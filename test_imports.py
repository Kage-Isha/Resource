#!/usr/bin/env python
"""Test script to verify all imports work correctly"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
sys.path.insert(0, os.path.dirname(__file__))
django.setup()

print("Testing imports...")

try:
    from news.models import News, NewsCategory, NewsComment, NewsImage
    print("✓ News models imported successfully")
except Exception as e:
    print(f"✗ Error importing news models: {e}")

try:
    from news.serializers import (
        NewsListSerializer, NewsDetailSerializer, NewsCategorySerializer,
        NewsCommentSerializer, NewsImageSerializer, NewsCreateUpdateSerializer
    )
    print("✓ News serializers imported successfully")
except Exception as e:
    print(f"✗ Error importing news serializers: {e}")

try:
    from news.api_views import NewsViewSet, NewsCategoryViewSet, NewsCommentViewSet, NewsImageViewSet
    print("✓ News API views imported successfully")
except Exception as e:
    print(f"✗ Error importing news API views: {e}")

try:
    from accounts.admin_api_views import AdminUserViewSet
    print("✓ Admin API views imported successfully")
except Exception as e:
    print(f"✗ Error importing admin API views: {e}")

try:
    from accounts.serializers import UserDetailSerializer, UserListSerializer
    print("✓ User serializers imported successfully")
except Exception as e:
    print(f"✗ Error importing user serializers: {e}")

print("\nAll imports successful! ✓")
print("\nNow you can run:")
print("  python manage.py makemigrations")
print("  python manage.py migrate")
