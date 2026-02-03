from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q, Count
from django.utils import timezone
from .report_models import Report, ReportStatistics
from .report_serializers import ReportDetailSerializer, ReportActionSerializer
from accounts.models import CustomUser


class IsAdminUser(permissions.BasePermission):
    """Custom permission to only allow admin users (staff or superadmin)"""
    def has_permission(self, request, view):
        return request.user and (request.user.is_staff or request.user.is_superuser)


class ReportPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminReportViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Admin ViewSet for managing user reports
    Only accessible by admin users
    """
    queryset = Report.objects.all()
    serializer_class = ReportDetailSerializer
    permission_classes = [IsAdminUser]
    pagination_class = ReportPagination
    
    def get_queryset(self):
        """Filter reports based on query parameters"""
        queryset = Report.objects.select_related(
            'reporter', 'reported_user', 'reviewed_by'
        ).order_by('-created_at')
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by type
        type_filter = self.request.query_params.get('type', None)
        if type_filter:
            queryset = queryset.filter(report_type=type_filter)
        
        # Filter by reason
        reason_filter = self.request.query_params.get('reason', None)
        if reason_filter:
            queryset = queryset.filter(reason=reason_filter)
        
        # Search by username
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(reporter__username__icontains=search) |
                Q(reported_user__username__icontains=search) |
                Q(description__icontains=search)
            )
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get report dashboard statistics"""
        total_reports = Report.objects.count()
        pending_reports = Report.objects.filter(status='pending').count()
        under_review_reports = Report.objects.filter(status='under_review').count()
        verified_reports = Report.objects.filter(status='verified').count()
        rejected_reports = Report.objects.filter(status='rejected').count()
        resolved_reports = Report.objects.filter(status='resolved').count()
        
        # Reports by type
        reports_by_type = list(Report.objects.values('report_type').annotate(
            count=Count('id')
        ).order_by('-count'))
        
        # Reports by reason
        reports_by_reason = list(Report.objects.values('reason').annotate(
            count=Count('id')
        ).order_by('-count'))
        
        # Most reported users
        most_reported_users = list(Report.objects.values(
            'reported_user__id',
            'reported_user__username',
            'reported_user__email',
            'reported_user__report_count'
        ).annotate(
            total_reports=Count('id')
        ).order_by('-total_reports')[:10])
        
        # Recent pending reports
        recent_reports = Report.objects.filter(
            status='pending'
        ).select_related('reporter', 'reported_user').order_by('-created_at')[:10]
        
        return Response({
            'summary': {
                'total_reports': total_reports,
                'pending_reports': pending_reports,
                'under_review_reports': under_review_reports,
                'verified_reports': verified_reports,
                'rejected_reports': rejected_reports,
                'resolved_reports': resolved_reports,
            },
            'reports_by_type': reports_by_type,
            'reports_by_reason': reports_by_reason,
            'most_reported_users': most_reported_users,
            'recent_reports': ReportDetailSerializer(
                recent_reports,
                many=True,
                context={'request': request}
            ).data
        })
    
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """Verify a report and increment reported user's report count"""
        report = self.get_object()
        
        action_taken = request.data.get('action_taken', 'Verified by admin')
        admin_notes = request.data.get('admin_notes', '')
        
        success = report.verify(
            admin_user=request.user,
            action_taken=action_taken,
            admin_notes=admin_notes
        )
        
        if success:
            # Statistics are now updated in the model's verify() method
            message = 'Report verified successfully. Reported user\'s report count has been incremented.'
            
            # Check if user is flagged (3+ reports)
            is_flagged = report.reported_user.report_count >= 3
            if is_flagged:
                message += f' User is now flagged with {report.reported_user.report_count} verified reports.'
            
            return Response({
                'success': True,
                'message': message,
                'user_flagged': is_flagged,
                'report': ReportDetailSerializer(report, context={'request': request}).data
            })
        else:
            return Response({
                'success': False,
                'message': 'Report has already been verified.'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a report (no violation found)"""
        report = self.get_object()
        
        admin_notes = request.data.get('admin_notes', 'No violation found')
        
        success = report.reject(
            admin_user=request.user,
            admin_notes=admin_notes
        )
        
        if success:
            # Update reporter's false report count using atomic operation
            from django.db.models import F
            from django.utils import timezone
            
            # Ensure statistics exist before updating
            stats, created = ReportStatistics.objects.get_or_create(
                user=report.reporter,
                defaults={'false_reports_made': 1}
            )
            if not created:
                ReportStatistics.objects.filter(user=report.reporter).update(
                    false_reports_made=F('false_reports_made') + 1
                )
            
            return Response({
                'success': True,
                'message': 'Report rejected successfully.',
                'report': ReportDetailSerializer(report, context={'request': request}).data
            })
        else:
            return Response({
                'success': False,
                'message': 'Report cannot be rejected in its current state.'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def mark_under_review(self, request, pk=None):
        """Mark report as under review"""
        report = self.get_object()
        
        success = report.mark_under_review(admin_user=request.user)
        
        if success:
            return Response({
                'success': True,
                'message': 'Report marked as under review.',
                'report': ReportDetailSerializer(report, context={'request': request}).data
            })
        else:
            return Response({
                'success': False,
                'message': 'Report is not in pending status.'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Mark report as resolved"""
        report = self.get_object()
        
        action_taken = request.data.get('action_taken', 'Resolved by admin')
        admin_notes = request.data.get('admin_notes', '')
        
        success = report.resolve(
            admin_user=request.user,
            action_taken=action_taken,
            admin_notes=admin_notes
        )
        
        if success:
            return Response({
                'success': True,
                'message': 'Report resolved successfully.',
                'report': ReportDetailSerializer(report, context={'request': request}).data
            })
        else:
            return Response({
                'success': False,
                'message': 'Failed to resolve report.'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def flagged_users(self, request):
        """Get list of flagged users (3+ verified reports)"""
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
                'profile_picture': request.build_absolute_uri(user.profile_picture.url) if user.profile_picture else None,
                'report_count': user.report_count,
                'total_reports_received': stats.total_reports_received,
                'verified_reports_received': stats.verified_reports_received,
                'last_reported_at': stats.last_reported_at,
                'is_active': user.is_active,
            })
        
        return Response({
            'count': len(user_data),
            'flagged_users': user_data
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get overall reporting statistics"""
        total_users = CustomUser.objects.count()
        users_with_reports = CustomUser.objects.filter(report_count__gt=0).count()
        flagged_users_count = CustomUser.objects.filter(report_count__gte=3).count()
        
        # Average reports per user
        avg_reports = Report.objects.count() / total_users if total_users > 0 else 0
        
        # Reports over time (last 30 days)
        from datetime import timedelta
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_reports = Report.objects.filter(created_at__gte=thirty_days_ago).count()
        
        return Response({
            'total_users': total_users,
            'users_with_reports': users_with_reports,
            'flagged_users_count': flagged_users_count,
            'average_reports_per_user': round(avg_reports, 2),
            'reports_last_30_days': recent_reports,
        })
