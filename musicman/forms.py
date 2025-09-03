from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from musicman.models import Song, Profile, CustomUser


# Song upload form
class SongForm(forms.ModelForm):
    class Meta:
        model = Song
        fields = ['title', 'artist', 'audio_file', 'cover_image', 'genre']


# Registration form using Django's default User model
class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


# Profile form to link additional info like image & phone
class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['profile_image', 'phone']


# Registration form using your CustomUser model
class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    profile_image = forms.ImageField(required=False)

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'password1', 'password2','profile_image']
