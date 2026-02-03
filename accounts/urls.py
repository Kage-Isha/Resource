from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from . import views
from . import api_views
from .views import (
    SignUpView, ProfileView, ProfileUpdateView, LocationUpdateView,
    CustomPasswordChangeView, custom_login, custom_logout,
    profile_redirect, delete_account, check_username_availability,
    check_email_availability, verify_email, resend_verification, verify_email_code_view,
    password_reset_request, password_reset_code_view, password_reset_new_password
)
from .api_views import (
    api_password_reset_send, api_password_reset_verify, api_password_reset_confirm
)

app_name = 'accounts'

urlpatterns = [
    # Authentication URLs
    path('login/', custom_login, name='login'),
    path('logout/', custom_logout, name='logout'),
    path('signup/', SignUpView.as_view(), name='signup'),
    path('signup/profile/', views.signup_profile_view, name='signup_profile'),
    path('verify-email-code/', verify_email_code_view, name='verify_email_code'),
    path('verify-email/<str:token>/', verify_email, name='verify_email'),
    path('resend-verification/', resend_verification, name='resend_verification'),
    
    # Profile URLs
    path('profile/', profile_redirect, name='profile_redirect'),
    path('profile/<int:pk>/', ProfileView.as_view(), name='profile'),
    path('profile/edit/', ProfileUpdateView.as_view(), name='profile_edit'),
    path('profile/location/', LocationUpdateView.as_view(), name='location_edit'),
    path('profile/change-password/', CustomPasswordChangeView.as_view(), name='password_change'),
    path('profile/delete/', delete_account, name='delete_account'),
    
    # API Endpoints - Authentication
    path('api/auth/register/', api_views.register, name='api_register'),
    path('api/auth/login/', api_views.login, name='api_login'),
    path('api/auth/me/', api_views.get_current_user, name='api_current_user'),
    path('api/auth/profile/', api_views.update_profile, name='api_update_profile'),
    path('api/auth/location/', api_views.update_location, name='api_update_location'),
    path('api/users/<str:username>/', api_views.get_user_profile, name='api_user_profile'),
    
    # API Endpoints - Validation
    path('api/check-username/', check_username_availability, name='check_username'),
    path('api/check-email/', check_email_availability, name='check_email'),
    
    # API Endpoints - Password Reset
    path('api/password-reset/send/', api_password_reset_send, name='api_password_reset_send'),
    path('api/password-reset/verify/', api_password_reset_verify, name='api_password_reset_verify'),
    path('api/password-reset/confirm/', api_password_reset_confirm, name='api_password_reset_confirm'),
    
    # Password Reset URLs (Code-based system, similar to email verification)
    path('password-reset/', password_reset_request, name='password_reset'),
    path('password-reset/code/', password_reset_code_view, name='password_reset_code'),
    path('password-reset/new-password/', password_reset_new_password, name='password_reset_new_password'),
]
