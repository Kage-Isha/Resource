from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from . import views
from . import api_views
from .views import (
    SignUpView, ProfileView, ProfileUpdateView, LocationUpdateView,
    CustomPasswordChangeView, custom_login, custom_logout,
    profile_redirect, delete_account, check_username_availability,
    check_email_availability
)

app_name = 'accounts'

urlpatterns = [
    # Authentication URLs
    path('login/', custom_login, name='login'),
    path('logout/', custom_logout, name='logout'),
    path('signup/', SignUpView.as_view(), name='signup'),
    path('signup/profile/', views.signup_profile_view, name='signup_profile'),
    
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
    
    # Password Reset URLs
    path('password-reset/', 
         auth_views.PasswordResetView.as_view(
             template_name='accounts/password_reset.html',
             email_template_name='accounts/password_reset_email.html',
             subject_template_name='accounts/password_reset_subject.txt',
             success_url=reverse_lazy('accounts:password_reset_done')
         ), name='password_reset'),
    
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(
             template_name='accounts/password_reset_done.html'
         ), name='password_reset_done'),
    
    path('password-reset-confirm/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(
             template_name='accounts/password_reset_confirm.html',
             success_url=reverse_lazy('accounts:password_reset_complete')
         ), name='password_reset_confirm'),
    
    path('password-reset/complete/', 
         auth_views.PasswordResetCompleteView.as_view(
             template_name='accounts/password_reset_complete.html'
         ), name='password_reset_complete'),
]
