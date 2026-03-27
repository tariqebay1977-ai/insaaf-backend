from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Follow


@receiver(post_save, sender=Follow)
def increment_counts(sender, instance, created, **kwargs):
    if created:
        from django.db.models import F
        from .models import User
        User.objects.filter(pk=instance.follower.pk).update(following_count=F('following_count') + 1)
        User.objects.filter(pk=instance.following.pk).update(followers_count=F('followers_count') + 1)


@receiver(post_delete, sender=Follow)
def decrement_counts(sender, instance, **kwargs):
    from django.db.models import F
    from .models import User
    User.objects.filter(pk=instance.follower.pk).update(following_count=F('following_count') - 1)
    User.objects.filter(pk=instance.following.pk).update(followers_count=F('followers_count') - 1)
