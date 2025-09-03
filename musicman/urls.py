from django.urls import path
from musicman import views

urlpatterns=[

    path('',views.music_player,name='musicplayer'),
    path('upload/', views.upload_song, name='upload_song'),
    path('register/',views.register,name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('playlists/',views.playlist_view, name='playlists'),
    path('toggle_like_song/', views.toggle_like_song, name='toggle_like_song'),
    path('favourites/', views.favourites_view, name='favourites'),
    path('playlist/<int:playlist_id>/', views.playlist_detail, name='playlist_detail'),
    path('toggle_like_genre/', views.toggle_like_genre, name='toggle_like_genre'),
    path('genre/<int:genre_id>/',views.playlist_by_genre, name='playlist_by_genre'),
    path('toggle_like_genre/<int:genre_id>/', views.toggle_like_genre, name='toggle_like_genre'),
    path('search/', views.search_view, name='search'),
    path('settings/', views.settings_view, name='settings'),
    path('profile/', views.profile_view, name='profile'),
    path('delete_song/<int:song_id>/', views.delete_song, name='delete_song'),
    path('create-playlist/', views.admin_create_playlist, name='admin_create_playlist'),
    path('modify/',views.admin_modify_view, name='admin_modify'),
    path('delete_playlist/<int:pk>/', views.delete_playlist, name='delete_playlist'),
    path('delete_genre/<int:pk>/', views.delete_genre, name='delete_genre'),
    path('extreme/',views.extreme,name='extreme'),
    path('spotisearch/',views.spotisearch,name='spotisearch'),

]