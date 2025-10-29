from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .admin_api_views import AdminUserViewSet, AdminManagementViewSet

app_name = 'admin_api'

router = DefaultRouter()
router.register(r'users', AdminUserViewSet, basename='admin-users')
router.register(r'admins', AdminManagementViewSet, basename='admin-management')

urlpatterns = [
    path('', include(router.urls)),
]
