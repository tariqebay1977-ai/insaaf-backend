from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, Follow


class RegisterSerializer(serializers.ModelSerializer):
    password  = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model  = User
        fields = ['email', 'username', 'name', 'password', 'password2']

    def validate_username(self, value):
        if not value.replace('_', '').isalnum():
            raise serializers.ValidationError('Username can only contain letters, numbers, and underscores.')
        return value.lower()

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email    = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(email=data['email'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Invalid email or password.')
        if user.is_suspended:
            raise serializers.ValidationError('This account has been suspended.')
        data['user'] = user
        return data


class UserMiniSerializer(serializers.ModelSerializer):
    """Compact user info for embedding in posts/notifications."""
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ['id', 'username', 'name', 'avatar_url', 'is_verified']

    def get_avatar_url(self, obj):
        return obj.avatar_url


class UserProfileSerializer(serializers.ModelSerializer):
    avatar_url  = serializers.SerializerMethodField()
    banner_url  = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    is_blocked   = serializers.SerializerMethodField()
    is_muted     = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = [
            'id', 'username', 'name', 'bio', 'location', 'website',
            'avatar_url', 'banner_url', 'is_verified', 'joined_at',
            'followers_count', 'following_count', 'posts_count',
            'is_following', 'is_blocked', 'is_muted',
        ]
        read_only_fields = ['id', 'joined_at', 'followers_count', 'following_count', 'posts_count', 'is_verified']

    def get_avatar_url(self, obj):
        return obj.avatar_url

    def get_banner_url(self, obj):
        return obj.banner_url

    def _get_request_user(self):
        request = self.context.get('request')
        return request.user if request and request.user.is_authenticated else None

    def get_is_following(self, obj):
        user = self._get_request_user()
        if not user or user == obj:
            return False
        return Follow.objects.filter(follower=user, following=obj).exists()

    def get_is_blocked(self, obj):
        from .models import Block
        user = self._get_request_user()
        if not user:
            return False
        return Block.objects.filter(blocker=user, blocked=obj).exists()

    def get_is_muted(self, obj):
        from .models import Mute
        user = self._get_request_user()
        if not user:
            return False
        return Mute.objects.filter(muter=user, muted=obj).exists()


class UpdateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ['name', 'bio', 'location', 'website', 'avatar', 'banner']

    def validate_name(self, value):
        if len(value.strip()) < 1:
            raise serializers.ValidationError('Name cannot be empty.')
        return value.strip()


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Old password is incorrect.')
        return value

# apps/users/serializers.py - Your UserSerializer is already there
class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer for search results"""
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'name', 'bio', 
            'location', 'website', 'avatar', 'banner',
            'is_verified', 'is_active', 'followers_count', 
            'following_count', 'joined_at'
        ]
        read_only_fields = fields
    
    def get_followers_count(self, obj):
        return obj.followers.count() if hasattr(obj, 'followers') else 0
    
    def get_following_count(self, obj):
        return obj.following.count() if hasattr(obj, 'following') else 0