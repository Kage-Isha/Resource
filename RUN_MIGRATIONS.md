# Setup Instructions - Report System

## ⚠️ IMPORTANT: Run These Commands

The report system has been created but needs to be added to the database. Run these commands:

### Step 1: Create Migrations
```bash
cd c:\Users\Acer\Desktop\new\bim_resource_share
python manage.py makemigrations accounts core
```

This will create migration files for:
- `accounts` app - Adding `report_count` field to CustomUser
- `core` app - Creating Report and ReportStatistics models

### Step 2: Apply Migrations
```bash
python manage.py migrate
```

This will create the database tables:
- `core_report` - Main reports table
- `core_reportstatistics` - User statistics table
- Update `accounts_customuser` - Add report_count column

### Step 3: Verify
```bash
python manage.py runserver
```

Then test:
1. Go to a post and click the flag icon
2. Fill out the report form (screenshot will be captured automatically)
3. Submit the report
4. Check admin panel at `/dashboard/reports`

---

## 🔍 Troubleshooting

### If migrations fail:
```bash
# Check for migration conflicts
python manage.py showmigrations

# If needed, fake the initial migration
python manage.py migrate --fake-initial
```

### If reports still don't show:
1. Check browser console for errors (F12)
2. Verify API endpoint: `http://localhost:8000/api/admin/reports/`
3. Check Django server logs for errors

---

## 📊 After Migration

Once migrations are complete, you'll have:

✅ Report submission working on frontend  
✅ Reports visible in admin panel  
✅ Screenshot auto-capture working  
✅ Admin can verify/reject reports  
✅ User report_count tracking  
✅ Flagged user indicators  

**Run the migrations now to activate the reporting system!**
