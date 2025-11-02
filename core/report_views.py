from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db.models import Q, Count
from django.utils import timezone
from .report_models import Report, ReportStatistics
from .report_serializers import (
    ReportSerializer, ReportDetailSerializer,
    ReportActionSerializer, ReportStatisticsSerializer
)


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to edit reports.
    Regular users can only create and view their own reports.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Admins can do anything
        if request.user.is_staff or request.user.is_superuser:
            return True
        
        # Users can only view their own reports
        if request.method in permissions.SAFE_METHODS:
            return obj.reporter == request.user
        
        return False


class ReportViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing reports.
    
    Endpoints:
    - POST /api/reports/ - Create a new report
    - GET /api/reports/ - List all reports (admin) or user's own reports
    - GET /api/reports/{id}/ - Get report details
    - GET /api/reports/my-reports/ - Get current user's reports
    - GET /api/reports/statistics/ - Get report statistics
    - POST /api/reports/{id}/take-action/ - Admin action on report (verify/reject/etc.)
    """
    
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    
    def get_queryset(self):
        """
        Return all reports for admins, only user's own reports for regular users.
        """
        user = self.request.user
        
        if user.is_staff or user.is_superuser:
            # Admins see all reports
            queryset = Report.objects.all()
        else:
            # Regular users see only their own reports
            queryset = Report.objects.filter(reporter=user)
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by report type
        type_filter = self.request.query_params.get('type', None)
        if type_filter:
            queryset = queryset.filter(report_type=type_filter)
        
        # Filter by reported user
        reported_user = self.request.query_params.get('reported_user', None)
        if reported_user:
            queryset = queryset.filter(reported_user__username=reported_user)
        
        return queryset.select_related('reporter', 'reported_user', 'reviewed_by').order_by('-created_at')
    
    def get_serializer_class(self):
        """Use detailed serializer for retrieve action."""
        if self.action == 'retrieve':
            return ReportDetailSerializer
        return ReportSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new report."""
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        report = serializer.save()
        
        return Response({
            'success': True,
            'message': 'Report submitted successfully. Our team will review it shortly.',
            'report': ReportSerializer(report, context={'request': request}).data
        }, status=status.HTTP_201_CREATED)
    
    def list(self, request, *args, **kwargs):
        """List reports with pagination."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'results': serializer.data
        })
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_reports(self, request):
        """Get current user's reports."""
        reports = Report.objects.filter(reporter=request.user).order_by('-created_at')
        
        # Filter by status if provided
        status_filter = request.query_params.get('status', None)
        if status_filter:
            reports = reports.filter(status=status_filter)
        
        serializer = ReportSerializer(reports, many=True, context={'request': request})
        
        return Response({
            'count': reports.count(),
            'results': serializer.data
        })
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def statistics(self, request):
        """Get report statistics for the current user."""
        stats, created = ReportStatistics.objects.get_or_create(user=request.user)
        serializer = ReportStatisticsSerializer(stats)
        
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def take_action(self, request, pk=None):
        """
        Admin action on a report.
        
        Actions:
        - verify: Verify the report and increment reported user's report count
        - reject: Reject the report (no violation found)
        - under_review: Mark as under review
        - resolve: Mark as resolved after action taken
        """
        report = self.get_object()
        serializer = ReportActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        action_type = serializer.validated_data['action']
        admin_notes = serializer.validated_data.get('admin_notes', '')
        action_taken = serializer.validated_data.get('action_taken', '')
        
        success = False
        message = ''
        
        if action_type == 'verify':
            success = report.verify(
                admin_user=request.user,
                action_taken=action_taken,
                admin_notes=admin_notes
            )
            message = 'Report verified successfully. Reported user\'s report count has been incremented.'
            
        elif action_type == 'reject':
            success = report.reject(
                admin_user=request.user,
                admin_notes=admin_notes
            )
            message = 'Report rejected. No violation found.'
            
            # Update reporter's false report count
            reporter_stats, _ = ReportStatistics.objects.get_or_create(user=report.reporter)
            reporter_stats.false_reports_made += 1
            reporter_stats.save()
            
        elif action_type == 'under_review':
            success = report.mark_under_review(admin_user=request.user)
            message = 'Report marked as under review.'
            
        elif action_type == 'resolve':
            success = report.resolve(
                admin_user=request.user,
                action_taken=action_taken,
                admin_notes=admin_notes
            )
            message = 'Report resolved successfully.'
        
        if success:
            # Update reported user's statistics if verified
            if action_type == 'verify':
                reported_stats, _ = ReportStatistics.objects.get_or_create(user=report.reported_user)
                reported_stats.verified_reports_received += 1
                reported_stats.save()
            
            return Response({
                'success': True,
                'message': message,
                'report': ReportDetailSerializer(report, context={'request': request}).data
            })
        else:
            return Response({
                'success': False,
                'message': 'Action could not be completed. Report may already be in this state.'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def admin_dashboard(self, request):
        """
        Get report dashboard statistics for admins.
        """
        total_reports = Report.objects.count()
        pending_reports = Report.objects.filter(status='pending').count()
        under_review_reports = Report.objects.filter(status='under_review').count()
        verified_reports = Report.objects.filter(status='verified').count()
        rejected_reports = Report.objects.filter(status='rejected').count()
        resolved_reports = Report.objects.filter(status='resolved').count()
        
        # Reports by type
        reports_by_type = Report.objects.values('report_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Reports by reason
        reports_by_reason = Report.objects.values('reason').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Most reported users
        from django.db.models import Count
        most_reported_users = Report.objects.values(
            'reported_user__username',
            'reported_user__id',
            'reported_user__report_count'
        ).annotate(
            report_count=Count('id')
        ).order_by('-report_count')[:10]
        
        # Recent reports
        recent_reports = Report.objects.filter(
            status='pending'
        ).order_by('-created_at')[:10]
        
        return Response({
            'summary': {
                'total_reports': total_reports,
                'pending_reports': pending_reports,
                'under_review_reports': under_review_reports,
                'verified_reports': verified_reports,
                'rejected_reports': rejected_reports,
                'resolved_reports': resolved_reports,
            },
            'reports_by_type': list(reports_by_type),
            'reports_by_reason': list(reports_by_reason),
            'most_reported_users': list(most_reported_users),
            'recent_reports': ReportSerializer(
                recent_reports,
                many=True,
                context={'request': request}
            ).data
        })
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def flagged_users(self, request):
        """
        Get list of flagged users (users with 3+ verified reports).
        """
        from accounts.models import CustomUser
        
        flagged_users = CustomUser.objects.filter(
            report_count__gte=3
        ).order_by('-report_count')
        
        user_data = []
        for user in flagged_users:
            stats, _ = ReportStatistics.objects.get_or_create(user=user)
            user_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'report_count': user.report_count,
                'total_reports_received': stats.total_reports_received,
                'verified_reports_received': stats.verified_reports_received,
                'last_reported_at': stats.last_reported_at,
            })
        
        return Response({
            'count': len(user_data),
            'flagged_users': user_data
        })


class UserReportStatisticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing user report statistics.
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = ReportStatisticsSerializer
    
    def get_queryset(self):
        """Return statistics for all users (admins) or just the current user."""
        user = self.request.user
        
        if user.is_staff or user.is_superuser:
            return ReportStatistics.objects.all().select_related('user')
        else:
            return ReportStatistics.objects.filter(user=user)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user's report statistics."""
        stats, created = ReportStatistics.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(stats)
        return Response(serializer.data)
