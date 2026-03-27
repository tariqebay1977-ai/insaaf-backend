from django.urls import path
from apps.users.views import RegisterView, LoginView, LogoutView, ChangePasswordView

urlpatterns = [
    path('register/', RegisterView.as_view(),         name='auth_register'),
    path('login/',    LoginView.as_view(),             name='auth_login'),
    path('logout/',   LogoutView.as_view(),            name='auth_logout'),
    path('password/', ChangePasswordView.as_view(),    name='auth_change_password'),
]
