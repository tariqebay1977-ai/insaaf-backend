from django.urls import path
from . import views

urlpatterns = [
    # Feed
    path('feed/',                              views.FeedView.as_view(),         name='post_feed'),
    path('search/',                            views.SearchPostsView.as_view(),   name='post_search'),
    path('trending/',                          views.trending_hashtags,           name='trending_hashtags'),
    path('bookmarks/',                         views.BookmarksView.as_view(),     name='post_bookmarks'),

    # CRUD
    path('',                                   views.CreatePostView.as_view(),    name='post_create'),
    path('<uuid:id>/',                         views.PostDetailView.as_view(),    name='post_detail'),
    path('<uuid:id>/replies/',                 views.PostRepliesView.as_view(),   name='post_replies'),

    # Actions
    path('<uuid:post_id>/like/',               views.like_toggle,                 name='post_like'),
    path('<uuid:post_id>/repost/',             views.repost_toggle,               name='post_repost'),
    path('<uuid:post_id>/bookmark/',           views.bookmark_toggle,             name='post_bookmark'),
    path('<uuid:post_id>/report/',             views.report_post,                 name='post_report'),

    # User posts
    path('user/<str:username>/',               views.UserPostsView.as_view(),     name='user_posts'),
]
