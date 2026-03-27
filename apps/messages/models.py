import uuid
from django.db import models
from django.conf import settings


class Conversation(models.Model):
    """
    A private 1-to-1 conversation between two users.
    The room is keyed by a deterministic sorted pair so we never
    create duplicate conversations for the same two users.
    """
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='conversations',
        through='ConversationParticipant',
    )
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True, db_index=True)

    # Cached last message for conversation list preview
    last_message_text   = models.TextField(blank=True)
    last_message_at     = models.DateTimeField(null=True, blank=True)
    last_message_sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+'
    )

    class Meta:
        db_table = 'conversations'
        ordering = ['-updated_at']

    def __str__(self):
        return f'Conversation {self.id}'

    @staticmethod
    def get_or_create_between(user_a, user_b):
        """Return existing conversation or create one."""
        existing = Conversation.objects.filter(
            participants=user_a
        ).filter(
            participants=user_b
        ).first()
        if existing:
            return existing, False

        conv = Conversation.objects.create()
        ConversationParticipant.objects.create(conversation=conv, user=user_a)
        ConversationParticipant.objects.create(conversation=conv, user=user_b)
        return conv, True


class ConversationParticipant(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    unread_count = models.PositiveIntegerField(default=0)
    is_muted     = models.BooleanField(default=False)
    joined_at    = models.DateTimeField(auto_now_add=True)
    last_read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table       = 'conversation_participants'
        unique_together = ('conversation', 'user')


class Message(models.Model):
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    body         = models.TextField(max_length=2000)
    media        = models.FileField(upload_to='messages/media/', null=True, blank=True)
    media_type   = models.CharField(max_length=10, blank=True)  # image/video

    is_deleted   = models.BooleanField(default=False)
    read_by      = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='read_messages',
        blank=True,
    )
    created_at   = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'messages'
        ordering = ['created_at']
        indexes  = [
            models.Index(fields=['conversation', 'created_at']),
        ]

    def __str__(self):
        return f'{self.sender.username}: {self.body[:40]}'
