from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Post, Like, Repost, Bookmark, Report
from .serializers import PostSerializer, CreatePostSerializer, ReportSerializer
from .utils import get_feed_queryset
from insaaf_backend.permissions import IsOwnerOrReadOnly
from apps.notifications.tasks import (
    send_like_notification, send_repost_notification, send_reply_notification
)


# ─── Feed ─────────────────────────────────────────────────────────────────────
class FeedView(generics.ListAPIView):
    """
    GET /api/v1/posts/feed/?type=for_you   — ranked feed
    GET /api/v1/posts/feed/?type=following — chronological
    """
    serializer_class   = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        feed_type = self.request.query_params.get('type', 'for_you')
        return get_feed_queryset(self.request.user, feed_type)


# ─── Create Post ──────────────────────────────────────────────────────────────
class CreatePostView(generics.CreateAPIView):
    serializer_class   = CreatePostSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser, JSONParser]

    def perform_create(self, serializer):
        post = serializer.save()
        # Update user post count
        from apps.users.models import User
        User.objects.filter(pk=self.request.user.pk).update(posts_count=F('posts_count') + 1)
        # If reply, notify parent author
        if post.post_type == 'reply' and post.parent:
            send_reply_notification.delay(
                str(post.author.id),
                str(post.parent.author.id),
                str(post.id)
            )
            Post.objects.filter(pk=post.parent.pk).update(replies_count=F('replies_count') + 1)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            PostSerializer(serializer.instance, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )


# ─── Single Post ──────────────────────────────────────────────────────────────
class PostDetailView(generics.RetrieveDestroyAPIView):
    serializer_class   = PostSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    lookup_field       = 'id'

    def get_queryset(self):
        return Post.objects.filter(is_deleted=False).select_related('author').prefetch_related('media')

    def perform_destroy(self, instance):
        instance.soft_delete()
        from apps.users.models import User
        User.objects.filter(pk=instance.author.pk).update(posts_count=F('posts_count') - 1)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # Increment view count async-safe
        Post.objects.filter(pk=instance.pk).update(views_count=F('views_count') + 1)
        return Response(self.get_serializer(instance).data)


# ─── Post Replies ─────────────────────────────────────────────────────────────
class PostRepliesView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        post = get_object_or_404(Post, id=self.kwargs['id'], is_deleted=False)
        return Post.objects.filter(
            parent=post, post_type='reply', is_deleted=False
        ).select_related('author').prefetch_related('media').order_by('-likes_count', '-created_at')


# ─── Like / Unlike ────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def like_toggle(request, post_id):
    post = get_object_or_404(Post, id=post_id, is_deleted=False)
    like, created = Like.objects.get_or_create(user=request.user, post=post)

    if not created:
        like.delete()
        Post.objects.filter(pk=post.pk).update(likes_count=F('likes_count') - 1)
        return Response({'success': True, 'liked': False, 'likes_count': post.likes_count - 1})

    Post.objects.filter(pk=post.pk).update(likes_count=F('likes_count') + 1)
    if post.author != request.user:
        send_like_notification.delay(str(request.user.id), str(post.author.id), str(post.id))
    return Response({'success': True, 'liked': True, 'likes_count': post.likes_count + 1})


# ─── Repost / Un-repost ───────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def repost_toggle(request, post_id):
    post = get_object_or_404(Post, id=post_id, is_deleted=False)
    repost, created = Repost.objects.get_or_create(user=request.user, post=post)

    if not created:
        repost.delete()
        Post.objects.filter(pk=post.pk).update(reposts_count=F('reposts_count') - 1)
        return Response({'success': True, 'reposted': False})

    Post.objects.filter(pk=post.pk).update(reposts_count=F('reposts_count') + 1)
    if post.author != request.user:
        send_repost_notification.delay(str(request.user.id), str(post.author.id), str(post.id))
    return Response({'success': True, 'reposted': True})


# ─── Bookmark / Un-bookmark ───────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def bookmark_toggle(request, post_id):
    post = get_object_or_404(Post, id=post_id, is_deleted=False)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, post=post)

    if not created:
        bookmark.delete()
        Post.objects.filter(pk=post.pk).update(bookmarks_count=F('bookmarks_count') - 1)
        return Response({'success': True, 'bookmarked': False})

    Post.objects.filter(pk=post.pk).update(bookmarks_count=F('bookmarks_count') + 1)
    return Response({'success': True, 'bookmarked': True})


# ─── My Bookmarks ─────────────────────────────────────────────────────────────
class BookmarksView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Post.objects.filter(
            bookmarks__user=self.request.user, is_deleted=False
        ).select_related('author').prefetch_related('media').order_by('-bookmarks__created_at')


# ─── Report Post ─────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def report_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, is_deleted=False)
    if Report.objects.filter(reporter=request.user, post=post).exists():
        return Response({'error': 'Already reported.'}, status=400)
    serializer = ReportSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(reporter=request.user, post=post)
    return Response({'success': True, 'message': 'Post reported.'})


# ─── User Posts ───────────────────────────────────────────────────────────────
class UserPostsView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from apps.users.models import User
        user = get_object_or_404(User, username=self.kwargs['username'])
        return Post.objects.filter(
            author=user, is_deleted=False, post_type__in=['post', 'quote']
        ).select_related('author').prefetch_related('media').order_by('-created_at')


# ─── Trending Hashtags ────────────────────────────────────────────────────────
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def trending_hashtags(request):
    from .models import Hashtag
    tags = Hashtag.objects.order_by('-posts_count')[:20]
    data = [{'name': t.name, 'posts_count': t.posts_count} for t in tags]
    return Response({'success': True, 'results': data})


# ─── Search Posts ────────────────────────────────────────────────────────────
class SearchPostsView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        if not q:
            return Post.objects.none()
        return Post.objects.filter(
            body__icontains=q, is_deleted=False
        ).select_related('author').prefetch_related('media').order_by('-created_at')
