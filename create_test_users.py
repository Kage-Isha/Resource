#!/usr/bin/env python
"""Script to create test users for the admin panel"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from accounts.models import CustomUser

# Create test users
test_users = [
    {
        'email': 'john.doe@example.com',
        'username': 'johndoe',
        'password': 'password123',
        'first_name': 'John',
        'last_name': 'Doe',
        'current_semester': '3',
        'is_verified': True
    },
    {
        'email': 'jane.smith@example.com',
        'username': 'janesmith',
        'password': 'password123',
        'first_name': 'Jane',
        'last_name': 'Smith',
        'current_semester': '5',
        'is_verified': True
    },
    {
        'email': 'bob.wilson@example.com',
        'username': 'bobwilson',
        'password': 'password123',
        'first_name': 'Bob',
        'last_name': 'Wilson',
        'current_semester': '2',
        'is_verified': False
    },
]

print("Creating test users...")
for user_data in test_users:
    try:
        user = CustomUser.objects.create_user(**user_data)
        print(f"✓ Created user: {user.username} ({user.email})")
    except Exception as e:
        print(f"✗ Error creating {user_data['username']}: {e}")

print(f"\nTotal users in database: {CustomUser.objects.count()}")
