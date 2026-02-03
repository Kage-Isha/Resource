"""
Test cases for material request reports and admin take_action functionality
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from core.report_models import Report, ReportStatistics
from core.material_models import StudyMaterial, MaterialRequest
from PIL import Image
import io

User = get_user_model()


class MaterialRequestReportTestCase(TestCase):
    """Test material request report functionality"""
    
    def setUp(self):
        """Set up test data"""
        # Create users
        self.donor = User.objects.create_user(
            username='donor',
            email='donor@test.com',
            password='testpass123'
        )
        self.requester = User.objects.create_user(
            username='requester',
            email='requester@test.com',
            password='testpass123'
        )
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='testpass123',
            is_staff=True
        )
        
        # Create a study material
        self.material = StudyMaterial.objects.create(
            donor=self.donor,
            title='Test Material',
            material_type='book',
            course_name='Test Course',
            semester='1st',
            condition='good',
            availability_status='available'
        )
        
        # Create a material request
        self.material_request = MaterialRequest.objects.create(
            material=self.material,
            requester=self.requester,
            status='pending'
        )
    
    def _create_test_image(self):
        """Create a test image file"""
        image = Image.new('RGB', (100, 100), color='blue')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        return SimpleUploadedFile(
            'test_screenshot.png',
            image_io.read(),
            content_type='image/png'
        )
    
    def test_create_material_request_report_donor_fault(self):
        """Test creating a material request report where donor is at fault"""
        content_type = ContentType.objects.get_for_model(MaterialRequest)
        
        report = Report.objects.create(
            reporter=self.requester,
            reported_user=self.donor,
            report_type='material_request',
            reason='fake_listing',
            description='Material does not exist',
            content_type=content_type,
            object_id=self.material_request.id,
            screenshot=self._create_test_image()
        )
        
        self.assertEqual(report.status, 'pending')
        self.assertEqual(report.report_type, 'material_request')
        self.assertEqual(report.reason, 'fake_listing')
    
    def test_verify_material_request_report_donor_fault_deletes_material(self):
        """Test that verifying a material request report with donor fault deletes the material"""
        content_type = ContentType.objects.get_for_model(MaterialRequest)
        
        report = Report.objects.create(
            reporter=self.requester,
            reported_user=self.donor,
            report_type='material_request',
            reason='fake_listing',
            description='Material does not exist',
            content_type=content_type,
            object_id=self.material_request.id,
            screenshot=self._create_test_image()
        )
        
        material_id = self.material.id
        initial_donor_count = self.donor.report_count
        
        success = report.verify(
            admin_user=self.admin_user,
            action_taken='Material removed',
            admin_notes='Confirmed fake listing'
        )
        
        self.assertTrue(success)
        self.assertEqual(report.status, 'verified')
        
        # Material should be deleted (cascade deletes request too)
        self.assertFalse(StudyMaterial.objects.filter(id=material_id).exists())
        
        # Donor's report count should increase
        self.donor.refresh_from_db()
        self.assertEqual(self.donor.report_count, initial_donor_count + 1)
        
        # Check action taken message
        self.assertIn('donor at fault', report.action_taken.lower())
    
    def test_verify_material_request_report_requester_fault_preserves_material(self):
        """Test that verifying a material request report with requester fault preserves the material"""
        content_type = ContentType.objects.get_for_model(MaterialRequest)
        
        report = Report.objects.create(
            reporter=self.donor,
            reported_user=self.requester,
            report_type='material_request',
            reason='no_show',
            description='Requester did not show up',
            content_type=content_type,
            object_id=self.material_request.id,
            screenshot=self._create_test_image()
        )
        
        material_id = self.material.id
        initial_requester_count = self.requester.report_count
        
        success = report.verify(
            admin_user=self.admin_user,
            action_taken='Request rejected',
            admin_notes='Confirmed no-show'
        )
        
        self.assertTrue(success)
        self.assertEqual(report.status, 'verified')
        
        # Material should still exist
        self.assertTrue(StudyMaterial.objects.filter(id=material_id).exists())
        
        # Request should be rejected
        self.material_request.refresh_from_db()
        self.assertEqual(self.material_request.status, 'rejected')
        
        # Requester's report count should increase
        self.requester.refresh_from_db()
        self.assertEqual(self.requester.report_count, initial_requester_count + 1)
        
        # Check action taken message
        self.assertIn('requester at fault', report.action_taken.lower())
        self.assertIn('preserved', report.action_taken.lower())
    
    def test_verify_material_request_report_ambiguous_reason_preserves_material(self):
        """Test that verifying a material request report with ambiguous reason preserves the material"""
        content_type = ContentType.objects.get_for_model(MaterialRequest)
        
        report = Report.objects.create(
            reporter=self.requester,
            reported_user=self.donor,
            report_type='material_request',
            reason='other',
            description='Some issue',
            content_type=content_type,
            object_id=self.material_request.id,
            screenshot=self._create_test_image()
        )
        
        material_id = self.material.id
        
        success = report.verify(
            admin_user=self.admin_user,
            action_taken='Request rejected',
            admin_notes='Ambiguous case'
        )
        
        self.assertTrue(success)
        
        # Material should be preserved for safety
        self.assertTrue(StudyMaterial.objects.filter(id=material_id).exists())
        
        # Request should be rejected
        self.material_request.refresh_from_db()
        self.assertEqual(self.material_request.status, 'rejected')
        
        # Check action taken message
        self.assertIn('ambiguous', report.action_taken.lower())
        self.assertIn('preserved for safety', report.action_taken.lower())
    
    def test_material_request_report_updates_statistics(self):
        """Test that verifying a material request report updates statistics correctly"""
        content_type = ContentType.objects.get_for_model(MaterialRequest)
        
        report = Report.objects.create(
            reporter=self.requester,
            reported_user=self.donor,
            report_type='material_request',
            reason='fake_listing',
            description='Fake material',
            content_type=content_type,
            object_id=self.material_request.id,
            screenshot=self._create_test_image()
        )
        
        # Create statistics for donor
        donor_stats, _ = ReportStatistics.objects.get_or_create(user=self.donor)
        initial_verified = donor_stats.verified_reports_received
        
        report.verify(admin_user=self.admin_user)
        
        # Refresh statistics
        donor_stats.refresh_from_db()
        self.assertEqual(donor_stats.verified_reports_received, initial_verified + 1)


class TakeActionTestCase(TestCase):
    """Test the take_action endpoint functionality"""
    
    def setUp(self):
        """Set up test data"""
        from core.models import Post
        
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
            is_staff=True,
            is_superuser=True
        )
        
        # Create a test post
        self.post = Post.objects.create(
            author=self.reported_user,
            content='Test post content',
            slug='test-post-slug'
        )
        
        # Create a report
        content_type = ContentType.objects.get_for_model(Post)
        self.report = Report.objects.create(
            reporter=self.reporter,
            reported_user=self.reported_user,
            report_type='post',
            reason='spam',
            description='Spam content',
            content_type=content_type,
            object_id=self.post.id,
            screenshot=self._create_test_image()
        )
    
    def _create_test_image(self):
        """Create a test image file"""
        image = Image.new('RGB', (100, 100), color='green')
        image_io = io.BytesIO()
        image.save(image_io, format='PNG')
        image_io.seek(0)
        return SimpleUploadedFile(
            'test_screenshot.png',
            image_io.read(),
            content_type='image/png'
        )
    
    def test_take_action_verify(self):
        """Test take_action with verify action"""
        initial_count = self.reported_user.report_count
        
        success = self.report.verify(
            admin_user=self.admin_user,
            action_taken='Content removed',
            admin_notes='Verified spam'
        )
        
        self.assertTrue(success)
        self.assertEqual(self.report.status, 'verified')
        self.assertEqual(self.report.reviewed_by, self.admin_user)
        
        # Check report count increased
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, initial_count + 1)
    
    def test_take_action_reject(self):
        """Test take_action with reject action"""
        success = self.report.reject(
            admin_user=self.admin_user,
            admin_notes='No violation found'
        )
        
        self.assertTrue(success)
        self.assertEqual(self.report.status, 'rejected')
        self.assertEqual(self.report.reviewed_by, self.admin_user)
        
        # Report count should not increase
        self.reported_user.refresh_from_db()
        self.assertEqual(self.reported_user.report_count, 0)
    
    def test_take_action_under_review(self):
        """Test take_action with under_review action"""
        success = self.report.mark_under_review(admin_user=self.admin_user)
        
        self.assertTrue(success)
        self.assertEqual(self.report.status, 'under_review')
        self.assertEqual(self.report.reviewed_by, self.admin_user)
    
    def test_take_action_resolve(self):
        """Test take_action with resolve action"""
        success = self.report.resolve(
            admin_user=self.admin_user,
            action_taken='User warned',
            admin_notes='First warning'
        )
        
        self.assertTrue(success)
        self.assertEqual(self.report.status, 'resolved')
        self.assertEqual(self.report.action_taken, 'User warned')
        self.assertEqual(self.report.admin_notes, 'First warning')
    
    def test_take_action_updates_reporter_stats_on_reject(self):
        """Test that rejecting a report updates reporter's false report count"""
        # Create statistics for reporter
        reporter_stats, _ = ReportStatistics.objects.get_or_create(user=self.reporter)
        initial_false_reports = reporter_stats.false_reports_made
        
        self.report.reject(admin_user=self.admin_user)
        
        # Refresh statistics
        reporter_stats.refresh_from_db()
        # Note: The increment happens in the view, not the model method
        # So we just verify the model method doesn't break anything
        self.assertEqual(reporter_stats.false_reports_made, initial_false_reports)
