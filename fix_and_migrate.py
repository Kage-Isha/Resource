#!/usr/bin/env python
"""
Fix encoding issues and migrate data from SQLite to PostgreSQL
"""
import json
import sys

print("=" * 60)
print("SQLite to PostgreSQL Data Migration (Encoding Fix)")
print("=" * 60)
print()

# Read the backup file with error handling
print("Step 1: Reading backup file with encoding fix...")
try:
    with open('sqlite_backup.json', 'r', encoding='utf-8', errors='replace') as f:
        data = json.load(f)
    print(f"✓ Successfully read {len(data)} objects")
except Exception as e:
    print(f"✗ Error reading file: {e}")
    sys.exit(1)

# Clean the data
print("\nStep 2: Cleaning data...")
cleaned_count = 0
for obj in data:
    # Clean string fields
    if 'fields' in obj:
        for key, value in obj['fields'].items():
            if isinstance(value, str):
                # Replace problematic characters
                original = value
                value = value.encode('utf-8', errors='replace').decode('utf-8')
                if value != original:
                    cleaned_count += 1
                obj['fields'][key] = value

print(f"✓ Cleaned {cleaned_count} problematic characters")

# Write cleaned data
print("\nStep 3: Writing cleaned backup...")
try:
    with open('sqlite_backup_clean.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("✓ Created sqlite_backup_clean.json")
except Exception as e:
    print(f"✗ Error writing file: {e}")
    sys.exit(1)

print()
print("=" * 60)
print("Data cleaned successfully!")
print("=" * 60)
print()
print("Next steps:")
print("1. Update settings.py to use PostgreSQL")
print("2. Run: python manage.py loaddata sqlite_backup_clean.json")
print()
