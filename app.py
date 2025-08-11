import streamlit as st
import requests
st.title("Playlist Generator")
st.markdown("Enter a prompt and th AI will generate a personalized playlist for you!")

st.subheader("Your Profile & Prompt")
user_id=st.number_input("Enter your User ID:",min_value=1,value=1,step=1)
prompt=st.text_area("Describe the type of playlist you want:",
                    "songs for a summer road trip with friends")

#generate button
if st.button("Generate Playlist"):
    if not prompt:
        st.error("Please enter a prompt.")
    else:
        with st.spinner("Generating your playlist.. this may takr a moment."):
            api_url="http://localhost:8000/generate-playlist"
            payload={ 
                "user_id":user_id,
                "prompt":prompt
            }
            
            try:
                print("printing the test payload here",api_url)
                response= requests.post(api_url,json=payload)
                response.raise_for_status()#raise excpetion for bad status
                
                playlist_data=response.json()
                
                #display results
                
                st.subheader(f"Generated Playlist for {playlist_data['user']}")
                st.markdown(f"**Prompt:** *{playlist_data['prompt']}*")
                
                #display the playlist as a numbered list
                
                for i, song in enumerate(playlist_data['playlist'],1):
                    st.write(f"{i}.{song}")
                    
            except requests.exceptions.RequestException as e:
                st.error(f"Error connecting to the API:{e}..Please ensure your fastapi is running")
            except Exception as e:
                st.error(f"An unexpected error occured:{e}")
                
                