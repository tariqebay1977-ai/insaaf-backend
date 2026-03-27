from django.urls import path
from . import views

urlpatterns = [
    path('',                                  views.start_conversation,          name='message_start'),
    path('list/',                             views.ConversationListView.as_view(), name='conversation_list'),
    path('unread/',                           views.total_unread,                name='messages_unread'),
    path('<uuid:conv_id>/',                   views.MessageListView.as_view(),   name='message_list'),
    path('<uuid:conv_id>/send/',              views.SendMessageView.as_view(),   name='message_send'),
    path('<uuid:conv_id>/<uuid:msg_id>/delete/', views.delete_message,          name='message_delete'),
]
