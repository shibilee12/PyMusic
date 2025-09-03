from django.db import models
from django.contrib.auth.models import AbstractUser
from mutagen.mp3 import MP3
from mutagen.wave import WAVE
import os
from django.conf import settings



class Genre(models.Model):
    name = models.CharField(max_length=100)
   
    def __str__(self):
        return self.name

class FavouriteGenre(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE)
    added_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ❤️ Genre: {self.genre.name}"

class Playlist(models.Model):
    name = models.CharField(max_length=100)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE)
    songs = models.ManyToManyField('Song', related_name='playlists')  


    def __str__(self):
        return self.name


class Song(models.Model):
    title = models.CharField(max_length=255)
    artist = models.CharField(max_length=255)
    audio_file = models.FileField(upload_to='songs/')
    cover_image = models.ImageField(upload_to='covers/')
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    duration = models.CharField(max_length=10, blank=True)  # format: mm:ss
    liked_by = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="liked_songs", blank=True)

    

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.audio_file and not self.duration:
            file_path = self.audio_file.path
            ext = os.path.splitext(file_path)[1].lower()

            try:
                if ext == '.mp3':
                    audio = MP3(file_path)
                elif ext == '.wav':
                    audio = WAVE(file_path)
                else:
                    audio = None

                if audio and audio.info:
                    total_seconds = int(audio.info.length)
                    minutes = total_seconds // 60
                    seconds = total_seconds % 60
                    self.duration = f"{minutes}:{seconds:02d}"
                    super().save(update_fields=['duration'])
            except Exception as e:
                print(f"Error calculating duration: {e}")

    def __str__(self):
        return f"{self.title} by {self.artist}"


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    profile_image =  models.ImageField(upload_to='profile_images/', null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f'{self.user.username} Profile'


class CustomUser(AbstractUser):
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    profile_image = models.ImageField(upload_to='profile_pics/', default='default.jpg')

    def __str__(self):
        return self.username

from django.db import models


class FavouriteSong(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favourite_songs')
    song = models.ForeignKey('Song', on_delete=models.CASCADE )
    added_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ❤️ {self.song.title}"
    



