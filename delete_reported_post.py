#!/usr/bin/env python
"""
Script to manually delete reported posts from verified reports.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from core.report_models import Report
from core.models import Post

def delete_reported_posts():
    # Get all verified post reports
    verified_reports = Report.objects.filter(
        report_type='post',
        status='verified'
    )
    
    print(f"Found {verified_reports.count()} verified post report(s)")
    print("-" * 50)
    
    for report in verified_reports:
        print(f"\nReport ID: {report.id}")
        print(f"Reporter: {report.reporter.username}")
        print(f"Reported User: {report.reported_user.username}")
        print(f"Content Type: {report.content_type}")
        print(f"Object ID: {report.object_id}")
        print(f"Current Action: {report.action_taken}")
        
        if report.object_id:
            try:
                post = Post.objects.get(id=report.object_id)
                print(f"✓ Post found - ID: {post.id}, Author: {post.author.username}")
                print(f"  Content preview: {post.content[:100] if post.content else 'No content'}")
                
                # Delete the post
                post_id = post.id
                post_author = post.author.username
                post.delete()
                
                # Update report
                report.action_taken = f'Post ID {post_id} deleted by script. Author: {post_author}'
                report.save()
                
                print(f"✓ POST DELETED SUCCESSFULLY")
                
            except Post.DoesNotExist:
                print(f"✗ Post does not exist (already deleted)")
                report.action_taken = 'Post was already deleted'
                report.save()
        else:
            print(f"✗ No object_id found in report")
    
    print("\n" + "=" * 50)
    print("Done!")

if __name__ == '__main__':
    delete_reported_posts()
