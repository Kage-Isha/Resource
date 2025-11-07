from django.db import migrations


def make_email_case_sensitive(apps, schema_editor):
    """Manually alter the email column to be case-sensitive using raw SQL"""
    if schema_editor.connection.vendor == 'postgresql':
        with schema_editor.connection.cursor() as cursor:
            # Drop the unique constraint first
            cursor.execute("""
                ALTER TABLE accounts_customuser 
                DROP CONSTRAINT IF EXISTS accounts_customuser_email_key;
            """)
            
            # Alter the column to use case-sensitive collation
            cursor.execute("""
                ALTER TABLE accounts_customuser 
                ALTER COLUMN email TYPE VARCHAR(254) COLLATE "C";
            """)
            
            # Re-add the unique constraint
            cursor.execute("""
                ALTER TABLE accounts_customuser 
                ADD CONSTRAINT accounts_customuser_email_key UNIQUE (email);
            """)


def reverse_email_case_sensitive(apps, schema_editor):
    """Reverse the case-sensitive email change"""
    if schema_editor.connection.vendor == 'postgresql':
        with schema_editor.connection.cursor() as cursor:
            # Drop the unique constraint
            cursor.execute("""
                ALTER TABLE accounts_customuser 
                DROP CONSTRAINT IF EXISTS accounts_customuser_email_key;
            """)
            
            # Alter back to default collation
            cursor.execute("""
                ALTER TABLE accounts_customuser 
                ALTER COLUMN email TYPE VARCHAR(254);
            """)
            
            # Re-add the unique constraint
            cursor.execute("""
                ALTER TABLE accounts_customuser 
                ADD CONSTRAINT accounts_customuser_email_key UNIQUE (email);
            """)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0005_alter_customuser_email'),
    ]

    operations = [
        migrations.RunPython(make_email_case_sensitive, reverse_email_case_sensitive),
    ]
