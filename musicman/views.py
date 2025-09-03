from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from .models import Song, Playlist, Genre,FavouriteGenre,Profile
from .forms import CustomUserCreationForm, SongForm
from django.http import Http404
from django.db.models import Q
from django.conf import settings
from django.contrib.auth.backends import ModelBackend 
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages

# =========================
# AUTHENTICATION VIEWS
# =========================

from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        profile = Profile.objects.create(user=instance)
    else:
        profile = Profile.objects.get(user=instance)

    # Now safely update profile image if exists
    if hasattr(instance, 'profile_image'):
        profile.profile_image = instance.profile_image
        profile.save()

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)  # Include FILES for profile image
        if form.is_valid():
            user = form.save()
            # Explicitly set the backend for login
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)
            return redirect('musicplayer')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})



def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('musicplayer')
        else:
            return render(request, 'login.html', {'error': 'Invalid credentials'})
    return render(request, 'login.html')

@login_required
def profile_view(request):
    user = request.user
    liked_songs = Song.objects.filter(liked_by=user)
    liked_genres = FavouriteGenre.objects.filter(user=user).values_list('genre', flat=True)
    return render(request, 'profile.html', {
        'user': user,
        'liked_songs': liked_songs,
        'liked_genres': liked_genres,
        'profile_image': request.user.profile_image.url if request.user.profile_image else None,
    })


def logout_view(request):
    logout(request)
    return redirect('login')

# =========================
# MAIN PLAYER VIEW
# =========================

def music_player(request):
    songs = Song.objects.all()
    return render(request, 'advancdplay.html', {
        'songs': songs,
        'username': request.user.username,
        'profile_image': request.user.profile_image.url if request.user.profile_image else None,
    })


# =========================
# SONG UPLOAD
# =========================
@login_required
@staff_member_required
def upload_song(request):
    if request.method == 'POST':
        form = SongForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('upload_song')
    else:
        form = SongForm()

    songs = Song.objects.all().order_by('-created_at')
    return render(request, 'upload_song.html', {'form': form, 'songs': songs})


# =========================
# PLAYLIST AND GENRE VIEWS
# =========================
def playlist_view(request):
    genre_id = request.GET.get('genre')
    playlist_id = request.GET.get('playlist')
    genre_id_int = None
    playlist_id_int = None

    playlists = Playlist.objects.select_related('genre').prefetch_related('songs').all().order_by('name')
    genres = Genre.objects.all().order_by('name')

    liked_genre_ids = []
    if request.user.is_authenticated:
        liked_genre_ids = FavouriteGenre.objects.filter(user=request.user).values_list('genre_id', flat=True)

    # Default: all songs
    songs = Song.objects.select_related('genre').all().order_by('title')

    # Filter by genre
    if genre_id:
        try:
            genre_id_int = int(genre_id)
            songs = songs.filter(genre_id=genre_id_int)
            playlists = playlists.filter(genre_id=genre_id_int)
        except ValueError:
            raise Http404("Invalid genre ID")

    
    elif playlist_id:
        try:
            playlist_id_int = int(playlist_id)
            playlist = Playlist.objects.prefetch_related('songs').get(id=playlist_id_int)
            songs = playlist.songs.all().order_by('title')
        except (ValueError, Playlist.DoesNotExist):
            raise Http404("Invalid playlist ID")

    context = {
        'playlists': playlists,
        'songs': songs,
        'genres': genres,
        'selected_genre_id': genre_id_int,
        'liked_genre_ids': liked_genre_ids,
        'user_playlists': Playlist.objects.filter(user=request.user) if request.user.is_authenticated else [],
        'profile_image': request.user.profile_image.url if request.user.profile_image else None
    }
    return render(request, 'playlists.html', context)


from django.shortcuts import render, redirect
from .models import Playlist, Genre, Song  # Ensure Song is imported
def create_playlist(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        genre_id = request.POST.get('genre')
        genre = Genre.objects.get(id=genre_id) if genre_id else None

        # Create playlist first
        playlist = Playlist.objects.create(name=name, user=request.user, genre=genre)

        # Get selected song IDs
        song_ids = request.POST.getlist('songs')  # not 'songs[]'
        print("Selected Song IDs:", song_ids)  # Debug

        if song_ids:
            songs = Song.objects.filter(id__in=song_ids)
            playlist.songs.set(songs)

        return redirect('playlist_view')

    genres = Genre.objects.all()
    query = request.GET.get('q')
    if query:
        songs = Song.objects.filter(title__icontains=query)
    else:
        songs = Song.objects.all()

    return render(request, 'create_playlist.html', {
        'genres': genres,
        'songs': songs,
        'query': query
    })



@login_required
def playlist_detail(request, playlist_id):
    playlist = get_object_or_404(Playlist, id=playlist_id)
    songs = playlist.songs.all()
    return render(request, 'playlist_detail.html', {
        'playlist': playlist,
        'songs': songs,
    })

# =========================
# FAVORITES / LIKE SYSTEM
# =========================


from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import FavouriteSong

@require_POST
@login_required
def toggle_like_song(request):
    song_id = request.POST.get('song_id')
    user = request.user

    try:
        song = Song.objects.get(id=song_id)
    except Song.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Song not found'}, status=404)

    if user in song.liked_by.all():
        # Remove like
        song.liked_by.remove(user)
        FavouriteSong.objects.filter(user=user, song=song).delete()
        liked = False
    else:
        # Add like
        song.liked_by.add(user)
        FavouriteSong.objects.get_or_create(user=user, song=song)
        liked = True

    return JsonResponse({'status': 'success', 'liked': liked})

@login_required
def favourites_view(request):
    user = request.user
    favorite_songs = FavouriteSong.objects.filter(user=user).select_related('song')
    favorite_genres = FavouriteGenre.objects.filter(user=user).select_related('genre')
    songs = [entry.song for entry in favorite_songs]
    genres = [entry.genre for entry in favorite_genres]
    return render(request, 'favourites.html', {'songs': songs,
                                               'genres': genres,
                                               'profile_image': request.user.profile_image.url if request.user.profile_image else None})




from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
@login_required
def toggle_like_genre(request):
    if request.method == 'POST':
        genre_id = request.POST.get('genre_id')

        try:
            genre = Genre.objects.get(id=genre_id)
        except Genre.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Genre not found'}, status=404)

        fav, created = FavouriteGenre.objects.get_or_create(user=request.user, genre=genre)

        if not created:
            fav.delete()
            liked = False
        else:
            liked = True

        return JsonResponse({'status': 'success', 'liked': liked})

    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)



def playlist_by_genre(request, genre_id):
    genre = get_object_or_404(Genre, id=genre_id)
    songs = Song.objects.filter(genre=genre)

    context = {
        'genre': genre,
        'songs': songs,
    }

    return render(request, 'playlist_by_genre.html', context)

'''
def search_view(request):
    query = request.GET.get('q', '').strip()
    songs = []
    genres = []

    if query:
        songs = Song.objects.filter(
            Q(title__icontains=query) | Q(artist__icontains=query)
        )
        genres = Genre.objects.filter(name__icontains=query)

    return render(request, 'search.html', {
        'query': query,
        'songs': songs,
        'genres': genres,
    })'''







from .spotify_helper import get_spotify_client
'''
def search_view(request):
    query = request.GET.get('q', '').strip()
    songs = []
    genres = []
    spotify_results = []
    youtube_results = []
     
    if query:
        # Local DB search
        songs = Song.objects.filter(Q(title__icontains=query) | Q(artist__icontains=query))
        genres = Genre.objects.filter(name__icontains=query)

        # Spotify search
        try:
            sp = get_spotify_client()
            results = sp.search(q=query, type='track', limit=15)
            all_tracks = results.get('tracks', {}).get('items', [])
            spotify_results = [t for t in all_tracks if t.get('preview_url')]

        except Exception as e:
            print("Spotify error:", str(e))

    return render(request, 'search.html', {
        'query': query,
        'songs': songs,
        'genres': genres,
        'spotify_results': spotify_results,
    })
'''

from youtubesearchpython import VideosSearch
def search_view(request):
    query = request.GET.get('q', '').strip()
    songs = []
    genres = []
    spotify_results = []
    youtube_results = []

    if query:
        songs = Song.objects.filter(Q(title__icontains=query) | Q(artist__icontains=query))
        genres = Genre.objects.filter(name__icontains=query)

        # Spotify
        try:
            sp = get_spotify_client()
            results = sp.search(q=query, type='track', limit=15)
            spotify_results = results.get('tracks', {}).get('items', [])
            print("Spotify:", [t['name'] for t in spotify_results])
        except Exception as e:
            print("Spotify error:", str(e))

        # YouTube
        try:
            yt = VideosSearch(query, limit=5)
            raw_results = yt.result().get("result", [])
            print("YouTube raw results:", raw_results)  # ← CHECK THIS
            youtube_results = [
                {
                    "id": v["id"],
                    "title": v["title"],
                    "channel": {"name": v.get("channel", {}).get("name", "Unknown")}
                }
                for v in raw_results
            ]
        except Exception as e:
            print("YouTube error:", str(e))

    return render(request, 'search.html', {
        'query': query,
        'songs': songs,
        'genres': genres,
        'spotify_results': spotify_results,
        'youtube_results': youtube_results,
    })



@login_required
def settings_view(request):
    return render(request, 'settings.html' )

@login_required
@staff_member_required
def delete_song(request, song_id):
    song = get_object_or_404(Song, id=song_id)
    if request.method == 'POST':
        song.delete()
        return redirect('upload_song')  
    return render(request, 'confirm_delete_song.html', {'song': song})

from django.shortcuts import render, redirect, get_object_or_404
from .models import Playlist, Genre, Song
from django.contrib import messages



@login_required
def admin_create_playlist(request):
    songs = Song.objects.all()
    query = request.GET.get('q', '')

    if query:
        songs = songs.filter(title__icontains=query)

    if request.method == 'POST':
        name = request.POST.get('name')
        song_ids = request.POST.getlist('songs')

        if not name:
            messages.error(request, "Playlist name is required.")
            return redirect('admin_create_playlist')

        # Create or get genre using the playlist name
        genre, created = Genre.objects.get_or_create(name=name)

        # Create playlist and set songs properly
        playlist = Playlist.objects.create(name=name, user=request.user, genre=genre)
        playlist.songs.set(Song.objects.filter(id__in=song_ids))  # FIXED LINE

        messages.success(request, "Playlist created successfully.")
        return redirect('playlists')

    return render(request, 'admin_create_playlist.html', {
        'songs': songs,
        'query': query
    })

# Delete playlist
def delete_playlist(request, pk):
    playlist = get_object_or_404(Playlist, pk=pk)
    playlist.delete()
    messages.success(request, 'Playlist deleted successfully.')
    return redirect('admin_modify')

# Delete genre
def delete_genre(request, pk):
    genre = get_object_or_404(Genre, pk=pk)
    genre.delete()
    messages.success(request, 'Genre deleted successfully.')
    return redirect('admin_modify')


@staff_member_required
@login_required
def admin_modify_view(request):
    query = request.GET.get("query")
    search_type = request.GET.get("search_type")
    results = None
    all_songs = Song.objects.all()

    # Search logic
    if query and search_type:
        if search_type == "playlist":
            results = Playlist.objects.filter(name__icontains=query).first()
        elif search_type == "genre":
            results = Genre.objects.filter(name__icontains=query).first()
        elif search_type == "song":
            results = Song.objects.filter(title__icontains=query).first()

    # Handle POST actions
    if request.method == "POST":
        if "update_genre" in request.POST:
            genre_id = request.POST.get("genre_id")
            new_name = request.POST.get("new_genre_name")
            genre = get_object_or_404(Genre, id=genre_id)
            genre.name = new_name
            genre.save()
            messages.success(request, "Genre updated.")

        elif "update_playlist" in request.POST:
            playlist_id = request.POST.get("playlist_id")
            new_name = request.POST.get("new_playlist_name")
            playlist = get_object_or_404(Playlist, id=playlist_id)
            playlist.name = new_name
            playlist.save()
            messages.success(request, "Playlist updated.")

        elif "add_song" in request.POST:
            playlist = get_object_or_404(Playlist, id=request.POST.get("playlist_id"))
            song = get_object_or_404(Song, id=request.POST.get("add_song_id"))
            playlist.songs.add(song)
            messages.success(request, f"Added {song.title} to {playlist.name}")

        elif "remove_song" in request.POST:
            playlist = get_object_or_404(Playlist, id=request.POST.get("playlist_id"))
            song = get_object_or_404(Song, id=request.POST.get("remove_song_id"))
            playlist.songs.remove(song)
            messages.success(request, f"Removed {song.title} from {playlist.name}")

        return redirect('admin_modify')  # Prevent resubmission

    return render(request, "modify.html", {
        "search_type": search_type,
        "query": query,
        "results": results,
        "all_songs": all_songs,
    })

from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
import json

from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse

def extreme(request):
    songs = Song.objects.all()
    db_songs = [
        {
            "title": song.title,
            "artist": song.artist,
            "audio_file": song.audio_file.url,
            "cover_image": song.cover_image.url if song.cover_image else ""
        }
        for song in songs
    ]
    context = {
        'db_songs': songs,
        'db_songs_json': json.dumps(db_songs, cls=DjangoJSONEncoder)
    }
    return render(request, "extreme.html", context)


from .spotify_api import search_spotify_tracks

def spotisearch(request):
    query = request.GET.get('q')
    results = []
    if query:
        results = search_spotify_tracks(query)
    return render(request, 'spotify.html', {'results': results,
                                            'query': query})
