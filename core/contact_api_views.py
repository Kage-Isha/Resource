from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from .models import ContactMessage
from rest_framework import serializers


class IsAdminUser(permissions.BasePermission):
    """Custom permission to only allow admin users (staff or superadmin)"""
    def has_permission(self, request, view):
        return request.user and (request.user.is_staff or request.user.is_superuser)


class ContactMessageSerializer(serializers.ModelSerializer):
    """Serializer for contact messages"""
    user_username = serializers.CharField(source='user.username', read_only=True, allow_null=True)
    user_email = serializers.EmailField(source='user.email', read_only=True, allow_null=True)
    user_type = serializers.SerializerMethodField()
    
    class Meta:
        model = ContactMessage
        fields = [
            'id', 'name', 'email', 'subject', 'message', 
            'user', 'user_username', 'user_email', 'user_type',
            'is_read', 'is_replied', 'admin_notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'user']
    
    def get_user_type(self, obj):
        return 'Registered' if obj.user else 'Guest'


class ContactMessagePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class ContactMessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for admin to view and manage contact messages
    Only accessible by admin users
    """
    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = [IsAdminUser]
    pagination_class = ContactMessagePagination
    
    def get_queryset(self):
        queryset = ContactMessage.objects.all()
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(email__icontains=search) |
                Q(message__icontains=search) |
                Q(user__username__icontains=search)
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
    def mark_read(self, request, pk=None):
        """Mark message as read"""
        message = self.get_object()
        message.mark_as_read()
        serializer = self.get_serializer(message)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_replied(self, request, pk=None):
        """Mark message as replied"""
        message = self.get_object()
        message.mark_as_replied()
        serializer = self.get_serializer(message)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_read(self, request, pk=None):
        """Toggle message read status"""
        message = self.get_object()
        message.is_read = not message.is_read
        message.save()
        serializer = self.get_serializer(message)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_replied(self, request, pk=None):
        """Toggle message replied status"""
        message = self.get_object()
        message.is_replied = not message.is_replied
        message.save()
        serializer = self.get_serializer(message)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get contact message statistics"""
        total_messages = ContactMessage.objects.count()
        unread_messages = ContactMessage.objects.filter(is_read=False).count()
        unreplied_messages = ContactMessage.objects.filter(is_replied=False).count()
        registered_users = ContactMessage.objects.filter(user__isnull=False).count()
        guest_users = ContactMessage.objects.filter(user__isnull=True).count()
        
        # Count by subject
        subject_counts = {}
        for choice in ContactMessage._meta.get_field('subject').choices:
            subject_key = choice[0]
            subject_counts[subject_key] = ContactMessage.objects.filter(subject=subject_key).count()
        
        return Response({
            'total_messages': total_messages,
            'unread_messages': unread_messages,
            'unreplied_messages': unreplied_messages,
            'registered_users': registered_users,
            'guest_users': guest_users,
            'by_subject': subject_counts
        })
