import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from core.material_models import StudyMaterial
from accounts.models import CustomUser, UserLocation

# Check all books and their locations
print("=== BOOKS AND THEIR LOCATIONS ===")
books = StudyMaterial.objects.filter(material_type='book')
print(f"Total books: {books.count()}\n")

for book in books:
    print(f"Book ID: {book.id}")
    print(f"Title: {book.title}")
    print(f"Donor: {book.donor.username}")
    print(f"Book Lat/Lon: {book.latitude}, {book.longitude}")
    
    # Check donor's location
    try:
        donor_loc = book.donor.user_location
        print(f"Donor Location: {donor_loc.latitude}, {donor_loc.longitude}")
        print(f"Donor Address: {donor_loc.city}, {donor_loc.country}")
    except:
        print("Donor has NO location set")
    print("-" * 50)

# Check all users with locations
print("\n=== USERS WITH LOCATIONS ===")
users = CustomUser.objects.all()
for user in users:
    try:
        loc = user.user_location
        print(f"{user.username}: Lat={loc.latitude}, Lon={loc.longitude}, City={loc.city}")
    except:
        print(f"{user.username}: NO LOCATION")
