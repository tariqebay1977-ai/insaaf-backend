from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import Notification
from .serializers import NotificationSerializer


class NotificationListView(generics.ListAPIView):
    """GET /api/v1/notifications/ — paginated list, newest first."""
    serializer_class   = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Notification.objects.filter(
            recipient=self.request.user
        ).select_related('actor', 'post').order_by('-created_at')

        notif_type = self.request.query_params.get('type')
        if notif_type == 'mentions':
            qs = qs.filter(notif_type__in=['mention', 'reply'])
        elif notif_type == 'likes':
            qs = qs.filter(notif_type__in=['like', 'repost'])

        return qs


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return Response({'success': True})


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def mark_read(request, notif_id):
    Notification.objects.filter(
        id=notif_id, recipient=request.user
    ).update(is_read=True)
    return Response({'success': True})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def unread_count(request):
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return Response({'unread_count': count})
