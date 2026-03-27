import uuid
from django.db import models
from django.conf import settings


class Notification(models.Model):
    TYPE_CHOICES = [
        ('like',      'Like'),
        ('repost',    'Repost'),
        ('follow',    'Follow'),
        ('reply',     'Reply'),
        ('mention',   'Mention'),
        ('quote',     'Quote'),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient  = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications'
    )
    actor      = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_notifications'
    )
    notif_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    post       = models.ForeignKey(
        'posts.Post', null=True, blank=True, on_delete=models.CASCADE, related_name='notifications'
    )
    is_read    = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes  = [
            models.Index(fields=['recipient', '-created_at']),
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f'{self.actor} → {self.recipient} [{self.notif_type}]'
