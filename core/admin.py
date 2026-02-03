from django.contrib import admin
from django.utils.html import format_html
from .models import Post, Like, Comment, UserFollowing, Conversation, Message, MessageReadReceipt, Notification, ContactMessage, Testimonial
from .report_models import Report, ReportStatistics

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
    
    def get_queryset(self, request):
        """Optimize queryset to prevent N+1 queries"""
        qs = super().get_queryset(request)
        return qs.prefetch_related('participants')
    
    def get_participants(self, obj):
        return ', '.join([user.username for user in obj.participants.all()])
    get_participants.short_description = 'Participants'

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'conversation', 'content_preview', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('sender__username', 'content')
    
    def content_preview(self, obj):
        try:
            decrypted = obj.get_content()
            return decrypted[:50] if decrypted else 'No content'
        except:
            return '[Encrypted]'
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


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'reporter_link', 'reported_user_link', 'report_type', 
        'reason', 'status_badge', 'screenshot_preview', 'created_at'
    )
    list_filter = ('status', 'report_type', 'reason', 'created_at')
    search_fields = (
        'reporter__username', 'reported_user__username', 
        'description', 'reported_message_text'
    )
    readonly_fields = (
        'reporter', 'reported_user', 'content_type', 'object_id',
        'created_at', 'updated_at', 'screenshot_display'
    )
    
    fieldsets = (
        ('Report Information', {
            'fields': (
                'reporter', 'reported_user', 'report_type', 'reason',
                'description', 'screenshot', 'screenshot_display'
            )
        }),
        ('Reported Content', {
            'fields': ('content_type', 'object_id', 'reported_message_text')
        }),
        ('Status & Review', {
            'fields': (
                'status', 'reviewed_by', 'reviewed_at',
                'admin_notes', 'action_taken'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['verify_reports', 'reject_reports', 'mark_under_review', 'delete_reported_posts']
    
    def reporter_link(self, obj):
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
            obj.reporter.id, obj.reporter.username
        )
    reporter_link.short_description = 'Reporter'
    
    def reported_user_link(self, obj):
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/">{}</a> (Reports: {})',
            obj.reported_user.id, obj.reported_user.username, obj.reported_user.report_count
        )
    reported_user_link.short_description = 'Reported User'
    
    def status_badge(self, obj):
        colors = {
            'pending': '#ffc107',
            'under_review': '#17a2b8',
            'verified': '#dc3545',
            'rejected': '#6c757d',
            'resolved': '#28a745',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def screenshot_preview(self, obj):
        if obj.screenshot:
            return format_html(
                '<a href="{}" target="_blank">View Screenshot</a>',
                obj.screenshot.url
            )
        return '-'
    screenshot_preview.short_description = 'Screenshot'
    
    def screenshot_display(self, obj):
        if obj.screenshot:
            return format_html(
                '<img src="{}" style="max-width: 500px; max-height: 400px;" />',
                obj.screenshot.url
            )
        return 'No screenshot'
    screenshot_display.short_description = 'Screenshot Preview'
    
    def verify_reports(self, request, queryset):
        """Verify selected reports, increment report counts, and delete reported content."""
        verified_count = 0
        posts_deleted = 0
        messages_deleted = 0
        
        for report in queryset:
            if report.verify(admin_user=request.user, action_taken='Verified by admin'):
                verified_count += 1
                if report.report_type == 'post':
                    posts_deleted += 1
                elif report.report_type == 'message':
                    messages_deleted += 1
        
        message = f'{verified_count} report(s) verified. Reported users\' report counts have been incremented.'
        if posts_deleted > 0:
            message += f' {posts_deleted} reported post(s) have been automatically deleted.'
        if messages_deleted > 0:
            message += f' {messages_deleted} reported message(s) have been automatically deleted.'
        
        self.message_user(request, message)
    verify_reports.short_description = 'Verify selected reports'
    
    def reject_reports(self, request, queryset):
        """Reject selected reports."""
        rejected_count = 0
        for report in queryset:
            if report.reject(admin_user=request.user, admin_notes='No violation found'):
                rejected_count += 1
        
        self.message_user(request, f'{rejected_count} report(s) rejected.')
    reject_reports.short_description = 'Reject selected reports'
    
    def mark_under_review(self, request, queryset):
        """Mark selected reports as under review."""
        updated_count = 0
        for report in queryset:
            if report.mark_under_review(admin_user=request.user):
                updated_count += 1
        
        self.message_user(request, f'{updated_count} report(s) marked as under review.')
    mark_under_review.short_description = 'Mark as under review'
    
    def delete_reported_posts(self, request, queryset):
        """Delete reported content (posts/messages) from selected reports."""
        deleted_count = 0
        already_deleted = 0
        profile_reports = 0
        
        for report in queryset:
            if report.report_type == 'profile':
                profile_reports += 1
                continue
                
            if report.delete_reported_content():
                deleted_count += 1
            else:
                already_deleted += 1
        
        message = f'{deleted_count} reported item(s) deleted successfully.'
        if already_deleted > 0:
            message += f' {already_deleted} item(s) were already deleted.'
        if profile_reports > 0:
            message += f' {profile_reports} profile report(s) skipped (cannot delete profiles).'
        
        self.message_user(request, message)
    delete_reported_posts.short_description = 'Delete reported content (posts/messages)'


@admin.register(ReportStatistics)
class ReportStatisticsAdmin(admin.ModelAdmin):
    list_display = (
        'user_link', 'total_reports_received', 'verified_reports_received',
        'total_reports_made', 'false_reports_made', 'accuracy_rate',
        'is_flagged', 'last_reported_at'
    )
    list_filter = ('last_reported_at', 'last_report_made_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = (
        'user', 'total_reports_received', 'verified_reports_received',
        'total_reports_made', 'false_reports_made', 'last_reported_at',
        'last_report_made_at', 'updated_at'
    )
    
    def user_link(self, obj):
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
            obj.user.id, obj.user.username
        )
    user_link.short_description = 'User'
    
    def accuracy_rate(self, obj):
        rate = obj.report_accuracy_rate
        color = '#28a745' if rate >= 80 else '#ffc107' if rate >= 50 else '#dc3545'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.1f}%</span>',
            color, rate
        )
    accuracy_rate.short_description = 'Report Accuracy'
    
    def is_flagged(self, obj):
        return obj.is_flagged_user
    is_flagged.boolean = True
    is_flagged.short_description = 'Flagged User'
