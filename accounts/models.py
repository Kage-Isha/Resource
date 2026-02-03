from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
import uuid

class CustomUserManager(BaseUserManager):
    """Custom user model manager where email is the unique identifier"""
    def create_user(self, email, username, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email must be set'))
        if not username:
            raise ValueError(_('The Username must be set'))
            
        email = self.normalize_email(email).lower()
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        """Create and save a SuperUser with the given email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        return self.create_user(email, username, password, **extra_fields)

class CustomUser(AbstractUser):
    """Custom user model that supports using email instead of username"""
    email = models.EmailField(_('email address'), unique=True, db_collation='C', db_index=True)
    username = models.CharField(max_length=30, unique=True)
    

    phone_regex = RegexValidator(
        regex=r'^(98|97)\d{8}$',
        message="Phone number must be 10 digits starting with 98 or 97."
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=10, blank=True)
    
    # Note: Location data (address, city, country, postal_code, latitude, longitude) 
    # is managed by the separate UserLocation model for better separation of concerns
    

    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    

    bio = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    current_semester = models.CharField(max_length=2, blank=True, null=True, help_text="Current semester (1-8)")
    

    facebook_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    

    successful_donations_count = models.PositiveIntegerField(default=0, help_text="Number of successful donations")
    

    report_count = models.PositiveIntegerField(default=0, help_text="Number of verified reports against this user")
    

    ban_count = models.PositiveIntegerField(default=0, help_text="Number of times user has been banned")
    is_banned = models.BooleanField(default=False, help_text="Whether user is currently banned")
    banned_at = models.DateTimeField(null=True, blank=True, help_text="When user was banned")
    ban_reason = models.TextField(blank=True, help_text="Reason for ban")
    

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Set the email as the username field
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    objects = CustomUserManager()
    
    def __str__(self):
        return self.email
    
    def save(self, *args, **kwargs):
        """Ensure email is always stored in lowercase"""
        if self.email:
            self.email = self.email.lower()
        super().save(*args, **kwargs)
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()
    
    def get_initials(self):
        """Get user initials for avatar"""
        if self.first_name and self.last_name:
            return f"{self.first_name[0]}{self.last_name[0]}".upper()
        elif self.username:
            return self.username[:2].upper()
        return self.email[:2].upper()
    
    def get_ban_threshold(self):
        """Get the report threshold for banning based on ban history"""
        if self.ban_count == 0:
            return 10  # First ban at 10 reports
        else:
            return 5   # Subsequent bans at 5 reports
    
    def auto_ban_if_needed(self):
        """Auto-ban user if report count reaches threshold"""
        from django.utils import timezone
        
        threshold = self.get_ban_threshold()
        if self.report_count >= threshold and not self.is_banned:
            self.is_banned = True
            self.is_active = False
            self.banned_at = timezone.now()
            self.ban_count += 1
            self.ban_reason = f"Automatically banned after {self.report_count} verified reports (Ban #{self.ban_count})"
            self.report_count = 0  # Reset count after ban
            self.save(update_fields=['is_banned', 'is_active', 'banned_at', 'ban_count', 'ban_reason', 'report_count'])
            return True
        return False
    
    def unban(self, admin_user=None, reason=""):
        """Unban user (admin action)"""
        if self.is_banned:
            self.is_banned = False
            self.is_active = True
            self.banned_at = None
            # Keep ban_count and report_count as is
            self.save(update_fields=['is_banned', 'is_active', 'banned_at'])
            return True
        return False
    
    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')
        ordering = ['-date_joined']

class UserLocation(models.Model):
    """Model to store user location data"""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='user_location')
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s Location"
    
    class Meta:
        verbose_name = _('User Location')
        verbose_name_plural = _('User Locations')


class EmailVerificationToken(models.Model):
    """Model to store email verification codes"""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='email_verification_token')
    code = models.CharField(max_length=6, unique=False)  # 6-digit code
    email = models.EmailField()  # Store the email being verified
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)  # Track failed attempts
    
    def __str__(self):
        return f"Email verification for {self.user.email}"
    
    def is_expired(self):
        """Check if code has expired"""
        from django.utils import timezone
        return timezone.now() > self.expires_at
    
    def is_valid_attempt(self):
        """Check if user has too many failed attempts"""
        return self.attempts < 5  # Max 5 attempts
    
    class Meta:
        verbose_name = _('Email Verification Token')
        verbose_name_plural = _('Email Verification Tokens')


class PasswordResetCode(models.Model):
    """Model to store password reset codes (6-digit codes like email verification)"""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='password_reset_code')
    code = models.CharField(max_length=6, unique=False)  # 6-digit code
    email = models.EmailField()  # Store the email for password reset
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    reset_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)  # Track failed attempts
    
    def __str__(self):
        return f"Password reset for {self.user.email}"
    
    def is_expired(self):
        """Check if code has expired"""
        from django.utils import timezone
        return timezone.now() > self.expires_at
    
    def is_valid_attempt(self):
        """Check if user has too many failed attempts"""
        return self.attempts < 5  # Max 5 attempts
    
    class Meta:
        verbose_name = _('Password Reset Code')
        verbose_name_plural = _('Password Reset Codes')
