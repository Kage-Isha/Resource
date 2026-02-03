import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Conversation, Message, UserFollowing
from .redis_utils import redis_client

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time chat"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        import logging
        logger = logging.getLogger(__name__)
        
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f'chat_{self.conversation_id}'
        self.user = self.scope['user']
        
        logger.info(f"ChatConsumer.connect() - User: {self.user}, Authenticated: {self.user.is_authenticated}")
        
        # Check if user is authenticated
        if not self.user.is_authenticated:
            logger.warning("User not authenticated, closing connection")
            await self.close()
            return
        
        # Check if user can access this conversation
        can_access = await self.can_user_access_conversation()
        logger.info(f"User can access conversation {self.conversation_id}: {can_access}")
        if not can_access:
            logger.warning(f"User {self.user.username} cannot access conversation {self.conversation_id}")
            await self.close()
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Mark user as online in Redis
        redis_client.set_user_online(self.user.id)
        
        # Update conversation activity
        redis_client.update_conversation_activity(self.conversation_id)
        
        # Get other participant and check if they're online
        other_participant = await self.get_other_participant()
        is_other_online = False
        if other_participant:
            is_other_online = redis_client.is_user_online(other_participant.id)
        
        # Send connection success message with cached messages
        cached_messages = redis_client.get_cached_messages(self.conversation_id)
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to chat',
            'cached_messages': cached_messages,
            'redis_connected': redis_client.is_connected(),
            'other_user_online': is_other_online
        }))
        
        # Broadcast to room that this user is now online
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_status',
                'user_id': self.user.id,
                'status': 'online'
            }
        )
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Mark user as offline in Redis
        if hasattr(self, 'user') and self.user.is_authenticated:
            # Delete the online key to mark user as offline
            try:
                if redis_client.redis:
                    key = f"user:online:{self.user.id}"
                    redis_client.redis.delete(key)
            except Exception:
                pass  # Best effort cleanup
        
        # Broadcast that user is offline
        if hasattr(self, 'room_group_name') and hasattr(self, 'user'):
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_status',
                    'user_id': self.user.id,
                    'status': 'offline'
                }
            )
        
        # Leave room group
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Receive message from WebSocket"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type', 'chat_message')
            
            if message_type == 'chat_message':
                await self.handle_chat_message(data)
            elif message_type == 'typing':
                await self.handle_typing(data)
            elif message_type == 'read_receipt':
                await self.handle_read_receipt(data)
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON'
            }))
        except Exception as e:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': str(e)
            }))
    
    async def handle_chat_message(self, data):
        """Handle incoming chat message"""
        from django.conf import settings
        
        content = data.get('message', '').strip()
        reply_to_id = data.get('reply_to_id') or data.get('reply_to')
        
        if not content:
            return
        
        # Check rate limit (from settings)
        rate_limit = getattr(settings, 'CHAT_RATE_LIMIT', 30)
        if not redis_client.check_rate_limit(self.user.id, 'send_message', limit=rate_limit, window_seconds=60):
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Rate limit exceeded. Please slow down.'
            }))
            return
        
        # Save message to database
        message = await self.save_message(content, reply_to_id)
        
        if message:
            # Prepare message data with enhanced fields for UI
            from datetime import datetime
            # Decrypt message content for transmission
            decrypted_content = message.get_content()
            
            message_data = {
                'id': message.id,
                'content': decrypted_content,  # Send decrypted content to client
                'sender_id': message.sender.id,
                'sender_name': message.sender.username,
                'sender_username': message.sender.username,  # Keep for backward compatibility
                'created_at': message.created_at.strftime('%b %d, %I:%M %p'),
                'is_read': message.is_read,
                'is_own': False,  # Will be set by client based on sender_id
                'media_file': message.media_file.url if message.media_file else None,
                'reply_to': {
                    'id': message.reply_to.id,
                    'content': message.reply_to.get_content(),  # Decrypt reply content
                    'sender_name': message.reply_to.sender.username,
                    'media_file': message.reply_to.media_file.url if message.reply_to.media_file else None,
                } if message.reply_to else None,
            }
            
            # Cache message in Redis
            redis_client.cache_message(self.conversation_id, message_data)
            
            # Update conversation activity
            redis_client.update_conversation_activity(self.conversation_id)
            
            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message_data
                }
            )
    
    async def handle_typing(self, data):
        """Handle typing indicator"""
        is_typing = data.get('is_typing', False)
        
        # Update typing status in Redis
        if is_typing:
            redis_client.set_typing(self.conversation_id, self.user.id)
        
        # Broadcast typing status to room group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'user_id': self.user.id,
                'username': self.user.username,
                'is_typing': is_typing,
            }
        )
    
    async def handle_read_receipt(self, data):
        """Handle message read receipt"""
        message_id = data.get('message_id')
        
        if message_id:
            await self.mark_message_as_read(message_id)
            
            # Broadcast read receipt to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'read_receipt',
                    'message_id': message_id,
                    'user_id': self.user.id,
                }
            )
    
    # Receive message from room group
    async def chat_message(self, event):
        """Send chat message to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event['message']
        }))
    
    async def typing_indicator(self, event):
        """Send typing indicator to WebSocket"""
        # Don't send typing indicator to the user who is typing
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'typing_indicator',
                'user_id': event['user_id'],
                'username': event['username'],
                'is_typing': event['is_typing'],
            }))
    
    async def read_receipt(self, event):
        """Send read receipt to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'read_receipt',
            'message_id': event['message_id'],
            'user_id': event['user_id'],
        }))
    
    async def user_status(self, event):
        """Send user online/offline status to WebSocket"""
        # Don't send status to the user themselves
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'user_status',
                'user_id': event['user_id'],
                'status': event['status'],
            }))
    
    # Database operations
    @database_sync_to_async
    def can_user_access_conversation(self):
        """Check if user can access the conversation"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            return conversation.can_user_access(self.user)
        except Conversation.DoesNotExist:
            return False
    
    @database_sync_to_async
    def save_message(self, content, reply_to_id=None):
        """Save message to database"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            
            # Get reply_to message if provided
            reply_to_message = None
            if reply_to_id:
                try:
                    reply_to_message = Message.objects.get(id=reply_to_id, conversation=conversation)
                except Message.DoesNotExist:
                    logger.warning(f"Reply message {reply_to_id} not found")
            
            message = Message.objects.create(
                conversation=conversation,
                sender=self.user,
                content=content,
                reply_to=reply_to_message
            )
            return message
        except Conversation.DoesNotExist:
            logger.error(f"Conversation {self.conversation_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error saving message: {e}", exc_info=True)
            return None
    
    @database_sync_to_async
    def mark_message_as_read(self, message_id):
        """Mark message as read"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            message = Message.objects.get(id=message_id)
            if message.sender != self.user:
                message.mark_as_read()
        except Message.DoesNotExist:
            logger.warning(f"Message {message_id} not found for read receipt")
        except Exception as e:
            logger.error(f"Error marking message as read: {e}", exc_info=True)
    
    @database_sync_to_async
    def get_other_participant(self):
        """Get the other participant in the conversation"""
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            return conversation.participants.exclude(id=self.user.id).first()
        except Conversation.DoesNotExist:
            return None


class NotificationConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time notifications"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope['user']
        
        # Check if user is authenticated
        if not self.user.is_authenticated:
            await self.close()
            return
        
        self.room_group_name = f'notifications_{self.user.id}'
        
        # Join notification group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Receive message from WebSocket"""
        pass  # Notifications are one-way (server to client)
    
    async def notification(self, event):
        """Send notification to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'notification': event['notification']
        }))


class PostUpdateConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time post updates (likes and comments)"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope['user']
        
        # Check if user is authenticated
        if not self.user.is_authenticated:
            await self.close()
            return
        
        # Join a general post updates group
        self.room_group_name = 'post_updates'
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Receive message from WebSocket"""
        pass  # Post updates are one-way (server to client)
    
    async def post_like_update(self, event):
        """Send like update to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'like_update',
            'post_id': event['post_id'],
            'like_count': event['like_count'],
            'user_id': event['user_id'],
            'action': event['action']  # 'like' or 'unlike'
        }))
    
    async def post_comment_update(self, event):
        """Send comment update to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'comment_update',
            'post_id': event['post_id'],
            'comment_count': event['comment_count'],
            'comment': event['comment']
        }))
