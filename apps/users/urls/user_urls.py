# apps/users/urls/user_urls.py
from django.urls import path
from apps.users.views import (
    MeView, 
    UserProfileView,
    follow_toggle, 
    block_toggle, 
    mute_toggle,
    FollowersListView, 
    FollowingListView, 
    UserSearchView,  # Use UserSearchView instead of SearchUsersView
)

urlpatterns = [
    path('me/', MeView.as_view(), name='user_me'),
    path('search/', UserSearchView.as_view(), name='user_search'),  # Only one search URL
    path('<str:username>/', UserProfileView.as_view(), name='user_profile'),
    path('<str:username>/follow/', follow_toggle, name='user_follow'),
    path('<str:username>/block/', block_toggle, name='user_block'),
    path('<str:username>/mute/', mute_toggle, name='user_mute'),
    path('<str:username>/followers/', FollowersListView.as_view(), name='user_followers'),
    path('<str:username>/following/', FollowingListView.as_view(), name='user_following'),
]