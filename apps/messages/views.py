from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import F
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Conversation, Message, ConversationParticipant
from .serializers import ConversationSerializer, MessageSerializer, SendMessageSerializer


class ConversationListView(generics.ListAPIView):
    """GET /api/v1/messages/ — all conversations for the current user."""
    serializer_class   = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(
            participants=self.request.user
        ).prefetch_related('participants').order_by('-updated_at')


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def start_conversation(request):
    """
    POST /api/v1/messages/
    Body: { "username": "targetusername" }
    Gets or creates a conversation with that user.
    """
    from apps.users.models import User
    username = request.data.get('username', '').strip()
    if not username:
        return Response({'error': 'Username is required.'}, status=400)

    target = get_object_or_404(User, username=username, is_active=True)
    if target == request.user:
        return Response({'error': 'Cannot message yourself.'}, status=400)

    conv, created = Conversation.get_or_create_between(request.user, target)
    return Response(
        ConversationSerializer(conv, context={'request': request}).data,
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


class MessageListView(generics.ListAPIView):
    """GET /api/v1/messages/<conv_id>/ — paginated message history."""
    serializer_class   = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        conv = self._get_conv()
        # Mark as read when fetching
        ConversationParticipant.objects.filter(
            conversation=conv, user=self.request.user
        ).update(unread_count=0, last_read_at=timezone.now())
        return Message.objects.filter(
            conversation=conv, is_deleted=False
        ).select_related('sender').order_by('created_at')

    def _get_conv(self):
        return get_object_or_404(
            Conversation,
            id=self.kwargs['conv_id'],
            participants=self.request.user,
        )


class SendMessageView(generics.CreateAPIView):
    """POST /api/v1/messages/<conv_id>/send/ — REST fallback (WebSocket preferred)."""
    serializer_class   = SendMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser, JSONParser]

    def perform_create(self, serializer):
        conv = get_object_or_404(
            Conversation,
            id=self.kwargs['conv_id'],
            participants=self.request.user,
        )
        msg = serializer.save(sender=self.request.user, conversation=conv)

        # Update conversation preview
        Conversation.objects.filter(pk=conv.pk).update(
            last_message_text=msg.body[:200],
            last_message_at=timezone.now(),
            last_message_sender=self.request.user,
            updated_at=timezone.now(),
        )
        # Increment unread for other participant
        ConversationParticipant.objects.filter(
            conversation=conv
        ).exclude(user=self.request.user).update(
            unread_count=F('unread_count') + 1
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            MessageSerializer(serializer.instance, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated])
def delete_message(request, conv_id, msg_id):
    msg = get_object_or_404(
        Message,
        id=msg_id,
        conversation_id=conv_id,
        sender=request.user,
    )
    msg.is_deleted = True
    msg.body = 'This message was deleted.'
    msg.save(update_fields=['is_deleted', 'body'])
    return Response({'success': True})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def total_unread(request):
    """Total unread message count across all conversations."""
    from django.db.models import Sum
    result = ConversationParticipant.objects.filter(
        user=request.user
    ).aggregate(total=Sum('unread_count'))
    return Response({'total_unread': result['total'] or 0})
