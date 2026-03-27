from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Follow, Block, Mute


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display  = ['username', 'email', 'name', 'is_verified', 'is_active', 'joined_at', 'followers_count']
    list_filter   = ['is_verified', 'is_active', 'is_suspended', 'is_staff']
    search_fields = ['username', 'email', 'name']
    ordering      = ['-joined_at']
    readonly_fields = ['joined_at', 'last_seen', 'followers_count', 'following_count', 'posts_count']

    fieldsets = (
        (None,           {'fields': ('email', 'username', 'password')}),
        ('Personal',     {'fields': ('name', 'bio', 'location', 'website', 'avatar', 'banner')}),
        ('Status',       {'fields': ('is_verified', 'is_active', 'is_suspended', 'is_staff', 'is_superuser')}),
        ('Stats',        {'fields': ('followers_count', 'following_count', 'posts_count', 'joined_at', 'last_seen')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('email', 'username', 'name', 'password1', 'password2')}),
    )


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display  = ['follower', 'following', 'created_at']
    search_fields = ['follower__username', 'following__username']
    raw_id_fields = ['follower', 'following']


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display  = ['blocker', 'blocked', 'created_at']
    raw_id_fields = ['blocker', 'blocked']


@admin.register(Mute)
class MuteAdmin(admin.ModelAdmin):
    list_display  = ['muter', 'muted', 'created_at']
    raw_id_fields = ['muter', 'muted']
