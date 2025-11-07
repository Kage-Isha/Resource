"""
API URLs for accounts app
Mounted at /api/auth/
"""
from django.urls import path
from . import api_views

app_name = 'accounts_api'

urlpatterns = [
    path('register/', api_views.register, name='register'),
    path('login/', api_views.login, name='login'),
    path('me/', api_views.get_current_user, name='current_user'),
    path('profile/', api_views.update_profile, name='update_profile'),
    path('location/', api_views.update_location, name='update_location'),
]
