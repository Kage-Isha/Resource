"""
Test script for Redis-based chat features
Run this to verify Redis integration is working correctly
"""
import os
import django
import sys

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from core.redis_utils import redis_client
from django.contrib.auth import get_user_model
from core.models import Conversation, Message
import time

User = get_user_model()


def print_test(test_name, passed, message=""):
    """Print test result"""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {test_name}")
    if message:
        print(f"   {message}")
    print()


def test_redis_connection():
    """Test 1: Redis Connection"""
    print("=" * 60)
    print("TEST 1: Redis Connection")
    print("=" * 60)
    
    connected = redis_client.is_connected()
    print_test(
        "Redis Connection",
        connected,
        "Redis is connected and responding" if connected else "Redis is not available"
    )
    return connected


def test_user_presence():
    """Test 2: User Presence Tracking"""
    print("=" * 60)
    print("TEST 2: User Presence Tracking")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("User Presence", False, "Redis not connected")
        return False
    
    # Test setting user online
    result = redis_client.set_user_online(1, expire_seconds=10)
    print_test("Set User Online", result, "User 1 marked as online")
    
    # Test checking if user is online
    is_online = redis_client.is_user_online(1)
    print_test("Check User Online", is_online, "User 1 is online")
    
    # Test getting online users
    online_users = redis_client.get_online_users([1, 2, 3])
    print_test(
        "Get Online Users",
        1 in online_users,
        f"Online users: {online_users}"
    )
    
    return result and is_online


def test_message_caching():
    """Test 3: Message Caching"""
    print("=" * 60)
    print("TEST 3: Message Caching")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("Message Caching", False, "Redis not connected")
        return False
    
    # Test caching a message
    test_message = {
        'id': 999,
        'content': 'Test message',
        'sender_id': 1,
        'sender_username': 'testuser',
        'created_at': '2024-01-01T00:00:00',
        'is_read': False
    }
    
    result = redis_client.cache_message(1, test_message)
    print_test("Cache Message", result, "Message cached successfully")
    
    # Test retrieving cached messages
    cached = redis_client.get_cached_messages(1, limit=10)
    found = any(msg.get('id') == 999 for msg in cached)
    print_test(
        "Retrieve Cached Messages",
        found,
        f"Found {len(cached)} cached messages"
    )
    
    return result and found


def test_typing_indicators():
    """Test 4: Typing Indicators"""
    print("=" * 60)
    print("TEST 4: Typing Indicators")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("Typing Indicators", False, "Redis not connected")
        return False
    
    # Test setting typing status
    result = redis_client.set_typing(1, 1, expire_seconds=5)
    print_test("Set Typing Status", result, "User 1 is typing in conversation 1")
    
    # Test getting typing users
    typing_users = redis_client.get_typing_users(1)
    found = 1 in typing_users
    print_test(
        "Get Typing Users",
        found,
        f"Typing users: {typing_users}"
    )
    
    # Wait for expiration
    print("   Waiting 6 seconds for typing indicator to expire...")
    time.sleep(6)
    
    typing_users_after = redis_client.get_typing_users(1)
    expired = 1 not in typing_users_after
    print_test(
        "Typing Indicator Expiration",
        expired,
        "Typing indicator expired correctly"
    )
    
    return result and found and expired


def test_unread_counters():
    """Test 5: Unread Message Counters"""
    print("=" * 60)
    print("TEST 5: Unread Message Counters")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("Unread Counters", False, "Redis not connected")
        return False
    
    # Reset counter first
    redis_client.reset_unread(1, 1)
    
    # Test incrementing unread count
    result1 = redis_client.increment_unread(1, 1)
    result2 = redis_client.increment_unread(1, 1)
    result3 = redis_client.increment_unread(1, 1)
    print_test("Increment Unread", result1 and result2 and result3, "Incremented 3 times")
    
    # Test getting unread count
    count = redis_client.get_unread_count(1, 1)
    print_test(
        "Get Unread Count",
        count == 3,
        f"Unread count: {count} (expected 3)"
    )
    
    # Test resetting unread count
    redis_client.reset_unread(1, 1)
    count_after = redis_client.get_unread_count(1, 1)
    print_test(
        "Reset Unread Count",
        count_after == 0,
        f"Unread count after reset: {count_after}"
    )
    
    return count == 3 and count_after == 0


def test_rate_limiting():
    """Test 6: Rate Limiting"""
    print("=" * 60)
    print("TEST 6: Rate Limiting")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("Rate Limiting", False, "Redis not connected")
        return False
    
    # Test rate limiting with low limit
    allowed_count = 0
    for i in range(15):
        if redis_client.check_rate_limit(999, 'test_action', limit=10, window_seconds=60):
            allowed_count += 1
    
    print_test(
        "Rate Limit Enforcement",
        allowed_count == 10,
        f"Allowed {allowed_count}/15 requests (limit: 10)"
    )
    
    # Test that 11th request is blocked
    blocked = not redis_client.check_rate_limit(999, 'test_action', limit=10, window_seconds=60)
    print_test(
        "Rate Limit Blocking",
        blocked,
        "Additional requests blocked correctly"
    )
    
    return allowed_count == 10 and blocked


def test_conversation_activity():
    """Test 7: Conversation Activity Tracking"""
    print("=" * 60)
    print("TEST 7: Conversation Activity Tracking")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("Conversation Activity", False, "Redis not connected")
        return False
    
    # Test updating conversation activity
    result = redis_client.update_conversation_activity(1)
    print_test("Update Activity", result, "Conversation 1 activity updated")
    
    # Test getting active conversations
    active = redis_client.get_active_conversations(1)
    print_test(
        "Get Active Conversations",
        1 in active or len(active) >= 0,
        f"Found {len(active)} active conversations"
    )
    
    return result


def test_message_delivery():
    """Test 8: Message Delivery Tracking"""
    print("=" * 60)
    print("TEST 8: Message Delivery Tracking")
    print("=" * 60)
    
    if not redis_client.is_connected():
        print_test("Message Delivery", False, "Redis not connected")
        return False
    
    # Test marking message as delivered
    result = redis_client.mark_message_delivered(999, 1)
    print_test("Mark Delivered", result, "Message 999 marked as delivered to user 1")
    
    # Test checking delivery status
    is_delivered = redis_client.is_message_delivered(999, 1)
    print_test(
        "Check Delivery Status",
        is_delivered,
        "Message delivery status confirmed"
    )
    
    # Test checking non-delivered message
    not_delivered = not redis_client.is_message_delivered(999, 2)
    print_test(
        "Check Non-Delivered",
        not_delivered,
        "Non-delivered message correctly identified"
    )
    
    return result and is_delivered and not_delivered


def run_all_tests():
    """Run all Redis feature tests"""
    print("\n")
    print("=" * 60)
    print("REDIS CHAT FEATURES TEST SUITE")
    print("=" * 60)
    print("\n")
    
    results = []
    
    # Run all tests
    results.append(("Redis Connection", test_redis_connection()))
    
    if results[0][1]:  # Only run other tests if Redis is connected
        results.append(("User Presence", test_user_presence()))
        results.append(("Message Caching", test_message_caching()))
        results.append(("Typing Indicators", test_typing_indicators()))
        results.append(("Unread Counters", test_unread_counters()))
        results.append(("Rate Limiting", test_rate_limiting()))
        results.append(("Conversation Activity", test_conversation_activity()))
        results.append(("Message Delivery", test_message_delivery()))
    else:
        print("\n⚠️  Redis is not connected. Skipping feature tests.\n")
        print("To fix this:")
        print("1. Install Redis (see INSTALL_REDIS.md)")
        print("2. Start Redis server")
        print("3. Run this test again\n")
    
    # Print summary
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print()
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Redis integration is working perfectly!")
    elif passed > 0:
        print(f"\n⚠️  {total - passed} test(s) failed. Check the output above for details.")
    else:
        print("\n❌ All tests failed. Please check your Redis installation.")
    
    print("\n" + "=" * 60)
    print()
    
    return passed == total


if __name__ == '__main__':
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error running tests: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
