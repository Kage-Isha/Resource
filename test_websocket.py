"""
Test script to check WebSocket and Redis configuration
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

def test_redis():
    """Test Redis connection"""
    print("\n=== Testing Redis Connection ===")
    try:
        import redis
        r = redis.Redis(host='127.0.0.1', port=6379, db=0)
        r.ping()
        print("✅ Redis is running and accessible")
        return True
    except Exception as e:
        print(f"❌ Redis connection failed: {e}")
        print("\n💡 To fix this:")
        print("   1. Install Redis: https://redis.io/download")
        print("   2. Start Redis server: redis-server")
        print("   3. Or on Windows, download and run Redis from: https://github.com/microsoftarchive/redis/releases")
        return False

def test_channels():
    """Test Channels configuration"""
    print("\n=== Testing Channels Configuration ===")
    try:
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        print(f"✅ Channel layer configured: {channel_layer}")
        return True
    except Exception as e:
        print(f"❌ Channels configuration failed: {e}")
        return False

def test_asgi():
    """Test ASGI configuration"""
    print("\n=== Testing ASGI Configuration ===")
    try:
        from bim_resource_share.asgi import application
        print("✅ ASGI application configured")
        return True
    except Exception as e:
        print(f"❌ ASGI configuration failed: {e}")
        return False

def main():
    print("=" * 60)
    print("WebSocket Configuration Test")
    print("=" * 60)
    
    redis_ok = test_redis()
    channels_ok = test_channels()
    asgi_ok = test_asgi()
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    if redis_ok and channels_ok and asgi_ok:
        print("✅ All tests passed!")
        print("\n💡 To run the server with WebSocket support:")
        print("   python -m daphne -b 0.0.0.0 -p 8000 bim_resource_share.asgi:application")
        print("\n   Or use the regular manage.py runserver (Daphne is configured as default)")
    else:
        print("❌ Some tests failed. Please fix the issues above.")
        if not redis_ok:
            print("\n⚠️  Redis is required for WebSocket support!")

if __name__ == '__main__':
    main()
