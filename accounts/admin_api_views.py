from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q, Count
from django.utils import timezone
from .models import CustomUser
from .serializers import (
    UserDetailSerializer, UserListSerializer, UserRegistrationSerializer,
    AdminCreateSerializer, AdminListSerializer, AdminUpdateSerializer,
    ContactMessageSerializer
)
from core.models import ContactMessage, Testimonial


class IsAdminUser(permissions.BasePermission):
    """Custom permission to only allow admin users (staff or superadmin)"""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        # Check if user is staff or superuser
        return request.user.is_staff or request.user.is_superuser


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
        
        if user.is_banned:
            # Unban user
            user.unban(admin_user=request.user)
            message = f'User {user.username} has been unbanned.'
        else:
            # Manual ban
            user.is_banned = True
            user.is_active = False
            user.banned_at = timezone.now()
            user.ban_count += 1
            user.ban_reason = request.data.get('reason', 'Manually banned by admin')
            user.save()
            message = f'User {user.username} has been banned.'
        
        serializer = self.get_serializer(user)
        return Response({
            'user': serializer.data,
            'message': message
        })
    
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


class ContactMessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for admin to view and manage contact messages
    Only accessible by admin users
    """
    queryset = ContactMessage.objects.all()
    permission_classes = [IsAdminUser]
    pagination_class = UserPagination
    serializer_class = ContactMessageSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """Override retrieve to automatically mark message as read when viewed"""
        instance = self.get_object()
        
        # Mark as read if not already read
        if not instance.is_read:
            instance.is_read = True
            instance.save(update_fields=['is_read'])
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    def get_queryset(self):
        # Get all contact messages
        queryset = ContactMessage.objects.all()
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(email__icontains=search) |
                Q(message__icontains=search)
            )
        
        # Filter by subject
        subject = self.request.query_params.get('subject', None)
        if subject:
            queryset = queryset.filter(subject=subject)
        
        # Filter by read status
        is_read = self.request.query_params.get('is_read', None)
        if is_read is not None:
            queryset = queryset.filter(is_read=is_read.lower() == 'true')
        
        # Filter by replied status
        is_replied = self.request.query_params.get('is_replied', None)
        if is_replied is not None:
            queryset = queryset.filter(is_replied=is_replied.lower() == 'true')
        
        # Filter by user type
        user_type = self.request.query_params.get('user_type', None)
        if user_type == 'registered':
            queryset = queryset.filter(user__isnull=False)
        elif user_type == 'guest':
            queryset = queryset.filter(user__isnull=True)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def toggle_read(self, request, pk=None):
        """Toggle message read status"""
        message = self.get_object()
        message.is_read = not message.is_read
        message.save()
        return Response(self.get_serializer(message).data)
    
    @action(detail=True, methods=['post'])
    def toggle_replied(self, request, pk=None):
        """Toggle message replied status"""
        message = self.get_object()
        message.is_replied = not message.is_replied
        message.save()
        return Response(self.get_serializer(message).data)
    
    @action(detail=True, methods=['post'])
    def send_reply(self, request, pk=None):
        """Send a reply to the contact message and create notification"""
        from django.utils import timezone
        from core.models import Notification
        
        message = self.get_object()
        reply_text = request.data.get('reply', '')
        
        if not reply_text:
            return Response(
                {'error': 'Reply message is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Only send reply to registered users
        if not message.user:
            return Response(
                {'error': 'Cannot send reply to guest users (no user account)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Save reply
        message.admin_reply = reply_text
        message.replied_by = request.user
        message.replied_at = timezone.now()
        message.is_replied = True
        message.save()
        
        # Create notification for the user
        Notification.objects.create(
            recipient=message.user,
            sender=request.user,
            notification_type='message',
            message=f'Admin replied to your {message.get_subject_display()} message: {reply_text}'
        )
        
        return Response({
            'message': 'Reply sent successfully',
            'data': self.get_serializer(message).data
        })
    
    @action(detail=True, methods=['post'])
    def create_testimonial(self, request, pk=None):
        """Create a testimonial from this contact message"""
        message = self.get_object()
        
        # Check if testimonial already exists
        if hasattr(message, 'testimonial'):
            return Response(
                {'error': 'A testimonial already exists for this message'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Only create from feedback messages
        if message.subject != 'feedback':
            return Response(
                {'error': 'Only feedback messages can be converted to testimonials'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Determine title based on user
        title = ''
        if message.user:
            if hasattr(message.user, 'current_semester') and message.user.current_semester:
                title = f'BIM Student, {message.user.get_current_semester_display()}'
            else:
                title = 'BIM Student'
        
        # Create testimonial
        testimonial = Testimonial.objects.create(
            contact_message=message,
            name=message.name,
            title=title,
            message=message.message,
            user=message.user,
            is_approved=False,
        )
        
        return Response({
            'message': 'Testimonial created successfully! Please review and approve it.',
            'testimonial_id': testimonial.id
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get contact message statistics (excluding converted testimonials)"""
        # Exclude messages that have been converted to testimonials
        base_queryset = ContactMessage.objects.filter(testimonial__isnull=True)
        
        total_messages = base_queryset.count()
        unread_messages = base_queryset.filter(is_read=False).count()
        unreplied_messages = base_queryset.filter(is_replied=False).count()
        registered_users = base_queryset.filter(user__isnull=False).count()
        guest_users = base_queryset.filter(user__isnull=True).count()
        
        by_subject = {
            'feedback': base_queryset.filter(subject='feedback').count(),
            'request': base_queryset.filter(subject='request').count(),
            'support': base_queryset.filter(subject='support').count(),
            'other': base_queryset.filter(subject='other').count(),
        }
        
        return Response({
            'total_messages': total_messages,
            'unread_messages': unread_messages,
            'unreplied_messages': unreplied_messages,
            'registered_users': registered_users,
            'guest_users': guest_users,
            'by_subject': by_subject
        })


class TestimonialViewSet(viewsets.ModelViewSet):
    """
    ViewSet for admin to view and manage testimonials
    Only accessible by admin users
    """
    queryset = Testimonial.objects.all()
    permission_classes = [IsAdminUser]
    pagination_class = UserPagination
    
    def get_serializer_class(self):
        from .serializers import TestimonialSerializer
        return TestimonialSerializer
    
    def get_queryset(self):
        queryset = Testimonial.objects.all()
        
        # Filter by approval status
        is_approved = self.request.query_params.get('is_approved', None)
        if is_approved is not None:
            queryset = queryset.filter(is_approved=is_approved.lower() == 'true')
        
        # Filter by featured status
        is_featured = self.request.query_params.get('is_featured', None)
        if is_featured is not None:
            queryset = queryset.filter(is_featured=is_featured.lower() == 'true')
        
        return queryset.order_by('-is_featured', 'display_order', '-created_at')
    
    @action(detail=True, methods=['post'])
    def toggle_approval(self, request, pk=None):
        """Toggle testimonial approval status"""
        testimonial = self.get_object()
        testimonial.is_approved = not testimonial.is_approved
        if testimonial.is_approved:
            testimonial.approved_by = request.user
            testimonial.approved_at = timezone.now()
        else:
            testimonial.approved_by = None
            testimonial.approved_at = None
        testimonial.save()
        return Response(self.get_serializer(testimonial).data)
    
    @action(detail=True, methods=['post'])
    def toggle_featured(self, request, pk=None):
        """Toggle testimonial featured status"""
        testimonial = self.get_object()
        testimonial.is_featured = not testimonial.is_featured
        testimonial.save()
        return Response(self.get_serializer(testimonial).data)
