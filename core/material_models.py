from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.utils import timezone
import uuid
import os
from math import radians, sin, cos, sqrt, atan2


# Material type choices
MATERIAL_TYPE_CHOICES = [
    ('book', 'Physical Book'),
    ('pdf', 'PDF Document'),
]

# Semester choices
SEMESTER_CHOICES = [
    ('1', 'Semester 1'),
    ('2', 'Semester 2'),
    ('3', 'Semester 3'),
    ('4', 'Semester 4'),
    ('5', 'Semester 5'),
    ('6', 'Semester 6'),
    ('7', 'Semester 7'),
    ('8', 'Semester 8'),
]

# TU BIM Course choices by semester
BIM_COURSES = {
    '1': [
        ('IT 232', 'C Programming'),
        ('MTH 204', 'Basic Mathematics'),
        ('ENG206', 'English I'),
        ('MGT 231', 'Foundation of Business Management'),
        ('IT 231', 'Foundation of Information Technology'),
    ],
    '2': [
        ('ENG 203', 'Business Communications'),
        ('IT 233', 'Digital Logic'),
        ('IT 235', 'Discrete Structure'),
        ('IT 234', 'Object Oriented Programming with Java'),
        ('MGT 241', 'Organizational Behavior & Human Resource Management'),
    ],
    '3': [
        ('STT 201', 'Business Statistics'),
        ('IT 238', 'Data Structure and Algorithms'),
        ('ACC 201', 'Financial Accounting'),
        ('IT 236', 'Microprocessor and Computer Architecture'),
        ('IT 237', 'Web Technology I'),
    ],
    '4': [
        ('IT 240', 'Business Data Communication and Networking'),
        ('ACC 202', 'Cost and Management Accounting'),
        ('IT220', 'Database Management System'),
        ('ECO 206', 'Economics for Business'),
        ('IT 241', 'Operating System'),
        ('IT 239', 'Web Technology II'),
    ],
    '5': [
        ('IT 228', 'Artificial Intelligence'),
        ('MKT201', 'Fundamentals of Marketing'),
        ('IT 244', 'Information Security'),
        ('IT 243', 'Programming with Python'),
        ('IT 242', 'Software Design and Development'),
    ],
    '6': [
        ('MGT 236', 'Business Environment'),
        ('IT 245', 'Business Information Systems'),
        ('RCH 201', 'Business Research Methods'),
        ('FIN 229', 'Fundamentals of Corporate Finance'),
        ('IT 246', 'IT Ethics and Cybersecurity'),
        ('IT 352', 'Project'),
    ],
    '7': [
        ('IT 247', 'E-Commerce and Internet Marketing'),
        ('Elective', 'Elective I'),
        ('MGT 205', 'Operations Management'),
        ('SOC 203', 'Sociology for Business Management'),
        ('MGT 240', 'Strategic Management'),
    ],
    '8': [
        ('IT 249', 'Business Intelligence'),
        ('IT 250', 'Digital Economy'),
        ('IT230', 'Economics of Information and Communication'),
        ('Elective', 'Elective II'),
        ('IT 350', 'Internship'),
    ],
}

# Flatten all courses for general search/filter
ALL_BIM_COURSES = []
for semester, courses in BIM_COURSES.items():
    ALL_BIM_COURSES.extend(courses)

# Request status choices
REQUEST_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
    ('completed', 'Completed'),
    ('cancelled', 'Cancelled'),
    ('on_hold', 'On Hold'),  # When another request is approved
    ('received', 'Received'),  # Requester confirmed receipt
    ('not_received', 'Not Received'),  # Requester didn't receive
]


def get_pdf_upload_path(instance, filename):
    """Generate file path for uploaded PDFs"""
    ext = filename.split('.')[-1].lower()
    filename = f"{uuid.uuid4().hex[:10]}.{ext}"
    return os.path.join('materials', 'pdfs', str(instance.donor.id), filename)


def get_book_image_path(instance, filename):
    """Generate file path for book images"""
    ext = filename.split('.')[-1].lower()
    filename = f"{uuid.uuid4().hex[:10]}.{ext}"
    return os.path.join('materials', 'book_images', str(instance.donor.id), filename)


class StudyMaterial(models.Model):
    """Model for study materials (books and PDFs)"""
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='donated_materials'
    )
    
    # Material details
    title = models.CharField(max_length=255, blank=True, help_text="Title of the material (optional for books, required for PDFs)")
    description = models.TextField(blank=True, help_text="Description or notes about the material")
    material_type = models.CharField(
        max_length=10,
        choices=MATERIAL_TYPE_CHOICES,
        help_text="Type of material (book or PDF)"
    )
    
    # Academic details
    semester = models.CharField(
        max_length=2,
        choices=SEMESTER_CHOICES,
        help_text="Semester for which this material is relevant"
    )
    course_code = models.CharField(max_length=50, default='N/A', help_text="Course code (e.g., IT 238)")
    course_name = models.CharField(max_length=255, default='Not Specified', help_text="Course name (e.g., Data Structure and Algorithms)")
    # Legacy field - kept for backward compatibility
    course = models.CharField(max_length=255, blank=True, help_text="Legacy course field")
    subject = models.CharField(max_length=255, blank=True, help_text="Legacy subject field")
    
    # For physical books
    book_image = models.ImageField(
        upload_to=get_book_image_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'webp'],
                message='Only image files are allowed.'
            )
        ],
        help_text="Photo of the physical book"
    )
    
    # For PDFs
    pdf_file = models.FileField(
        upload_to=get_pdf_upload_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf'],
                message='Only PDF files are allowed.'
            )
        ],
        help_text="PDF file of the material"
    )
    
    # Location (automatically taken from donor's profile)
    latitude = models.FloatField(null=True, blank=True, help_text="Donor's latitude")
    longitude = models.FloatField(null=True, blank=True, help_text="Donor's longitude")
    location_address = models.CharField(max_length=500, blank=True, help_text="Donor's address")
    
    # Status
    is_available = models.BooleanField(default=True, help_text="Is this material still available?")
    is_active = models.BooleanField(default=True, help_text="Is this donation active?")
    has_approved_request = models.BooleanField(default=False, help_text="Has an approved request (on hold for others)")
    approved_request = models.ForeignKey(
        'MaterialRequest',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_for_material',
        help_text="Currently approved request"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['material_type', 'semester', 'course']),
            models.Index(fields=['donor', 'is_available']),
            models.Index(fields=['latitude', 'longitude']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_material_type_display()}) - {self.donor.username}"
    
    def save(self, *args, **kwargs):
        """Auto-populate location from donor's profile"""
        try:
            if not self.latitude or not self.longitude:
                # Get location from donor's user_location
                if hasattr(self.donor, 'user_location'):
                    try:
                        user_loc = self.donor.user_location
                        if user_loc.latitude and user_loc.longitude:
                            self.latitude = user_loc.latitude
                            self.longitude = user_loc.longitude
                        if user_loc.address:
                            self.location_address = user_loc.address
                    except Exception:
                        pass
            
            # Validate that book has image and PDF has file
            if self.material_type == 'book' and not self.book_image:
                raise ValueError("Physical books must have an image")
            if self.material_type == 'pdf' and not self.pdf_file:
                raise ValueError("PDF materials must have a PDF file")
            
            super().save(*args, **kwargs)
        except Exception as e:
            raise ValueError(f"Error saving material: {str(e)}")
    
    @staticmethod
    def calculate_distance(lat1, lon1, lat2, lon2):
        """
        Calculate distance between two points using Haversine formula
        
        Args:
            lat1, lon1: Origin coordinates
            lat2, lon2: Destination coordinates
        
        Returns:
            Distance in kilometers (straight-line distance)
        """
        from math import radians, sin, cos, sqrt, atan2
        
        if not all([lat1, lon1, lat2, lon2]):
            return None
        
        # Haversine formula
        R = 6371.0  # Earth radius in km
        
        lat1_rad = radians(lat1)
        lon1_rad = radians(lon1)
        lat2_rad = radians(lat2)
        lon2_rad = radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        
        distance = R * c
        
        return distance
    
    def is_within_radius(self, user_lat, user_lon, radius_km=1.9):
        """
        Check if material is within specified radius of user's location
        
        Args:
            user_lat, user_lon: User's coordinates
            radius_km: Radius in kilometers (default: 1.9)
        
        Returns:
            Boolean indicating if within radius
        """
        if not self.latitude or not self.longitude:
            return False
        
        distance = self.calculate_distance(
            self.latitude, self.longitude,
            user_lat, user_lon
        )
        
        return distance is not None and distance <= radius_km
    
    def get_distance_from(self, user_lat, user_lon):
        """
        Get distance from user's location
        
        Args:
            user_lat, user_lon: User's coordinates
        
        Returns:
            Distance in kilometers (straight-line distance)
        """
        return self.calculate_distance(
            self.latitude, self.longitude,
            user_lat, user_lon
        )


class MaterialRequest(models.Model):
    """Model for material requests from receivers"""
    material = models.ForeignKey(
        StudyMaterial,
        on_delete=models.CASCADE,
        related_name='requests'
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='material_requests'
    )
    
    # Request details
    message = models.TextField(blank=True, help_text="Message to the donor")
    status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default='pending',
        help_text="Status of the request"
    )
    
    # Timestamps
    requested_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True, help_text="When requester confirmed receipt")
    
    # Conversation (created when request is approved)
    conversation = models.ForeignKey(
        'Conversation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='material_requests'
    )
    chat_active = models.BooleanField(default=False, help_text="Is the temporary chat room active?")
    chat_closed_at = models.DateTimeField(null=True, blank=True, help_text="When chat was closed")
    
    # Feedback from requester
    requester_feedback = models.TextField(blank=True, help_text="Feedback from requester after receiving")
    requester_rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Rating from requester (1-5)"
    )
    feedback_submitted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['requested_at']  # First come, first served
        unique_together = ('material', 'requester')  # One request per user per material
        indexes = [
            models.Index(fields=['material', 'status']),
            models.Index(fields=['requester', 'status']),
            models.Index(fields=['requested_at']),
        ]
    
    def __str__(self):
        return f"{self.requester.username} requests {self.material.title} - {self.status}"
    
    def approve(self):
        """Approve the request and create temporary chat conversation"""
        from .models import Conversation
        from django.db import transaction
        
        try:
            with transaction.atomic():
                self.status = 'approved'
                self.responded_at = timezone.now()
                self.chat_active = True  # Activate temporary chat
                
                # Only create a new conversation if one doesn't exist
                # This preserves existing messages
                if not self.conversation:
                    conversation = Conversation.objects.create()
                    conversation.participants.add(self.material.donor, self.requester)
                    self.conversation = conversation
                
                self.save()
                
                # Mark material as having approved request
                self.material.has_approved_request = True
                self.material.approved_request = self
                self.material.save()
                
                # Put all other pending requests on hold (NOT rejected)
                MaterialRequest.objects.filter(
                    material=self.material,
                    status='pending'
                ).exclude(id=self.id).update(
                    status='on_hold'
                )
            
            return True
        except Exception as e:
            print(f"Error approving request: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def reject(self):
        """Reject the request and close chat"""
        try:
            was_approved = self.status == 'approved'
            
            self.status = 'rejected'
            self.responded_at = timezone.now()
            
            # Close chat if it was active
            if self.chat_active:
                self.chat_active = False
                self.chat_closed_at = timezone.now()
            
            self.save()
            
            # If this was the approved request, reactivate material and restore pending requests
            if was_approved:
                self.material.has_approved_request = False
                self.material.approved_request = None
                self.material.is_available = True
                self.material.save()
                
                # Restore all on_hold requests back to pending (maintaining original order)
                MaterialRequest.objects.filter(
                    material=self.material,
                    status='on_hold'
                ).update(
                    status='pending'
                )
            
            return True
        except Exception as e:
            print(f"Error rejecting request: {e}")
            return False
    
    def complete(self):
        """Mark request as completed by donor (handover done)"""
        try:
            self.status = 'completed'
            self.completed_at = timezone.now()
            self.save()
            
            # Material still available until requester confirms receipt
            # Don't mark as inactive yet
            
            return True
        except Exception as e:
            print(f"Error completing request: {e}")
            return False
    
    def mark_received(self, feedback='', rating=None):
        """Mark as received by requester (successful handover) and close chat"""
        try:
            self.status = 'received'
            self.received_at = timezone.now()
            self.requester_feedback = feedback
            self.requester_rating = rating
            self.feedback_submitted_at = timezone.now() if feedback else None
            
            # Close chat
            if self.chat_active:
                self.chat_active = False
                self.chat_closed_at = timezone.now()
            
            self.save()
            
            # Delete temporary conversation
            if self.conversation:
                self.conversation.delete()
                self.conversation = None
                self.save()
            
            # Increment donor's successful donation count
            donor = self.material.donor
            if hasattr(donor, 'successful_donations_count'):
                donor.successful_donations_count += 1
                donor.save()
            
            # Mark material as unavailable and inactive
            self.material.is_available = False
            self.material.is_active = False
            self.material.has_approved_request = False
            self.material.approved_request = None
            self.material.save()
            
            # Reject all remaining requests
            MaterialRequest.objects.filter(
                material=self.material,
                status__in=['pending', 'on_hold']
            ).update(
                status='rejected',
                responded_at=timezone.now()
            )
            
            return True
        except Exception as e:
            print(f"Error marking as received: {e}")
            return False
    
    def mark_not_received(self, feedback=''):
        """Mark as not received by requester (failed handover)"""
        try:
            self.status = 'not_received'
            self.received_at = timezone.now()
            self.requester_feedback = feedback
            self.feedback_submitted_at = timezone.now() if feedback else None
            
            # Close chat
            if self.chat_active:
                self.chat_active = False
                self.chat_closed_at = timezone.now()
            
            self.save()
            
            # Delete temporary conversation
            if self.conversation:
                self.conversation.delete()
                self.conversation = None
                self.save()
            
            # Make material available again
            self.material.has_approved_request = False
            self.material.approved_request = None
            self.material.is_available = True
            self.material.save()
            
            # Restore on_hold requests to pending
            MaterialRequest.objects.filter(
                material=self.material,
                status='on_hold'
            ).update(
                status='pending'
            )
            
            return True
        except Exception as e:
            print(f"Error marking as not received: {e}")
            return False
    
    def submit_feedback(self, feedback, rating=None):
        """Submit or update feedback"""
        try:
            self.requester_feedback = feedback
            self.requester_rating = rating
            self.feedback_submitted_at = timezone.now()
            self.save()
            return True
        except Exception as e:
            print(f"Error submitting feedback: {e}")
            return False
    
    def cancel(self):
        """Cancel the request (by requester)"""
        try:
            was_approved = self.status == 'approved'
            
            self.status = 'cancelled'
            self.save()
            
            # If this was the approved request, reactivate material
            if was_approved:
                self.material.has_approved_request = False
                self.material.approved_request = None
                self.material.is_available = True
                self.material.save()
                
                # Restore on_hold requests to pending
                MaterialRequest.objects.filter(
                    material=self.material,
                    status='on_hold'
                ).update(
                    status='pending'
                )
            
            return True
        except Exception as e:
            print(f"Error cancelling request: {e}")
            return False


class MaterialDownload(models.Model):
    """Track PDF downloads"""
    material = models.ForeignKey(
        StudyMaterial,
        on_delete=models.CASCADE,
        related_name='downloads'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='material_downloads'
    )
    downloaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-downloaded_at']
        indexes = [
            models.Index(fields=['material', '-downloaded_at']),
            models.Index(fields=['user', '-downloaded_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} downloaded {self.material.title}"
