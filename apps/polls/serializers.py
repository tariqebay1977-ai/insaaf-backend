from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from .models import Poll, PollOption, PollVote
from apps.users.serializers import UserMiniSerializer


class PollOptionSerializer(serializers.ModelSerializer):
    percentage = serializers.ReadOnlyField()

    class Meta:
        model  = PollOption
        fields = ['id', 'text', 'votes', 'percentage', 'order']


class PollSerializer(serializers.ModelSerializer):
    author     = UserMiniSerializer(read_only=True)
    options    = PollOptionSerializer(many=True, read_only=True)
    is_expired = serializers.ReadOnlyField()
    voted_for  = serializers.SerializerMethodField()

    class Meta:
        model  = Poll
        fields = [
            'id', 'author', 'question', 'options',
            'total_votes', 'expires_at', 'is_expired',
            'voted_for', 'created_at',
        ]
        read_only_fields = ['id', 'author', 'total_votes', 'created_at']

    def get_voted_for(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        vote = PollVote.objects.filter(user=request.user, poll=obj).first()
        return str(vote.option.id) if vote else None


class CreatePollSerializer(serializers.Serializer):
    question       = serializers.CharField(max_length=300)
    options        = serializers.ListField(
        child=serializers.CharField(max_length=100),
        min_length=2, max_length=4,
    )
    duration_hours = serializers.IntegerField(min_value=1, max_value=168, default=24)

    def validate_options(self, value):
        cleaned = [o.strip() for o in value if o.strip()]
        if len(cleaned) < 2:
            raise serializers.ValidationError('At least 2 non-empty options are required.')
        if len(set(cleaned)) != len(cleaned):
            raise serializers.ValidationError('Poll options must be unique.')
        return cleaned

    def create(self, validated_data):
        options   = validated_data.pop('options')
        hours     = validated_data.pop('duration_hours')
        expires   = timezone.now() + timedelta(hours=hours)
        poll      = Poll.objects.create(
            author=self.context['request'].user,
            expires_at=expires,
            **validated_data
        )
        for i, text in enumerate(options):
            PollOption.objects.create(poll=poll, text=text, order=i)
        return poll
