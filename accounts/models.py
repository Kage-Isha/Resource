from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator

class CustomUserManager(BaseUserManager):
    """Custom user model manager where email is the unique identifier"""
    def create_user(self, email, username, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email must be set'))
        if not username:
            raise ValueError(_('The Username must be set'))
            
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        """Create and save a SuperUser with the given email and password."""
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        return self.create_user(email, username, password, **extra_fields)

class CustomUser(AbstractUser):
    """Custom user model that supports using email instead of username"""
    email = models.EmailField(_('email address'), unique=True, db_collation='C')
    username = models.CharField(max_length=30, unique=True)
    
    # User profile fields
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    
    # Location fields for proximity search
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    
    # Profile image
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    
    # Additional fields
    bio = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    current_semester = models.CharField(max_length=2, blank=True, null=True, help_text="Current semester (1-8)")
    
    # Social media links
    facebook_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    
    # Donation statistics
    successful_donations_count = models.PositiveIntegerField(default=0, help_text="Number of successful donations")
    
    # Report count (verified reports against this user)
    report_count = models.PositiveIntegerField(default=0, help_text="Number of verified reports against this user")
    
    # Ban tracking
    ban_count = models.PositiveIntegerField(default=0, help_text="Number of times user has been banned")
    is_banned = models.BooleanField(default=False, help_text="Whether user is currently banned")
    banned_at = models.DateTimeField(null=True, blank=True, help_text="When user was banned")
    ban_reason = models.TextField(blank=True, help_text="Reason for ban")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Set the email as the username field
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    objects = CustomUserManager()
    
    def __str__(self):
        return self.email
    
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
