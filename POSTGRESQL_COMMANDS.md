# PostgreSQL Quick Reference Commands

## 🔧 Database Management

### Connect to PostgreSQL
```bash
psql -U postgres
```

### Create Database
```sql
CREATE DATABASE bim_resource_share;
```

### List Databases
```sql
\l
```

### Connect to Database
```sql
\c bim_resource_share
```

### List Tables
```sql
\dt
```

### Describe Table
```sql
\d table_name
```

### Exit
```sql
\q
```

---

## 🗑️ Drop and Recreate Database

```bash
# Connect
psql -U postgres

# Drop database (WARNING: deletes all data)
DROP DATABASE bim_resource_share;

# Recreate
CREATE DATABASE bim_resource_share;

# Exit
\q
```

---

## 📊 Useful Queries

### Check Database Size
```sql
SELECT pg_size_pretty(pg_database_size('bim_resource_share'));
```

### List All Users
```sql
SELECT * FROM accounts_customuser;
```

### Count Records
```sql
SELECT COUNT(*) FROM core_post;
SELECT COUNT(*) FROM core_studymaterial;
SELECT COUNT(*) FROM core_message;
```

### Recent Posts
```sql
SELECT id, content, created_at FROM core_post ORDER BY created_at DESC LIMIT 10;
```

---

## 🔐 User Management

### Create PostgreSQL User
```sql
CREATE USER bim_user WITH PASSWORD 'your_password';
```

### Grant Permissions
```sql
GRANT ALL PRIVILEGES ON DATABASE bim_resource_share TO bim_user;
```

### Change Password
```sql
ALTER USER postgres PASSWORD 'new_password';
```

---

## 🚀 Performance

### Analyze Database
```sql
ANALYZE;
```

### Vacuum Database
```sql
VACUUM ANALYZE;
```

### Show Active Connections
```sql
SELECT * FROM pg_stat_activity WHERE datname = 'bim_resource_share';
```

---

## 🔄 Backup & Restore

### Backup
```bash
pg_dump -U postgres bim_resource_share > backup.sql
```

### Restore
```bash
psql -U postgres bim_resource_share < backup.sql
```

### Backup with Django
```bash
python manage.py dumpdata > backup.json
```

### Restore with Django
```bash
python manage.py loaddata backup.json
```
