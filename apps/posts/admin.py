from django.contrib import admin
from .models import Post, PostMedia, Like, Repost, Bookmark, Report, Hashtag


class PostMediaInline(admin.TabularInline):
    model  = PostMedia
    extra  = 0
    fields = ['media_type', 'file', 'thumbnail', 'order']


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display   = ['author', 'body_preview', 'post_type', 'likes_count', 'reposts_count', 'is_deleted', 'created_at']
    list_filter    = ['post_type', 'is_deleted', 'is_pinned']
    search_fields  = ['body', 'author__username']
    raw_id_fields  = ['author', 'parent', 'quoted_post']
    inlines        = [PostMediaInline]
    readonly_fields = ['likes_count', 'reposts_count', 'replies_count', 'views_count', 'created_at']

    def body_preview(self, obj):
        return obj.body[:60]
    body_preview.short_description = 'Body'


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display  = ['reporter', 'post', 'reason', 'resolved', 'created_at']
    list_filter   = ['reason', 'resolved']
    raw_id_fields = ['reporter', 'post']
    actions       = ['mark_resolved']

    def mark_resolved(self, request, queryset):
        queryset.update(resolved=True)
    mark_resolved.short_description = 'Mark selected reports as resolved'


@admin.register(Hashtag)
class HashtagAdmin(admin.ModelAdmin):
    list_display  = ['name', 'posts_count', 'created_at']
    search_fields = ['name']
    ordering      = ['-posts_count']
