from django.contrib import admin
from .models import Poll, PollOption, PollVote


class PollOptionInline(admin.TabularInline):
    model  = PollOption
    extra  = 0
    fields = ['text', 'votes', 'order']
    readonly_fields = ['votes']


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display  = ['question', 'author', 'total_votes', 'expires_at', 'created_at']
    search_fields = ['question', 'author__username']
    raw_id_fields = ['author']
    inlines       = [PollOptionInline]
    readonly_fields = ['total_votes', 'created_at']
