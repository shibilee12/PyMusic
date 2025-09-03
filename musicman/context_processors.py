def user_profile_data(request):
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        return {
            'username': request.user.username,
            'profile_image': getattr(profile, 'profile_image', None) if profile else None
        }
    return {
        'username': None,
        'profile_image': None
    }
