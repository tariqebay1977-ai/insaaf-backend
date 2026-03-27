import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Authenticate via JWT token passed as query param
        user = await self._get_user()
        if not user:
            await self.close(code=4001)
            return

        self.user       = user
        self.group_name = f'notifications_{user.id}'

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Send unread count on connect
        count = await self._unread_count()
        await self.send(text_data=json.dumps({'type': 'unread_count', 'count': count}))

    async def disconnect(self, code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        if data.get('type') == 'mark_read':
            await self._mark_all_read()
            await self.send(text_data=json.dumps({'type': 'marked_read'}))

    async def send_notification(self, event):
        """Called by channel layer when a new notification arrives."""
        await self.send(text_data=json.dumps({
            'type':         'notification',
            'notification': event['data'],
        }))

    @database_sync_to_async
    def _get_user(self):
        from apps.users.models import User
        query = self.scope.get('query_string', b'').decode()
        params = dict(p.split('=') for p in query.split('&') if '=' in p)
        token_str = params.get('token', '')
        try:
            token = AccessToken(token_str)
            return User.objects.get(id=token['user_id'])
        except (TokenError, User.DoesNotExist, Exception):
            return None

    @database_sync_to_async
    def _unread_count(self):
        from .models import Notification
        return Notification.objects.filter(recipient=self.user, is_read=False).count()

    @database_sync_to_async
    def _mark_all_read(self):
        from .models import Notification
        Notification.objects.filter(recipient=self.user, is_read=False).update(is_read=True)
