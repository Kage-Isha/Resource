from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .admin_api_views import AdminUserViewSet, AdminManagementViewSet, ContactMessageViewSet, TestimonialViewSet

app_name = 'admin_api'

router = DefaultRouter()
router.register(r'users', AdminUserViewSet, basename='admin-users')
router.register(r'admins', AdminManagementViewSet, basename='admin-management')
router.register(r'contacts', ContactMessageViewSet, basename='admin-contacts')
router.register(r'testimonials', TestimonialViewSet, basename='admin-testimonials')

urlpatterns = [
    path('', include(router.urls)),
]
