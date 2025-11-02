# Admin Panel - Report Management API

## 🎯 Overview

This API provides endpoints for your custom admin panel to manage user reports. All endpoints require admin authentication (staff or superuser).

---

## 🔐 Authentication

All endpoints require admin authentication:
- User must be `is_staff=True` or `is_superuser=True`
- Include authentication token in headers

```javascript
headers: {
  'Authorization': 'Token YOUR_ADMIN_TOKEN',
  'Content-Type': 'application/json'
}
```

---

## 📊 Admin Endpoints

### 1. Get Report Dashboard Statistics

**Endpoint:** `GET /api/admin/reports/dashboard/`

**Description:** Get comprehensive statistics for the admin dashboard

**Response:**
```json
{
  "summary": {
    "total_reports": 150,
    "pending_reports": 25,
    "under_review_reports": 10,
    "verified_reports": 80,
    "rejected_reports": 30,
    "resolved_reports": 5
  },
  "reports_by_type": [
    {"report_type": "post", "count": 75},
    {"report_type": "message", "count": 50},
    {"report_type": "profile", "count": 25}
  ],
  "reports_by_reason": [
    {"reason": "spam", "count": 60},
    {"reason": "harassment", "count": 40},
    {"reason": "hate_speech", "count": 30}
  ],
  "most_reported_users": [
    {
      "reported_user__id": 123,
      "reported_user__username": "baduser1",
      "reported_user__email": "bad@example.com",
      "reported_user__report_count": 5,
      "total_reports": 8
    }
  ],
  "recent_reports": [...]
}
```

---

### 2. List All Reports (with Filters)

**Endpoint:** `GET /api/admin/reports/`

**Query Parameters:**
- `status` - Filter by status (pending, under_review, verified, rejected, resolved)
- `type` - Filter by report type (post, message, profile)
- `reason` - Filter by reason (spam, harassment, etc.)
- `search` - Search by username or description
- `page` - Page number
- `page_size` - Items per page (default: 20, max: 100)

**Examples:**
```
GET /api/admin/reports/?status=pending
GET /api/admin/reports/?type=post&status=pending
GET /api/admin/reports/?search=john
GET /api/admin/reports/?page=2&page_size=50
```

**Response:**
```json
{
  "count": 150,
  "next": "http://localhost:8000/api/admin/reports/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "reporter": {
        "id": 1,
        "username": "alice",
        "email": "alice@example.com",
        "profile_picture": "/media/profile_pics/alice.jpg"
      },
      "reported_user": {
        "id": 2,
        "username": "bob",
        "email": "bob@example.com",
        "profile_picture": "/media/profile_pics/bob.jpg",
        "report_count": 2
      },
      "report_type": "post",
      "report_type_display": "Post Report",
      "reason": "spam",
      "reason_display": "Spam or Misleading",
      "description": "This post contains spam...",
      "screenshot": "/media/reports/screenshots/2025/11/02/screenshot.png",
      "reported_content_details": {
        "type": "post",
        "id": 123,
        "content": "Post content...",
        "created_at": "2025-11-01T15:00:00Z"
      },
      "status": "pending",
      "status_display": "Pending Review",
      "reviewed_by_username": null,
      "reviewed_at": null,
      "admin_notes": "",
      "action_taken": "",
      "created_at": "2025-11-02T10:30:00Z",
      "updated_at": "2025-11-02T10:30:00Z"
    }
  ]
}
```

---

### 3. Get Report Details

**Endpoint:** `GET /api/admin/reports/{id}/`

**Response:**
```json
{
  "id": 1,
  "reporter": {
    "id": 1,
    "username": "alice",
    "email": "alice@example.com",
    "profile_picture": "/media/profile_pics/alice.jpg"
  },
  "reported_user": {
    "id": 2,
    "username": "bob",
    "email": "bob@example.com",
    "profile_picture": "/media/profile_pics/bob.jpg",
    "report_count": 2
  },
  "report_type": "post",
  "reason": "spam",
  "description": "Detailed description...",
  "screenshot": "/media/reports/screenshots/2025/11/02/screenshot.png",
  "reported_content_details": {...},
  "status": "pending",
  "created_at": "2025-11-02T10:30:00Z"
}
```

---

### 4. Verify Report

**Endpoint:** `POST /api/admin/reports/{id}/verify/`

**Request Body:**
```json
{
  "action_taken": "Post removed, user warned for spam violation",
  "admin_notes": "Clear violation of spam policy"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Report verified successfully. Reported user's report count has been incremented.",
  "report": {
    "id": 1,
    "status": "verified",
    "reviewed_by_username": "admin",
    "reviewed_at": "2025-11-02T11:00:00Z",
    "action_taken": "Post removed, user warned for spam violation",
    "admin_notes": "Clear violation of spam policy"
  }
}
```

**Effect:**
- Report status → `verified`
- Reported user's `report_count` +1
- Notification sent to reported user
- Statistics updated

---

### 5. Reject Report

**Endpoint:** `POST /api/admin/reports/{id}/reject/`

**Request Body:**
```json
{
  "admin_notes": "No violation found, content is acceptable"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Report rejected successfully.",
  "report": {
    "id": 1,
    "status": "rejected",
    "reviewed_by_username": "admin",
    "reviewed_at": "2025-11-02T11:00:00Z",
    "admin_notes": "No violation found"
  }
}
```

**Effect:**
- Report status → `rejected`
- Reporter's `false_reports_made` +1
- Notification sent to reporter

---

### 6. Mark Report Under Review

**Endpoint:** `POST /api/admin/reports/{id}/mark_under_review/`

**Response:**
```json
{
  "success": true,
  "message": "Report marked as under review.",
  "report": {
    "id": 1,
    "status": "under_review",
    "reviewed_by_username": "admin"
  }
}
```

---

### 7. Resolve Report

**Endpoint:** `POST /api/admin/reports/{id}/resolve/`

**Request Body:**
```json
{
  "action_taken": "User account suspended for 7 days",
  "admin_notes": "Severe violation, temporary suspension applied"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Report resolved successfully.",
  "report": {
    "id": 1,
    "status": "resolved",
    "action_taken": "User account suspended for 7 days"
  }
}
```

---

### 8. Get Flagged Users

**Endpoint:** `GET /api/admin/reports/flagged_users/`

**Description:** Get list of users with 3+ verified reports

**Response:**
```json
{
  "count": 5,
  "flagged_users": [
    {
      "id": 123,
      "username": "baduser1",
      "email": "baduser1@example.com",
      "profile_picture": "/media/profile_pics/baduser1.jpg",
      "report_count": 5,
      "total_reports_received": 8,
      "verified_reports_received": 5,
      "last_reported_at": "2025-11-02T10:00:00Z",
      "is_active": true
    }
  ]
}
```

---

### 9. Get Overall Statistics

**Endpoint:** `GET /api/admin/reports/statistics/`

**Response:**
```json
{
  "total_users": 1000,
  "users_with_reports": 50,
  "flagged_users_count": 5,
  "average_reports_per_user": 0.15,
  "reports_last_30_days": 25
}
```

---

## 🎨 Frontend Integration Examples

### Fetch Dashboard Statistics

```javascript
async function fetchReportDashboard() {
  const response = await fetch('/api/admin/reports/dashboard/', {
    headers: {
      'Authorization': `Token ${adminToken}`,
    }
  });
  
  const data = await response.json();
  
  // Update dashboard UI
  document.getElementById('pending-count').textContent = data.summary.pending_reports;
  document.getElementById('verified-count').textContent = data.summary.verified_reports;
  
  // Render charts
  renderReportsByType(data.reports_by_type);
  renderReportsByReason(data.reports_by_reason);
}
```

### List Reports with Filters

```javascript
async function fetchReports(status = '', page = 1) {
  const params = new URLSearchParams({
    page: page,
    page_size: 20
  });
  
  if (status) {
    params.append('status', status);
  }
  
  const response = await fetch(`/api/admin/reports/?${params}`, {
    headers: {
      'Authorization': `Token ${adminToken}`,
    }
  });
  
  const data = await response.json();
  
  // Render reports table
  renderReportsTable(data.results);
  renderPagination(data.count, page);
}
```

### Verify Report

```javascript
async function verifyReport(reportId) {
  const actionTaken = document.getElementById('action-taken').value;
  const adminNotes = document.getElementById('admin-notes').value;
  
  const response = await fetch(`/api/admin/reports/${reportId}/verify/`, {
    method: 'POST',
    headers: {
      'Authorization': `Token ${adminToken}`,
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify({
      action_taken: actionTaken,
      admin_notes: adminNotes
    })
  });
  
  const data = await response.json();
  
  if (data.success) {
    alert('✅ Report verified successfully!');
    // Refresh report list
    fetchReports();
  } else {
    alert('❌ ' + data.message);
  }
}
```

### Reject Report

```javascript
async function rejectReport(reportId) {
  const adminNotes = document.getElementById('reject-notes').value;
  
  const response = await fetch(`/api/admin/reports/${reportId}/reject/`, {
    method: 'POST',
    headers: {
      'Authorization': `Token ${adminToken}`,
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify({
      admin_notes: adminNotes
    })
  });
  
  const data = await response.json();
  
  if (data.success) {
    alert('✅ Report rejected successfully!');
    fetchReports();
  }
}
```

### Get Flagged Users

```javascript
async function fetchFlaggedUsers() {
  const response = await fetch('/api/admin/reports/flagged_users/', {
    headers: {
      'Authorization': `Token ${adminToken}`,
    }
  });
  
  const data = await response.json();
  
  // Render flagged users table
  renderFlaggedUsersTable(data.flagged_users);
}
```

---

## 📋 Report Status Flow

```
PENDING → UNDER_REVIEW → VERIFIED/REJECTED/RESOLVED
```

**Status Descriptions:**
- **pending** - New report, awaiting admin review
- **under_review** - Admin is investigating
- **verified** - Violation confirmed, report_count incremented
- **rejected** - No violation found
- **resolved** - Action taken, case closed

---

## 🎯 Admin Panel UI Suggestions

### Dashboard Cards
```
┌─────────────────┬─────────────────┬─────────────────┐
│ Pending Reports │ Under Review    │ Verified Today  │
│      25         │       10        │        5        │
└─────────────────┴─────────────────┴─────────────────┘
```

### Reports Table
```
| ID | Reporter | Reported User | Type    | Reason      | Status  | Date       | Actions          |
|----|----------|---------------|---------|-------------|---------|------------|------------------|
| 1  | alice    | bob          | Post    | Spam        | Pending | 2025-11-02 | View | Verify | Reject |
| 2  | john     | jane         | Profile | Harassment  | Pending | 2025-11-01 | View | Verify | Reject |
```

### Filters
```
Status: [All ▼] | Type: [All ▼] | Reason: [All ▼] | Search: [____]
```

### Report Detail Modal
```
┌─────────────────────────────────────────────────┐
│ Report #1 - Post Report                         │
├─────────────────────────────────────────────────┤
│ Reporter: alice (@alice)                        │
│ Reported: bob (@bob) - Reports: 2               │
│ Reason: Spam or Misleading                      │
│ Description: This post contains spam...         │
│                                                 │
│ Screenshot: [View Full Size]                    │
│ [Screenshot Preview]                            │
│                                                 │
│ Action Taken: [________________________]        │
│ Admin Notes:  [________________________]        │
│                                                 │
│ [Verify] [Reject] [Mark Under Review] [Close]  │
└─────────────────────────────────────────────────┘
```

---

## ✅ Summary

Your custom admin panel now has full access to:

✅ **Dashboard Statistics** - Overview of all reports  
✅ **Report List** - Filterable, searchable, paginated  
✅ **Report Details** - Full information with screenshot  
✅ **Verify Reports** - Increment user report counts  
✅ **Reject Reports** - Track false reports  
✅ **Flagged Users** - Users with 3+ verified reports  
✅ **Statistics** - Overall reporting metrics  

**All endpoints are secured with admin-only permissions!** 🔒
