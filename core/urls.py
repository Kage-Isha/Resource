from django.urls import path, include
from django.shortcuts import render
from rest_framework.routers import DefaultRouter
from . import views
from . import material_views
from . import redis_views
from . import report_views

app_name = 'core'

# REST API Router
router = DefaultRouter()
router.register(r'posts', views.PostViewSet, basename='post')
router.register(r'comments', views.CommentViewSet, basename='comment')
router.register(r'materials', material_views.StudyMaterialViewSet, basename='material')
router.register(r'reports', report_views.ReportViewSet, basename='report')
router.register(r'report-statistics', report_views.UserReportStatisticsViewSet, basename='report-statistics')

# Admin API Router
from . import admin_report_views
admin_router = DefaultRouter()
admin_router.register(r'admin/reports', admin_report_views.AdminReportViewSet, basename='admin-report')

urlpatterns = [
    # Template-based pages
    path('', views.home_view, name='home'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
    path('feed/', views.feed_view, name='feed'),
    path('explore/', views.explore_view, name='explore'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('chat/', views.chat_view, name='chat'),
    path('chat/<int:conversation_id>/', views.chat_conversation_view, name='chat_conversation'),
    path('test-auth/', lambda request: render(request, 'test_auth.html'), name='test_auth'),
    
    # Post actions
    path('posts/create/', views.create_post_view, name='create_post'),
    path('posts/<slug:slug>/delete/', views.delete_post_view, name='delete_post'),
    path('posts/<slug:slug>/like/', views.like_post_view, name='like_post'),
    path('posts/<slug:slug>/unlike/', views.unlike_post_view, name='unlike_post'),
    path('posts/<slug:slug>/comment/', views.create_comment_view, name='create_comment'),
    path('comments/<int:comment_id>/delete/', views.delete_comment_view, name='delete_comment'),
    
    # Follow actions
    path('users/<str:username>/follow/', views.follow_user_view, name='follow_user'),
    path('users/<str:username>/unfollow/', views.unfollow_user_view, name='unfollow_user'),
    
    # Notification actions
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/unread-count/', views.get_unread_notifications_count, name='unread_notifications_count'),
    
    # Followers/Following lists
    path('users/<str:username>/followers/', views.followers_list_view, name='followers_list'),
    path('users/<str:username>/following/', views.following_list_view, name='following_list'),
    
    # API endpoints - ALL specific paths MUST come before router and username patterns
    path('api/posts/stats/', views.get_post_stats, name='get_post_stats'),
    path('api/search-suggestions/', views.search_suggestions, name='search_suggestions'),
    path('api/users/mutual-followers/', views.get_mutual_followers, name='get_mutual_followers'),
    path('api/users/donation-stats/', material_views.get_user_donation_stats, name='my_donation_stats'),
    
    # DRF Router - comes after specific paths
    path('api/', include(router.urls)),
    path('api/', include(admin_router.urls)),
    
    # Follow system endpoints - username patterns come last
    path('api/users/<str:username>/follow/', views.follow_user, name='api_follow_user'),
    path('api/users/<str:username>/unfollow/', views.unfollow_user, name='api_unfollow_user'),
    path('api/users/<str:username>/following-status/', views.check_following_status, name='check_following_status'),
    path('api/users/<str:username>/followers/', views.get_followers, name='api_get_followers'),
    path('api/users/<str:username>/following/', views.get_following, name='api_get_following'),
    
    # Chat system endpoints
    path('api/conversations/', views.get_conversations, name='get_conversations'),
    path('api/conversations/<str:username>/create/', views.create_or_get_conversation, name='create_conversation'),
    path('api/conversations/<int:conversation_id>/messages/', views.get_conversation_messages, name='get_messages'),
    path('api/conversations/<int:conversation_id>/send/', views.send_message, name='send_message'),
    path('conversations/<int:conversation_id>/send/', views.send_message_http, name='send_message_http'),
    path('api/conversations/<int:conversation_id>/mark-read/', views.mark_messages_as_read, name='mark_read'),
    path('api/messages/unread-count/', views.get_unread_count, name='unread_count'),
    
    # Redis-based chat features
    path('api/redis/status/', redis_views.redis_status, name='redis_status'),
    path('api/redis/online-users/', redis_views.online_users, name='online_users'),
    path('api/redis/unread-messages/', redis_views.unread_messages, name='redis_unread_messages'),
    path('api/redis/conversations/<int:conversation_id>/mark-read/', redis_views.mark_conversation_read, name='redis_mark_read'),
    path('api/redis/conversations/<int:conversation_id>/typing/', redis_views.typing_users, name='typing_users'),
    path('api/redis/conversations/<int:conversation_id>/cached-messages/', redis_views.cached_messages, name='cached_messages'),
    path('api/redis/heartbeat/', redis_views.heartbeat, name='heartbeat'),
    path('api/users/online-status/', redis_views.online_status, name='online_status'),
    
    # Material sharing system endpoints
    path('api/materials/search/', material_views.search_materials, name='search_materials'),
    path('api/materials/<int:material_id>/request/', material_views.request_material, name='request_material'),
    path('api/materials/<int:material_id>/requests/', material_views.get_material_requests, name='get_material_requests'),
    path('api/materials/<int:material_id>/download/', material_views.download_pdf, name='download_pdf'),
    path('api/materials/<int:material_id>/stats/', material_views.get_download_stats, name='download_stats'),
    
    # Material request management
    path('api/requests/<int:request_id>/approve/', material_views.approve_request, name='approve_request'),
    path('api/requests/<int:request_id>/reject/', material_views.reject_request, name='reject_request'),
    path('api/requests/<int:request_id>/complete/', material_views.complete_request, name='complete_request'),
    path('api/requests/my-requests/', material_views.my_requests, name='my_requests'),
    
    # Feedback system
    path('api/requests/<int:request_id>/mark-received/', material_views.mark_received, name='mark_received'),
    path('api/requests/<int:request_id>/mark-not-received/', material_views.mark_not_received, name='mark_not_received'),
    path('api/requests/<int:request_id>/submit-feedback/', material_views.submit_feedback, name='submit_feedback'),
    path('api/materials/<int:material_id>/feedback/', material_views.get_donation_feedback, name='get_donation_feedback'),
    # Moved to top with other specific paths - path('api/users/donation-stats/', material_views.get_user_donation_stats, name='my_donation_stats'),
    path('api/users/<str:username>/donation-stats/', material_views.get_user_donation_stats, name='user_donation_stats'),
]
