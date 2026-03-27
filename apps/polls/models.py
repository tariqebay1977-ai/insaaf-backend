import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class Poll(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='polls')
    question    = models.CharField(max_length=300)
    total_votes = models.PositiveIntegerField(default=0)
    expires_at  = models.DateTimeField()
    created_at  = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'polls'
        ordering = ['-created_at']

    def __str__(self):
        return self.question

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at


class PollOption(models.Model):
    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    poll       = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='options')
    text       = models.CharField(max_length=100)
    votes      = models.PositiveIntegerField(default=0)
    order      = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'poll_options'
        ordering = ['order']

    def __str__(self):
        return f'{self.poll.question} — {self.text}'

    @property
    def percentage(self):
        if self.poll.total_votes == 0:
            return 0
        return round((self.votes / self.poll.total_votes) * 100, 1)


class PollVote(models.Model):
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='poll_votes')
    poll       = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='votes')
    option     = models.ForeignKey(PollOption, on_delete=models.CASCADE, related_name='voter_records')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table       = 'poll_votes'
        unique_together = ('user', 'poll')
