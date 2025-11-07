"""
Django unit tests for Report models
Tests all report functionality including verification, rejection, and auto-delete
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from core.report_models import Report, ReportStatistics
from core.models import Post, Message, Conversation, Notification
from PIL import Image
import io

User = get_user_model()


class ReportModelTestCase(TestCase):
    """Test Report model functionality"""
    
    def setUp(self):
        """Set up test data"""
        # Create users
        self.reporter = User.objects.create_user(
            username='reporter',
            email='reporter@test.com',
            password='testpass123'
        )
        self.reported_user = User.objects.create_user(
            username='reported_user',
            email='reported@test.com',
            password='testpass123'
        )
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='testpass123',
            is_staff=True
        )
        
        # Create a test post
        self.post = Post.objects.create(
            author=self.reported_user,
            content='Test post content',
            slug='test-post-slug'
        )
        
        # Create a test screenshot
        self.screenshot = self._create_test_image()
    
    def _create_test_image(self):
        """Create a test image file"""
        image = Image.new('RGB', (100, 100), color='red')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        return SimpleUploadedFile(
            'test_screenshot.png',
            image_io.read(),
            content_type='image/png'
        )
    
    def test_create_post_report(self):
        """Test creating a post report"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='This is spam content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self.screenshot
        )
        
        self.assertEqual(report.status, 'pending')
        self.assertEqual(report.reporter, self.reporter)
        self.assertEqual(report.reported_user, self.reported_user)
        self.assertEqual(report.report_type, 'post')
        self.assertEqual(report.reason, 'spam')
        self.assertIsNotNone(report.screenshot)
    
    def test_verify_report_increments_count(self):
        """Test that verifying a report increments the reported user's count"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='harassment',
            description='Harassment content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        initial_count = self.reported_user.report_count
        
        success = report.verify(
            admin_user=self.admin_user,
            action_taken='Content removed',
            admin_notes='Verified harassment'
        )
        
        self.assertTrue(success)
        self.assertEqual(report.status, 'verified')
        self.assertEqual(report.reviewed_by, self.admin_user)
        self.assertIsNotNone(report.reviewed_at)
        
        # Refresh from database
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, initial_count + 1)
    
    def test_verify_report_deletes_post(self):
        """Test that verifying a post report auto-deletes the post"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='violence',
            description='Violent content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        post_id = self.post.id
        
        report.verify(admin_user=self.admin_user)
        
        # Post should be deleted
        self.assertFalse(Post.objects.filter(id=post_id).exists())
        self.assertIn('deleted automatically', report.action_taken.lower())
    
    def test_verify_report_creates_notification(self):
        """Test that verifying a report creates a notification"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='hate_speech',
            description='Hate speech content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        initial_notification_count = Notification.objects.filter(
            recipient=self.reported_user
        ).count()
        
        report.verify(admin_user=self.admin_user)
        
        # Check notification was created
        final_notification_count = Notification.objects.filter(
            recipient=self.reported_user
        ).count()
        
        self.assertEqual(final_notification_count, initial_notification_count + 1)
        
        notification = Notification.objects.filter(
            recipient=self.reported_user,
            notification_type='report_verified'
        ).first()
        
        self.assertIsNotNone(notification)
        self.assertIn('verified', notification.message.lower())
    
    def test_reject_report(self):
        """Test rejecting a report"""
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
        
        success = report.reject(
            admin_user=self.admin_user,
            admin_notes='No violation found'
        )
        
        self.assertTrue(success)
        self.assertEqual(report.status, 'rejected')
        self.assertEqual(report.reviewed_by, self.admin_user)
        self.assertIsNotNone(report.reviewed_at)
        self.assertEqual(report.admin_notes, 'No violation found')
        
        # Post should still exist
        self.assertTrue(Post.objects.filter(id=self.post.id).exists())
    
    def test_reject_report_creates_notification(self):
        """Test that rejecting a report notifies the reporter"""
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
        
        report.reject(admin_user=self.admin_user)
        
        notification = Notification.objects.filter(
            recipient=self.reporter,
            notification_type='report_rejected'
        ).first()
        
        self.assertIsNotNone(notification)
        self.assertIn('no violation', notification.message.lower())
    
    def test_mark_under_review(self):
        """Test marking report as under review"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        success = report.mark_under_review(admin_user=self.admin_user)
        
        self.assertTrue(success)
        self.assertEqual(report.status, 'under_review')
        self.assertEqual(report.reviewed_by, self.admin_user)
    
    def test_resolve_report(self):
        """Test resolving a report"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        success = report.resolve(
            admin_user=self.admin_user,
            action_taken='User warned',
            admin_notes='First warning issued'
        )
        
        self.assertTrue(success)
        self.assertEqual(report.status, 'resolved')
        self.assertEqual(report.action_taken, 'User warned')
        self.assertEqual(report.admin_notes, 'First warning issued')
    
    def test_profile_report(self):
        """Test creating a profile report"""
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='profile',
            reason='impersonation',
            description='Fake profile',
            screenshot=self._create_test_image()
        )
        
        self.assertEqual(report.report_type, 'profile')
        self.assertIsNone(report.content_type)
        self.assertIsNone(report.object_id)
    
    def test_message_report(self):
        """Test creating and verifying a message report"""
        # Create conversation and message
        conversation = Conversation.objects.create()
        conversation.participants.add(self.reporter, self.reported_user)
        
        message = Message.objects.create(
            conversation=conversation,
            sender=self.reported_user,
            content='Inappropriate message'
        )
        
        content_type = ContentType.objects.get_for_model(Message)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='message',
            reason='harassment',
            description='Harassing message',
            content_type=content_type,
            object_id=message.id,
            reported_message_text='Inappropriate message',
            screenshot=self._create_test_image()
        )
        
        message_id = message.id
        
        report.verify(admin_user=self.admin_user)
        
        # Message should be deleted
        self.assertFalse(Message.objects.filter(id=message_id).exists())
        self.assertIn('message', report.action_taken.lower())
    
    def test_cannot_verify_twice(self):
        """Test that a report cannot be verified twice"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        # First verification
        success1 = report.verify(admin_user=self.admin_user)
        self.assertTrue(success1)
        
        # Second verification attempt
        success2 = report.verify(admin_user=self.admin_user)
        self.assertFalse(success2)
    
    def test_report_str_method(self):
        """Test the string representation of a report"""
        content_type = ContentType.objects.get_for_model(Post)
        
        report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
        
        expected = f"Post Report by {self.reporter.username} against {self.reported_user.username}"
        self.assertEqual(str(report), expected)


class ReportStatisticsTestCase(TestCase):
    """Test ReportStatistics model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
    
    def test_create_statistics(self):
        """Test creating report statistics"""
        stats = ReportStatistics.objects.create(user=self.user)
        
        self.assertEqual(stats.total_reports_received, 0)
        self.assertEqual(stats.verified_reports_received, 0)
        self.assertEqual(stats.total_reports_made, 0)
        self.assertEqual(stats.false_reports_made, 0)
    
    def test_report_accuracy_rate(self):
        """Test calculating report accuracy rate"""
        stats = ReportStatistics.objects.create(
            user=self.user,
            total_reports_made=10,
            false_reports_made=2
        )
        
        accuracy = stats.report_accuracy_rate
        self.assertEqual(accuracy, 80.0)
    
    def test_report_accuracy_rate_zero_reports(self):
        """Test accuracy rate with zero reports"""
        stats = ReportStatistics.objects.create(user=self.user)
        
        accuracy = stats.report_accuracy_rate
        self.assertEqual(accuracy, 0)
    
    def test_is_flagged_user(self):
        """Test flagged user detection"""
        stats = ReportStatistics.objects.create(
            user=self.user,
            verified_reports_received=3
        )
        
        self.assertTrue(stats.is_flagged_user)
    
    def test_is_not_flagged_user(self):
        """Test non-flagged user"""
        stats = ReportStatistics.objects.create(
            user=self.user,
            verified_reports_received=2
        )
        
        self.assertFalse(stats.is_flagged_user)
    
    def test_statistics_str_method(self):
        """Test string representation"""
        stats = ReportStatistics.objects.create(user=self.user)
        
        expected = f"Report stats for {self.user.username}"
        self.assertEqual(str(stats), expected)
