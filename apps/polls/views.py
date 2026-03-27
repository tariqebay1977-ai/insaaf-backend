from django.shortcuts import get_object_or_404
from django.db.models import F
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Poll, PollOption, PollVote
from .serializers import PollSerializer, CreatePollSerializer


class PollListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreatePollSerializer
        return PollSerializer

    def get_queryset(self):
        return Poll.objects.select_related('author').prefetch_related('options').order_by('-created_at')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        poll = serializer.save()
        return Response(
            PollSerializer(poll, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class PollDetailView(generics.RetrieveDestroyAPIView):
    serializer_class   = PollSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset           = Poll.objects.select_related('author').prefetch_related('options')
    lookup_field       = 'id'

    def perform_destroy(self, instance):
        if instance.author != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You can only delete your own polls.')
        instance.delete()


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def cast_vote(request, poll_id):
    """
    POST /api/v1/polls/<poll_id>/vote/
    Body: { "option_id": "<uuid>" }
    """
    poll = get_object_or_404(Poll, id=poll_id)

    if poll.is_expired:
        return Response({'error': 'This poll has expired.'}, status=400)

    if PollVote.objects.filter(user=request.user, poll=poll).exists():
        return Response({'error': 'You have already voted.'}, status=400)

    option_id = request.data.get('option_id')
    option    = get_object_or_404(PollOption, id=option_id, poll=poll)

    PollVote.objects.create(user=request.user, poll=poll, option=option)
    PollOption.objects.filter(pk=option.pk).update(votes=F('votes') + 1)
    Poll.objects.filter(pk=poll.pk).update(total_votes=F('total_votes') + 1)

    # Return fresh poll data with updated counts
    poll.refresh_from_db()
    return Response(PollSerializer(poll, context={'request': request}).data)
