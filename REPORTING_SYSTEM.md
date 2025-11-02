# Reporting System Documentation

## 🎯 Overview

A comprehensive reporting system that allows users to report posts, messages, and profiles. The system includes screenshot uploads, admin verification, and automatic report count tracking for flagged users.

---

## ✨ Key Features

### For Users
- ✅ **Report Posts** - Report inappropriate posts with screenshots
- ✅ **Report Messages** - Report abusive messages with evidence
- ✅ **Report Profiles** - Report user profiles for violations
- ✅ **Screenshot Upload** - Upload screenshot evidence (required)
- ✅ **Multiple Report Reasons** - Choose from 9 different violation types
- ✅ **Track Reports** - View status of submitted reports
- ✅ **Report Statistics** - See your reporting history and accuracy

### For Admins
- ✅ **Admin Dashboard** - Comprehensive overview of all reports
- ✅ **Verify Reports** - Verify reports and increment user report counts
- ✅ **Reject Reports** - Reject false reports
- ✅ **Flagged Users** - View users with 3+ verified reports
- ✅ **Report Statistics** - Track reporting patterns and accuracy
- ✅ **Bulk Actions** - Process multiple reports at once
- ✅ **Screenshot Preview** - View evidence directly in admin panel

---

## 🔄 Report Flow

### User Submits Report
```
1. User encounters violation (post/message/profile)
2. User takes screenshot of the violation
3. User fills out report form:
   - Select report type (post/message/profile)
   - Choose reason (spam, harassment, hate speech, etc.)
   - Provide description
   - Upload screenshot
   - For messages: Include message text
4. System creates report with status: PENDING
```

### Admin Reviews Report
```
1. Admin views report in dashboard
2. Admin reviews screenshot and details
3. Admin takes action:
   
   Option A: VERIFY
   - Report status → VERIFIED
   - Reported user's report_count +1
   - Notification sent to reported user
   
   Option B: REJECT
   - Report status → REJECTED
   - Reporter's false_reports_made +1
   - Notification sent to reporter
   
   Option C: UNDER REVIEW
   - Report status → UNDER_REVIEW
   - Admin investigates further
   
   Option D: RESOLVE
   - Report status → RESOLVED
   - Action taken documented
```

---

## 🔌 API Endpoints

### 1. Create Report

**Endpoint:** `POST /api/reports/`

**Authentication:** Required

**Request Body (Post Report):**
```json
{
  "report_type": "post",
  "post_id": 123,
  "reason": "spam",
  "description": "This post contains spam content promoting fake products.",
  "screenshot": "<file upload>"
}
```

**Request Body (Message Report):**
```json
{
  "report_type": "message",
  "message_id": 456,
  "reason": "harassment",
  "description": "This user is sending harassing messages.",
  "reported_message_text": "The actual message content here",
  "screenshot": "<file upload>"
}
```

**Request Body (Profile Report):**
```json
{
  "report_type": "profile",
  "profile_username": "baduser123",
  "reason": "impersonation",
  "description": "This user is impersonating a faculty member.",
  "screenshot": "<file upload>"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Report submitted successfully. Our team will review it shortly.",
  "report": {
    "id": 1,
    "reporter_username": "alice",
    "reported_user_username": "bob",
    "report_type": "post",
    "report_type_display": "Post Report",
    "reason": "spam",
    "reason_display": "Spam or Misleading",
    "description": "This post contains spam...",
    "screenshot": "/media/reports/screenshots/2025/11/02/screenshot.png",
    "status": "pending",
    "status_display": "Pending Review",
    "created_at": "2025-11-02T10:30:00Z"
  }
}
```

---

### 2. List Reports

**Endpoint:** `GET /api/reports/`

**Authentication:** Required

**Query Parameters:**
- `status` - Filter by status (pending, under_review, verified, rejected, resolved)
- `type` - Filter by report type (post, message, profile)
- `reported_user` - Filter by reported username

**Response:**
```json
{
  "count": 5,
  "results": [
    {
      "id": 1,
      "reporter_username": "alice",
      "reported_user_username": "bob",
      "report_type": "post",
      "reason": "spam",
      "status": "pending",
      "created_at": "2025-11-02T10:30:00Z"
    }
  ]
}
```

**Note:** Regular users only see their own reports. Admins see all reports.

---

### 3. Get Report Details

**Endpoint:** `GET /api/reports/{id}/`

**Authentication:** Required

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
  "description": "This post contains spam...",
  "screenshot": "/media/reports/screenshots/2025/11/02/screenshot.png",
  "reported_content_details": {
    "type": "post",
    "id": 123,
    "content": "Post content here...",
    "created_at": "2025-11-01T15:00:00Z",
    "media_type": "image"
  },
  "status": "verified",
  "reviewed_by_username": "admin",
  "reviewed_at": "2025-11-02T11:00:00Z",
  "admin_notes": "Confirmed spam violation",
  "action_taken": "Post removed, user warned",
  "created_at": "2025-11-02T10:30:00Z"
}
```

---

### 4. Get My Reports

**Endpoint:** `GET /api/reports/my-reports/`

**Authentication:** Required

**Query Parameters:**
- `status` - Filter by status

**Response:**
```json
{
  "count": 3,
  "results": [...]
}
```

---

### 5. Get Report Statistics

**Endpoint:** `GET /api/reports/statistics/`

**Authentication:** Required

**Response:**
```json
{
  "username": "alice",
  "total_reports_received": 0,
  "verified_reports_received": 0,
  "total_reports_made": 3,
  "false_reports_made": 0,
  "report_accuracy_rate": 100.0,
  "is_flagged_user": false,
  "last_reported_at": null,
  "last_report_made_at": "2025-11-02T10:30:00Z"
}
```

---

### 6. Admin: Take Action on Report

**Endpoint:** `POST /api/reports/{id}/take-action/`

**Authentication:** Admin only

**Request Body (Verify):**
```json
{
  "action": "verify",
  "action_taken": "Post removed, user warned for spam violation",
  "admin_notes": "Clear violation of spam policy"
}
```

**Request Body (Reject):**
```json
{
  "action": "reject",
  "admin_notes": "No violation found, content is acceptable"
}
```

**Request Body (Under Review):**
```json
{
  "action": "under_review"
}
```

**Request Body (Resolve):**
```json
{
  "action": "resolve",
  "action_taken": "User account suspended for 7 days",
  "admin_notes": "Severe violation, temporary suspension applied"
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

---

### 7. Admin: Dashboard Statistics

**Endpoint:** `GET /api/reports/admin-dashboard/`

**Authentication:** Admin only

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
      "reported_user__username": "baduser1",
      "reported_user__id": 123,
      "reported_user__report_count": 5,
      "report_count": 8
    }
  ],
  "recent_reports": [...]
}
```

---

### 8. Admin: Flagged Users

**Endpoint:** `GET /api/reports/flagged-users/`

**Authentication:** Admin only

**Response:**
```json
{
  "count": 5,
  "flagged_users": [
    {
      "id": 123,
      "username": "baduser1",
      "email": "baduser1@example.com",
      "report_count": 5,
      "total_reports_received": 8,
      "verified_reports_received": 5,
      "last_reported_at": "2025-11-02T10:00:00Z"
    }
  ]
}
```

---

## 📊 Report Reasons

| Code | Display Name | Description |
|------|--------------|-------------|
| `spam` | Spam or Misleading | Spam content, scams, or misleading information |
| `harassment` | Harassment or Bullying | Harassment, bullying, or threatening behavior |
| `hate_speech` | Hate Speech | Hate speech or discrimination |
| `violence` | Violence or Dangerous Content | Violence, self-harm, or dangerous activities |
| `nudity` | Nudity or Sexual Content | Inappropriate sexual content |
| `false_info` | False Information | Misinformation or fake news |
| `intellectual_property` | Intellectual Property Violation | Copyright or trademark infringement |
| `impersonation` | Impersonation | Impersonating another person or entity |
| `other` | Other | Other violations not listed above |

---

## 📊 Report Status Flow

```
PENDING → UNDER_REVIEW → VERIFIED/REJECTED/RESOLVED
   ↓           ↓              ↓
Initial    Investigating   Final Decision
```

**Status Descriptions:**
- **Pending** - Report submitted, awaiting admin review
- **Under Review** - Admin is investigating the report
- **Verified** - Report confirmed, violation found, report_count incremented
- **Rejected** - No violation found, report dismissed
- **Resolved** - Action taken, case closed

---

## 🎬 Real-World Example

### Scenario: Reporting a Spam Post

**Step 1: User Encounters Spam**
```
Alice sees a post from Bob promoting fake products.
She takes a screenshot of the post.
```

**Step 2: Submit Report**
```http
POST /api/reports/
Content-Type: multipart/form-data

{
  "report_type": "post",
  "post_id": 123,
  "reason": "spam",
  "description": "This post is promoting fake products and scamming students.",
  "screenshot": <screenshot.png>
}

Response:
{
  "success": true,
  "message": "Report submitted successfully..."
}
```

**Step 3: Admin Reviews**
```
Admin logs into admin panel
Views report with screenshot
Confirms it's spam
Clicks "Verify Reports" action
```

**Step 4: System Updates**
```
✅ Report status: PENDING → VERIFIED
✅ Bob's report_count: 0 → 1
✅ Notification sent to Bob
✅ Admin notes: "Confirmed spam violation"
✅ Action taken: "Post removed, user warned"
```

**Step 5: Bob Receives Notification**
```
Notification: "A report against you has been verified by an admin. 
Reason: Spam or Misleading"
```

---

## 💡 Frontend Integration

### React Component - Report Button

```jsx
import React, { useState } from 'react';

function ReportButton({ reportType, itemId, reportedUsername }) {
  const [showModal, setShowModal] = useState(false);
  const [reason, setReason] = useState('spam');
  const [description, setDescription] = useState('');
  const [screenshot, setScreenshot] = useState(null);
  const [messageText, setMessageText] = useState('');
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    
    const formData = new FormData();
    formData.append('report_type', reportType);
    formData.append('reason', reason);
    formData.append('description', description);
    formData.append('screenshot', screenshot);
    
    if (reportType === 'post') {
      formData.append('post_id', itemId);
    } else if (reportType === 'message') {
      formData.append('message_id', itemId);
      formData.append('reported_message_text', messageText);
    } else if (reportType === 'profile') {
      formData.append('profile_username', reportedUsername);
    }
    
    const response = await fetch('/api/reports/', {
      method: 'POST',
      headers: {
        'Authorization': `Token ${authToken}`
      },
      body: formData
    });
    
    const data = await response.json();
    
    if (data.success) {
      alert('Report submitted successfully!');
      setShowModal(false);
    }
  };
  
  return (
    <>
      <button onClick={() => setShowModal(true)} className="btn-report">
        🚩 Report
      </button>
      
      {showModal && (
        <div className="modal">
          <h3>Report {reportType}</h3>
          <form onSubmit={handleSubmit}>
            <select value={reason} onChange={(e) => setReason(e.target.value)}>
              <option value="spam">Spam or Misleading</option>
              <option value="harassment">Harassment or Bullying</option>
              <option value="hate_speech">Hate Speech</option>
              <option value="violence">Violence or Dangerous Content</option>
              <option value="nudity">Nudity or Sexual Content</option>
              <option value="false_info">False Information</option>
              <option value="intellectual_property">IP Violation</option>
              <option value="impersonation">Impersonation</option>
              <option value="other">Other</option>
            </select>
            
            <textarea
              placeholder="Describe the violation..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required
            />
            
            {reportType === 'message' && (
              <textarea
                placeholder="Copy the message text here..."
                value={messageText}
                onChange={(e) => setMessageText(e.target.value)}
              />
            )}
            
            <input
              type="file"
              accept="image/*"
              onChange={(e) => setScreenshot(e.target.files[0])}
              required
            />
            <small>Screenshot is required as evidence</small>
            
            <button type="submit">Submit Report</button>
            <button type="button" onClick={() => setShowModal(false)}>
              Cancel
            </button>
          </form>
        </div>
      )}
    </>
  );
}
```

---

## 🔒 Security & Privacy

### User Privacy
- ✅ Users can only view their own reports
- ✅ Reported users are notified only after verification
- ✅ Reporter identity is visible to admins only

### Admin Controls
- ✅ Only admins can verify/reject reports
- ✅ All admin actions are logged
- ✅ Screenshot evidence required for all reports

### Abuse Prevention
- ✅ False report tracking
- ✅ Report accuracy rate calculation
- ✅ Automatic flagging of users with 3+ verified reports

---

## 📊 Database Models

### Report Model
```python
- reporter: ForeignKey(CustomUser)
- reported_user: ForeignKey(CustomUser)
- report_type: CharField (post/message/profile)
- reason: CharField (9 choices)
- description: TextField
- screenshot: ImageField (required)
- reported_message_text: TextField (for messages)
- status: CharField (pending/under_review/verified/rejected/resolved)
- reviewed_by: ForeignKey(CustomUser, admin)
- reviewed_at: DateTimeField
- admin_notes: TextField
- action_taken: CharField
- created_at: DateTimeField
- updated_at: DateTimeField
```

### ReportStatistics Model
```python
- user: OneToOneField(CustomUser)
- total_reports_received: PositiveIntegerField
- verified_reports_received: PositiveIntegerField
- total_reports_made: PositiveIntegerField
- false_reports_made: PositiveIntegerField
- last_reported_at: DateTimeField
- last_report_made_at: DateTimeField
```

### CustomUser Model (Updated)
```python
- report_count: PositiveIntegerField (default=0)
  # Incremented when a report against this user is verified
```

---

## ✅ Summary

### What's Included

1. **Report Posts, Messages, and Profiles**
   - Comprehensive reporting for all content types
   - Screenshot evidence required

2. **Admin Verification System**
   - Verify, reject, or mark under review
   - Increment report_count on verification
   - Track all admin actions

3. **Report Statistics**
   - Track reports received and made
   - Calculate report accuracy rate
   - Identify flagged users (3+ verified reports)

4. **Notifications**
   - Notify reported users when verified
   - Notify reporters when rejected

5. **Admin Dashboard**
   - Overview of all reports
   - Filter by status, type, reason
   - View flagged users
   - Bulk actions support

### Benefits

✅ **User Safety** - Protect users from harmful content  
✅ **Accountability** - Track problematic users with report counts  
✅ **Evidence-Based** - Screenshot requirement ensures validity  
✅ **Admin Efficiency** - Comprehensive dashboard and bulk actions  
✅ **Transparency** - Users can track their report status  
✅ **Abuse Prevention** - False report tracking discourages misuse  

---

**The reporting system is complete and production-ready! 🚀**
