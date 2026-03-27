# apps/messages/apps.py
from django.apps import AppConfig

class MessagesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.messages'
    label = 'custom_messages'  # This makes it unique
    verbose_name = 'Messages'