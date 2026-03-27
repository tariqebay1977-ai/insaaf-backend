import uuid
from django.db import models
from django.conf import settings


class Post(models.Model):
    POST_TYPE_CHOICES = [
        ('post',    'Post'),
        ('repost',  'Repost'),
        ('reply',   'Reply'),
        ('quote',   'Quote Post'),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author     = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='posts')
    body       = models.TextField(max_length=500, blank=True)
    post_type  = models.CharField(max_length=10, choices=POST_TYPE_CHOICES, default='post')

    # For replies and quotes
    parent     = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replies')
    quoted_post = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='quotes')

    # Cached counters — fast reads without COUNT(*) queries
    likes_count    = models.PositiveIntegerField(default=0, db_index=True)
    reposts_count  = models.PositiveIntegerField(default=0)
    replies_count  = models.PositiveIntegerField(default=0)
    views_count    = models.PositiveIntegerField(default=0)
    bookmarks_count = models.PositiveIntegerField(default=0)

    is_pinned   = models.BooleanField(default=False)
    is_deleted  = models.BooleanField(default=False)
    created_at  = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'posts'
        ordering = ['-created_at']
        indexes  = [
            models.Index(fields=['author', '-created_at']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['-likes_count']),
        ]

    def __str__(self):
        return f'{self.author.username}: {self.body[:50]}'

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=['is_deleted'])


class PostMedia(models.Model):
    MEDIA_TYPE_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('gif',   'GIF'),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post       = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='media')
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    file       = models.FileField(upload_to='posts/media/')
    thumbnail  = models.ImageField(upload_to='posts/thumbnails/', null=True, blank=True)
    width      = models.PositiveIntegerField(null=True, blank=True)
    height     = models.PositiveIntegerField(null=True, blank=True)
    duration   = models.FloatField(null=True, blank=True)  # seconds for video
    order      = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'post_media'
        ordering = ['order']

    @property
    def url(self):
        return self.file.url if self.file else None

    @property
    def thumbnail_url(self):
        return self.thumbnail.url if self.thumbnail else None


class Like(models.Model):
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='likes')
    post       = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table       = 'likes'
        unique_together = ('user', 'post')
        indexes        = [models.Index(fields=['post', '-created_at'])]


class Repost(models.Model):
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reposts')
    post       = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='reposts')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table       = 'reposts'
        unique_together = ('user', 'post')


class Bookmark(models.Model):
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarks')
    post       = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='bookmarks')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table       = 'bookmarks'
        unique_together = ('user', 'post')
        ordering       = ['-created_at']


class Report(models.Model):
    REASON_CHOICES = [
        ('spam',       'Spam'),
        ('hate',       'Hate Speech'),
        ('harassment', 'Harassment'),
        ('violence',   'Violence'),
        ('misinformation', 'Misinformation'),
        ('other',      'Other'),
    ]

    reporter   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    post       = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='reports')
    reason     = models.CharField(max_length=20, choices=REASON_CHOICES)
    detail     = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved   = models.BooleanField(default=False)

    class Meta:
        db_table       = 'reports'
        unique_together = ('reporter', 'post')


class Hashtag(models.Model):
    name       = models.CharField(max_length=100, unique=True, db_index=True)
    posts_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hashtags'
        ordering = ['-posts_count']

    def __str__(self):
        return f'#{self.name}'


class PostHashtag(models.Model):
    post    = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='hashtags')
    hashtag = models.ForeignKey(Hashtag, on_delete=models.CASCADE, related_name='posts')

    class Meta:
        db_table       = 'post_hashtags'
        unique_together = ('post', 'hashtag')
