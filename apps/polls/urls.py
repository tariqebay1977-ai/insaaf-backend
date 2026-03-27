from django.urls import path
from . import views

urlpatterns = [
    path('',                        views.PollListCreateView.as_view(), name='poll_list_create'),
    path('<uuid:id>/',              views.PollDetailView.as_view(),     name='poll_detail'),
    path('<uuid:poll_id>/vote/',    views.cast_vote,                    name='poll_vote'),
]
