# Fix: Admin Token Authentication Error

## Problem
Admin panel shows: **401 Unauthorized - "Invalid token"**

## Solution: Re-login to Admin Panel

### Step 1: Logout
1. Go to admin panel (http://localhost:3000)
2. Click **Logout** in sidebar

### Step 2: Login Again
1. Login with your admin credentials
2. Email: Your admin email
3. Password: Your admin password

### Step 3: Verify Token
After login, press F12 and run in console:
```javascript
console.log('Token:', localStorage.getItem('adminToken'))
console.log('User:', JSON.parse(localStorage.getItem('userInfo')))
```

Should show:
- Valid token string
- `is_staff: true` or `is_superuser: true`

### Step 4: Check Reports Page
Go to Reports page - it should now load the report data.

---

## Alternative: Create New Admin Token

If re-login doesn't work, create a new token via Django shell:

```bash
python manage.py shell
```

```python
from rest_framework.authtoken.models import Token
from accounts.models import CustomUser

# Get your admin user
admin = CustomUser.objects.get(email='your_admin_email@example.com')

# Delete old token and create new one
Token.objects.filter(user=admin).delete()
new_token = Token.objects.create(user=admin)
print(f'New admin token: {new_token.key}')
```

Then in admin panel console (F12):
```javascript
localStorage.setItem('adminToken', 'YOUR_NEW_TOKEN_HERE')
location.reload()
```

---

## Why This Happened

Token authentication requires:
1. Valid token in localStorage
2. Token exists in database
3. Token belongs to admin user (is_staff=True)

The token may have been:
- Deleted from database
- Expired (if you have token expiry enabled)
- Never created properly

**Re-login is the simplest fix!**
