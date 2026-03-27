# insaaf_backend/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),

    # ── Auth ──────────────────────────────────────────────────────────────────
    path('api/v1/auth/',          include('apps.users.urls.auth_urls')),
    path('api/v1/auth/refresh/',  TokenRefreshView.as_view(), name='token_refresh'),

    # ── Users / Profiles ──────────────────────────────────────────────────────
    path('api/v1/users/',         include('apps.users.urls.user_urls')),

    # ── Posts / Feed ──────────────────────────────────────────────────────────
    path('api/v1/posts/',         include('apps.posts.urls')),

    # ── Notifications ─────────────────────────────────────────────────────────
    path('api/v1/notifications/', include('apps.notifications.urls')),

    # ── Direct Messages ───────────────────────────────────────────────────────
    path('api/v1/messages/',      include('apps.messages.urls')),

    # ── Polls ─────────────────────────────────────────────────────────────────
    path('api/v1/polls/',         include('apps.polls.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)