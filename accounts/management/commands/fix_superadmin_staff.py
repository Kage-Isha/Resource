from django.core.management.base import BaseCommand
from accounts.models import CustomUser


class Command(BaseCommand):
    help = 'Fix existing superadmin users to have is_staff=False'

    def handle(self, *args, **options):
        # Get all superadmin users
        superadmins = CustomUser.objects.filter(is_superuser=True)
        
        self.stdout.write(f"Found {superadmins.count()} superadmin(s)")
        
        updated_count = 0
        for admin in superadmins:
            if admin.is_staff:
                self.stdout.write(f"Updating {admin.email} - Setting is_staff to False")
                admin.is_staff = False
                admin.save()
                updated_count += 1
            else:
                self.stdout.write(f"{admin.email} - Already correct (is_staff=False)")
        
        self.stdout.write(self.style.SUCCESS(f"\nDone! Updated {updated_count} superadmin(s)"))
        
        # Show current stats
        total_staff = CustomUser.objects.filter(is_staff=True, is_superuser=False).count()
        total_superadmins = CustomUser.objects.filter(is_superuser=True).count()
        
        self.stdout.write("\nCurrent stats:")
        self.stdout.write(f"Staff admins (is_staff=True, is_superuser=False): {total_staff}")
        self.stdout.write(f"Superadmins (is_superuser=True, is_staff=False): {total_superadmins}")
