#!/usr/bin/env python
"""
Test script to verify forgot password functionality is working properly.
Tests the entire password reset flow.
"""

import os
import sys
import django
from django.test import Client
from django.urls import reverse

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.contrib.auth import get_user_model
from django.core.mail import outbox as mail_outbox
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

User = get_user_model()

def test_password_reset_flow():
    """Test the complete password reset flow"""
    print("\n" + "="*70)
    print("TEST: Password Reset Flow")
    print("="*70)
    
    client = Client()
    
    # Test 1: Check if password reset page is accessible
    print("\n[1] Testing password reset page accessibility...")
    response = client.get(reverse('accounts:password_reset'))
    if response.status_code == 200:
        print("✓ Password reset page is accessible (HTTP 200)")
    else:
        print(f"✗ Password reset page returned HTTP {response.status_code}")
    
    # Test 2: Create a test user
    print("\n[2] Creating test user...")
    User.objects.filter(email='passwordtest@example.com').delete()
    test_user = User.objects.create_user(
        email='passwordtest@example.com',
        username='passwordtestuser',
        password='OldPassword123!'
    )
    print(f"✓ Test user created: {test_user.email}")
    
    # Test 3: Submit password reset form with valid email
    print("\n[3] Testing password reset form submission with valid email...")
    response = client.post(reverse('accounts:password_reset'), {
        'email': 'passwordtest@example.com'
    })
    if response.status_code == 302:  # Should redirect to password_reset_done
        print("✓ Form submitted successfully (HTTP 302 redirect)")
    else:
        print(f"✗ Form submission returned HTTP {response.status_code}")
    
    # Test 4: Check if email was sent
    print("\n[4] Testing email sending...")
    if len(mail_outbox) > 0:
        print(f"✓ Email was sent ({len(mail_outbox)} email(s) in outbox)")
        email = mail_outbox[-1]
        print(f"  - To: {email.to}")
        print(f"  - Subject: {email.subject}")
        print(f"  - Body preview: {email.body[:100]}...")
    else:
        print("✗ No email was sent (check EMAIL_BACKEND setting)")
        print(f"  Current EMAIL_BACKEND: {os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')}")
    
    # Test 5: Check password_reset_done page
    print("\n[5] Testing password reset done page...")
    response = client.get(reverse('accounts:password_reset_done'))
    if response.status_code == 200:
        print("✓ Password reset done page is accessible (HTTP 200)")
    else:
        print(f"✗ Password reset done page returned HTTP {response.status_code}")
    
    # Test 6: Generate and test password reset token
    print("\n[6] Testing password reset token generation...")
    try:
        uid = urlsafe_base64_encode(force_bytes(test_user.pk))
        token = default_token_generator.make_token(test_user)
        print(f"✓ Token generated successfully")
        print(f"  - UID: {uid}")
        print(f"  - Token: {token[:20]}...")
    except Exception as e:
        print(f"✗ Token generation failed: {e}")
    
    # Test 7: Test password reset confirm page with valid token
    print("\n[7] Testing password reset confirm page with valid token...")
    try:
        response = client.get(reverse('accounts:password_reset_confirm', kwargs={
            'uidb64': uid,
            'token': token
        }))
        if response.status_code == 200:
            print("✓ Password reset confirm page is accessible with valid token (HTTP 200)")
        else:
            print(f"✗ Password reset confirm page returned HTTP {response.status_code}")
    except Exception as e:
        print(f"✗ Error accessing password reset confirm page: {e}")
    
    # Test 8: Test password reset confirm page with invalid token
    print("\n[8] Testing password reset confirm page with invalid token...")
    response = client.get(reverse('accounts:password_reset_confirm', kwargs={
        'uidb64': uid,
        'token': 'invalid-token'
    }))
    if response.status_code == 200:
        print("✓ Invalid token page is accessible (HTTP 200)")
        # Check if it shows invalid link message
        if 'invalid' in response.content.decode().lower() or 'expired' in response.content.decode().lower():
            print("✓ Invalid link message is displayed")
        else:
            print("⚠ Invalid link message may not be displayed")
    else:
        print(f"✗ Invalid token page returned HTTP {response.status_code}")
    
    # Test 9: Test password reset with valid token and new password
    print("\n[9] Testing password reset with valid token and new password...")
    try:
        response = client.post(reverse('accounts:password_reset_confirm', kwargs={
            'uidb64': uid,
            'token': token
        }), {
            'new_password1': 'NewPassword123!',
            'new_password2': 'NewPassword123!'
        })
        if response.status_code == 302:  # Should redirect to password_reset_complete
            print("✓ Password reset form submitted successfully (HTTP 302 redirect)")
        else:
            print(f"✗ Password reset form returned HTTP {response.status_code}")
    except Exception as e:
        print(f"✗ Error submitting password reset form: {e}")
    
    # Test 10: Test password reset complete page
    print("\n[10] Testing password reset complete page...")
    response = client.get(reverse('accounts:password_reset_complete'))
    if response.status_code == 200:
        print("✓ Password reset complete page is accessible (HTTP 200)")
    else:
        print(f"✗ Password reset complete page returned HTTP {response.status_code}")
    
    # Test 11: Test login with new password
    print("\n[11] Testing login with new password...")
    test_user.refresh_from_db()
    # Note: We need to verify the password was actually changed
    if test_user.check_password('NewPassword123!'):
        print("✓ Password was successfully changed")
    else:
        print("✗ Password was not changed")
    
    # Test 12: Test password reset with non-existent email
    print("\n[12] Testing password reset with non-existent email...")
    response = client.post(reverse('accounts:password_reset'), {
        'email': 'nonexistent@example.com'
    })
    if response.status_code == 302:
        print("✓ Form accepted non-existent email (security best practice)")
    else:
        print(f"✗ Form returned HTTP {response.status_code}")
    
    # Test 13: Test password reset with mismatched passwords
    print("\n[13] Testing password reset with mismatched passwords...")
    try:
        # Create a fresh token for this test
        test_user2 = User.objects.create_user(
            email='passwordtest2@example.com',
            username='passwordtestuser2',
            password='OldPassword123!'
        )
        uid2 = urlsafe_base64_encode(force_bytes(test_user2.pk))
        token2 = default_token_generator.make_token(test_user2)
        
        response = client.post(reverse('accounts:password_reset_confirm', kwargs={
            'uidb64': uid2,
            'token': token2
        }), {
            'new_password1': 'NewPassword123!',
            'new_password2': 'DifferentPassword123!'
        })
        if response.status_code == 200:
            print("✓ Form rejected mismatched passwords (HTTP 200 with form errors)")
        else:
            print(f"✗ Form returned HTTP {response.status_code}")
        
        test_user2.delete()
    except Exception as e:
        print(f"✗ Error testing mismatched passwords: {e}")
    
    # Cleanup
    print("\n[Cleanup] Removing test user...")
    test_user.delete()
    print("✓ Test user removed")


def test_email_configuration():
    """Test email configuration"""
    print("\n" + "="*70)
    print("TEST: Email Configuration")
    print("="*70)
    
    from django.conf import settings
    
    print("\n[1] Email Backend Configuration:")
    print(f"  EMAIL_BACKEND: {settings.EMAIL_BACKEND}")
    print(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
    print(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
    print(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
    print(f"  EMAIL_HOST_USER: {settings.EMAIL_HOST_USER if settings.EMAIL_HOST_USER else '(empty)'}")
    print(f"  DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")
    
    if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
        print("\n⚠ WARNING: Using Console Email Backend")
        print("  Emails will be printed to console, not actually sent")
        print("  For production, configure SMTP settings in .env file")
    elif settings.EMAIL_BACKEND == 'django.core.mail.backends.smtp.EmailBackend':
        print("\n✓ Using SMTP Email Backend")
        if settings.EMAIL_HOST_USER:
            print("✓ Email credentials configured")
        else:
            print("✗ Email credentials not configured")
    
    print("\n[2] Email Verification Settings:")
    print(f"  ACCOUNT_EMAIL_VERIFICATION: {settings.ACCOUNT_EMAIL_VERIFICATION}")
    print(f"  ACCOUNT_EMAIL_REQUIRED: {settings.ACCOUNT_EMAIL_REQUIRED}")


def test_url_configuration():
    """Test URL configuration"""
    print("\n" + "="*70)
    print("TEST: URL Configuration")
    print("="*70)
    
    print("\n[1] Password Reset URLs:")
    print(f"  password_reset: {reverse('accounts:password_reset')}")
    print(f"  password_reset_done: {reverse('accounts:password_reset_done')}")
    print(f"  password_reset_complete: {reverse('accounts:password_reset_complete')}")
    
    # Test with sample UID and token
    sample_uid = 'MQ'  # Base64 encoded "1"
    sample_token = 'sample-token'
    print(f"  password_reset_confirm: {reverse('accounts:password_reset_confirm', kwargs={'uidb64': sample_uid, 'token': sample_token})}")


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " "*15 + "FORGOT PASSWORD FUNCTIONALITY TEST SUITE" + " "*12 + "║")
    print("╚" + "="*68 + "╝")
    
    try:
        test_email_configuration()
        test_url_configuration()
        test_password_reset_flow()
        
        print("\n" + "="*70)
        print("TEST SUITE COMPLETED")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
