from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q, Count
from .models import CustomUser
from .serializers import (
    UserDetailSerializer, UserListSerializer, UserRegistrationSerializer,
    AdminCreateSerializer, AdminListSerializer, AdminUpdateSerializer
)


class IsAdminUser(permissions.BasePermission):
    """Custom permission to only allow admin users (staff or superadmin)"""
    def has_permission(self, request, view):
        return request.user and (request.user.is_staff or request.user.is_superuser)


class IsSuperAdminUser(permissions.BasePermission):
    """Custom permission to only allow superadmin users"""
    def has_permission(self, request, view):
        return request.user and request.user.is_superuser


class UserPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminUserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for admin to view and manage users
    Only accessible by admin users
    """
    queryset = CustomUser.objects.all()
    permission_classes = [IsAdminUser]
    pagination_class = UserPagination
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return UserDetailSerializer
        elif self.action == 'create':
            return UserRegistrationSerializer
        return UserListSerializer
    
    def get_queryset(self):
        # Start with all users except superusers and staff admins
        queryset = CustomUser.objects.filter(is_superuser=False, is_staff=False)
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) | 
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )
        
        # Filter by verification status
        is_verified = self.request.query_params.get('is_verified', None)
        if is_verified is not None:
            queryset = queryset.filter(is_verified=is_verified.lower() == 'true')
        
        # Filter by staff status
        is_staff = self.request.query_params.get('is_staff', None)
        if is_staff is not None:
            queryset = queryset.filter(is_staff=is_staff.lower() == 'true')
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Filter by semester
        semester = self.request.query_params.get('semester', None)
        if semester:
            queryset = queryset.filter(current_semester=semester)
        
        return queryset.order_by('-date_joined')
    
    @action(detail=True, methods=['post'])
    def toggle_verification(self, request, pk=None):
        """Toggle user verification status"""
        user = self.get_object()
        user.is_verified = not user.is_verified
        user.save()
        serializer = self.get_serializer(user)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_ban(self, request, pk=None):
        """Toggle user ban status (banned users cannot login)"""
        user = self.get_object()
        user.is_active = not user.is_active
        user.save()
        serializer = self.get_serializer(user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get user statistics (excluding admins and superadmins)"""
        # Only count regular users (not staff or superadmin)
        total_users = CustomUser.objects.filter(is_superuser=False, is_staff=False).count()
        verified_users = CustomUser.objects.filter(is_verified=True, is_superuser=False, is_staff=False).count()
        active_users = CustomUser.objects.filter(is_active=True, is_superuser=False, is_staff=False).count()
        staff_users = CustomUser.objects.filter(is_staff=True, is_superuser=False).count()
        
        return Response({
            'total_users': total_users,
            'verified_users': verified_users,
            'active_users': active_users,
            'staff_users': staff_users,
            'unverified_users': total_users - verified_users,
            'inactive_users': total_users - active_users
        })


class AdminManagementViewSet(viewsets.ModelViewSet):
    """
    ViewSet for superadmin to manage staff admins
    Only accessible by superadmin users
    """
    permission_classes = [IsSuperAdminUser]
    pagination_class = UserPagination
    
    def get_serializer_class(self):
        if self.action == 'create':
            return AdminCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return AdminUpdateSerializer
        return AdminListSerializer
    
    def get_queryset(self):
        # Only show staff users (admins), exclude superusers
        queryset = CustomUser.objects.filter(is_staff=True, is_superuser=False)
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) | 
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('-date_joined')
    
    def destroy(self, request, *args, **kwargs):
        """Delete an admin user"""
        admin = self.get_object()
        
        # Prevent deleting superusers
        if admin.is_superuser:
            return Response(
                {'error': 'Cannot delete superadmin users'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        admin.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle admin active status"""
        admin = self.get_object()
        
        # Prevent deactivating superusers
        if admin.is_superuser:
            return Response(
                {'error': 'Cannot modify superadmin status'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        admin.is_active = not admin.is_active
        admin.save()
        serializer = self.get_serializer(admin)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get admin statistics"""
        total_admins = CustomUser.objects.filter(is_staff=True, is_superuser=False).count()
        active_admins = CustomUser.objects.filter(is_staff=True, is_superuser=False, is_active=True).count()
        
        return Response({
            'total_admins': total_admins,
            'active_admins': active_admins,
            'inactive_admins': total_admins - active_admins
        })
