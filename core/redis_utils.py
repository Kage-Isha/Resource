"""
Redis utility functions for enhanced chat features
"""
import redis
import json
from datetime import datetime, timedelta
from django.conf import settings
from typing import Optional, List, Dict


class RedisClient:
    """Redis client for chat system enhancements"""
    
    def __init__(self):
        """Initialize Redis connection"""
        try:
            redis_config = settings.CHANNEL_LAYERS['default']['CONFIG']['hosts'][0]
            self.redis = redis.Redis(
                host=redis_config[0],
                port=redis_config[1],
                decode_responses=True
            )
            self.redis.ping()
        except Exception as e:
            print(f"Redis connection error: {e}")
            self.redis = None
    
    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        try:
            return self.redis is not None and self.redis.ping()
        except:
            return False
    
    # User Presence Tracking
    def set_user_online(self, user_id: int, expire_seconds: int = 300):
        """Mark user as online with expiration"""
        if not self.redis:
            return False
        try:
            key = f"user:online:{user_id}"
            self.redis.setex(key, expire_seconds, datetime.now().isoformat())
            return True
        except Exception as e:
            print(f"Error setting user online: {e}")
            return False
    
    def is_user_online(self, user_id: int) -> bool:
        """Check if user is online"""
        if not self.redis:
            return False
        try:
            key = f"user:online:{user_id}"
            return self.redis.exists(key) > 0
        except:
            return False
    
    def get_online_users(self, user_ids: List[int]) -> List[int]:
        """Get list of online users from given user IDs"""
        if not self.redis:
            return []
        online_users = []
        for user_id in user_ids:
            if self.is_user_online(user_id):
                online_users.append(user_id)
        return online_users
    
    # Message Caching
    def cache_message(self, conversation_id: int, message_data: Dict, expire_seconds: int = 3600):
        """Cache recent messages for quick retrieval"""
        if not self.redis:
            return False
        try:
            from django.conf import settings
            cache_limit = getattr(settings, 'CHAT_MESSAGE_CACHE_LIMIT', 100)
            
            key = f"conversation:messages:{conversation_id}"
            # Add message to sorted set with timestamp as score
            timestamp = datetime.now().timestamp()
            self.redis.zadd(key, {json.dumps(message_data): timestamp})
            # Keep only last N messages (from settings)
            self.redis.zremrangebyrank(key, 0, -(cache_limit + 1))
            # Set expiration
            self.redis.expire(key, expire_seconds)
            return True
        except Exception as e:
            print(f"Error caching message: {e}")
            return False
    
    def get_cached_messages(self, conversation_id: int, limit: int = 50) -> List[Dict]:
        """Get cached messages for a conversation"""
        if not self.redis:
            return []
        try:
            key = f"conversation:messages:{conversation_id}"
            # Get last N messages
            messages = self.redis.zrange(key, -limit, -1)
            return [json.loads(msg) for msg in messages]
        except Exception as e:
            print(f"Error getting cached messages: {e}")
            return []
    
    # Typing Indicators
    def set_typing(self, conversation_id: int, user_id: int, expire_seconds: int = None):
        """Set typing indicator with auto-expiration"""
        if not self.redis:
            return False
        try:
            from django.conf import settings
            if expire_seconds is None:
                expire_seconds = getattr(settings, 'CHAT_TYPING_INDICATOR_EXPIRE', 5)
            
            key = f"conversation:typing:{conversation_id}"
            self.redis.setex(f"{key}:{user_id}", expire_seconds, "1")
            return True
        except Exception as e:
            print(f"Error setting typing: {e}")
            return False
    
    def get_typing_users(self, conversation_id: int) -> List[int]:
        """Get list of users currently typing"""
        if not self.redis:
            return []
        try:
            pattern = f"conversation:typing:{conversation_id}:*"
            keys = self.redis.keys(pattern)
            user_ids = [int(key.split(':')[-1]) for key in keys]
            return user_ids
        except Exception as e:
            print(f"Error getting typing users: {e}")
            return []
    
    # Unread Message Counters
    def increment_unread(self, user_id: int, conversation_id: int):
        """Increment unread message counter"""
        if not self.redis:
            return False
        try:
            key = f"user:unread:{user_id}:{conversation_id}"
            self.redis.incr(key)
            return True
        except Exception as e:
            print(f"Error incrementing unread: {e}")
            return False
    
    def reset_unread(self, user_id: int, conversation_id: int):
        """Reset unread message counter"""
        if not self.redis:
            return False
        try:
            key = f"user:unread:{user_id}:{conversation_id}"
            self.redis.delete(key)
            return True
        except Exception as e:
            print(f"Error resetting unread: {e}")
            return False
    
    def get_unread_count(self, user_id: int, conversation_id: int) -> int:
        """Get unread message count"""
        if not self.redis:
            return 0
        try:
            key = f"user:unread:{user_id}:{conversation_id}"
            count = self.redis.get(key)
            return int(count) if count else 0
        except:
            return 0
    
    def get_total_unread(self, user_id: int) -> int:
        """Get total unread messages across all conversations"""
        if not self.redis:
            return 0
        try:
            pattern = f"user:unread:{user_id}:*"
            keys = self.redis.keys(pattern)
            total = 0
            for key in keys:
                count = self.redis.get(key)
                total += int(count) if count else 0
            return total
        except:
            return 0
    
    # Rate Limiting
    def check_rate_limit(self, user_id: int, action: str, limit: int = 10, window_seconds: int = 60) -> bool:
        """Check if user has exceeded rate limit for an action"""
        if not self.redis:
            return True  # Allow if Redis is not available
        try:
            key = f"ratelimit:{action}:{user_id}"
            current = self.redis.get(key)
            
            if current is None:
                # First request in window
                self.redis.setex(key, window_seconds, 1)
                return True
            
            if int(current) >= limit:
                return False
            
            # Increment counter
            self.redis.incr(key)
            return True
        except Exception as e:
            print(f"Error checking rate limit: {e}")
            return True  # Allow on error
    
    # Conversation Activity
    def update_conversation_activity(self, conversation_id: int):
        """Update last activity timestamp for conversation"""
        if not self.redis:
            return False
        try:
            key = f"conversation:activity:{conversation_id}"
            self.redis.set(key, datetime.now().isoformat())
            self.redis.expire(key, 86400)  # 24 hours
            return True
        except Exception as e:
            print(f"Error updating conversation activity: {e}")
            return False
    
    def get_active_conversations(self, user_id: int, limit: int = 20) -> List[int]:
        """Get list of active conversation IDs for a user"""
        if not self.redis:
            return []
        try:
            pattern = f"conversation:activity:*"
            keys = self.redis.keys(pattern)
            conversations = []
            for key in keys:
                conv_id = int(key.split(':')[-1])
                conversations.append(conv_id)
            return conversations[:limit]
        except Exception as e:
            print(f"Error getting active conversations: {e}")
            return []
    
    # Message Delivery Status
    def mark_message_delivered(self, message_id: int, user_id: int):
        """Mark message as delivered to user"""
        if not self.redis:
            return False
        try:
            key = f"message:delivered:{message_id}"
            self.redis.sadd(key, user_id)
            self.redis.expire(key, 86400)  # 24 hours
            return True
        except Exception as e:
            print(f"Error marking message delivered: {e}")
            return False
    
    def is_message_delivered(self, message_id: int, user_id: int) -> bool:
        """Check if message was delivered to user"""
        if not self.redis:
            return False
        try:
            key = f"message:delivered:{message_id}"
            return self.redis.sismember(key, user_id)
        except:
            return False


# Global Redis client instance
redis_client = RedisClient()
