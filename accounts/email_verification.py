from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import random
from .models import EmailVerificationToken


def generate_verification_code(user, email):
    """
    Generate a 6-digit verification code for the user.
    """
    # Delete any existing codes for this user
    EmailVerificationToken.objects.filter(user=user).delete()
    
    # Generate 6-digit code
    code = str(random.randint(100000, 999999))
    expires_at = timezone.now() + timedelta(minutes=10)  # Code valid for 10 minutes
    
    verification_token = EmailVerificationToken.objects.create(
        user=user,
        code=code,
        email=email,
        expires_at=expires_at
    )
    
    return verification_token


def send_verification_email(user, email, request=None):
    """
    Send verification email with 6-digit code to the user.
    """
    # Generate code
    verification_token = generate_verification_code(user, email)
    
    # Prepare email context
    context = {
        'user': user,
        'code': verification_token.code,
        'email': email,
        'expiry_minutes': 10
    }
    
    # Render email template
    html_message = render_to_string('accounts/emails/verify_email.html', context)
    plain_message = strip_tags(html_message)
    
    # Send email
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"Attempting to send verification email to {email}")
        
        result = send_mail(
            subject='Your Email Verification Code',
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Verification email sent successfully to {email}")
        return True
    except Exception as e:
        logger.error(f"Error sending verification email to {email}: {type(e).__name__} - {str(e)}")
        return False


def verify_email_code(user, code):
    """
    Verify an email code and mark email as verified.
    Returns (success, message, user)
    """
    try:
        token = EmailVerificationToken.objects.get(user=user)
    except EmailVerificationToken.DoesNotExist:
        return False, "No verification code found. Please register again.", None
    
    # Check if code is already used
    if token.is_used:
        return False, "This code has already been used.", None
    
    # Check if code is expired
    if token.is_expired():
        return False, "This code has expired. Please request a new one.", None
    
    # Check if too many attempts
    if not token.is_valid_attempt():
        return False, "Too many failed attempts. Please request a new code.", None
    
    # Check if code matches
    if token.code != code:
        token.attempts += 1
        token.save()
        remaining = 5 - token.attempts
        return False, f"Invalid code. {remaining} attempts remaining.", None
    
    # Mark code as used
    token.is_used = True
    token.verified_at = timezone.now()
    token.save()
    
    # Mark user email as verified
    user.is_verified = True
    user.is_active = True  # Activate user after email verification
    user.save()
    
    return True, "Email verified successfully! You can now log in.", user


def resend_verification_email(user, request=None):
    """
    Resend verification code to user.
    Returns (success, message)
    """
    if user.is_verified:
        return False, "Your email is already verified."
    
    success = send_verification_email(user, user.email, request)
    if success:
        return True, "Verification code sent. Please check your inbox."
    else:
        return False, "Failed to send verification email. Please try again."
