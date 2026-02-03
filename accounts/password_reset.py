"""
Password reset functionality using 6-digit codes (similar to email verification).
"""

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import random
from .models import PasswordResetCode


def generate_password_reset_code(user, email):
    """
    Generate a 6-digit password reset code for the user.
    """
    # Delete any existing codes for this user
    PasswordResetCode.objects.filter(user=user).delete()
    
    # Generate 6-digit code
    code = str(random.randint(100000, 999999))
    expires_at = timezone.now() + timedelta(minutes=10)  # Code valid for 10 minutes
    
    reset_code = PasswordResetCode.objects.create(
        user=user,
        code=code,
        email=email,
        expires_at=expires_at
    )
    
    return reset_code


def send_password_reset_email(user, email, request=None):
    """
    Send password reset email with 6-digit code to the user.
    """
    # Generate code
    reset_code = generate_password_reset_code(user, email)
    
    # Prepare email context
    context = {
        'user': user,
        'code': reset_code.code,
        'email': email,
        'expiry_minutes': 10
    }
    
    # Render email template
    html_message = render_to_string('accounts/emails/password_reset_code.html', context)
    plain_message = strip_tags(html_message)
    
    # Send email
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"Attempting to send password reset email to {email}")
        
        result = send_mail(
            subject='Your Password Reset Code',
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Password reset email sent successfully to {email}")
        return True
    except Exception as e:
        logger.error(f"Error sending password reset email to {email}: {type(e).__name__} - {str(e)}")
        return False


def verify_password_reset_code(user, code):
    """
    Verify a password reset code.
    Returns (success, message)
    """
    try:
        reset_code = PasswordResetCode.objects.get(user=user)
    except PasswordResetCode.DoesNotExist:
        return False, "No password reset code found. Please request a new one."
    
    # Check if code is already used
    if reset_code.is_used:
        return False, "This code has already been used."
    
    # Check if code is expired
    if reset_code.is_expired():
        return False, "This code has expired. Please request a new one."
    
    # Check if too many attempts
    if not reset_code.is_valid_attempt():
        return False, "Too many failed attempts. Please request a new code."
    
    # Check if code matches
    if reset_code.code != code:
        reset_code.attempts += 1
        reset_code.save()
        remaining = 5 - reset_code.attempts
        return False, f"Invalid code. {remaining} attempts remaining."
    
    # Mark code as used
    reset_code.is_used = True
    reset_code.reset_at = timezone.now()
    reset_code.save()
    
    return True, "Code verified successfully. You can now reset your password."


def reset_password(user, new_password):
    """
    Reset user password after code verification.
    """
    try:
        user.set_password(new_password)
        user.save()
        
        # Mark code as used (if not already)
        try:
            reset_code = PasswordResetCode.objects.get(user=user)
            reset_code.is_used = True
            reset_code.save()
        except PasswordResetCode.DoesNotExist:
            pass
        
        return True, "Password reset successfully!"
    except Exception as e:
        return False, f"Error resetting password: {str(e)}"


def resend_password_reset_code(user, request=None):
    """
    Resend password reset code to user.
    Returns (success, message)
    """
    success = send_password_reset_email(user, user.email, request)
    if success:
        return True, "Password reset code sent. Please check your inbox."
    else:
        return False, "Failed to send password reset code. Please try again."
