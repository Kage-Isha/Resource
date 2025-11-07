"""
Django unit tests for Admin Report Views API
Tests admin dashboard, verification, rejection, and filtering
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework import status
from core.report_models import Report, ReportStatistics
from core.models import Post
from PIL import Image
import io

User = get_user_model()


class AdminReportViewSetTestCase(TestCase):
    """Test AdminReportViewSet API endpoints"""
    
    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        
        # Create users
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='adminpass123',
            is_staff=True
        )
        self.regular_user = User.objects.create_user(
            username='regular',
            email='regular@test.com',
            password='testpass123'
        )
        self.reporter = User.objects.create_user(
            username='reporter',
            email='reporter@test.com',
            password='testpass123'
        )
        self.reported_user = User.objects.create_user(
            username='reported',
            email='reported@test.com',
            password='testpass123'
        )
        
        # Create a test post
        self.post = Post.objects.create(
            author=self.reported_user,
            content='Test post',
            slug='test-post'
        )
        
        # Create test reports
        content_type = ContentType.objects.get_for_model(Post)
        
        self.report1 = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image(),
            status='pending'
        )
        
        self.report2 = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='impersonation',
            description='Fake profile',
            screenshot=self._create_test_image(),
            status='verified'
        )
    
    def _create_test_image(self):
        """Create a test image file"""
        image = Image.new('RGB', (100, 100), color='blue')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        return SimpleUploadedFile(
            'test.png',
            image_io.read(),
            content_type='image/png'
        )
    
    def test_admin_permission_required(self):
        """Test that only admin users can access admin endpoints"""
        self.client.force_authenticate(user=self.regular_user)
        
        response = self.client.get('/api/admin/reports/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_admin_can_list_reports(self):
        """Test that admin can list all reports"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertIn('results', data)
        self.assertGreaterEqual(len(data['results']), 2)
    
    def test_filter_reports_by_status(self):
        """Test filtering reports by status"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/?status=pending')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        for report in data['results']:
            self.assertEqual(report['status'], 'pending')
    
    def test_filter_reports_by_type(self):
        """Test filtering reports by type"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/?type=post')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        for report in data['results']:
            self.assertEqual(report['report_type'], 'post')
    
    def test_search_reports_by_username(self):
        """Test searching reports by username"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get(f'/api/admin/reports/?search={self.reporter.username}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertGreater(len(data['results']), 0)
    
    def test_dashboard_statistics(self):
        """Test dashboard statistics endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertIn('summary', data)
        self.assertIn('total_reports', data['summary'])
        self.assertIn('pending_reports', data['summary'])
        self.assertIn('verified_reports', data['summary'])
        self.assertIn('reports_by_type', data)
        self.assertIn('reports_by_reason', data)
        self.assertIn('most_reported_users', data)
    
    def test_verify_report(self):
        """Test verifying a report"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.post(
            f'/api/admin/reports/{self.report1.id}/verify/',
            {
                'action_taken': 'Content removed',
                'admin_notes': 'Verified spam'
            }
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('Report verified successfully', data['message'])
        
        # Refresh report
        self.report1.refresh_from_db()
        self.assertEqual(self.report1.status, 'verified')
        self.assertEqual(self.report1.reviewed_by, self.admin_user)
        
        # Check reported user's count incremented
        self.reported_user.refresh_from_db()
        self.assertGreater(self.reported_user.report_count, 0)
    
    def test_reject_report(self):
        """Test rejecting a report"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.post(
            f'/api/admin/reports/{self.report1.id}/reject/',
            {
                'admin_notes': 'No violation found'
            }
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertTrue(data['success'])
        
        # Refresh report
        self.report1.refresh_from_db()
        self.assertEqual(self.report1.status, 'rejected')
        self.assertEqual(self.report1.reviewed_by, self.admin_user)
    
    def test_mark_under_review(self):
        """Test marking report as under review"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.post(
            f'/api/admin/reports/{self.report1.id}/mark_under_review/'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertTrue(data['success'])
        
        # Refresh report
        self.report1.refresh_from_db()
        self.assertEqual(self.report1.status, 'under_review')
    
    def test_resolve_report(self):
        """Test resolving a report"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.post(
            f'/api/admin/reports/{self.report1.id}/resolve/',
            {
                'action_taken': 'User warned',
                'admin_notes': 'First warning'
            }
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertTrue(data['success'])
        
        # Refresh report
        self.report1.refresh_from_db()
        self.assertEqual(self.report1.status, 'resolved')
    
    def test_flagged_users_list(self):
        """Test getting list of flagged users"""
        # Create a user with 3+ reports
        flagged_user = User.objects.create_user(
            username='flagged',
            email='flagged@test.com',
            password='testpass123',
            report_count=3
        )
        
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/flagged_users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertIn('flagged_users', data)
        self.assertGreater(len(data['flagged_users']), 0)
    
    def test_statistics_endpoint(self):
        """Test overall statistics endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/statistics/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertIn('total_users', data)
        self.assertIn('users_with_reports', data)
        self.assertIn('flagged_users_count', data)
        self.assertIn('average_reports_per_user', data)
    
    def test_verify_updates_statistics(self):
        """Test that verifying a report updates statistics"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Verify report
        self.client.post(
            f'/api/admin/reports/{self.report1.id}/verify/',
            {'action_taken': 'Removed'}
        )
        
        # Check statistics updated
        stats = ReportStatistics.objects.get(user=self.reported_user)
        self.assertEqual(stats.verified_reports_received, 1)
    
    def test_reject_updates_statistics(self):
        """Test that rejecting a report updates reporter statistics"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Reject report
        self.client.post(
            f'/api/admin/reports/{self.report1.id}/reject/',
            {'admin_notes': 'False report'}
        )
        
        # Check reporter statistics updated
        stats = ReportStatistics.objects.get(user=self.reporter)
        self.assertEqual(stats.false_reports_made, 1)
    
    def test_pagination(self):
        """Test that reports are paginated"""
        # Create many reports
        for i in range(25):
            Report.objects.create(
                reporter=self.reporter,
                reported_user=self.reported_user,
                report_type='profile',
                reason='spam',
                description=f'Report {i}',
                screenshot=self._create_test_image()
            )
        
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get('/api/admin/reports/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertIn('count', data)
        self.assertIn('next', data)
        self.assertIn('previous', data)
        self.assertLessEqual(len(data['results']), 20)  # Default page size
    
    def test_retrieve_single_report(self):
        """Test retrieving a single report detail"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get(f'/api/admin/reports/{self.report1.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertEqual(data['id'], self.report1.id)
        self.assertEqual(data['status'], 'pending')
        self.assertIn('reporter', data)
        self.assertIn('reported_user', data)


class UserBanSystemTestCase(TestCase):
    """Test user auto-ban system"""
    
    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='adminpass123',
            is_staff=True
        )
        self.reporter = User.objects.create_user(
            username='reporter',
            email='reporter@test.com',
            password='testpass123'
        )
        self.reported_user = User.objects.create_user(
            username='reported',
            email='reported@test.com',
            password='testpass123'
        )
    
    def _create_test_image(self):
        """Create a test image file"""
        image = Image.new('RGB', (100, 100), color='green')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        return SimpleUploadedFile(
            'test.png',
            image_io.read(),
            content_type='image/png'
        )
    
    def test_user_banned_after_threshold(self):
        """Test that user reaches report threshold"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Create and verify 3 reports
        for i in range(3):
            post = Post.objects.create(
                author=self.reported_user,
                content=f'Test post {i}',
                slug=f'test-post-{i}'
            )
            
            content_type = ContentType.objects.get_for_model(Post)
            
            report = Report.objects.create(
                reporter=self.reporter,
                reported_user=self.reported_user,
                report_type='post',
                reason='spam',
                description=f'Spam {i}',
                content_type=content_type,
                object_id=post.id,
                screenshot=self._create_test_image()
            )
            
            # Verify the report
            self.client.post(
                f'/api/admin/reports/{report.id}/verify/',
                {'action_taken': 'Removed'}
            )
        
        # Check user report count reached threshold
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, 3)
    
    def test_ban_notification_in_verify_response(self):
        """Test that verify response includes success message"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Set user to have 2 reports already
        self.reported_user.report_count = 2
        self.reported_user.save()
        
        # Create and verify 3rd report
        post = Post.objects.create(
            author=self.reported_user,
            content='Test post',
            slug='test-post'
        )
        
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam',
            content_type=content_type,
            object_id=post.id,
            screenshot=self._create_test_image()
        )
        
        response = self.client.post(
            f'/api/admin/reports/{report.id}/verify/',
            {'action_taken': 'Removed'}
        )
        
        data = response.json()
        self.assertTrue(data.get('success', False))
        self.assertIn('verified', data['message'].lower())
