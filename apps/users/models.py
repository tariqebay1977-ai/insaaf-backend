import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, username, password=None, **extra):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user  = self.model(email=email, username=username, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        return self.create_user(email, username, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email       = models.EmailField(unique=True, db_index=True)
    username    = models.CharField(max_length=50, unique=True, db_index=True)
    name        = models.CharField(max_length=100)
    bio         = models.TextField(max_length=500, blank=True)
    location    = models.CharField(max_length=100, blank=True)
    website     = models.URLField(blank=True)
    avatar      = models.ImageField(upload_to='avatars/', null=True, blank=True)
    banner      = models.ImageField(upload_to='banners/', null=True, blank=True)

    is_verified   = models.BooleanField(default=False)   # blue tick
    is_active     = models.BooleanField(default=True)
    is_staff      = models.BooleanField(default=False)
    is_suspended  = models.BooleanField(default=False)

    joined_at   = models.DateTimeField(default=timezone.now)
    last_seen   = models.DateTimeField(null=True, blank=True)

    # Follower counts cached for fast reads (updated via signals)
    followers_count = models.PositiveIntegerField(default=0, db_index=True)
    following_count = models.PositiveIntegerField(default=0)
    posts_count     = models.PositiveIntegerField(default=0)

    objects = UserManager()

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['username', 'name']

    class Meta:
        db_table = 'users'
        indexes  = [
            models.Index(fields=['username']),
            models.Index(fields=['followers_count']),
        ]

    def __str__(self):
        return f'@{self.username}'

    @property
    def avatar_url(self):
        return self.avatar.url if self.avatar else None

    @property
    def banner_url(self):
        return self.banner.url if self.banner else None


class Follow(models.Model):
    """Who follows whom."""
    follower  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following_set')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers_set')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'follows'
        unique_together = ('follower', 'following')
        indexes = [
            models.Index(fields=['follower']),
            models.Index(fields=['following']),
        ]

    def __str__(self):
        return f'{self.follower} → {self.following}'


class Block(models.Model):
    blocker  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocking_set')
    blocked  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by_set')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'blocks'
        unique_together = ('blocker', 'blocked')


class Mute(models.Model):
    muter    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='muting_set')
    muted    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='muted_by_set')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mutes'
        unique_together = ('muter', 'muted')


class PasswordResetToken(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE)
    token      = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used       = models.BooleanField(default=False)

    class Meta:
        db_table = 'password_reset_tokens'
