from django.contrib import admin
from .models import Conversation, Message, ConversationParticipant


class ParticipantInline(admin.TabularInline):
    model  = ConversationParticipant
    extra  = 0
    fields = ['user', 'unread_count', 'is_muted']


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display  = ['id', 'last_message_text', 'last_message_at', 'updated_at']
    inlines       = [ParticipantInline]
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display  = ['sender', 'conversation', 'body_preview', 'is_deleted', 'created_at']
    list_filter   = ['is_deleted']
    search_fields = ['sender__username', 'body']
    raw_id_fields = ['sender', 'conversation']

    def body_preview(self, obj):
        return obj.body[:60]
    body_preview.short_description = 'Message'
