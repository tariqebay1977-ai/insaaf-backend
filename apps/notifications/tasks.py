from celery import shared_task
import logging

logger = logging.getLogger(__name__)


def _push_ws_notification(recipient_id, data):
    """Push notification to user's WebSocket channel."""
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'notifications_{recipient_id}',
        {'type': 'send_notification', 'data': data}
    )


def _create_notification(actor_id, recipient_id, notif_type, post_id=None):
    from apps.users.models import User
    from .models import Notification

    if actor_id == recipient_id:
        return None
    try:
        actor     = User.objects.get(id=actor_id)
        recipient = User.objects.get(id=recipient_id)
    except User.DoesNotExist:
        return None

    post = None
    if post_id:
        from apps.posts.models import Post
        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            pass

    notif = Notification.objects.create(
        actor=actor, recipient=recipient,
        notif_type=notif_type, post=post
    )
    return notif


@shared_task(bind=True, max_retries=3)
def send_like_notification(self, actor_id, recipient_id, post_id):
    try:
        notif = _create_notification(actor_id, recipient_id, 'like', post_id)
        if notif:
            from .serializers import NotificationSerializer
            _push_ws_notification(recipient_id, NotificationSerializer(notif).data)
    except Exception as exc:
        logger.error(f'send_like_notification failed: {exc}')
        raise self.retry(exc=exc, countdown=5)


@shared_task(bind=True, max_retries=3)
def send_repost_notification(self, actor_id, recipient_id, post_id):
    try:
        notif = _create_notification(actor_id, recipient_id, 'repost', post_id)
        if notif:
            from .serializers import NotificationSerializer
            _push_ws_notification(recipient_id, NotificationSerializer(notif).data)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)


@shared_task(bind=True, max_retries=3)
def send_follow_notification(self, actor_id, recipient_id):
    try:
        notif = _create_notification(actor_id, recipient_id, 'follow')
        if notif:
            from .serializers import NotificationSerializer
            _push_ws_notification(recipient_id, NotificationSerializer(notif).data)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)


@shared_task(bind=True, max_retries=3)
def send_reply_notification(self, actor_id, recipient_id, post_id):
    try:
        notif = _create_notification(actor_id, recipient_id, 'reply', post_id)
        if notif:
            from .serializers import NotificationSerializer
            _push_ws_notification(recipient_id, NotificationSerializer(notif).data)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)


@shared_task(bind=True, max_retries=3)
def send_mention_notification(self, actor_id, recipient_id, post_id):
    try:
        notif = _create_notification(actor_id, recipient_id, 'mention', post_id)
        if notif:
            from .serializers import NotificationSerializer
            _push_ws_notification(recipient_id, NotificationSerializer(notif).data)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)
