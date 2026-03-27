from rest_framework import serializers
from .models import Notification
from apps.users.serializers import UserMiniSerializer


class NotificationSerializer(serializers.ModelSerializer):
    actor    = UserMiniSerializer(read_only=True)
    post_id  = serializers.SerializerMethodField()
    post_preview = serializers.SerializerMethodField()

    class Meta:
        model  = Notification
        fields = ['id', 'actor', 'notif_type', 'post_id', 'post_preview', 'is_read', 'created_at']

    def get_post_id(self, obj):
        return str(obj.post.id) if obj.post else None

    def get_post_preview(self, obj):
        if obj.post and obj.post.body:
            return obj.post.body[:80] + ('…' if len(obj.post.body) > 80 else '')
        return None
