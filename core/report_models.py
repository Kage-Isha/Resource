from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


class Report(models.Model):
    """
    Model for user reports on posts, messages, and profiles.
    Supports screenshot uploads and admin verification.
    """
    
    REPORT_TYPE_CHOICES = [
        ('post', 'Post Report'),
        ('message', 'Message Report'),
        ('profile', 'Profile Report'),
        ('material', 'Material Listing Report'),
        ('material_request', 'Material Request Report'),
    ]
    
    REPORT_REASON_CHOICES = [
        ('spam', 'Spam or Misleading'),
        ('harassment', 'Harassment or Bullying'),
        ('hate_speech', 'Hate Speech'),
        ('violence', 'Violence or Dangerous Content'),
        ('nudity', 'Nudity or Sexual Content'),
        ('false_info', 'False Information'),
        ('intellectual_property', 'Intellectual Property Violation'),
        ('impersonation', 'Impersonation'),
        ('fake_listing', 'Fake or Non-existent Material'),
        ('wrong_info', 'Wrong Course/Semester Information'),
        ('scam', 'Scam or Fraudulent Activity'),
        ('no_show', 'User Didn\'t Show Up for Exchange'),
        ('wrong_item', 'Wrong or Misrepresented Item'),
        ('false_claim', 'False Claim about Receipt/Delivery'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('under_review', 'Under Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('resolved', 'Resolved'),
    ]
    
    # Reporter information
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports_made',
        help_text='User who submitted the report'
    )
    
    # Report type and reason
    report_type = models.CharField(
        max_length=20,
        choices=REPORT_TYPE_CHOICES,
        help_text='Type of content being reported'
    )
    reason = models.CharField(
        max_length=50,
        choices=REPORT_REASON_CHOICES,
        help_text='Reason for the report'
    )
    description = models.TextField(
        help_text='Detailed description of the issue'
    )
    
    # Reported user (the person whose content/profile is being reported)
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports_received',
        help_text='User who is being reported'
    )
    
    # Generic foreign key to link to any model (Post, Message, or User profile)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text='Type of the reported object'
    )
    object_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='ID of the reported object'
    )
    reported_content = GenericForeignKey('content_type', 'object_id')
    
    # Screenshot evidence
    screenshot = models.ImageField(
        upload_to='reports/screenshots/%Y/%m/%d/',
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'webp'],
                message='Only image files (jpg, jpeg, png, gif, webp) are allowed.'
            )
        ],
        help_text='Screenshot of the reported content'
    )
    
    # Additional context
    reported_message_text = models.TextField(
        blank=True,
        null=True,
        help_text='Text content of the reported message (for messages)'
    )
    
    # Status and verification
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True,
        help_text='Current status of the report'
    )
    
    # Admin review
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reports_reviewed',
        help_text='Admin who reviewed this report'
    )
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the report was reviewed'
    )
    admin_notes = models.TextField(
        blank=True,
        help_text='Internal notes from admin'
    )
    
    # Action taken
    action_taken = models.CharField(
        max_length=100,
        blank=True,
        help_text='Action taken by admin (e.g., content removed, user warned, etc.)'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['reported_user', '-created_at']),
            models.Index(fields=['reporter', '-created_at']),
            models.Index(fields=['report_type', 'status']),
        ]
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
    
    def __str__(self):
        return f"{self.get_report_type_display()} by {self.reporter.username} against {self.reported_user.username}"
    
    def verify(self, admin_user, action_taken='', admin_notes=''):
        """
        Verify the report, increment the reported user's report count,
        and automatically delete the reported post if applicable.
        Uses transaction to ensure data consistency.
        """
        from django.db import transaction
        from django.db.models import F
        
        if self.status == 'verified':
            return False
        
        # Track who is actually at fault (will be set for material_request reports)
        actual_fault_user = self.reported_user
        
        # Use a single transaction for all database operations
        with transaction.atomic():
            # Update report status
            self.status = 'verified'
            self.reviewed_by = admin_user
            self.reviewed_at = timezone.now()
            self.action_taken = action_taken if action_taken else 'Content removed'
            self.admin_notes = admin_notes
            self.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'action_taken', 'admin_notes', 'updated_at'])
            
            # Automatically delete the reported content
            if self.report_type == 'post':
                try:
                    from .models import Post
                    # Get the post using content_type and object_id
                    if self.content_type and self.object_id:
                        try:
                            post = Post.objects.select_for_update().get(id=self.object_id)
                            post_author = post.author.username
                            post_id = post.id
                            post.delete()
                            self.action_taken = f'Post ID {post_id} deleted automatically. Author: {post_author}'
                            self.save(update_fields=['action_taken', 'updated_at'])
                        except Post.DoesNotExist:
                            self.admin_notes += f'\nPost already deleted or does not exist (ID: {self.object_id})'
                            self.action_taken = 'Post was already deleted'
                            self.save(update_fields=['admin_notes', 'action_taken', 'updated_at'])
                except Exception as e:
                    self.admin_notes += f'\nError deleting post: {str(e)}'
                    self.save(update_fields=['admin_notes', 'updated_at'])
            
            elif self.report_type == 'message':
                try:
                    from .models import Message
                    # Get the message using content_type and object_id
                    if self.content_type and self.object_id:
                        try:
                            message = Message.objects.select_for_update().get(id=self.object_id)
                            message_sender = message.sender.username
                            message_id = message.id
                            has_media = bool(message.media_file)
                            message.delete()
                            content_type = 'message with photo' if has_media else 'message'
                            self.action_taken = f'Message ID {message_id} ({content_type}) deleted automatically. Sender: {message_sender}'
                            self.save(update_fields=['action_taken', 'updated_at'])
                        except Message.DoesNotExist:
                            self.admin_notes += f'\nMessage already deleted or does not exist (ID: {self.object_id})'
                            self.action_taken = 'Message was already deleted'
                            self.save(update_fields=['admin_notes', 'action_taken', 'updated_at'])
                except Exception as e:
                    self.admin_notes += f'\nError deleting message: {str(e)}'
                    self.save(update_fields=['admin_notes', 'updated_at'])
            
            elif self.report_type == 'material':
                try:
                    from .material_models import StudyMaterial
                    # Get the material using content_type and object_id
                    if self.content_type and self.object_id:
                        try:
                            material = StudyMaterial.objects.select_for_update().get(id=self.object_id)
                            material_donor = material.donor.username
                            material_id = material.id
                            material_title = material.title
                            material_type = material.get_material_type_display()
                            material.delete()
                            self.action_taken = f'Material ID {material_id} ({material_type}: "{material_title}") deleted automatically. Donor: {material_donor}'
                            self.save(update_fields=['action_taken', 'updated_at'])
                        except StudyMaterial.DoesNotExist:
                            self.admin_notes += f'\nMaterial already deleted or does not exist (ID: {self.object_id})'
                            self.action_taken = 'Material was already deleted'
                            self.save(update_fields=['admin_notes', 'action_taken', 'updated_at'])
                except Exception as e:
                    self.admin_notes += f'\nError deleting material: {str(e)}'
                    self.save(update_fields=['admin_notes', 'updated_at'])
            
            elif self.report_type == 'material_request':
                try:
                    from .material_models import MaterialRequest, StudyMaterial
                    # Get the material request using content_type and object_id
                    if self.content_type and self.object_id:
                        try:
                            material_request = MaterialRequest.objects.select_for_update().get(id=self.object_id)
                            requester = material_request.requester.username
                            donor = material_request.material.donor.username
                            material_title = material_request.material.title
                            material_id = material_request.material.id
                            request_id = material_request.id
                            request_status = material_request.status
                            
                            # Determine if the report is about donor's fault or requester's fault
                            # Only delete material if donor is at fault
                            donor_fault_reasons = [
                                'fake_listing', 'wrong_info', 'scam', 'wrong_item',
                                'spam', 'harassment', 'hate_speech', 'violence', 
                                'nudity', 'false_info', 'intellectual_property', 'impersonation'
                            ]
                            
                            requester_fault_reasons = ['no_show', 'false_claim']
                            
                            if self.reason in donor_fault_reasons:
                                # Donor is at fault - delete the material
                                actual_fault_user = material_request.material.donor
                                material = material_request.material
                                material.delete()
                                self.action_taken = f'Material Request ID {request_id} (Status: {request_status}) and Material ID {material_id} ("{material_title}") deleted automatically. Donor at fault. Reason: {self.get_reason_display()}. Donor: {donor}, Requester: {requester}'
                            elif self.reason in requester_fault_reasons:
                                # Requester is at fault - only delete/reject the request, keep material
                                actual_fault_user = material_request.requester
                                material_request.status = 'rejected'
                                material_request.responded_at = timezone.now()
                                material_request.save(update_fields=['status', 'responded_at'])
                                self.action_taken = f'Material Request ID {request_id} (Status: {request_status}) rejected automatically. Requester at fault. Reason: {self.get_reason_display()}. Material ID {material_id} ("{material_title}") preserved. Donor: {donor}, Requester: {requester}'
                            else:
                                # Ambiguous or 'other' - be conservative, don't delete material
                                actual_fault_user = self.reported_user
                                material_request.status = 'rejected'
                                material_request.responded_at = timezone.now()
                                material_request.save(update_fields=['status', 'responded_at'])
                                self.action_taken = f'Material Request ID {request_id} (Status: {request_status}) rejected automatically. Reason ambiguous: {self.get_reason_display()}. Material ID {material_id} ("{material_title}") preserved for safety. Donor: {donor}, Requester: {requester}'
                            
                            self.save(update_fields=['action_taken', 'updated_at'])
                        except MaterialRequest.DoesNotExist:
                            self.admin_notes += f'\nMaterial request already deleted or does not exist (ID: {self.object_id})'
                            self.action_taken = 'Material request was already deleted'
                            self.save(update_fields=['admin_notes', 'action_taken', 'updated_at'])
                            return False
                except Exception as e:
                    self.admin_notes += f'\nError processing material request report: {str(e)}'
                    self.save(update_fields=['admin_notes', 'updated_at'])
                    return False
            
            # Increment the actual fault user's report count using select_for_update to prevent race conditions
            from accounts.models import CustomUser
            user_to_update = CustomUser.objects.select_for_update().get(id=actual_fault_user.id)
            user_to_update.report_count = F('report_count') + 1
            user_to_update.save(update_fields=['report_count'])
            
            # Update ReportStatistics for verified reports using atomic F() expression
            stats, created = ReportStatistics.objects.get_or_create(
                user=actual_fault_user,
                defaults={
                    'verified_reports_received': 1,
                    'last_reported_at': timezone.now()
                }
            )
            if not created:
                ReportStatistics.objects.filter(user=actual_fault_user).update(
                    verified_reports_received=F('verified_reports_received') + 1,
                    last_reported_at=timezone.now()
                )
            
            # Create notification for the actual fault user
            from .models import Notification
            notification_message = f'A report against you has been verified by an admin. Reason: {self.get_reason_display()}'
            if self.report_type == 'post':
                notification_message += '. The reported post has been removed.'
            elif self.report_type == 'message':
                notification_message += '. The reported message has been removed.'
            elif self.report_type == 'material':
                notification_message += '. The reported material has been removed.'
            elif self.report_type == 'material_request':
                # Check if material was deleted or just request was rejected
                if 'deleted automatically' in self.action_taken:
                    notification_message += '. The reported material and request have been removed.'
                elif 'rejected automatically' in self.action_taken:
                    notification_message += '. The reported material request has been rejected.'
                else:
                    notification_message += '. Action has been taken on the reported material request.'
            
            Notification.objects.create(
                recipient=actual_fault_user,
                sender=None,
                notification_type='report_verified',
                message=notification_message
            )
        
        return True
    
    def reject(self, admin_user, admin_notes=''):
        """
        Reject the report (no violation found).
        """
        if self.status not in ['verified', 'rejected']:
            self.status = 'rejected'
            self.reviewed_by = admin_user
            self.reviewed_at = timezone.now()
            self.admin_notes = admin_notes
            self.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'admin_notes', 'updated_at'])
            
            # Optionally notify the reporter
            from .models import Notification
            Notification.objects.create(
                recipient=self.reporter,
                sender=None,
                notification_type='report_rejected',
                message=f'Your report has been reviewed and no violation was found.'
            )
            
            return True
        return False
    
    def mark_under_review(self, admin_user):
        """
        Mark the report as under review.
        """
        if self.status == 'pending':
            self.status = 'under_review'
            self.reviewed_by = admin_user
            self.save(update_fields=['status', 'reviewed_by', 'updated_at'])
            return True
        return False
    
    def resolve(self, admin_user, action_taken='', admin_notes=''):
        """
        Mark the report as resolved after action has been taken.
        """
        self.status = 'resolved'
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.action_taken = action_taken
        self.admin_notes = admin_notes
        self.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'action_taken', 'admin_notes', 'updated_at'])
        return True
    
    def delete_reported_content(self):
        """
        Manually delete the reported content (for already verified reports).
        Returns True if successful, False otherwise.
        """
        if self.report_type == 'post':
            try:
                from .models import Post
                if self.content_type and self.object_id:
                    try:
                        post = Post.objects.get(id=self.object_id)
                        post_author = post.author.username
                        post_id = post.id
                        post.delete()
                        self.action_taken = f'Post ID {post_id} deleted manually. Author: {post_author}'
                        self.save(update_fields=['action_taken', 'updated_at'])
                        return True
                    except Post.DoesNotExist:
                        self.admin_notes += f'\nPost already deleted or does not exist (ID: {self.object_id})'
                        self.save(update_fields=['admin_notes', 'updated_at'])
                        return False
            except Exception as e:
                self.admin_notes += f'\nError deleting post: {str(e)}'
                self.save(update_fields=['admin_notes', 'updated_at'])
                return False
        
        elif self.report_type == 'message':
            try:
                from .models import Message
                if self.content_type and self.object_id:
                    try:
                        message = Message.objects.get(id=self.object_id)
                        message_sender = message.sender.username
                        message_id = message.id
                        has_media = bool(message.media_file)
                        message.delete()
                        content_type = 'message with photo' if has_media else 'message'
                        self.action_taken = f'Message ID {message_id} ({content_type}) deleted manually. Sender: {message_sender}'
                        self.save(update_fields=['action_taken', 'updated_at'])
                        return True
                    except Message.DoesNotExist:
                        self.admin_notes += f'\nMessage already deleted or does not exist (ID: {self.object_id})'
                        self.save(update_fields=['admin_notes', 'updated_at'])
                        return False
            except Exception as e:
                self.admin_notes += f'\nError deleting message: {str(e)}'
                self.save(update_fields=['admin_notes', 'updated_at'])
                return False
        
        return False


class ReportStatistics(models.Model):
    """
    Model to track reporting statistics and patterns.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='report_statistics',
        help_text='User whose statistics are being tracked'
    )
    
    # Reports received
    total_reports_received = models.PositiveIntegerField(
        default=0,
        help_text='Total number of reports received'
    )
    verified_reports_received = models.PositiveIntegerField(
        default=0,
        help_text='Number of verified reports received'
    )
    
    # Reports made
    total_reports_made = models.PositiveIntegerField(
        default=0,
        help_text='Total number of reports made by this user'
    )
    false_reports_made = models.PositiveIntegerField(
        default=0,
        help_text='Number of false/rejected reports made'
    )
    
    # Timestamps
    last_reported_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Last time this user was reported'
    )
    last_report_made_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Last time this user made a report'
    )
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Report Statistics'
        verbose_name_plural = 'Report Statistics'
    
    def __str__(self):
        return f"Report stats for {self.user.username}"
    
    @property
    def report_accuracy_rate(self):
        """Calculate the accuracy rate of reports made by this user."""
        if self.total_reports_made == 0:
            return 0
        accurate_reports = self.total_reports_made - self.false_reports_made
        return (accurate_reports / self.total_reports_made) * 100
    
    @property
    def is_flagged_user(self):
        """Check if user has excessive verified reports (potential problematic user)."""
        return self.verified_reports_received >= 3
