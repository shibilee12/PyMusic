# musicman/spotify_api.py
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import os

SPOTIFY_CLIENT_ID = 'your-client-id'
SPOTIFY_CLIENT_SECRET = 'your-client-secret'

client_credentials_manager = SpotifyClientCredentials(
    client_id=SPOTIFY_CLIENT_ID,
    client_secret=SPOTIFY_CLIENT_SECRET
)

sp = spotipy.Spotify(client_credentials_manager=client_credentials_manager)

def search_spotify_tracks(query):
    results = sp.search(q=query, type='track', limit=10)
    tracks = results['tracks']['items']
    return [{
        'name': track['name'],
        'artist': track['artists'][0]['name'],
        'preview_url': track['preview_url'],
        'cover': track['album']['images'][0]['url'] if track['album']['images'] else None
    } for track in tracks]
