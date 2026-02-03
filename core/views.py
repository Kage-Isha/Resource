from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from rest_framework import viewsets, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Exists, OuterRef
from .models import (
    Post, Like, Comment, UserFollowing, 
    Conversation, Message, MessageReadReceipt, Notification
)
from .serializers import (
    PostSerializer, LikeSerializer, CommentSerializer,
    UserFollowingSerializer, ConversationSerializer,
    MessageSerializer, UserSerializer
)

User = get_user_model()




def broadcast_post_update(post, action, user_id):
    """Helper to broadcast post updates via WebSocket without failing the request"""
    import threading
    
    def _do_broadcast():
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            import logging
            logger = logging.getLogger(__name__)
            
            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    'post_updates',
                    {
                        'type': 'post_like_update',
                        'post_id': post.id,
                        'like_count': post.like_count,
                        'user_id': user_id,
                        'action': action
                    }
                )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"WebSocket broadcast failed for {action}: {e}")

    # Run broadcast in a separate thread to avoid blocking the main request
    threading.Thread(target=_do_broadcast, daemon=True).start()



def home_view(request):
    """Home page - redirect to feed if authenticated"""
    if request.user.is_authenticated:
        return redirect('core:feed')
    return render(request, 'core/home.html')


def about_view(request):
    """About page with testimonials"""
    from .models import Testimonial
    
    # Get approved testimonials, featured first
    testimonials = Testimonial.objects.filter(is_approved=True).order_by('-is_featured', 'display_order', '-created_at')[:6]
    
    return render(request, 'core/about.html', {
        'testimonials': testimonials
    })


def contact_view(request):
    """Contact page"""
    from .forms import ContactForm
    from .models import ContactMessage
    
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # Save the contact message to database
            contact_message = ContactMessage.objects.create(
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                subject=form.cleaned_data['subject'],
                message=form.cleaned_data['message'],
                user=request.user if request.user.is_authenticated else None
            )
            
            messages.success(request, 'Thank you for your message! We will get back to you soon.')
            return redirect('core:contact')
    else:
        # Pre-fill form with user data if authenticated
        initial_data = {}
        if request.user.is_authenticated:
            initial_data['name'] = request.user.get_full_name() or request.user.username
            initial_data['email'] = request.user.email
        
        form = ContactForm(initial=initial_data)
    
    return render(request, 'core/contact.html', {'form': form})


def faq_view(request):
    """FAQ page"""
    return render(request, 'core/faq.html')






@login_required
def feed_view(request):
    """Feed page showing posts from followed users"""
    from django.core.paginator import Paginator
    
    following_ids = UserFollowing.objects.filter(
        user=request.user
    ).values_list('following_user_id', flat=True)
    
    # Fix N+1 query problem with annotations
    liked_posts = Like.objects.filter(
        user=request.user,
        post=OuterRef('pk')
    )
    following_users = UserFollowing.objects.filter(
        user=request.user,
        following_user=OuterRef('author')
    )
    # Check if post author also follows current user (mutual followers)
    author_follows_back = UserFollowing.objects.filter(
        user=OuterRef('author'),
        following_user=request.user
    )
    
    posts = Post.objects.filter(
        author_id__in=following_ids
    ).select_related('author').prefetch_related('likes', 'comments').annotate(
        is_liked=Exists(liked_posts),
        is_following=Exists(following_users),
        is_mutual_follower=Exists(author_follows_back)
    ).order_by('-created_at')
    
    # Add pagination
    paginator = Paginator(posts, 20)  # 20 posts per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'core/feed.html', {'page_obj': page_obj, 'posts': page_obj})


@login_required
def explore_view(request):
    """Explore page with all posts and user search"""
    from django.core.paginator import Paginator
    import re
    
    search_query = request.GET.get('search', '').strip()
    search_results = []
    
    if search_query:
        # Sanitize and validate search input
        if len(search_query) > 100:
            search_query = search_query[:100]
        search_query = re.sub(r'[^\w\s@.-]', '', search_query)
        
        # Annotate search results with is_following
        following_subquery = UserFollowing.objects.filter(
            user=request.user,
            following_user=OuterRef('pk')
        )
        
        search_results = User.objects.filter(
            Q(username__icontains=search_query) | 
            Q(first_name__icontains=search_query) | 
            Q(last_name__icontains=search_query)
        ).filter(
            is_staff=False,
            is_superuser=False
        ).exclude(id=request.user.id).annotate(
            is_following=Exists(following_subquery)
        )[:20]  # Limit search results
    
    # Fix N+1 query problem with annotations
    liked_posts = Like.objects.filter(
        user=request.user,
        post=OuterRef('pk')
    )
    following_users = UserFollowing.objects.filter(
        user=request.user,
        following_user=OuterRef('author')
    )
    # Check if post author also follows current user (mutual followers)
    author_follows_back = UserFollowing.objects.filter(
        user=OuterRef('author'),
        following_user=request.user
    )
    
    posts = Post.objects.select_related('author').prefetch_related('likes', 'comments').annotate(
        is_liked=Exists(liked_posts),
        is_following=Exists(following_users),
        is_mutual_follower=Exists(author_follows_back)
    ).order_by('-created_at')
    
    # Add pagination
    paginator = Paginator(posts, 20)  # 20 posts per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get unread notifications count
    unread_notifications_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    
    return render(request, 'core/explore.html', {
        'page_obj': page_obj,
        'posts': page_obj,
        'search_query': search_query,
        'search_results': search_results,
        'unread_notifications_count': unread_notifications_count,
    })


@login_required
def profile_view(request, username):
    """User profile page"""
    from django.core.paginator import Paginator
    
    profile_user = get_object_or_404(User, username=username)
    
    # Fix N+1 query problem with annotations
    liked_posts = Like.objects.filter(
        user=request.user,
        post=OuterRef('pk')
    )
    
    following_users = UserFollowing.objects.filter(
        user=request.user,
        following_user=OuterRef('author')
    )
    
    posts = Post.objects.filter(
        author=profile_user
    ).select_related('author').prefetch_related('likes', 'comments').annotate(
        is_liked=Exists(liked_posts),
        is_following=Exists(following_users)
    ).order_by('-created_at')
    
    # Add pagination
    paginator = Paginator(posts, 20)  # 20 posts per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    is_following = UserFollowing.is_following(request.user, profile_user) if profile_user != request.user else False
    is_mutual = UserFollowing.are_mutual_followers(request.user, profile_user) if profile_user != request.user else False
    
    context = {
        'profile_user': profile_user,
        'page_obj': page_obj,
        'posts': page_obj,
        'posts_count': posts.count(),
        'followers_count': profile_user.followers.count(),
        'following_count': profile_user.following.count(),
        'is_following': is_following,
        'is_mutual': is_mutual,
    }
    return render(request, 'core/profile.html', context)


@login_required
def create_post_view(request):
    """Create a new post"""
    from django.utils.html import escape
    import logging
    logger = logging.getLogger(__name__)
    
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        media_file = request.FILES.get('media_file')
        
        # Input validation
        MAX_CONTENT_LENGTH = 5000
        MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
        
        if not content and not media_file:
            return redirect('core:feed')
        
        # Validate content length
        if content and len(content) > MAX_CONTENT_LENGTH:
            return redirect('core:feed')
        
        # Validate file size
        if media_file and media_file.size > MAX_FILE_SIZE:
            return redirect('core:feed')
        
        # Sanitize content
        content = escape(content)
        
        # Determine media type
        media_type = None
        if media_file:
            if media_file.content_type.startswith('image/'):
                media_type = 'image'
            elif media_file.content_type.startswith('video/'):
                media_type = 'video'
        
        post = Post.objects.create(
            author=request.user,
            content=content,
            media_file=media_file,
            media_type=media_type
        )
        
        
        return redirect('core:feed')
    
    return redirect('core:feed')


@login_required
def delete_post_view(request, slug):
    """Delete a post"""
    post = get_object_or_404(Post, slug=slug, author=request.user)
    
    if request.method == 'POST':
        post.delete()
        
    
    return redirect('core:feed')


@login_required
def like_post_view(request, slug):
    """Like a post (Optimized)"""
    post = get_object_or_404(Post, slug=slug)
    
    if request.method == 'POST':
        # Single DB call to ensure like exists - model handles atomic increment
        like, created = Like.objects.get_or_create(user=request.user, post=post)
        
        if created:
            # Refresh ONLY if newly created to get updated count from DB
            post.refresh_from_db(fields=['like_count'])
            # Broadcast update via WebSocket
            broadcast_post_update(post, 'like', request.user.id)
        
        # Return JSON response for AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({
                'status': 'success',
                'like_count': post.like_count,
                'liked': True
            })
    
    return redirect(request.META.get('HTTP_REFERER', 'core:feed'))


@login_required
def unlike_post_view(request, slug):
    """Unlike a post (Optimized)"""
    post = get_object_or_404(Post, slug=slug)
    
    if request.method == 'POST':
        # Delete the like - model handles atomic decrement
        deleted_count, _ = Like.objects.filter(user=request.user, post=post).delete()
        
        if deleted_count > 0:
            # Refresh to get updated count from DB
            post.refresh_from_db(fields=['like_count'])
            # Broadcast update via WebSocket
            broadcast_post_update(post, 'unlike', request.user.id)
        
        # Return JSON response for AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({
                'status': 'success',
                'like_count': post.like_count,
                'liked': False
            })
    
    return redirect(request.META.get('HTTP_REFERER', 'core:feed'))


@login_required
def create_comment_view(request, slug):
    """Create a comment or reply on a post"""
    import random
    post = get_object_or_404(Post, slug=slug)
    
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        parent_id = request.POST.get('parent_id', None)
        
        if content:
            # Validate parent_id belongs to the same post (prevent cross-post replies)
            validated_parent_id = None
            if parent_id:
                try:
                    parent_comment = Comment.objects.get(id=parent_id, post=post)
                    validated_parent_id = parent_comment.id
                except Comment.DoesNotExist:
                    # Invalid parent_id - silently ignore and create as top-level comment
                    pass
            
            # Create comment or reply
            comment = Comment.objects.create(
                author=request.user,
                post=post,
                content=content,
                parent_id=validated_parent_id
            )
            
            # Broadcast comment update via WebSocket
            try:
                from channels.layers import get_channel_layer
                from asgiref.sync import async_to_sync
                import logging
                logger = logging.getLogger(__name__)
                
                channel_layer = get_channel_layer()
                if channel_layer:
                    async_to_sync(channel_layer.group_send)(
                        'post_updates',
                        {
                            'type': 'post_comment_update',
                            'post_id': post.id,
                            'comment_count': post.comment_count,
                            'comment': {
                                'id': comment.id,
                                'content': comment.content,
                                'author_username': comment.author.username,
                                'author_id': comment.author.id,
                                'created_at': comment.created_at.isoformat(),
                                'parent_id': parent_id,
                            }
                        }
                    )
            except Exception as e:
                logger.error(f"WebSocket broadcast failed for comment: {e}")
                # Continue - don't fail the request
            
            # Create notifications
            from .models import Notification
            
            if parent_id:
                # This is a reply - notify the parent comment author
                try:
                    parent_comment = Comment.objects.get(id=parent_id)
                    if request.user != parent_comment.author:
                        Notification.objects.create(
                            recipient=parent_comment.author,
                            sender=request.user,
                            notification_type='reply',
                            message=f'{request.user.username} replied to your comment',
                            post=post,
                            comment=comment
                        )
                except Comment.DoesNotExist:
                    pass
            else:
                # This is a top-level comment - notify post author
                if request.user != post.author:
                    Notification.objects.create(
                        recipient=post.author,
                        sender=request.user,
                        notification_type='comment',
                        message=f'{request.user.username} commented on your post',
                        post=post,
                        comment=comment
                    )
            
            # Return JSON response for AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
                return JsonResponse({
                    'status': 'success',
                    'comment_count': post.comment_count,
                    'comment': {
                        'id': comment.id,
                        'content': comment.content,
                        'author_username': comment.author.username,
                        'author_id': comment.author.id,
                        'created_at': comment.created_at.isoformat(),
                        'parent_id': parent_id,
                    }
                })
    
    return redirect(request.META.get('HTTP_REFERER', 'core:feed'))


@login_required
def delete_comment_view(request, comment_id):
    """Delete a comment"""
    comment = get_object_or_404(Comment, id=comment_id, author=request.user)
    
    if request.method == 'POST':
        comment.delete()
        
    
    return redirect(request.META.get('HTTP_REFERER', 'core:feed'))


@login_required
def follow_user_view(request, username):
    """Follow a user"""
    user_to_follow = get_object_or_404(User, username=username)
    
    if request.method == 'POST' and user_to_follow != request.user:
        following, created = UserFollowing.objects.get_or_create(
            user=request.user,
            following_user=user_to_follow
        )
        
        # Create notification for the followed user (only for follows, not messages)
        if created:
            from .models import Notification
            # Delete any existing unread follow notifications from this user to prevent duplicates
            Notification.objects.filter(
                recipient=user_to_follow,
                sender=request.user,
                notification_type='follow',
                is_read=False
            ).delete()
            
            # Create new notification
            Notification.objects.create(
                recipient=user_to_follow,
                sender=request.user,
                notification_type='follow',
                message=f'{request.user.username} started following you'
            )
        
        # Return JSON for AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({
                'status': 'success',
                'message': f'You are now following {username}!',
                'following': True
            })
        
        
    
    # Redirect back to the previous page or profile
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('core:profile', username=username)


@login_required
def unfollow_user_view(request, username):
    """Unfollow a user"""
    user_to_unfollow = get_object_or_404(User, username=username)
    
    if request.method == 'POST':
        UserFollowing.objects.filter(
            user=request.user,
            following_user=user_to_unfollow
        ).delete()
        
        # Return JSON for AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({
                'status': 'success',
                'message': f'You unfollowed {username}!',
                'following': False
            })
        
        
    
    # Redirect back to the previous page or profile
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('core:profile', username=username)


@login_required
def notifications_view(request):
    """View all notifications for the current user with pagination"""
    page = int(request.GET.get('page', 1))
    per_page = 6
    
    all_notifications = Notification.objects.filter(
        recipient=request.user
    ).select_related('sender', 'post', 'comment').order_by('-created_at')
    
    # Deduplicate follow notifications - keep only the most recent from each sender
    seen_follows = set()
    notifications = []
    
    for notification in all_notifications:
        if notification.notification_type == 'follow' and notification.sender:
            # Create a unique key for this follow notification
            follow_key = (notification.sender.id, notification.notification_type)
            
            if follow_key not in seen_follows:
                seen_follows.add(follow_key)
                notifications.append(notification)
        else:
            # Include all non-follow notifications
            notifications.append(notification)
    
    # Calculate pagination
    total_notifications = len(notifications)
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    paginated_notifications = notifications[start_index:end_index]
    
    has_more = end_index < total_notifications
    
    # Check if user is following back the sender for follow notifications
    for notification in paginated_notifications:
        if notification.notification_type == 'follow' and notification.sender:
            notification.is_following_back = UserFollowing.objects.filter(
                user=request.user,
                following_user=notification.sender
            ).exists()
    
    # Mark all as read when viewing
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    
    # AJAX request for load more
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        from django.template.loader import render_to_string
        html = render_to_string('core/partials/notification_items.html', {
            'notifications': paginated_notifications,
            'request': request
        })
        return JsonResponse({
            'html': html,
            'has_more': has_more,
            'next_page': page + 1
        })
    
    return render(request, 'core/notifications.html', {
        'notifications': paginated_notifications,
        'has_more': has_more,
        'current_page': page
    })


@login_required
def mark_notification_read(request, notification_id):
    """Mark a single notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.mark_as_read()
    return JsonResponse({'status': 'success'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_unread_notifications_count(request):
    """Get count of unread notifications"""
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return Response({'count': count})


@login_required
def followers_list_view(request, username):
    """View list of followers for a user"""
    profile_user = get_object_or_404(User, username=username)
    
    # Get all followers
    followers = UserFollowing.objects.filter(
        following_user=profile_user
    ).select_related('user').order_by('-created_at')
    
    # Check if current user is following each follower
    for follower in followers:
        follower.is_following = UserFollowing.objects.filter(
            user=request.user,
            following_user=follower.user
        ).exists()
    
    return render(request, 'core/followers_list.html', {
        'profile_user': profile_user,
        'followers': followers,
        'is_followers': True
    })


@login_required
def following_list_view(request, username):
    """View list of users being followed"""
    profile_user = get_object_or_404(User, username=username)
    
    # Get all following
    following = UserFollowing.objects.filter(
        user=profile_user
    ).select_related('following_user').order_by('-created_at')
    
    # Check if current user is following each user
    for follow in following:
        follow.is_following = UserFollowing.objects.filter(
            user=request.user,
            following_user=follow.following_user
        ).exists()
    
    return render(request, 'core/following_list.html', {
        'profile_user': profile_user,
        'following': following,
        'is_followers': False
    })


@login_required
def chat_view(request):
    """Chat page showing all conversations and mutual followers"""
    from .material_models import MaterialRequest
    import logging
    logger = logging.getLogger(__name__)
    
    # Get all conversations for the user
    all_conversations = Conversation.objects.filter(
        participants=request.user
    ).prefetch_related('participants', 'last_message').order_by('-updated_at')
    
    # Filter out temporary material request conversations
    # Only show conversations that are NOT associated with material requests
    material_request_conversation_ids = set(MaterialRequest.objects.filter(
        conversation__isnull=False
    ).values_list('conversation_id', flat=True))
    
    # Exclude material request conversations and set other_participant for all
    # Also deduplicate conversations - only keep the most recent one per user pair
    conversations = []
    seen_user_pairs = set()
    
    for conv in all_conversations:
        if conv.id not in material_request_conversation_ids:
            # Always set other_participant (even if None) to avoid template errors
            try:
                conv.other_participant = conv.participants.exclude(id=request.user.id).first()
            except Exception as e:
                logger.error(f"Conv {conv.id}: Error setting other_participant: {e}")
                conv.other_participant = None
            
            # Create a unique identifier for this user pair (sorted to avoid duplicates)
            if conv.other_participant:
                user_pair = tuple(sorted([request.user.id, conv.other_participant.id]))
                
                # Only add if we haven't seen this user pair before
                if user_pair not in seen_user_pairs:
                    seen_user_pairs.add(user_pair)
                    conversations.append(conv)
            else:
                conversations.append(conv)
    
    # Filter out conversations with non-mutual followers
    from .redis_utils import redis_client
    
    valid_conversations = []
    for conv in conversations:
        try:
            # Skip conversations where other participant doesn't exist (deleted user)
            if not conv.other_participant:
                continue
            
            # Skip conversations where other participant is inactive/deleted
            if not conv.other_participant.is_active:
                continue
            
            # Only show conversations with mutual followers
            if UserFollowing.are_mutual_followers(request.user, conv.other_participant):
                # Decrypt last message content for display
                if conv.last_message:
                    try:
                        conv.last_message.decrypted_content = conv.last_message.get_content()
                    except Exception:
                        conv.last_message.decrypted_content = "Message unavailable"
                
                # Check if other participant is online
                conv.is_other_online = redis_client.is_user_online(conv.other_participant.id)
                
                valid_conversations.append(conv)
        except Exception as e:
            logger.warning(f"Error processing conversation {conv.id}: {e}")
            continue
    
    conversations = valid_conversations
    
    # Get mutual followers (users who follow each other)
    # Users that the current user follows
    following_ids = UserFollowing.objects.filter(user=request.user).values_list('following_user_id', flat=True)
    
    # Users who follow the current user AND are followed by the current user (mutual)
    mutual_followers = User.objects.filter(
        id__in=following_ids,
        following__following_user=request.user
    ).exclude(id=request.user.id).distinct()
    
    # Check if REGULAR (non-material-request) conversation exists with each mutual follower
    conversation_user_ids = set()
    for conv in conversations:
        if conv.other_participant:
            conversation_user_ids.add(conv.other_participant.id)
    
    # Filter out users who already have REGULAR conversations
    # (Material request conversations don't count)
    available_mutual_followers = []
    for user in mutual_followers:
        if user.id not in conversation_user_ids:
            # Check if user is online
            user.is_online = redis_client.is_user_online(user.id)
            available_mutual_followers.append(user)
    
    return render(request, 'core/chat.html', {
        'conversations': conversations,
        'mutual_followers': available_mutual_followers
    })


@login_required
def chat_conversation_view(request, conversation_id):
    """Chat page for a specific conversation"""
    from .material_models import MaterialRequest
    import logging
    logger = logging.getLogger(__name__)
    
    # Handle new conversation creation
    if conversation_id == 0:
        username = request.GET.get('username')
        if username:
            other_user = get_object_or_404(User, username=username)
            # Check if they are mutual followers
            if UserFollowing.are_mutual_followers(request.user, other_user):
                conversation, created = Conversation.get_or_create_conversation(request.user, other_user)
                if conversation:
                    return redirect('core:chat_conversation', conversation_id=conversation.id)
            
            return redirect('core:chat')
    
    conversation = get_object_or_404(Conversation.objects.prefetch_related('participants'), id=conversation_id)
    
    # Check if this is a temporary material request conversation
    is_material_request_chat = MaterialRequest.objects.filter(conversation=conversation).exists()
    if is_material_request_chat:
        
        return redirect('core:chat')
    
    if not conversation.can_user_access(request.user):
        
        return redirect('core:chat')
    
    # Check if users are still mutual followers
    other_participant = conversation.participants.exclude(id=request.user.id).first()
    
    # Debug logging
    logger.info(f"Conversation {conversation_id}: other_participant = {other_participant}")
    logger.info(f"Conversation participants count: {conversation.participants.count()}")
    
    # Redirect if other participant doesn't exist (deleted user) or not mutual followers
    if not other_participant:
        return redirect('core:chat')
    
    # Redirect if other participant is inactive/deleted
    if not other_participant.is_active:
        return redirect('core:chat')
    
    if not UserFollowing.are_mutual_followers(request.user, other_participant):
        return redirect('core:chat')
    
    # Set other_participant on the selected conversation for template access
    conversation.other_participant = other_participant
    
    # Get all conversations excluding material request chats
    material_request_conversation_ids = MaterialRequest.objects.filter(
        conversation__isnull=False
    ).values_list('conversation_id', flat=True)
    
    conversations = Conversation.objects.filter(
        participants=request.user
    ).exclude(id__in=material_request_conversation_ids).prefetch_related('participants', 'last_message').order_by('-updated_at')
    
    # Add other_participant to each conversation and filter out non-mutual followers
    valid_conversations = []
    for conv in conversations:
        try:
            conv.other_participant = conv.participants.exclude(id=request.user.id).first()
            # Only show conversations with mutual followers and active users
            if (conv.other_participant and 
                conv.other_participant.is_active and 
                UserFollowing.are_mutual_followers(request.user, conv.other_participant)):
                # Decrypt last message content for display in sidebar
                if conv.last_message:
                    conv.last_message.decrypted_content = conv.last_message.get_content()
                valid_conversations.append(conv)
        except Exception as e:
            logger.warning(f"Error processing conversation {conv.id} in detail view: {e}")
            continue
    
    conversations = valid_conversations
    
    # Get mutual followers for sidebar
    following_ids = UserFollowing.objects.filter(user=request.user).values_list('following_user_id', flat=True)
    mutual_followers = User.objects.filter(
        id__in=following_ids,
        following__following_user=request.user
    ).exclude(id=request.user.id).distinct()
    
    conversation_user_ids = set()
    for conv in conversations:
        if conv.other_participant:
            conversation_user_ids.add(conv.other_participant.id)
    
    available_mutual_followers = [user for user in mutual_followers if user.id not in conversation_user_ids]
    
    # Get messages for selected conversation
    messages_list = Message.objects.filter(
        conversation=conversation
    ).select_related('sender', 'reply_to__sender').order_by('created_at')
    
    # Decrypt message content for template rendering
    for message in messages_list:
        message.decrypted_content = message.get_content()
        if message.reply_to:
            message.reply_to.decrypted_content = message.reply_to.get_content()
    
    # Mark messages as read
    Message.objects.filter(
        conversation=conversation,
        is_read=False
    ).exclude(sender=request.user).update(is_read=True)
    
    context = {
        'conversations': conversations,
        'selected_conversation': conversation,
        'messages': messages_list,
        'mutual_followers': available_mutual_followers,
    }
    
    return render(request, 'core/chat.html', context)


@login_required
def send_message_http(request, conversation_id):
    """HTTP endpoint to send a message"""
    if request.method == 'POST':
        try:
            conversation = get_object_or_404(Conversation, id=conversation_id)
            
            if not conversation.can_user_access(request.user):
                return JsonResponse({'status': 'error', 'message': 'Access denied'}, status=403)
            
            # Check if there's a file upload
            media_file = request.FILES.get('media_file')
            reply_to_id = request.POST.get('reply_to_id') or request.POST.get('reply_to')
            
            # Get reply_to message if provided
            reply_to_message = None
            if reply_to_id:
                try:
                    reply_to_message = Message.objects.get(id=reply_to_id, conversation=conversation)
                except Message.DoesNotExist:
                    pass
            
            if media_file:
                # Handle file upload (FormData)
                content = request.POST.get('content', '').strip()
                
                message = Message.objects.create(
                    conversation=conversation,
                    sender=request.user,
                    content=content or '',
                    media_file=media_file,
                    reply_to=reply_to_message
                )
            else:
                # Handle JSON (text-only message)
                import json
                try:
                    data = json.loads(request.body)
                    content = data.get('content', '').strip()
                    if not reply_to_id:
                        reply_to_id = data.get('reply_to_id') or data.get('reply_to')
                        if reply_to_id:
                            try:
                                reply_to_message = Message.objects.get(id=reply_to_id, conversation=conversation)
                            except Message.DoesNotExist:
                                pass
                except:
                    # Fallback to POST data
                    content = request.POST.get('content', '').strip()
                
                if not content:
                    return JsonResponse({'status': 'error', 'message': 'Message cannot be empty'}, status=400)
                
                message = Message.objects.create(
                    conversation=conversation,
                    sender=request.user,
                    content=content,
                    reply_to=reply_to_message
                )
            
            return JsonResponse({
                'status': 'success',
                'message': {
                    'id': message.id,
                    'content': message.get_content(),  # Decrypt message content
                    'sender_id': message.sender.id,
                    'sender_name': message.sender.username,
                    'media_file': message.media_file.url if message.media_file else None,
                    'created_at': message.created_at.isoformat(),
                    'reply_to': {
                        'id': message.reply_to.id,
                        'content': message.reply_to.get_content(),  # Decrypt reply content
                        'sender_name': message.reply_to.sender.username,
                        'media_file': message.reply_to.media_file.url if message.reply_to.media_file else None,
                    } if message.reply_to else None,
                }
            })
        except Exception as e:
            import traceback
            traceback.print_exc()
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)


# ============= Follow System Views =============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def follow_user(request, username):
    """Follow a user"""
    try:
        user_to_follow = User.objects.get(username=username)
        
        if user_to_follow == request.user:
            return Response(
                {'error': 'You cannot follow yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if already following
        if UserFollowing.is_following(request.user, user_to_follow):
            return Response(
                {'error': 'You are already following this user'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create follow relationship
        UserFollowing.objects.create(
            user=request.user,
            following_user=user_to_follow
        )
        
        # Create notification for the followed user
        Notification.objects.filter(
            recipient=user_to_follow,
            sender=request.user,
            notification_type='follow',
            is_read=False
        ).delete()
        
        Notification.objects.create(
            recipient=user_to_follow,
            sender=request.user,
            notification_type='follow',
            message=f'{request.user.username} started following you'
        )
        
        # Check if mutual follow
        is_mutual = UserFollowing.are_mutual_followers(request.user, user_to_follow)
        
        return Response({
            'success': True,
            'following': True,
            'is_mutual': is_mutual,
            'followers_count': user_to_follow.followers.count(),
            'message': 'Successfully followed user' + (' - You can now chat!' if is_mutual else '')
        }, status=status.HTTP_201_CREATED)
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def unfollow_user(request, username):
    """Unfollow a user"""
    try:
        user_to_unfollow = User.objects.get(username=username)
        
        follow = UserFollowing.objects.filter(
            user=request.user,
            following_user=user_to_unfollow
        ).first()
        
        if not follow:
            return Response(
                {'error': 'You are not following this user'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        follow.delete()
        
        return Response({
            'success': True,
            'following': False,
            'followers_count': user_to_unfollow.followers.count(),
            'message': 'Successfully unfollowed user'
        }, status=status.HTTP_200_OK)
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_following_status(request, username):
    """Check if current user is following another user"""
    try:
        target_user = User.objects.get(username=username)
        
        is_following = UserFollowing.is_following(request.user, target_user)
        is_mutual = UserFollowing.are_mutual_followers(request.user, target_user)
        
        return Response({
            'following': is_following,
            'is_mutual': is_mutual,
            'can_chat': is_mutual,
            'followers_count': target_user.followers.count(),
            'following_count': target_user.following.count()
        })
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_followers(request, username):
    """Get list of followers for a user"""
    try:
        user = User.objects.get(username=username)
        followers = UserFollowing.objects.filter(following_user=user).select_related('user')
        
        serializer = UserFollowingSerializer(followers, many=True, context={'request': request})
        
        return Response({
            'count': followers.count(),
            'followers': serializer.data
        })
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_following(request, username):
    """Get list of users that a user is following"""
    try:
        user = User.objects.get(username=username)
        following = UserFollowing.objects.filter(user=user).select_related('following_user')
        
        serializer = UserFollowingSerializer(following, many=True, context={'request': request})
        
        return Response({
            'count': following.count(),
            'following': serializer.data
        })
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_mutual_followers(request):
    """Get list of mutual followers (users you can chat with)"""
    # Get users where both follow each other
    following_ids = UserFollowing.objects.filter(
        user=request.user
    ).values_list('following_user_id', flat=True)
    
    mutual_followers = User.objects.filter(
        id__in=following_ids,
        following__following_user=request.user
    ).distinct()
    
    serializer = UserSerializer(mutual_followers, many=True, context={'request': request})
    
    return Response({
        'count': mutual_followers.count(),
        'mutual_followers': serializer.data
    })


# ============= Chat System Views =============

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_conversations(request):
    """Get all conversations for the current user"""
    from .material_models import MaterialRequest
    
    # Get all conversations excluding ACTIVE temporary material request chats
    active_material_request_conversation_ids = MaterialRequest.objects.filter(
        conversation__isnull=False,
        chat_active=True  # Only exclude active temporary chats
    ).values_list('conversation_id', flat=True)
    
    all_conversations = Conversation.objects.filter(
        participants=request.user
    ).exclude(id__in=active_material_request_conversation_ids).prefetch_related('participants', 'last_message')
    
    # Filter out conversations with deleted users
    valid_conversations = []
    for conv in all_conversations:
        other_user = conv.get_other_participant(request.user)
        # Only include conversations where other participant exists and users are mutual followers
        if other_user and UserFollowing.are_mutual_followers(request.user, other_user):
            valid_conversations.append(conv)
    
    serializer = ConversationSerializer(
        valid_conversations, 
        many=True, 
        context={'request': request}
    )
    
    return Response({
        'count': len(valid_conversations),
        'conversations': serializer.data
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_or_get_conversation(request, username):
    """Create or get a conversation with another user"""
    try:
        other_user = User.objects.get(username=username)
        
        if other_user == request.user:
            return Response(
                {'error': 'You cannot chat with yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if users are mutual followers
        if not UserFollowing.are_mutual_followers(request.user, other_user):
            return Response(
                {'error': 'You can only chat with mutual followers'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get or create conversation
        conversation, created = Conversation.get_or_create_conversation(
            request.user, other_user
        )
        
        if conversation is None:
            return Response(
                {'error': 'Cannot create conversation'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = ConversationSerializer(conversation, context={'request': request})
        
        return Response({
            'conversation': serializer.data,
            'created': created
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_conversation_messages(request, conversation_id):
    """Get all messages in a conversation"""
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Check if user can access this conversation
        if not conversation.can_user_access(request.user):
            return Response(
                {'error': 'You do not have access to this conversation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get all messages with reply_to relationship
        messages_list = Message.objects.filter(
            conversation=conversation
        ).select_related('sender', 'reply_to__sender').order_by('created_at')
        
        # Return enhanced JSON format with sender name and is_own flag
        messages_data = [{
            'id': msg.id,
            'content': msg.get_content(),  # Decrypt message content
            'sender_id': msg.sender.id,
            'sender_name': msg.sender.username,
            'is_own': msg.sender.id == request.user.id,
            'created_at': msg.created_at.strftime('%b %d, %I:%M %p'),
            'is_read': msg.is_read,
            'media_file': msg.media_file.url if msg.media_file else None,
            'reply_to': {
                'id': msg.reply_to.id,
                'content': msg.reply_to.get_content(),  # Decrypt reply content
                'sender_name': msg.reply_to.sender.username,
                'media_file': msg.reply_to.media_file.url if msg.reply_to.media_file else None,
            } if msg.reply_to else None,
        } for msg in messages_list]
        
        return Response({
            'messages': messages_data
        })
        
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_message(request, conversation_id):
    """Send a message in a conversation"""
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Check if user can access this conversation
        if not conversation.can_user_access(request.user):
            return Response(
                {'error': 'You do not have access to this conversation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        content = request.data.get('content', '').strip()
        
        if not content:
            return Response(
                {'error': 'Message content cannot be empty'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create message
        message = Message.objects.create(
            conversation=conversation,
            sender=request.user,
            content=content
        )
        
        serializer = MessageSerializer(message, context={'request': request})
        
        return Response({
            'success': True,
            'message': serializer.data
        }, status=status.HTTP_201_CREATED)
        
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def mark_messages_as_read(request, conversation_id):
    """Mark all messages in a conversation as read"""
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Check if user can access this conversation
        if not conversation.can_user_access(request.user):
            return Response(
                {'error': 'You do not have access to this conversation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Mark all unread messages as read
        unread_messages = Message.objects.filter(
            conversation=conversation,
            is_read=False
        ).exclude(sender=request.user)
        
        count = unread_messages.count()
        
        for message in unread_messages:
            message.mark_as_read()
        
        return Response({
            'success': True,
            'marked_as_read': count
        })
        
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_unread_count(request):
    """Get count of unread messages for the current user"""
    unread_count = Message.objects.filter(
        conversation__participants=request.user,
        is_read=False
    ).exclude(sender=request.user).count()
    
    return Response({
        'unread_count': unread_count
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_post_stats(request):
    """Get like and comment counts for multiple posts"""
    post_ids = request.GET.get('ids', '').split(',')
    post_ids = [int(pid) for pid in post_ids if pid.strip().isdigit()]
    
    if not post_ids:
        return Response({'posts': []})
    
    posts = Post.objects.filter(id__in=post_ids).annotate(
        like_count_db=Count('likes', distinct=True),
        comment_count_db=Count('comments', distinct=True)
    ).values('id', 'like_count_db', 'comment_count_db')
    
    result = [{
        'id': post['id'],
        'like_count': post['like_count_db'],
        'comment_count': post['comment_count_db']
    } for post in posts]
    
    return Response({'posts': result})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_suggestions(request):
    """Get user search suggestions for autocomplete - search by username only (exclude admins)"""
    query = request.GET.get('q', '').strip().lower()
    
    if len(query) < 1:
        return Response({'users': []})
    
    # Search users by username only (case-insensitive, starts with query)
    # Exclude current user, staff admins, and superadmins
    users = User.objects.filter(
        username__istartswith=query,
        is_staff=False,
        is_superuser=False
    ).exclude(id=request.user.id).order_by('username')[:10]
    
    result = [{
        'id': user.id,
        'username': user.username,
        'full_name': user.get_full_name() or user.username,
        'initials': user.get_initials(),
        'profile_picture': user.profile_picture.url if user.profile_picture else None,
    } for user in users]
    
    return Response({'users': result})


# ============= Post Views =============

class PostViewSet(viewsets.ModelViewSet):
    """ViewSet for Post CRUD operations"""
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'slug'
    
    def get_queryset(self):
        queryset = Post.objects.select_related('author').prefetch_related('likes')
        
        # Filter by author
        author = self.request.query_params.get('author')
        if author:
            queryset = queryset.filter(author__username=author)
        
        # Filter by following (feed)
        if self.request.query_params.get('feed') == 'true':
            following_ids = UserFollowing.objects.filter(
                user=self.request.user
            ).values_list('following_user_id', flat=True)
            queryset = queryset.filter(author_id__in=following_ids)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
    
    @action(detail=True, methods=['post'])
    def like(self, request, slug=None):
        """Like a post"""
        post = self.get_object()
        
        # Check if already liked
        if Like.objects.filter(user=request.user, post=post).exists():
            return Response(
                {'error': 'You have already liked this post'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        Like.objects.create(user=request.user, post=post)
        
        # Refresh to get updated count from signal
        post.refresh_from_db(fields=['like_count'])
        
        # Broadcast update
        broadcast_post_update(post, 'like', request.user.id)
        
        return Response({
            'liked': True,
            'like_count': post.like_count
        })
    
    @action(detail=True, methods=['delete'])
    def unlike(self, request, slug=None):
        """Unlike a post"""
        post = self.get_object()
        
        like = Like.objects.filter(user=request.user, post=post).first()
        if like:
            like.delete()
            # Refresh to get updated count from signal
            post.refresh_from_db(fields=['like_count'])
            # Broadcast update
            broadcast_post_update(post, 'unlike', request.user.id)
        
        return Response({
            'liked': False,
            'like_count': post.like_count
        })


class CommentViewSet(viewsets.ModelViewSet):
    """ViewSet for Comment CRUD operations"""
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Comment.objects.select_related('author', 'post')
        
        # Filter by post
        post_slug = self.request.query_params.get('post')
        if post_slug:
            queryset = queryset.filter(post__slug=post_slug)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
