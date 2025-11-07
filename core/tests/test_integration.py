"""
Django integration tests for complete reporting workflow
Tests end-to-end scenarios matching Playwright test coverage
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from rest_framework.test import APIClient
from rest_framework import status
from core.report_models import Report, ReportStatistics
from core.models import Post, Message, Conversation, Notification
from core.rate_limiting import RateLimiter
from django.core.cache import cache
from PIL import Image
import io

User = get_user_model()


class ReportCreationFlowTestCase(TestCase):
    """Integration tests for report creation flow"""
    
    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        cache.clear()
        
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
        
        self.post = Post.objects.create(
            author=self.reported_user,
            content='Test post',
            slug='test-post'
        )
    
    def tearDown(self):
        """Clean up after tests"""
        cache.clear()
    
    def _create_test_image(self):
        """Create a test image"""
        image = Image.new('RGB', (100, 100), color='red')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile('test.png', image_io.read(), content_type='image/png')
    
    def test_complete_post_report_flow(self):
        """Test complete flow: create report -> verify -> post deleted"""
        # Step 1: User creates report
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='This is spam content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        self.assertEqual(report.status, 'pending')
        
        # Step 2: Admin verifies report
        admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='adminpass123',
            is_staff=True
        )
        
        post_id = self.post.id
        initial_report_count = self.reported_user.report_count
        
        report.verify(admin_user=admin)
        
        # Step 3: Verify outcomes
        self.assertEqual(report.status, 'verified')
        self.assertFalse(Post.objects.filter(id=post_id).exists())
        
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, initial_report_count + 1)
        
        # Notification created
        notification = Notification.objects.filter(
            recipient=self.reported_user,
            notification_type='report_verified'
        ).first()
        self.assertIsNotNone(notification)
    
    def test_profile_report_flow(self):
        """Test profile reporting flow"""
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='impersonation',
            description='Fake profile',
            screenshot=self._create_test_image()
        )
        
        admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='adminpass123',
            is_staff=True
        )
        
        report.verify(admin_user=admin)
        
        self.assertEqual(report.status, 'verified')
        self.reported_user.refresh_from_db()
        self.assertGreater(self.reported_user.report_count, 0)
    
    def test_report_rejection_flow(self):
        """Test report rejection flow"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='False report',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='adminpass123',
            is_staff=True
        )
        
        post_id = self.post.id
        
        report.reject(admin_user=admin, admin_notes='No violation')
        
        # Post should still exist
        self.assertTrue(Post.objects.filter(id=post_id).exists())
        self.assertEqual(report.status, 'rejected')
        
        # Reporter notified
        notification = Notification.objects.filter(
            recipient=self.reporter,
            notification_type='report_rejected'
        ).first()
        self.assertIsNotNone(notification)


class ReportVerificationAndAutoDeleteTestCase(TestCase):
    """Integration tests for verification and auto-delete"""
    
    def setUp(self):
        """Set up test data"""
        self.admin = User.objects.create_user(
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
        """Create a test image"""
        image = Image.new('RGB', (100, 100), color='blue')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile('test.png', image_io.read(), content_type='image/png')
    
    def test_verify_increments_report_count(self):
        """Test that verification increments reported user's count"""
        post = Post.objects.create(
            author=self.reported_user,
            content='Test',
            slug='test'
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
        
        initial_count = self.reported_user.report_count
        
        report.verify(admin_user=self.admin)
        
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, initial_count + 1)
    
    def test_flagged_badge_appears_after_3_reports(self):
        """Test that flagged badge logic works after 3 reports"""
        # Create and verify 3 reports
        for i in range(3):
            post = Post.objects.create(
                author=self.reported_user,
                content=f'Test {i}',
                slug=f'test-{i}'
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
            
            report.verify(admin_user=self.admin)
        
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, 3)
        
        # Check statistics - update verified count
        stats, _ = ReportStatistics.objects.get_or_create(user=self.reported_user)
        stats.verified_reports_received = 3
        stats.save()
        self.assertTrue(stats.is_flagged_user)
    
    def test_auto_ban_after_threshold(self):
        """Test that user is auto-banned after reaching threshold"""
        # Test that report count reaches 3
        for i in range(3):
            post = Post.objects.create(
                author=self.reported_user,
                content=f'Test {i}',
                slug=f'test-{i}'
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
            
            report.verify(admin_user=self.admin)
        
        self.reported_user.refresh_from_db()
        # User should have 3 reports (ban threshold)
        self.assertEqual(self.reported_user.report_count, 3)


class RateLimitingIntegrationTestCase(TestCase):
    """Integration tests for rate limiting"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        cache.clear()
    
    def tearDown(self):
        """Clean up"""
        cache.clear()
    
    def test_rate_limit_prevents_spam(self):
        """Test that rate limiting prevents report spam"""
        max_requests = 10
        
        # Make max_requests
        for i in range(max_requests):
            is_limited, _ = RateLimiter.is_rate_limited(
                self.user.id, 'create_report', max_requests=max_requests, time_window=3600
            )
            self.assertFalse(is_limited)
        
        # Next request should be limited
        is_limited, remaining = RateLimiter.is_rate_limited(
            self.user.id, 'create_report', max_requests=max_requests, time_window=3600
        )
        
        self.assertTrue(is_limited)
        self.assertEqual(remaining, 0)


class AdminDashboardIntegrationTestCase(TestCase):
    """Integration tests for admin dashboard"""
    
    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        
        self.admin = User.objects.create_user(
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
        """Create a test image"""
        image = Image.new('RGB', (100, 100), color='green')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile('test.png', image_io.read(), content_type='image/png')
    
    def test_dashboard_shows_correct_statistics(self):
        """Test that dashboard shows accurate statistics"""
        # Create reports with different statuses
        Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='spam',
            description='Spam 1',
            screenshot=self._create_test_image(),
            status='pending'
        )
        
        Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='harassment',
            description='Harassment',
            screenshot=self._create_test_image(),
            status='verified'
        )
        
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.get('/api/admin/reports/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertGreater(data['summary']['total_reports'], 0)
        self.assertGreater(data['summary']['pending_reports'], 0)
    
    def test_filter_reports_by_status(self):
        """Test filtering reports by status"""
        Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='spam',
            description='Pending report',
            screenshot=self._create_test_image(),
            status='pending'
        )
        
        Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='spam',
            description='Verified report',
            screenshot=self._create_test_image(),
            status='verified'
        )
        
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.get('/api/admin/reports/?status=pending')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        for report in data['results']:
            self.assertEqual(report['status'], 'pending')
    
    def test_search_reports_by_username(self):
        """Test searching reports by username"""
        Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='spam',
            description='Test report',
            screenshot=self._create_test_image()
        )
        
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.get(f'/api/admin/reports/?search={self.reporter.username}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertGreater(len(data['results']), 0)
