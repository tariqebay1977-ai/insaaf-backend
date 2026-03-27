from django.utils import timezone
from django.db import transaction
from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import User, Follow, Block, Mute
from .serializers import (
    RegisterSerializer, LoginSerializer,
    UserProfileSerializer, UpdateProfileSerializer,
    UserMiniSerializer, ChangePasswordSerializer, UserSerializer,
)
from apps.notifications.tasks import send_follow_notification


class AuthRateThrottle(AnonRateThrottle):
    rate = '10/minute'


# ─── Registration ─────────────────────────────────────────────────────────────
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes   = [AuthRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = _get_tokens(user)
        return Response({
            'success': True,
            'user':    UserProfileSerializer(user, context={'request': request}).data,
            **tokens,
        }, status=status.HTTP_201_CREATED)


# ─── Login ────────────────────────────────────────────────────────────────────
class LoginView(generics.GenericAPIView):
    serializer_class   = LoginSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes   = [AuthRateThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        user.last_seen = timezone.now()
        user.save(update_fields=['last_seen'])
        tokens = _get_tokens(user)
        return Response({
            'success': True,
            'user':    UserProfileSerializer(user, context={'request': request}).data,
            **tokens,
        })


# ─── Logout ───────────────────────────────────────────────────────────────────
class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data.get('refresh'))
            token.blacklist()
        except TokenError:
            pass
        return Response({'success': True, 'message': 'Logged out.'})


# ─── Me ───────────────────────────────────────────────────────────────────────
class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UpdateProfileSerializer
        return UserProfileSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return super().update(request, *args, **kwargs)


# ─── Public Profile ───────────────────────────────────────────────────────────
class UserProfileView(generics.RetrieveAPIView):
    serializer_class   = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    lookup_field       = 'username'
    queryset           = User.objects.filter(is_active=True)


# ─── Follow / Unfollow ────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def follow_toggle(request, username):
    from django.db.models import F as models_F
    target = _get_user_or_404(username)
    if target == request.user:
        return Response({'error': 'Cannot follow yourself.'}, status=400)

    follow, created = Follow.objects.get_or_create(
        follower=request.user, following=target
    )
    if not created:
        follow.delete()
        User.objects.filter(pk=request.user.pk).update(following_count=models_F('following_count') - 1)
        User.objects.filter(pk=target.pk).update(followers_count=models_F('followers_count') - 1)
        return Response({'success': True, 'following': False})

    User.objects.filter(pk=request.user.pk).update(following_count=models_F('following_count') + 1)
    User.objects.filter(pk=target.pk).update(followers_count=models_F('followers_count') + 1)
    send_follow_notification.delay(str(request.user.id), str(target.id))
    return Response({'success': True, 'following': True})


# ─── Block / Unblock ─────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def block_toggle(request, username):
    target = _get_user_or_404(username)
    if target == request.user:
        return Response({'error': 'Cannot block yourself.'}, status=400)

    block, created = Block.objects.get_or_create(blocker=request.user, blocked=target)
    if not created:
        block.delete()
        return Response({'success': True, 'blocked': False})

    # Auto-unfollow both ways on block
    Follow.objects.filter(follower=request.user, following=target).delete()
    Follow.objects.filter(follower=target, following=request.user).delete()
    return Response({'success': True, 'blocked': True})


# ─── Mute / Unmute ────────────────────────────────────────────────────────────
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def mute_toggle(request, username):
    target = _get_user_or_404(username)
    mute, created = Mute.objects.get_or_create(muter=request.user, muted=target)
    if not created:
        mute.delete()
        return Response({'success': True, 'muted': False})
    return Response({'success': True, 'muted': True})


# ─── Followers / Following Lists ──────────────────────────────────────────────
class FollowersListView(generics.ListAPIView):
    serializer_class   = UserMiniSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = _get_user_or_404(self.kwargs['username'])
        return User.objects.filter(following_set__following=user).order_by('-following_set__created_at')


class FollowingListView(generics.ListAPIView):
    serializer_class   = UserMiniSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = _get_user_or_404(self.kwargs['username'])
        return User.objects.filter(followers_set__follower=user).order_by('-followers_set__created_at')


# ─── Search Users ─────────────────────────────────────────────────────────────
class UserSearchView(APIView):
    """
    GET /api/v1/users/search/?q=username
    Search users by username, name, or email
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        try:
            query = request.query_params.get('q', '').strip()
            
            if not query:
                return Response({
                    'success': False,
                    'error': 'Search query is required',
                    'data': [],
                    'count': 0
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if len(query) < 2:
                return Response({
                    'success': True,
                    'data': [],
                    'count': 0,
                    'message': 'Please enter at least 2 characters'
                }, status=status.HTTP_200_OK)
            
            # Search users (exclude current user)
            users = User.objects.filter(
                models_Q(username__icontains=query) |
                models_Q(name__icontains=query) |
                models_Q(email__icontains=query)
            ).exclude(
                id=request.user.id
            ).distinct().order_by('username')[:20]
            
            # Serialize using UserSerializer
            serializer = UserSerializer(users, many=True, context={'request': request})
            
            return Response({
                'success': True,
                'data': serializer.data,
                'count': users.count(),
                'query': query
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e),
                'data': [],
                'count': 0
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ─── Change Password ──────────────────────────────────────────────────────────
class ChangePasswordView(generics.UpdateAPIView):
    serializer_class   = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'success': True, 'message': 'Password changed.'})


# ─── Helpers ──────────────────────────────────────────────────────────────────
def _get_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {'access': str(refresh.access_token), 'refresh': str(refresh)}


def _get_user_or_404(username):
    from django.shortcuts import get_object_or_404
    return get_object_or_404(User, username=username, is_active=True)


# Import Django helpers used in views
from django.db.models import F as models_F, Q as models_Q