from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db.models import Q
from core.models import (
    Post, Like, Comment, UserFollowing, Conversation, Message, 
    MessageReadReceipt, Notification, ContactMessage, Testimonial
)
from core.material_models import StudyMaterial, MaterialRequest, MaterialDownload
from core.report_models import Report, ReportStatistics
from news.models import News, NewsComment

User = get_user_model()


class Command(BaseCommand):
    help = 'Clean up orphaned data from deleted users (before CASCADE was implemented)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No data will be deleted'))
        else:
            self.stdout.write(self.style.WARNING('LIVE MODE - Data will be permanently deleted'))
            confirm = input('Are you sure you want to continue? (yes/no): ')
            if confirm.lower() != 'yes':
                self.stdout.write(self.style.ERROR('Aborted'))
                return
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write('Starting orphaned data cleanup...')
        self.stdout.write('='*60 + '\n')
        
        total_deleted = 0
        
        # Get all valid user IDs
        valid_user_ids = set(User.objects.values_list('id', flat=True))
        self.stdout.write(f'Found {len(valid_user_ids)} valid users in database\n')
        
        # 1. Clean up Posts
        orphaned_posts = Post.objects.exclude(author_id__in=valid_user_ids)
        count = orphaned_posts.count()
        if count > 0:
            self.stdout.write(f'📝 Posts from deleted users: {count}')
            if not dry_run:
                orphaned_posts.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned posts'))
            total_deleted += count
        
        # 2. Clean up Likes
        orphaned_likes = Like.objects.exclude(user_id__in=valid_user_ids)
        count = orphaned_likes.count()
        if count > 0:
            self.stdout.write(f'👍 Likes from deleted users: {count}')
            if not dry_run:
                orphaned_likes.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned likes'))
            total_deleted += count
        
        # 3. Clean up Comments
        orphaned_comments = Comment.objects.exclude(author_id__in=valid_user_ids)
        count = orphaned_comments.count()
        if count > 0:
            self.stdout.write(f'💬 Comments from deleted users: {count}')
            if not dry_run:
                orphaned_comments.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned comments'))
            total_deleted += count
        
        # 4. Clean up UserFollowing (both sides)
        orphaned_following = UserFollowing.objects.exclude(
            user_id__in=valid_user_ids
        ) | UserFollowing.objects.exclude(
            following_user_id__in=valid_user_ids
        )
        count = orphaned_following.count()
        if count > 0:
            self.stdout.write(f'👥 Follow relationships with deleted users: {count}')
            if not dry_run:
                orphaned_following.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned follow relationships'))
            total_deleted += count
        
        # 5. Clean up Messages
        orphaned_messages = Message.objects.exclude(sender_id__in=valid_user_ids)
        count = orphaned_messages.count()
        if count > 0:
            self.stdout.write(f'✉️  Messages from deleted users: {count}')
            if not dry_run:
                orphaned_messages.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned messages'))
            total_deleted += count
        
        # 6. Clean up MessageReadReceipts
        orphaned_receipts = MessageReadReceipt.objects.exclude(user_id__in=valid_user_ids)
        count = orphaned_receipts.count()
        if count > 0:
            self.stdout.write(f'📬 Message read receipts from deleted users: {count}')
            if not dry_run:
                orphaned_receipts.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned read receipts'))
            total_deleted += count
        
        # 7. Clean up Notifications (recipient or sender)
        orphaned_notifications = Notification.objects.exclude(
            recipient_id__in=valid_user_ids
        ) | Notification.objects.exclude(
            sender_id__in=valid_user_ids
        )
        count = orphaned_notifications.count()
        if count > 0:
            self.stdout.write(f'🔔 Notifications involving deleted users: {count}')
            if not dry_run:
                orphaned_notifications.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned notifications'))
            total_deleted += count
        
        # 8. Clean up StudyMaterials
        orphaned_materials = StudyMaterial.objects.exclude(donor_id__in=valid_user_ids)
        count = orphaned_materials.count()
        if count > 0:
            self.stdout.write(f'📚 Study materials from deleted donors: {count}')
            if not dry_run:
                orphaned_materials.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned materials'))
            total_deleted += count
        
        # 9. Clean up MaterialRequests
        orphaned_requests = MaterialRequest.objects.exclude(requester_id__in=valid_user_ids)
        count = orphaned_requests.count()
        if count > 0:
            self.stdout.write(f'📋 Material requests from deleted users: {count}')
            if not dry_run:
                orphaned_requests.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned material requests'))
            total_deleted += count
        
        # 10. Clean up MaterialDownloads
        orphaned_downloads = MaterialDownload.objects.exclude(user_id__in=valid_user_ids)
        count = orphaned_downloads.count()
        if count > 0:
            self.stdout.write(f'⬇️  Material downloads from deleted users: {count}')
            if not dry_run:
                orphaned_downloads.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned downloads'))
            total_deleted += count
        
        # 11. Clean up Reports (reporter, reported_user, or reviewed_by)
        orphaned_reports = Report.objects.exclude(
            reporter_id__in=valid_user_ids
        ) | Report.objects.exclude(
            reported_user_id__in=valid_user_ids
        ) | Report.objects.exclude(
            reviewed_by_id__in=valid_user_ids
        )
        count = orphaned_reports.count()
        if count > 0:
            self.stdout.write(f'🚨 Reports involving deleted users: {count}')
            if not dry_run:
                orphaned_reports.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned reports'))
            total_deleted += count
        
        # 12. Clean up ReportStatistics
        orphaned_stats = ReportStatistics.objects.exclude(user_id__in=valid_user_ids)
        count = orphaned_stats.count()
        if count > 0:
            self.stdout.write(f'📊 Report statistics from deleted users: {count}')
            if not dry_run:
                orphaned_stats.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned report statistics'))
            total_deleted += count
        
        # 13. Clean up News articles
        orphaned_news = News.objects.exclude(author_id__in=valid_user_ids)
        count = orphaned_news.count()
        if count > 0:
            self.stdout.write(f'📰 News articles from deleted users: {count}')
            if not dry_run:
                orphaned_news.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned news articles'))
            total_deleted += count
        
        # 14. Clean up News comments
        orphaned_news_comments = NewsComment.objects.exclude(author_id__in=valid_user_ids)
        count = orphaned_news_comments.count()
        if count > 0:
            self.stdout.write(f'💭 News comments from deleted users: {count}')
            if not dry_run:
                orphaned_news_comments.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned news comments'))
            total_deleted += count
        
        # 15. Clean up ContactMessages (user or replied_by)
        orphaned_contacts = ContactMessage.objects.exclude(
            user_id__in=valid_user_ids
        ) | ContactMessage.objects.exclude(
            replied_by_id__in=valid_user_ids
        )
        count = orphaned_contacts.count()
        if count > 0:
            self.stdout.write(f'📧 Contact messages involving deleted users: {count}')
            if not dry_run:
                orphaned_contacts.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned contact messages'))
            total_deleted += count
        
        # 16. Clean up Testimonials (user or approved_by)
        orphaned_testimonials = Testimonial.objects.exclude(
            user_id__in=valid_user_ids
        ) | Testimonial.objects.exclude(
            approved_by_id__in=valid_user_ids
        )
        count = orphaned_testimonials.count()
        if count > 0:
            self.stdout.write(f'⭐ Testimonials involving deleted users: {count}')
            if not dry_run:
                orphaned_testimonials.delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned testimonials'))
            total_deleted += count
        
        # 17. Clean up Conversations with deleted participants
        self.stdout.write(f'\n🔍 Checking conversations for deleted participants...')
        conversations_to_delete = []
        for conv in Conversation.objects.prefetch_related('participants'):
            participant_ids = set(conv.participants.values_list('id', flat=True))
            # Delete conversation if ANY participant is deleted
            if not participant_ids.issubset(valid_user_ids):
                conversations_to_delete.append(conv.id)
        
        if conversations_to_delete:
            count = len(conversations_to_delete)
            self.stdout.write(f'💬 Conversations with deleted participants: {count}')
            if not dry_run:
                # Delete conversations (messages will cascade delete automatically)
                Conversation.objects.filter(id__in=conversations_to_delete).delete()
                self.stdout.write(self.style.SUCCESS(f'   ✓ Deleted {count} orphaned conversations'))
            total_deleted += count
        
        # Summary
        self.stdout.write('\n' + '='*60)
        if dry_run:
            self.stdout.write(self.style.WARNING(f'DRY RUN COMPLETE: Would delete {total_deleted} orphaned records'))
        else:
            self.stdout.write(self.style.SUCCESS(f'CLEANUP COMPLETE: Deleted {total_deleted} orphaned records'))
        self.stdout.write('='*60)
