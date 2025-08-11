import pandas as pd
import pinecone
from pinecone import Pinecone,ServerlessSpec
from tqdm.auto import tqdm
from dotenv import load_dotenv
import google.generativeai as genai
import os

load_dotenv()

pinecone_api_key=os.getenv("PINECONE_API_KEY")
google_api_key=os.getenv("GOOGLE_API_KEY")
pinecone_environment=os.getenv("PINECONE_ENVIRONMENT")

if not pinecone_api_key or not google_api_key:
    raise ValueError("Pinecone API key or google API key is not set in the environment variables.")

genai.configure(api_key=google_api_key)

pc=Pinecone(api_key=pinecone_api_key)

index_name='playlist-rag'
print(f"DEBUGGING: Initializing Pinecone client with key: '{pinecone_api_key}'")
print(f"DEBUGGING: Attempting to list indexes...")
print(f"DEBUGGING: Available indexes are: {pc.list_indexes()}")
embed_dimension= 768

if index_name in pc.list_indexes():
    pc.delete_index(index_name)
    print(f"Index '{index_name}' is deleted")
    
print(f"Creating new index '{index_name}'...")
pc.create_index(
    name=index_name,
    dimension=embed_dimension,
    metric='cosine',
    spec=ServerlessSpec(cloud='aws', region='us-east-1')
)
print(f"Index '{index_name}' created successfully.")


index = pc.Index(index_name)

#data loading
print("Loading data and genrating embeddings")
df=pd.read_csv('cleaned_lyrics.csv')

batch_size=100
vector_data=[]

def get_embeddings(texts):
    """
    Generates embeddings for a list of texts using th openai api.
    """
    response= genai.embed_content(
        content=texts,
        model="models/embedding-001"
        
    )
    embeddings = [embedding for embedding in response['embedding']]
    print(f"  > Received {len(embeddings)} embeddings from the API.")
    return embeddings
    



print("\nGenerating embeddings and upserting data to Pinecone")

for i in tqdm(range(0,len(df),batch_size)):
    i_end=min(i+batch_size,len(df))
    batch=df.iloc[i:i_end]
    
    lyrics_batch=batch['cleaned_lyrics'].tolist()
    ids_batch=[str(x) for x in batch.index]
    metadata_batch=[{'artist' : row['artist'],'song':row['song']}for _, row in batch.iterrows()]
    
    print(f"Processing batch {i //batch_size +1}/{len(df) // batch_size +1}...")
    embeddings=get_embeddings(lyrics_batch)
    vectors=list(zip(ids_batch,embeddings,metadata_batch))
    
    index.upsert(vectors)
    print(f" upserted {len(vectors)} vectors to the index")
    
print(f"data upseted successfully to index '{index_name}'.")

    

    
    
    


