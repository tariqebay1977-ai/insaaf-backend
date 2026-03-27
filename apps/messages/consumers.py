import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError


class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.user = await self._authenticate()
        if not self.user:
            await self.close(code=4001)
            return

        self.conv_id    = self.scope['url_route']['kwargs']['conv_id']
        self.group_name = f'chat_{self.conv_id}'

        # Verify this user is actually a participant
        is_participant = await self._is_participant()
        if not is_participant:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        msg_type = data.get('type')

        if msg_type == 'message':
            body = data.get('body', '').strip()
            if not body:
                return
            message = await self._save_message(body)
            if message:
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        'type':    'chat_message',
                        'message': message,
                    }
                )

        elif msg_type == 'typing':
            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type':     'typing_indicator',
                    'user_id':  str(self.user.id),
                    'username': self.user.username,
                    'is_typing': data.get('is_typing', False),
                }
            )

        elif msg_type == 'read':
            await self._mark_read()

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type':    'message',
            'message': event['message'],
        }))

    async def typing_indicator(self, event):
        # Don't echo typing back to the sender
        if str(self.user.id) != event['user_id']:
            await self.send(text_data=json.dumps({
                'type':      'typing',
                'username':  event['username'],
                'is_typing': event['is_typing'],
            }))

    @database_sync_to_async
    def _authenticate(self):
        from apps.users.models import User
        query  = self.scope.get('query_string', b'').decode()
        params = dict(p.split('=') for p in query.split('&') if '=' in p)
        token_str = params.get('token', '')
        try:
            token = AccessToken(token_str)
            return User.objects.get(id=token['user_id'])
        except Exception:
            return None

    @database_sync_to_async
    def _is_participant(self):
        from .models import ConversationParticipant
        return ConversationParticipant.objects.filter(
            conversation_id=self.conv_id, user=self.user
        ).exists()

    @database_sync_to_async
    def _save_message(self, body):
        from .models import Message, Conversation
        from django.utils import timezone
        try:
            conv = Conversation.objects.get(id=self.conv_id)
            msg  = Message.objects.create(
                conversation=conv, sender=self.user, body=body
            )
            # Update conversation preview
            Conversation.objects.filter(pk=conv.pk).update(
                last_message_text=body[:200],
                last_message_at=timezone.now(),
                last_message_sender=self.user,
                updated_at=timezone.now(),
            )
            # Increment unread for the OTHER participant
            from .models import ConversationParticipant
            from django.db.models import F
            ConversationParticipant.objects.filter(
                conversation=conv
            ).exclude(user=self.user).update(
                unread_count=F('unread_count') + 1
            )
            return {
                'id':         str(msg.id),
                'sender_id':  str(self.user.id),
                'username':   self.user.username,
                'avatar_url': self.user.avatar_url,
                'body':       msg.body,
                'created_at': msg.created_at.isoformat(),
                'is_mine':    True,
            }
        except Exception as e:
            return None

    @database_sync_to_async
    def _mark_read(self):
        from .models import ConversationParticipant
        from django.utils import timezone
        ConversationParticipant.objects.filter(
            conversation_id=self.conv_id, user=self.user
        ).update(unread_count=0, last_read_at=timezone.now())
