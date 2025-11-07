from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.urls import reverse
from django.conf import settings
from django.core.validators import FileExtensionValidator
import uuid
import os

# Media type choices
MEDIA_TYPE_CHOICES = [
    ('image', 'Image'),
    ('video', 'Video'),
]

def get_media_upload_path(instance, filename):
    """Generate file path for uploaded media"""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        ext = filename.split('.')[-1].lower()
        filename = f"{uuid.uuid4().hex[:10]}.{ext}"
        return os.path.join('posts', str(instance.author.id), filename)
    except Exception as e:
        logger.error(f"Error processing filename {filename}: {e}")
        return os.path.join('posts', 'default', f"{uuid.uuid4().hex[:10]}_{filename}")

class Post(models.Model):
    """Model for user posts that can contain text, images, or videos."""
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posts'
    )
    content = models.TextField(blank=True, help_text="Post content (text)")
    media_file = models.FileField(
        upload_to=get_media_upload_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'mp4', 'mov', 'avi', 'webm'],
                message='Only image (jpg, jpeg, png, gif) and video (mp4, mov, avi, webm) files are allowed.'
            )
        ],
        help_text="Upload an image or video file"
    )
    media_type = models.CharField(
        max_length=10,
        choices=MEDIA_TYPE_CHOICES,
        blank=True,
        null=True,
        help_text="Type of media (image or video)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    likes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='liked_posts',
        through='Like',
        blank=True
    )
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    like_count = models.PositiveIntegerField(default=0, db_index=True)
    comment_count = models.PositiveIntegerField(default=0, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['author']),
            models.Index(fields=['like_count']),
            models.Index(fields=['comment_count']),
        ]

    def __str__(self):
        return f"{self.author.username}'s post - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

    def save(self, *args, **kwargs):
        try:
            # Generate slug if not exists
            if not self.slug:
                self.slug = f"{self.author.username}-{uuid.uuid4().hex[:8]}"
            
            # Set media type based on file extension if media_file is provided
            if self.media_file:
                try:
                    ext = self.media_file.name.split('.')[-1].lower()
                    if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp']:
                        self.media_type = 'image'
                    elif ext in ['mp4', 'mov', 'avi', 'webm', 'mkv', 'flv']:
                        self.media_type = 'video'
                except Exception as e:
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.warning(f"Could not determine media type for {self.media_file.name}: {e}")
            
            super().save(*args, **kwargs)
        except Exception as e:
            raise ValueError(f"Error saving post: {str(e)}")

    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'slug': self.slug})

    def update_like_count(self):
        """Update the cached like count (use sparingly - prefer atomic updates)"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            self.like_count = self.likes.count()
            self.save(update_fields=['like_count'])
            return self.like_count
        except Exception as e:
            logger.error(f"Error updating like count: {e}")
            return self.like_count

    def update_comment_count(self):
        """Update the cached comment count (use sparingly - prefer atomic updates)"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            self.comment_count = self.comments.count()
            self.save(update_fields=['comment_count'])
            return self.comment_count
        except Exception as e:
            logger.error(f"Error updating comment count: {e}")
            return self.comment_count

    def get_likes_count(self):
        """Get the like count, using cached value"""
        return self.like_count

    def get_comments_count(self):
        """Get the comment count, using cached value"""
        return self.comment_count

    def is_video(self):
        return self.media_type == 'video'

    def is_image(self):
        return self.media_type == 'image'

class Like(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='user_likes')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='post_likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'post')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} likes {self.post}"

    def save(self, *args, **kwargs):
        from django.db.models import F
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            is_new = self.pk is None
            super().save(*args, **kwargs)
            # Use atomic F() expression to avoid race conditions
            if is_new:
                Post.objects.filter(pk=self.post_id).update(
                    like_count=F('like_count') + 1
                )
        except Exception as e:
            logger.error(f"Error saving like: {e}", exc_info=True)
            raise

    def delete(self, *args, **kwargs):
        from django.db.models import F
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            post_id = self.post_id
            super().delete(*args, **kwargs)
            # Use atomic F() expression to avoid race conditions
            Post.objects.filter(pk=post_id).update(
                like_count=F('like_count') - 1
            )
        except Exception as e:
            logger.error(f"Error deleting like: {e}", exc_info=True)
            raise

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')

    class Meta:
        ordering = ['created_at']  # Oldest first, like Facebook

    def __str__(self):
        return f"{self.author.username}'s comment on {self.post}"

    def save(self, *args, **kwargs):
        from django.db.models import F
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            is_new = self.pk is None
            super().save(*args, **kwargs)
            # Use atomic F() expression to avoid race conditions
            if is_new:
                Post.objects.filter(pk=self.post_id).update(
                    comment_count=F('comment_count') + 1
                )
        except Exception as e:
            logger.error(f"Error saving comment: {e}", exc_info=True)
            raise

    def delete(self, *args, **kwargs):
        from django.db.models import F
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            post_id = self.post_id
            super().delete(*args, **kwargs)
            # Use atomic F() expression to avoid race conditions
            Post.objects.filter(pk=post_id).update(
                comment_count=F('comment_count') - 1
            )
        except Exception as e:
            logger.error(f"Error deleting comment: {e}", exc_info=True)
            raise

    def is_reply(self):
        return self.parent is not None

    def get_replies(self):
        return Comment.objects.filter(parent=self)

class UserFollowing(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='following')
    following_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'following_user')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'following_user']),
        ]

    def __str__(self):
        return f"{self.user.username} follows {self.following_user.username}"
    
    @staticmethod
    def is_following(user, target_user):
        """Check if user is following target_user"""
        return UserFollowing.objects.filter(user=user, following_user=target_user).exists()
    
    @staticmethod
    def are_mutual_followers(user1, user2):
        """Check if two users follow each other (required for chat)"""
        return (UserFollowing.objects.filter(user=user1, following_user=user2).exists() and
                UserFollowing.objects.filter(user=user2, following_user=user1).exists())


class Conversation(models.Model):
    """Model for chat conversations between users who follow each other"""
    participants = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='conversations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_message = models.ForeignKey('Message', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    
    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['-updated_at']),
        ]
    
    def __str__(self):
        usernames = [user.username for user in self.participants.all()[:2]]
        return f"Conversation: {' & '.join(usernames)}"
    
    def get_other_participant(self, user):
        """Get the other participant in the conversation"""
        return self.participants.exclude(id=user.id).first()
    
    def can_user_access(self, user):
        """Check if user can access this conversation (must be participant and mutual followers OR temporary material request chat)"""
        if not self.participants.filter(id=user.id).exists():
            return False
        
        other_user = self.get_other_participant(user)
        if not other_user:
            return False
        
        # Check if this is a temporary chat for a material request
        # Import here to avoid circular import
        from .material_models import MaterialRequest
        
        # Check if there's an active material request with this conversation
        has_active_request = MaterialRequest.objects.filter(
            conversation=self,
            chat_active=True,
            status__in=['approved', 'completed']
        ).exists()
        
        if has_active_request:
            return True
        
        # Otherwise, require mutual followers
        return UserFollowing.are_mutual_followers(user, other_user)
    
    @staticmethod
    def get_or_create_conversation(user1, user2):
        """Get or create a conversation between two users if they follow each other"""
        from .material_models import MaterialRequest
        
        if not UserFollowing.are_mutual_followers(user1, user2):
            return None, False
        
        # Get ACTIVE material request conversation IDs to exclude
        # Only exclude conversations that have active or recently completed material requests
        active_material_request_conversation_ids = set(MaterialRequest.objects.filter(
            conversation__isnull=False,
            chat_active=True  # Only exclude if chat is still active
        ).values_list('conversation_id', flat=True))
        
        # Check if a REGULAR (non-material-request) conversation already exists
        existing_conversations = Conversation.objects.filter(
            participants=user1
        ).filter(
            participants=user2
        )
        
        # Find first conversation that is NOT an ACTIVE material request chat
        for conv in existing_conversations:
            if conv.id not in active_material_request_conversation_ids:
                return conv, False
        
        # Create new conversation (for regular mutual follower chat)
        conversation = Conversation.objects.create()
        conversation.participants.add(user1, user2)
        return conversation, True


class Message(models.Model):
    """Model for individual messages in a conversation"""
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField(help_text='Encrypted message content using AES-256-GCM')
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Reply to another message (like Messenger)
    reply_to = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replies',
        help_text='Message this is replying to'
    )
    
    # Optional: Support for media messages
    media_file = models.FileField(
        upload_to='chat_media/%Y/%m/%d/',
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'mp4', 'mov', 'pdf', 'doc', 'docx'],
                message='Only image, video, and document files are allowed.'
            )
        ]
    )
    
    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['sender']),
            models.Index(fields=['is_read']),
        ]
    
    def __str__(self):
        return f"Message from {self.sender.username} at {self.created_at}"
    
    def set_content(self, plaintext: str):
        """Encrypt and set message content"""
        from .encryption import encrypt_message
        self.content = encrypt_message(plaintext)
    
    def get_content(self) -> str:
        """Decrypt and get message content"""
        from .encryption import decrypt_message
        return decrypt_message(self.content)
    
    def save(self, *args, **kwargs):
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            # Encrypt content before saving if it's not already encrypted
            skip_encryption = kwargs.pop('skip_encryption', False)
            
            if self.content and not skip_encryption:
                # Check if content is already encrypted by looking for encryption marker
                # Encrypted messages start with base64 and contain specific patterns
                if not self._is_encrypted(self.content):
                    from .encryption import encrypt_message
                    self.content = encrypt_message(self.content)
            
            super().save(*args, **kwargs)
            # Update conversation's last_message and updated_at
            self.conversation.last_message = self
            self.conversation.save(update_fields=['last_message', 'updated_at'])
        except Exception as e:
            logger.error(f"Error saving message: {e}", exc_info=True)
            raise
    
    def _is_encrypted(self, content: str) -> bool:
        """Check if content is already encrypted"""
        try:
            import base64
            # Try to decode as base64
            decoded = base64.b64decode(content)
            # Encrypted content should be at least 32 bytes (nonce + tag + minimal data)
            return len(decoded) >= 32
        except Exception:
            return False
    
    def mark_as_read(self):
        """Mark message as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class MessageReadReceipt(models.Model):
    """Track when users read messages"""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='read_receipts')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='message_reads')
    read_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('message', 'user')
        ordering = ['-read_at']
    
    def __str__(self):
        return f"{self.user.username} read message at {self.read_at}"


class Notification(models.Model):
    """Model for user notifications"""
    NOTIFICATION_TYPES = [
        ('follow', 'New Follower'),
        ('like', 'Post Liked'),
        ('comment', 'New Comment'),
        ('reply', 'Comment Reply'),
        ('message', 'New Message'),
        ('material_request', 'Material Request'),
        ('request_approved', 'Request Approved'),
        ('request_rejected', 'Request Rejected'),
        ('request_completed', 'Request Completed'),
        ('report_verified', 'Report Verified'),
        ('report_rejected', 'Report Rejected'),
    ]
    
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_notifications',
        null=True,
        blank=True
    )
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Optional: Link to related objects
    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', '-created_at']),
            models.Index(fields=['is_read']),
        ]
    
    def __str__(self):
        return f"Notification for {self.recipient.username}: {self.notification_type}"
    
    def mark_as_read(self):
        """Mark notification as read"""
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])


class ContactMessage(models.Model):
    """Model for contact form submissions"""
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=50, choices=[
        ('feedback', 'Feedback'),
        ('request', 'Request'),
        ('support', 'Technical Support'),
        ('other', 'Other'),
    ])
    message = models.TextField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contact_messages',
        help_text='User who submitted the message (if logged in)'
    )
    is_read = models.BooleanField(default=False)
    is_replied = models.BooleanField(default=False)
    admin_notes = models.TextField(blank=True, help_text='Internal notes for admins')
    admin_reply = models.TextField(blank=True, help_text='Reply message sent to user')
    replied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contact_replies',
        help_text='Admin who replied to this message'
    )
    replied_at = models.DateTimeField(null=True, blank=True, help_text='When admin replied')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['is_read']),
            models.Index(fields=['subject']),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.subject} ({self.created_at.strftime('%Y-%m-%d')})"
    
    def mark_as_read(self):
        """Mark message as read"""
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])
    
    def mark_as_replied(self):
        """Mark message as replied"""
        if not self.is_replied:
            self.is_replied = True
            self.save(update_fields=['is_replied'])


class Testimonial(models.Model):
    """Model for approved testimonials to display on About Us page"""
    contact_message = models.OneToOneField(
        ContactMessage,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='testimonial',
        help_text='Original contact message (if created from contact form)'
    )
    name = models.CharField(max_length=100, help_text='Name to display')
    title = models.CharField(max_length=100, blank=True, help_text='Title/Role (e.g., BIM Student, 5th Semester)')
    message = models.TextField(help_text='Testimonial message')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='testimonials',
        help_text='User who gave the testimonial (if available)'
    )
    is_approved = models.BooleanField(default=False, help_text='Show on About Us page')
    is_featured = models.BooleanField(default=False, help_text='Feature prominently')
    display_order = models.IntegerField(default=0, help_text='Order to display (lower numbers first)')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_testimonials',
        help_text='Admin who approved this testimonial'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['display_order', '-created_at']
        indexes = [
            models.Index(fields=['is_approved', 'display_order']),
            models.Index(fields=['is_featured']),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.message[:50]}..."
    
    def approve(self, admin_user=None):
        """Approve testimonial for display"""
        if not self.is_approved:
            self.is_approved = True
            self.approved_by = admin_user
            self.approved_at = timezone.now()
            self.save(update_fields=['is_approved', 'approved_by', 'approved_at'])


# Import material models
from .material_models import (
    StudyMaterial, MaterialRequest, MaterialDownload,
    MATERIAL_TYPE_CHOICES, SEMESTER_CHOICES, REQUEST_STATUS_CHOICES
)

# Import report models
from .report_models import Report, ReportStatistics