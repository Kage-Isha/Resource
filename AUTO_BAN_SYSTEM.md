# Auto-Ban System Documentation

## 🎯 Overview

Users are automatically banned when they accumulate verified reports. The system uses progressive thresholds:

- **1st Ban:** 10 verified reports
- **2nd+ Bans:** 5 verified reports

## 📊 How It Works

### 1. Report Verification
When an admin verifies a report:
1. Reported user's `report_count` increments by 1
2. System checks if `report_count` >= ban threshold
3. If threshold reached → Auto-ban triggered

### 2. Auto-Ban Process
When auto-ban is triggered:
```python
# User fields updated:
is_banned = True
is_active = False  # User cannot login
banned_at = Current timestamp
ban_count += 1     # Tracks total bans
report_count = 0   # Reset to 0
ban_reason = "Automatically banned after X verified reports (Ban #N)"
```

### 3. Ban Thresholds
```python
def get_ban_threshold(user):
    if user.ban_count == 0:
        return 10  # First ban
    else:
        return 5   # All subsequent bans
```

**Examples:**
- User with 0 bans → Needs 10 reports to be banned
- User with 1 ban → Needs 5 reports for 2nd ban
- User with 2 bans → Needs 5 reports for 3rd ban

### 4. Admin Unban
When admin unbans a user:
```python
is_banned = False
is_active = True   # User can login again
banned_at = None
# ban_count stays the same (tracks history)
# report_count stays at 0 (from last ban)
```

## 🔄 User Journey Example

### Scenario 1: First-Time Offender
```
Reports: 0 → 5 → 9 → 10 → AUTO-BAN
Status: Active → Active → Active → Banned
Ban Count: 0 → 0 → 0 → 1
Report Count: 0 → 5 → 9 → 0 (reset)
```

### Scenario 2: Repeat Offender
```
Initial State:
- ban_count = 1 (was banned before)
- report_count = 0 (reset from last ban)
- is_banned = False (admin unbanned them)

Reports: 0 → 3 → 5 → AUTO-BAN
Status: Active → Active → Banned
Ban Count: 1 → 1 → 2
Report Count: 0 → 3 → 0 (reset)
```

### Scenario 3: Third Ban
```
Initial State:
- ban_count = 2
- report_count = 0
- is_banned = False

Reports: 0 → 5 → AUTO-BAN
Status: Active → Banned
Ban Count: 2 → 3
Report Count: 0 → 0 (reset)
```

## 📋 Database Fields

### CustomUser Model
```python
# Report tracking
report_count = IntegerField(default=0)  # Current verified reports
ban_count = IntegerField(default=0)     # Total times banned
is_banned = BooleanField(default=False) # Currently banned?
banned_at = DateTimeField(null=True)    # When banned
ban_reason = TextField(blank=True)      # Why banned
is_active = BooleanField(default=True)  # Can login?
```

## 🔧 Admin Actions

### View User Ban Status
In admin panel Users page:
- See `ban_count` column
- See `is_banned` status
- See `report_count` (current reports)

### Unban a User
1. Go to Users page
2. Find banned user
3. Click "Unban" button
4. User can now login
5. Their `ban_count` remains (history)
6. Their `report_count` stays at 0

### Manual Ban
Admins can also manually ban users:
1. Click "Ban" button on user
2. User is banned immediately
3. `ban_count` increments
4. `report_count` resets to 0

## 📊 Admin Panel Display

### User List
```
| Username | Reports | Bans | Status  | Actions |
|----------|---------|------|---------|---------|
| john     | 3       | 0    | Active  | Ban     |
| jane     | 0       | 1    | Active  | Ban     |
| baduser  | 0       | 2    | Banned  | Unban   |
```

### Ban Indicators
- 🚫 Red badge if `is_banned = True`
- ⚠️ Warning if `report_count >= 7` (close to threshold)
- 🔴 Critical if `ban_count >= 2` (repeat offender)

## 🔔 Notifications

When user is auto-banned:
- Admin sees alert: "User has been automatically banned (Ban #N)"
- User sees: "Your account has been suspended due to multiple violations"

## 📈 Statistics

### Admin Dashboard
```
Total Bans: 15
Active Bans: 5
Repeat Offenders (2+ bans): 3
Users Near Threshold: 8
```

## 🛡️ Security Features

1. **Cannot self-unban:** Users cannot unban themselves
2. **Ban history preserved:** `ban_count` never decreases
3. **Automatic enforcement:** No manual intervention needed
4. **Progressive penalties:** Faster bans for repeat offenders
5. **Audit trail:** `banned_at` and `ban_reason` tracked

## 🔄 Migration Required

Run these commands to add ban fields:

```bash
cd c:\Users\Acer\Desktop\new\bim_resource_share
python manage.py makemigrations accounts
python manage.py migrate
```

## 📝 API Endpoints

### Check Ban Status
```
GET /api/admin/users/{id}/
Response: {
  "is_banned": true,
  "ban_count": 2,
  "report_count": 0,
  "banned_at": "2025-11-02T14:30:00Z",
  "ban_reason": "Automatically banned after 5 verified reports (Ban #2)"
}
```

### Unban User
```
POST /api/admin/users/{id}/toggle_ban/
Response: {
  "message": "User john has been unbanned.",
  "user": {...}
}
```

## ✅ Testing Checklist

- [ ] Verify 10 reports → Auto-ban (1st time)
- [ ] Unban user via admin panel
- [ ] Verify 5 reports → Auto-ban (2nd time)
- [ ] Check `ban_count` increments correctly
- [ ] Check `report_count` resets to 0 on ban
- [ ] Banned user cannot login
- [ ] Unbanned user can login
- [ ] Admin sees ban notifications
- [ ] Ban history preserved in database
