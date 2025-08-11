import pandas as pd
import re

def clean_lyrics(text):
    """
    This finction cleans string of lyrics and performs cleaning steps for th text data.
    """
    if not isinstance(text,str):
        return"" #handles missing data and will return empty str
    
    text=text.lower()
    text= re.sub(r'\[.*?\]','',text) #removes text in square bracket whicch is mostly chours or verse\
    text=re.sub(r'[^a-z0-0\s]','',text) #regex to keep only letters anumber ans spaces
    text=re.sub(r'\s+',' ',text)#removes extra spaces
    return text


df=pd.read_csv('C:/Users/Yuvik/OneDrive/Desktop/playlist_genrator/topSongsLyrics1950_2019.csv')
df.dropna(subset=['lyrics'],inplace=True)#drop rowsw where lyrics is missing

df['cleaned_lyrics']=df['lyrics'].apply(clean_lyrics) #apply clean lyrics function to clean the lyrics columns
df.to_csv('cleaned_lyrics.csv',index=False)
print(df[['lyrics','cleaned_lyrics']].head())