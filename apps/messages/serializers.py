from rest_framework import serializers
from .models import Conversation, Message, ConversationParticipant
from apps.users.serializers import UserMiniSerializer


class MessageSerializer(serializers.ModelSerializer):
    sender     = UserMiniSerializer(read_only=True)
    media_url  = serializers.SerializerMethodField()
    is_mine    = serializers.SerializerMethodField()

    class Meta:
        model  = Message
        fields = ['id', 'sender', 'body', 'media_url', 'media_type', 'is_mine', 'created_at']
        read_only_fields = ['id', 'sender', 'created_at']

    def get_media_url(self, obj):
        return obj.media.url if obj.media else None

    def get_is_mine(self, obj):
        request = self.context.get('request')
        return request and obj.sender == request.user


class SendMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Message
        fields = ['body', 'media', 'media_type']

    def validate_body(self, value):
        if not value.strip():
            raise serializers.ValidationError('Message cannot be empty.')
        return value.strip()


class ConversationSerializer(serializers.ModelSerializer):
    other_user   = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model  = Conversation
        fields = ['id', 'other_user', 'last_message', 'unread_count', 'updated_at']

    def _me(self):
        return self.context['request'].user

    def get_other_user(self, obj):
        other = obj.participants.exclude(id=self._me().id).first()
        return UserMiniSerializer(other).data if other else None

    def get_last_message(self, obj):
        if obj.last_message_text:
            return {
                'text':      obj.last_message_text[:80],
                'sent_at':   obj.last_message_at,
                'is_mine':   obj.last_message_sender == self._me() if obj.last_message_sender else False,
            }
        return None

    def get_unread_count(self, obj):
        try:
            participant = obj.conversationparticipant_set.get(user=self._me())
            return participant.unread_count
        except Exception:
            return 0
