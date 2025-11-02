# Troubleshooting Reports Not Showing in Admin Panel

## Issue
There is 1 report in the database but admin panel shows "No reports found"

## Possible Causes & Solutions

### 1. Check Browser Console for Errors
Open the admin panel and press **F12** to open Developer Tools, then:
1. Go to the **Console** tab
2. Look for any red error messages
3. Check the **Network** tab for failed API requests

Common errors:
- **401 Unauthorized** - Admin token is invalid or expired
- **403 Forbidden** - User doesn't have admin permissions
- **CORS error** - Backend not allowing requests from admin panel
- **404 Not Found** - API endpoint URL is wrong

### 2. Verify Admin Token
In browser console (F12), run:
```javascript
console.log('Admin Token:', localStorage.getItem('adminToken'))
console.log('User Info:', JSON.parse(localStorage.getItem('userInfo')))
```

Check if:
- Token exists
- User has `is_staff: true` or `is_superuser: true`

### 3. Test API Endpoint Directly
Open a new browser tab and go to:
```
http://localhost:8000/api/admin/reports/
```

You should see:
- **Login required** - Good, endpoint exists
- **JSON data** - If you're logged in as admin
- **404 error** - Endpoint not configured

### 4. Check Django Server Logs
Look at the terminal where Django is running for errors like:
```
AttributeError: module 'core' has no attribute 'admin_report_views'
ImportError: cannot import name 'AdminReportViewSet'
```

### 5. Verify URL Configuration
Check if admin router is properly included in `core/urls.py`:
```python
# Should have these lines:
from . import admin_report_views
admin_router = DefaultRouter()
admin_router.register(r'admin/reports', admin_report_views.AdminReportViewSet, basename='admin-report')

# In urlpatterns:
path('api/', include(admin_router.urls)),
```

### 6. Test with curl
From command line:
```bash
# Get admin token first (replace with your credentials)
curl -X POST http://localhost:8000/api/accounts/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"yourpassword"}'

# Use the token to fetch reports
curl http://localhost:8000/api/admin/reports/ \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### 7. Check CORS Settings
In `settings.py`, verify:
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",  # Admin panel
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True
```

### 8. Restart Django Server
Sometimes changes require a server restart:
```bash
# Stop server (Ctrl+C)
# Start again
python manage.py runserver
```

### 9. Check Database Directly
Verify the report exists:
```bash
python manage.py shell
```
```python
from core.report_models import Report
reports = Report.objects.all()
print(f"Total reports: {reports.count()}")
for report in reports:
    print(f"Report #{report.id}: {report.reporter.username} -> {report.reported_user.username}")
```

### 10. Check Admin Panel API URL
In `admin-panel/src/app/dashboard/reports/page.tsx`, verify:
```typescript
// Should be:
const response = await fetch('http://localhost:8000/api/admin/reports/', {
  headers: {
    'Authorization': `Token ${token}`,
  },
})
```

## Quick Debug Steps

1. **Open admin panel** → Press F12 → Console tab
2. **Look for errors** in red
3. **Go to Network tab** → Refresh page
4. **Find the request** to `/api/admin/reports/`
5. **Check the response**:
   - Status code (should be 200)
   - Response body (should have JSON with reports)
   - Headers (check Authorization header is sent)

## Most Common Fix

**Re-login to admin panel:**
1. Logout from admin panel
2. Login again with admin credentials
3. This refreshes the admin token
4. Try viewing reports again

## If Still Not Working

Check these files were created correctly:
- ✅ `core/admin_report_views.py` exists
- ✅ `core/report_models.py` exists
- ✅ `core/urls.py` includes admin_router
- ✅ Migrations were run (`python manage.py migrate`)
- ✅ Django server is running without errors
