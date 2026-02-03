#!/usr/bin/env python
"""
Test script to verify email validation is working properly.
Tests both form-level and serializer-level email validation.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.test import TestCase
from accounts.forms import CustomUserCreationForm, EmailVerificationForm
from accounts.serializers import UserRegistrationSerializer, AdminCreateSerializer
from accounts.models import CustomUser
from django.core.exceptions import ValidationError

def test_form_email_validation():
    """Test email validation in CustomUserCreationForm"""
    print("\n" + "="*70)
    print("TEST 1: CustomUserCreationForm Email Validation")
    print("="*70)
    
    # Test 1.1: Valid email format
    print("\n[1.1] Testing valid email format...")
    form_data = {
        'email': 'test@example.com',
        'username': 'testuser',
        'password1': 'SecurePass123!',
        'password2': 'SecurePass123!'
    }
    form = CustomUserCreationForm(form_data)
    if form.is_valid():
        print("✓ Valid email accepted: test@example.com")
    else:
        print("✗ Valid email rejected:", form.errors)
    
    # Test 1.2: Invalid email format
    print("\n[1.2] Testing invalid email format...")
    form_data['email'] = 'invalid-email'
    form = CustomUserCreationForm(form_data)
    if not form.is_valid() and 'email' in form.errors:
        print("✓ Invalid email rejected:", form.errors['email'])
    else:
        print("✗ Invalid email was accepted (should be rejected)")
    
    # Test 1.3: Duplicate email
    print("\n[1.3] Testing duplicate email detection...")
    # Create a user first
    CustomUser.objects.filter(email='duplicate@example.com').delete()
    CustomUser.objects.create_user(
        email='duplicate@example.com',
        username='dupuser',
        password='TestPass123!'
    )
    
    form_data = {
        'email': 'duplicate@example.com',
        'username': 'newuser',
        'password1': 'SecurePass123!',
        'password2': 'SecurePass123!'
    }
    form = CustomUserCreationForm(form_data)
    if not form.is_valid() and 'email' in form.errors:
        print("✓ Duplicate email rejected:", form.errors['email'])
    else:
        print("✗ Duplicate email was accepted (should be rejected)")
    
    # Test 1.4: Email with special characters (valid)
    print("\n[1.4] Testing email with special characters...")
    form_data = {
        'email': 'user+tag@example.co.uk',
        'username': 'specialuser',
        'password1': 'SecurePass123!',
        'password2': 'SecurePass123!'
    }
    form = CustomUserCreationForm(form_data)
    if form.is_valid():
        print("✓ Email with special characters accepted: user+tag@example.co.uk")
    else:
        print("✗ Email with special characters rejected:", form.errors)
    
    # Test 1.5: Email case insensitivity
    print("\n[1.5] Testing email case insensitivity...")
    CustomUser.objects.filter(email='casetest@example.com').delete()
    CustomUser.objects.create_user(
        email='casetest@example.com',
        username='caseuser',
        password='TestPass123!'
    )
    
    form_data = {
        'email': 'CASETEST@EXAMPLE.COM',
        'username': 'newcaseuser',
        'password1': 'SecurePass123!',
        'password2': 'SecurePass123!'
    }
    form = CustomUserCreationForm(form_data)
    if not form.is_valid() and 'email' in form.errors:
        print("✓ Case-insensitive duplicate detected:", form.errors['email'])
    else:
        print("✗ Case-insensitive duplicate not detected (should be rejected)")
    
    # Cleanup
    CustomUser.objects.filter(email__in=['duplicate@example.com', 'casetest@example.com']).delete()


def test_serializer_email_validation():
    """Test email validation in UserRegistrationSerializer"""
    print("\n" + "="*70)
    print("TEST 2: UserRegistrationSerializer Email Validation")
    print("="*70)
    
    # Test 2.1: Valid email
    print("\n[2.1] Testing valid email in serializer...")
    data = {
        'username': 'serialuser',
        'email': 'serial@example.com',
        'password': 'SecurePass123!',
        'password2': 'SecurePass123!',
        'first_name': 'Test',
        'last_name': 'User'
    }
    serializer = UserRegistrationSerializer(data=data)
    if serializer.is_valid():
        print("✓ Valid email accepted in serializer")
    else:
        print("✗ Valid email rejected:", serializer.errors)
    
    # Test 2.2: Duplicate email in serializer
    print("\n[2.2] Testing duplicate email in serializer...")
    CustomUser.objects.filter(email='serialdup@example.com').delete()
    CustomUser.objects.create_user(
        email='serialdup@example.com',
        username='serialdup',
        password='TestPass123!'
    )
    
    data = {
        'username': 'newserialuser',
        'email': 'serialdup@example.com',
        'password': 'SecurePass123!',
        'password2': 'SecurePass123!',
        'first_name': 'Test',
        'last_name': 'User'
    }
    serializer = UserRegistrationSerializer(data=data)
    if not serializer.is_valid() and 'email' in serializer.errors:
        print("✓ Duplicate email rejected in serializer:", serializer.errors['email'])
    else:
        print("✗ Duplicate email accepted (should be rejected)")
    
    # Cleanup
    CustomUser.objects.filter(email='serialdup@example.com').delete()


def test_admin_serializer_email_validation():
    """Test email validation in AdminCreateSerializer"""
    print("\n" + "="*70)
    print("TEST 3: AdminCreateSerializer Email Validation")
    print("="*70)
    
    # Test 3.1: Valid email for admin
    print("\n[3.1] Testing valid email for admin creation...")
    data = {
        'username': 'adminuser',
        'email': 'admin@example.com',
        'password': 'SecurePass123!',
        'password2': 'SecurePass123!',
        'first_name': 'Admin',
        'last_name': 'User'
    }
    serializer = AdminCreateSerializer(data=data)
    if serializer.is_valid():
        print("✓ Valid email accepted for admin")
    else:
        print("✗ Valid email rejected:", serializer.errors)
    
    # Test 3.2: Duplicate email check across all users
    print("\n[3.2] Testing duplicate email across all users...")
    CustomUser.objects.filter(email='admindup@example.com').delete()
    CustomUser.objects.create_user(
        email='admindup@example.com',
        username='regularuser',
        password='TestPass123!'
    )
    
    data = {
        'username': 'newadmin',
        'email': 'admindup@example.com',
        'password': 'SecurePass123!',
        'password2': 'SecurePass123!',
        'first_name': 'Admin',
        'last_name': 'User'
    }
    serializer = AdminCreateSerializer(data=data)
    if not serializer.is_valid() and 'email' in serializer.errors:
        print("✓ Duplicate email rejected for admin:", serializer.errors['email'])
    else:
        print("✗ Duplicate email accepted (should be rejected)")
    
    # Cleanup
    CustomUser.objects.filter(email='admindup@example.com').delete()


def test_email_verification_form():
    """Test EmailVerificationForm validation"""
    print("\n" + "="*70)
    print("TEST 4: EmailVerificationForm Validation")
    print("="*70)
    
    # Test 4.1: Valid 6-digit code
    print("\n[4.1] Testing valid 6-digit code...")
    form_data = {'code': '123456'}
    form = EmailVerificationForm(form_data)
    if form.is_valid():
        print("✓ Valid 6-digit code accepted: 123456")
    else:
        print("✗ Valid code rejected:", form.errors)
    
    # Test 4.2: Non-digit code
    print("\n[4.2] Testing non-digit code...")
    form_data = {'code': '12345a'}
    form = EmailVerificationForm(form_data)
    if not form.is_valid() and 'code' in form.errors:
        print("✓ Non-digit code rejected:", form.errors['code'])
    else:
        print("✗ Non-digit code accepted (should be rejected)")
    
    # Test 4.3: Code too short
    print("\n[4.3] Testing code too short...")
    form_data = {'code': '12345'}
    form = EmailVerificationForm(form_data)
    if not form.is_valid() and 'code' in form.errors:
        print("✓ Short code rejected:", form.errors['code'])
    else:
        print("✗ Short code accepted (should be rejected)")
    
    # Test 4.4: Code too long
    print("\n[4.4] Testing code too long...")
    form_data = {'code': '1234567'}
    form = EmailVerificationForm(form_data)
    if not form.is_valid() and 'code' in form.errors:
        print("✓ Long code rejected:", form.errors['code'])
    else:
        print("✗ Long code accepted (should be rejected)")


def test_model_email_validation():
    """Test email validation at model level"""
    print("\n" + "="*70)
    print("TEST 5: Model-Level Email Validation")
    print("="*70)
    
    # Test 5.1: Email field uniqueness
    print("\n[5.1] Testing email field uniqueness at model level...")
    CustomUser.objects.filter(email='modeltest@example.com').delete()
    
    user1 = CustomUser.objects.create_user(
        email='modeltest@example.com',
        username='modeluser1',
        password='TestPass123!'
    )
    print("✓ First user created with email: modeltest@example.com")
    
    try:
        user2 = CustomUser.objects.create_user(
            email='modeltest@example.com',
            username='modeluser2',
            password='TestPass123!'
        )
        print("✗ Duplicate email was allowed at model level (should fail)")
    except Exception as e:
        print(f"✓ Duplicate email rejected at model level: {type(e).__name__}")
    
    # Cleanup
    CustomUser.objects.filter(email='modeltest@example.com').delete()
    
    # Test 5.2: Email normalization
    print("\n[5.2] Testing email normalization...")
    CustomUser.objects.filter(email='normalize@example.com').delete()
    CustomUser.objects.filter(username='normaluser').delete()
    
    user = CustomUser.objects.create_user(
        email='NORMALIZE@EXAMPLE.COM',
        username='normaluser',
        password='TestPass123!'
    )
    
    # Check if email is stored in lowercase
    user.refresh_from_db()
    if user.email == 'normalize@example.com':
        print(f"✓ Email normalized to lowercase: {user.email}")
    else:
        print(f"✗ Email not normalized: {user.email}")
    
    # Cleanup
    CustomUser.objects.filter(email='normalize@example.com').delete()
    CustomUser.objects.filter(username='normaluser').delete()


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " "*15 + "EMAIL VALIDATION TEST SUITE" + " "*26 + "║")
    print("╚" + "="*68 + "╝")
    
    try:
        test_form_email_validation()
        test_serializer_email_validation()
        test_admin_serializer_email_validation()
        test_email_verification_form()
        test_model_email_validation()
        
        print("\n" + "="*70)
        print("TEST SUITE COMPLETED")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
