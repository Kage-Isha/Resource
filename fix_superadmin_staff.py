"""
Script to fix existing superadmin users to have is_staff=False
Run this with: python manage.py shell < fix_superadmin_staff.py
"""
from accounts.models import CustomUser

# Get all superadmin users
superadmins = CustomUser.objects.filter(is_superuser=True)

print(f"Found {superadmins.count()} superadmin(s)")

for admin in superadmins:
    if admin.is_staff:
        print(f"Updating {admin.email} - Setting is_staff to False")
        admin.is_staff = False
        admin.save()
    else:
        print(f"{admin.email} - Already correct (is_staff=False)")

print("\nDone! All superadmins now have is_staff=False")

# Show current stats
total_staff = CustomUser.objects.filter(is_staff=True, is_superuser=False).count()
total_superadmins = CustomUser.objects.filter(is_superuser=True).count()

print(f"\nCurrent stats:")
print(f"Staff admins (is_staff=True, is_superuser=False): {total_staff}")
print(f"Superadmins (is_superuser=True, is_staff=False): {total_superadmins}")
