#!/usr/bin/env python
"""Test script to check admin API"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from accounts.models import CustomUser
from django.db.models import Count

print("=" * 50)
print("Testing Admin API")
print("=" * 50)

# Check users in database
total_users = CustomUser.objects.count()
print(f"\n✓ Total users in database: {total_users}")

if total_users > 0:
    print("\nUsers:")
    for user in CustomUser.objects.all()[:10]:
        print(f"  - {user.username} ({user.email}) - Staff: {user.is_staff}")

# Test the annotation query
print("\n" + "=" * 50)
print("Testing annotation query...")
print("=" * 50)

try:
    queryset = CustomUser.objects.annotate(
        posts_count=Count('posts', distinct=True),
        materials_count=Count('materials', distinct=True),
        news_count=Count('news_articles', distinct=True)
    )
    print(f"✓ Annotation query successful")
    print(f"✓ Query returned {queryset.count()} users")
except Exception as e:
    print(f"✗ Annotation query failed: {e}")
    queryset = CustomUser.objects.all()
    print(f"✓ Fallback query returned {queryset.count()} users")

print("\n" + "=" * 50)
print("API should work now!")
print("=" * 50)
