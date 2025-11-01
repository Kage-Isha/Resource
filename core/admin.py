from django.contrib import admin
from .models import Post, Like, Comment, UserFollowing, Conversation, Message, MessageReadReceipt, Notification, ContactMessage, Testimonial

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('author', 'content_preview', 'media_type', 'like_count', 'comment_count', 'created_at')
    list_filter = ('media_type', 'created_at')
    search_fields = ('author__username', 'content')
    readonly_fields = ('slug', 'like_count', 'comment_count', 'created_at', 'updated_at')
    
    def content_preview(self, obj):
        return obj.content[:50] if obj.content else 'No content'
    content_preview.short_description = 'Content'

@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'post__content')

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'content_preview', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('author__username', 'content')
    
    def content_preview(self, obj):
        return obj.content[:50]
    content_preview.short_description = 'Content'

@admin.register(UserFollowing)
class UserFollowingAdmin(admin.ModelAdmin):
    list_display = ('user', 'following_user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'following_user__username')

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_participants', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    
    def get_participants(self, obj):
        return ', '.join([user.username for user in obj.participants.all()])
    get_participants.short_description = 'Participants'

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'conversation', 'content_preview', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('sender__username', 'content')
    
    def content_preview(self, obj):
        return obj.content[:50]
    content_preview.short_description = 'Content'

@admin.register(MessageReadReceipt)
class MessageReadReceiptAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'read_at')
    list_filter = ('read_at',)
    search_fields = ('user__username',)

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'sender', 'notification_type', 'message_preview', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__username', 'sender__username', 'message')
    readonly_fields = ('created_at',)
    
    def message_preview(self, obj):
        return obj.message[:50]
    message_preview.short_description = 'Message'

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'user_type', 'is_read', 'is_replied', 'has_testimonial', 'created_at')
    list_filter = ('subject', 'is_read', 'is_replied', 'created_at')
    search_fields = ('name', 'email', 'message', 'user__username')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Contact Information', {
            'fields': ('name', 'email', 'user', 'subject')
        }),
        ('Message', {
            'fields': ('message',)
        }),
        ('Status', {
            'fields': ('is_read', 'is_replied', 'admin_notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    actions = ['create_testimonial_from_message', 'mark_as_read', 'mark_as_replied']
    
    def user_type(self, obj):
        return 'Registered' if obj.user else 'Guest'
    user_type.short_description = 'User Type'
    
    def has_testimonial(self, obj):
        return hasattr(obj, 'testimonial')
    has_testimonial.boolean = True
    has_testimonial.short_description = 'Posted as Testimonial'
    
    def create_testimonial_from_message(self, request, queryset):
        """Create testimonials from selected contact messages"""
        created_count = 0
        already_exists = 0
        
        for message in queryset:
            # Check if testimonial already exists
            if hasattr(message, 'testimonial'):
                already_exists += 1
                continue
            
            # Only create from feedback messages
            if message.subject == 'feedback':
                # Determine title based on user
                title = ''
                if message.user:
                    if hasattr(message.user, 'current_semester') and message.user.current_semester:
                        title = f'BIM Student, {message.user.get_current_semester_display()}'
                    else:
                        title = 'BIM Student'
                
                # Create testimonial
                Testimonial.objects.create(
                    contact_message=message,
                    name=message.name,
                    title=title,
                    message=message.message,
                    user=message.user,
                    is_approved=False,  # Requires manual approval
                )
                created_count += 1
        
        if created_count > 0:
            self.message_user(request, f'{created_count} testimonial(s) created successfully. Please review and approve them.')
        if already_exists > 0:
            self.message_user(request, f'{already_exists} message(s) already have testimonials.', level='warning')
        if created_count == 0 and already_exists == 0:
            self.message_user(request, 'No feedback messages selected. Only feedback messages can be converted to testimonials.', level='warning')
    
    create_testimonial_from_message.short_description = 'Create testimonial from feedback'
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f'{queryset.count()} message(s) marked as read.')
    mark_as_read.short_description = 'Mark as read'
    
    def mark_as_replied(self, request, queryset):
        queryset.update(is_replied=True)
        self.message_user(request, f'{queryset.count()} message(s) marked as replied.')
    mark_as_replied.short_description = 'Mark as replied'


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ('name', 'title', 'message_preview', 'is_approved', 'is_featured', 'display_order', 'created_at')
    list_filter = ('is_approved', 'is_featured', 'created_at')
    search_fields = ('name', 'title', 'message', 'user__username')
    readonly_fields = ('contact_message', 'created_at', 'updated_at', 'approved_by', 'approved_at')
    list_editable = ('is_approved', 'is_featured', 'display_order')
    fieldsets = (
        ('Testimonial Information', {
            'fields': ('name', 'title', 'message', 'user')
        }),
        ('Display Settings', {
            'fields': ('is_approved', 'is_featured', 'display_order')
        }),
        ('Source', {
            'fields': ('contact_message',),
            'classes': ('collapse',)
        }),
        ('Approval Info', {
            'fields': ('approved_by', 'approved_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def message_preview(self, obj):
        return obj.message[:100] + '...' if len(obj.message) > 100 else obj.message
    message_preview.short_description = 'Message'
    
    actions = ['approve_testimonials', 'feature_testimonials']
    
    def approve_testimonials(self, request, queryset):
        for testimonial in queryset:
            testimonial.approve(admin_user=request.user)
        self.message_user(request, f'{queryset.count()} testimonials approved.')
    approve_testimonials.short_description = 'Approve selected testimonials'
    
    def feature_testimonials(self, request, queryset):
        queryset.update(is_featured=True)
        self.message_user(request, f'{queryset.count()} testimonials marked as featured.')
    feature_testimonials.short_description = 'Mark as featured'
