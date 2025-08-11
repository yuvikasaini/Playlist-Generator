from fastapi import FastAPI, Depends, HTTPException, Body
from pydantic import BaseModel
from typing import List, Optional, TypedDict
from langgraph.graph import StateGraph, START
import os
from dotenv import load_dotenv
from pinecone import Pinecone
import google.generativeai as genai
from database import User, create_db_and_tables, Session, engine
from sqlmodel import select
from contextlib import asynccontextmanager

# --- Configuration ---
load_dotenv()

# Get API keys from the .env file
pinecone_api_key = os.getenv("PINECONE_API_KEY")
google_api_key = os.getenv("GOOGLE_API_KEY")

if not pinecone_api_key or not google_api_key:
    raise ValueError("API keys not found. Please check your .env file.")

# Initialize the Gemini and Pinecone clients
genai.configure(api_key=google_api_key)
pc = Pinecone(api_key=pinecone_api_key)

# Define the lifespan event handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup tasks
    print("Application starting up...")
    create_db_and_tables()
    print("Startup complete.")
    yield
    # Shutdown tasks (none for this app, but useful to have)
    print("Application shutting down...")

app = FastAPI(lifespan=lifespan)

# --- Database & LLM Initialization ---
def get_session():
    with Session(engine) as session:
        yield session

llm_model = genai.GenerativeModel('gemini-1.5-flash-latest')
index_name = 'playlist-rag'

# Check if the Pinecone index exists
if index_name not in [index_info['name'] for index_info in pc.list_indexes()]:
    raise Exception(f"Index '{index_name}' does not exist. Please run rag.py first.")

pinecone_index = pc.Index(index_name)
embedding_model = "models/embedding-001"

# --- LangGraph State Definition ---
# This dictionary will hold the state as it passes between nodes
class PlaylistGeneratorState(TypedDict):
    user_id: int
    prompt: str
    user_profile: Optional[User]
    relevant_songs: List[str]
    playlist: Optional[List[str]]

# --- LangGraph Nodes (The steps of our process) ---
def retrieve_songs(state: PlaylistGeneratorState) -> PlaylistGeneratorState:
    """
    Node 1: Generates embeddings for a query and retrieves similar songs from Pinecone.
    """
    print("Node: Retrieving songs from Pinecone...")
    query_text = state['prompt']

    try:
        query_vector = genai.embed_content(
            model=embedding_model,
            content=query_text
        )['embedding']
        
        results = pinecone_index.query(
            vector=query_vector,
            top_k=5,
            include_metadata=True
        )
        
        songs = []
        for match in results.matches:
            artist = match.metadata.get('artist', 'Unknown Artist')
            song = match.metadata.get('song', 'Unknown Song')
            songs.append(f"Artist: {artist}, Song: {song}")
        
        state['relevant_songs'] = songs
        return state
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving songs from Pinecone: {e}")

def generate_playlist(state: PlaylistGeneratorState) -> PlaylistGeneratorState:
    """
    Node 2: Combines the user prompt and retrieved songs to generate a playlist with Gemini.
    """
    print("Node: Generating playlist with Gemini LLM...")
    user_profile = state['user_profile']
    context = "\nBased on these songs:\n" + "\n".join(state['relevant_songs'])
    
    full_prompt = (
        f"You are a music expert. Your task is to generate a playlist of 5 songs for the user "
        f"based on their prompt, and some relevant songs from a lyrics database. "
        f"Do not mention the source songs in your response. "
        f"The user's prompt is: '{state['prompt']}'. "
        f"The user's profile is as follows: Age={user_profile.age}, Gender={user_profile.gender}, "
        f"Favorite Genre={user_profile.favorite_genre}, Preferred Mood={user_profile.preferred_mood}. "
        f"The playlist should match the user's prompt and profile. "
        f"Format the output as a numbered list with the song title and artist. "
        f"If the provided songs are not relevant, ignore them and suggest appropriate songs instead. "
        f"Context from relevant songs: '{context}'"
    )
    
    try:
        response = llm_model.generate_content(full_prompt)
        playlist_text = response.text.strip()
        playlist_lines = [line.strip() for line in playlist_text.split('\n') if line.strip()]
        
        state['playlist'] = playlist_lines
        return state
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating playlist: {e}")

# --- Graph Construction ---
graph_builder = StateGraph(PlaylistGeneratorState)
graph_builder.add_node("retrieve", retrieve_songs)
graph_builder.add_node("generate", generate_playlist)
graph_builder.add_edge("retrieve", "generate")
graph_builder.set_entry_point("retrieve")
app_graph = graph_builder.compile()

# --- API Models and Endpoints ---
class PromptRequest(BaseModel):
    user_id: int
    prompt: str
    
class PlaylistResponse(BaseModel):
    user: str
    prompt: str
    playlist: List[str]
    
@app.get("/")
def read_root():
    return {"message": "LangGraph Playlist Generator API is running!"}

@app.post("/generate-playlist", response_model=PlaylistResponse)
def generate_playlist_endpoint(request: PromptRequest, session: Session = Depends(get_session)):
    """
    Triggers the LangGraph to generate a personalized playlist.
    """
    try:
        user = session.get(User, request.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        initial_state = {
            "user_id": request.user_id,
            "prompt": request.prompt,
            "user_profile": user,
            "relevant_songs": [],
            "playlist": None
        }
        print(f"User '{user.username}' requested a playlist with prompt: '{request.prompt}'")
        final_state = app_graph.invoke(initial_state)
        print(f"Generated playlist for user '{user.username}':\n{final_state['playlist']}")
        return PlaylistResponse(
            user=user.username,
            prompt=request.prompt,
            playlist=final_state['playlist']
        )
    except Exception as e:
        print("ERROR in /generate-playlist:", e)
        raise