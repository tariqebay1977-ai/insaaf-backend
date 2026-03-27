import re
from django.db.models import F


def extract_hashtags(post):
    """Parse #hashtags from post body and link them."""
    from .models import Hashtag, PostHashtag
    tags = re.findall(r'#(\w+)', post.body.lower())
    for tag in set(tags):
        if len(tag) > 100:
            continue
        hashtag, created = Hashtag.objects.get_or_create(name=tag)
        if not created:
            Hashtag.objects.filter(pk=hashtag.pk).update(posts_count=F('posts_count') + 1)
        else:
            hashtag.posts_count = 1
            hashtag.save()
        PostHashtag.objects.get_or_create(post=post, hashtag=hashtag)


def process_mentions(post):
    """Parse @mentions and trigger notifications."""
    from apps.users.models import User
    from apps.notifications.tasks import send_mention_notification
    mentions = re.findall(r'@(\w+)', post.body)
    for username in set(mentions):
        try:
            mentioned = User.objects.get(username=username.lower())
            if mentioned != post.author:
                send_mention_notification.delay(
                    str(post.author.id),
                    str(mentioned.id),
                    str(post.id)
                )
        except User.DoesNotExist:
            pass


def get_feed_queryset(user, feed_type='for_you'):
    """
    Build the feed queryset.
    - 'for_you': a ranked mix of posts from followed users + trending
    - 'following': strictly from followed accounts
    """
    from .models import Post
    from apps.users.models import Follow, Block

    # IDs the user has blocked or been blocked by
    blocked_ids = list(
        Block.objects.filter(blocker=user).values_list('blocked_id', flat=True)
    ) + list(
        Block.objects.filter(blocked=user).values_list('blocker_id', flat=True)
    )

    base_qs = Post.objects.filter(
        is_deleted=False,
        post_type__in=['post', 'quote'],
    ).exclude(author_id__in=blocked_ids).select_related('author').prefetch_related('media')

    if feed_type == 'following':
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        return base_qs.filter(author_id__in=following_ids).order_by('-created_at')

    # For You: following + trending posts ordered by engagement
    from django.utils import timezone
    from datetime import timedelta
    cutoff = timezone.now() - timedelta(days=7)
    return base_qs.filter(created_at__gte=cutoff).order_by('-likes_count', '-created_at')
