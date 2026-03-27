from rest_framework import serializers
from .models import Post, PostMedia, Like, Repost, Bookmark, Report
from apps.users.serializers import UserMiniSerializer
import re


class PostMediaSerializer(serializers.ModelSerializer):
    url           = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model  = PostMedia
        fields = ['id', 'media_type', 'url', 'thumbnail_url', 'width', 'height', 'duration', 'order']

    def get_url(self, obj):
        return obj.url

    def get_thumbnail_url(self, obj):
        return obj.thumbnail_url


class PostSerializer(serializers.ModelSerializer):
    author      = UserMiniSerializer(read_only=True)
    media       = PostMediaSerializer(many=True, read_only=True)
    is_liked     = serializers.SerializerMethodField()
    is_reposted  = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    parent_author = serializers.SerializerMethodField()

    class Meta:
        model  = Post
        fields = [
            'id', 'author', 'body', 'post_type', 'media',
            'parent', 'parent_author', 'quoted_post',
            'likes_count', 'reposts_count', 'replies_count',
            'views_count', 'bookmarks_count',
            'is_liked', 'is_reposted', 'is_bookmarked',
            'is_pinned', 'created_at',
        ]
        read_only_fields = [
            'id', 'author', 'likes_count', 'reposts_count',
            'replies_count', 'views_count', 'bookmarks_count', 'created_at',
        ]

    def _user(self):
        request = self.context.get('request')
        return request.user if request and request.user.is_authenticated else None

    def get_is_liked(self, obj):
        user = self._user()
        if not user:
            return False
        return Like.objects.filter(user=user, post=obj).exists()

    def get_is_reposted(self, obj):
        user = self._user()
        if not user:
            return False
        return Repost.objects.filter(user=user, post=obj).exists()

    def get_is_bookmarked(self, obj):
        user = self._user()
        if not user:
            return False
        return Bookmark.objects.filter(user=user, post=obj).exists()

    def get_parent_author(self, obj):
        if obj.parent:
            return obj.parent.author.username
        return None


class CreatePostSerializer(serializers.ModelSerializer):
    media_files = serializers.ListField(
        child=serializers.FileField(), write_only=True, required=False
    )
    media_types = serializers.ListField(
        child=serializers.ChoiceField(choices=['image', 'video', 'gif']),
        write_only=True, required=False
    )

    class Meta:
        model  = Post
        fields = ['body', 'post_type', 'parent', 'quoted_post', 'media_files', 'media_types']

    def validate_body(self, value):
        if len(value.strip()) > 500:
            raise serializers.ValidationError('Post body cannot exceed 500 characters.')
        return value.strip()

    def validate(self, data):
        body  = data.get('body', '').strip()
        files = data.get('media_files', [])
        if not body and not files:
            raise serializers.ValidationError('Post must have text or media.')
        if len(files) > 4:
            raise serializers.ValidationError('Maximum 4 media files per post.')
        return data

    def create(self, validated_data):
        from .utils import extract_hashtags, process_mentions
        media_files = validated_data.pop('media_files', [])
        media_types = validated_data.pop('media_types', [])

        post = Post.objects.create(
            author=self.context['request'].user,
            **validated_data
        )

        # Attach media
        for i, (f, t) in enumerate(zip(media_files, media_types or ['image'] * len(media_files))):
            PostMedia.objects.create(post=post, file=f, media_type=t, order=i)

        # Extract and link hashtags
        extract_hashtags(post)
        process_mentions(post)

        return post


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Report
        fields = ['reason', 'detail']
