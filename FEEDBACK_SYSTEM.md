# Feedback & Verification System Documentation

## 🎯 Overview

A comprehensive feedback system where requesters confirm receipt of materials and provide ratings/feedback to donors. Successful donations increment the donor's donation count.

---

## ✨ Key Features

### For Requesters
- ✅ **Received Button** - Confirm successful receipt
- ✅ **Not Received Button** - Report failed handover
- ✅ **Feedback** - Provide written feedback
- ✅ **Rating** - Rate donor (1-5 stars)
- ✅ **Update Feedback** - Can update feedback later

### For Donors
- ✅ **Donation Count** - Tracks successful donations (starts at 0)
- ✅ **View Feedback** - See all feedback from requesters
- ✅ **Average Rating** - See average rating across all donations
- ✅ **Public Stats** - Donation stats visible to all users

---

## 🔄 Complete Flow

### Step-by-Step Process

**1. Donor Marks as Complete**
```http
POST /api/requests/{request_id}/complete/

Status: APPROVED → COMPLETED
```

**2. Requester Sees Two Buttons**
- **Received** - Book successfully received
- **Not Received** - Book not received

**3a. If Received (Success)**
```http
POST /api/requests/{request_id}/mark-received/
Content-Type: application/json

{
  "feedback": "Great book! Donor was very helpful.",
  "rating": 5
}

Result:
- Status: COMPLETED → RECEIVED ✅
- Donor's donation count: +1
- Material: Inactive
- Other requests: Rejected
```

**3b. If Not Received (Failed)**
```http
POST /api/requests/{request_id}/mark-not-received/
Content-Type: application/json

{
  "feedback": "Donor didn't show up at meeting point."
}

Result:
- Status: COMPLETED → NOT_RECEIVED ❌
- Material: Available again
- On-hold requests: Restored to PENDING
- Donor's count: No change
```

**4. Submit/Update Feedback (Optional)**
```http
POST /api/requests/{request_id}/submit-feedback/
Content-Type: application/json

{
  "feedback": "Updated: Book condition was excellent!",
  "rating": 5
}
```

---

## 📊 Request Status Flow (Updated)

```
PENDING → APPROVED → COMPLETED
   ↓          ↓           ↓
ON_HOLD      CHAT    RECEIVED (Success)
                          ↓
                    Donor Count +1
                    Material Inactive

                     OR

                    NOT_RECEIVED (Failed)
                          ↓
                    Material Available
                    Queue Restored
```

---

## 🔌 API Endpoints

### 1. Mark as Received (Requester)

```http
POST /api/requests/{request_id}/mark-received/
Authorization: Token {your_token}
Content-Type: application/json

{
  "feedback": "Great experience! Book was in perfect condition.",
  "rating": 5
}
```

**Validation:**
- ✅ Only requester can mark as received
- ✅ Only COMPLETED requests can be marked
- ✅ Rating must be 1-5 (optional)
- ✅ Feedback is optional

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 1,
    "status": "received",
    "received_at": "2025-10-23T10:30:00Z",
    "requester_feedback": "Great experience!",
    "requester_rating": 5,
    "feedback_submitted_at": "2025-10-23T10:30:00Z"
  },
  "donor_donations_count": 5,
  "message": "Material marked as received. Thank you for your feedback!"
}
```

**What Happens:**
1. ✅ Request status: COMPLETED → RECEIVED
2. ✅ Donor's `successful_donations_count` +1
3. ✅ Material marked as inactive
4. ✅ All remaining requests rejected
5. ✅ Feedback saved

---

### 2. Mark as Not Received (Requester)

```http
POST /api/requests/{request_id}/mark-not-received/
Authorization: Token {your_token}
Content-Type: application/json

{
  "feedback": "Donor didn't show up at the agreed meeting point."
}
```

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 1,
    "status": "not_received",
    "received_at": "2025-10-23T10:30:00Z",
    "requester_feedback": "Donor didn't show up...",
    "feedback_submitted_at": "2025-10-23T10:30:00Z"
  },
  "message": "Marked as not received. Material is now available again for other requesters."
}
```

**What Happens:**
1. ✅ Request status: COMPLETED → NOT_RECEIVED
2. ✅ Material becomes available again
3. ✅ On-hold requests restored to PENDING
4. ✅ Donor's count unchanged
5. ✅ Feedback saved (visible to donor)

---

### 3. Submit/Update Feedback (Requester)

```http
POST /api/requests/{request_id}/submit-feedback/
Authorization: Token {your_token}
Content-Type: application/json

{
  "feedback": "Updated feedback: The book helped me ace my exams!",
  "rating": 5
}
```

**Validation:**
- ✅ Only requester can submit feedback
- ✅ Only for RECEIVED or NOT_RECEIVED requests
- ✅ Feedback cannot be empty
- ✅ Rating must be 1-5 (optional)

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 1,
    "requester_feedback": "Updated feedback...",
    "requester_rating": 5,
    "feedback_submitted_at": "2025-10-23T11:00:00Z"
  },
  "message": "Feedback submitted successfully"
}
```

---

### 4. Get Donation Feedback (Donor)

```http
GET /api/materials/{material_id}/feedback/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "count": 3,
  "average_rating": 4.7,
  "feedback": [
    {
      "id": 1,
      "requester": {
        "id": 2,
        "username": "bob",
        "profile_picture": "/media/profile_pics/bob.jpg"
      },
      "status": "received",
      "requester_feedback": "Great book! Very helpful.",
      "requester_rating": 5,
      "feedback_submitted_at": "2025-10-23T10:30:00Z"
    },
    {
      "id": 2,
      "requester": {
        "id": 3,
        "username": "charlie"
      },
      "status": "received",
      "requester_feedback": "Good condition, thanks!",
      "requester_rating": 4,
      "feedback_submitted_at": "2025-10-23T11:00:00Z"
    }
  ]
}
```

---

### 5. Get User Donation Stats

**Get Own Stats:**
```http
GET /api/users/donation-stats/
Authorization: Token {your_token}
```

**Get Another User's Stats:**
```http
GET /api/users/{username}/donation-stats/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "username": "alice",
  "total_donations": 10,
  "active_donations": 3,
  "successful_donations": 7,
  "average_rating": 4.5,
  "total_ratings": 7
}
```

**Fields:**
- `total_donations` - Total materials donated
- `active_donations` - Currently active donations
- `successful_donations` - Confirmed successful handovers
- `average_rating` - Average rating from all feedback
- `total_ratings` - Number of ratings received

---

## 🎬 Real-World Example

### Complete Transaction with Feedback

**Day 1 - 10:00 AM**
```
Alice donates "Data Structures" book
```

**Day 1 - 10:30 AM**
```
Bob requests the book
Status: PENDING
```

**Day 1 - 11:00 AM**
```
Alice approves Bob
Status: APPROVED
Chat created
```

**Day 1 - 3:00 PM**
```
Alice and Bob chat
Bob: "Can we meet at college library at 5 PM?"
Alice: "Sure, see you there!"
```

**Day 1 - 5:00 PM**
```
They meet at library
Alice hands over the book
Alice clicks "Complete" button

Status: COMPLETED
```

**Day 1 - 5:05 PM**
```
Bob receives the book
Bob clicks "Received" button
Provides feedback and rating

POST /api/requests/1/mark-received/
{
  "feedback": "Great book! Alice was very punctual and friendly.",
  "rating": 5
}

Result:
- Status: RECEIVED ✅
- Alice's donation count: 0 → 1 🎉
- Material: Inactive
- Transaction complete
```

**Day 2 - 10:00 AM**
```
Bob updates his feedback

POST /api/requests/1/submit-feedback/
{
  "feedback": "Update: This book helped me ace my exam! Highly recommend.",
  "rating": 5
}
```

**Anytime**
```
Alice views her stats

GET /api/users/donation-stats/

Response:
{
  "successful_donations": 1,
  "average_rating": 5.0,
  "total_ratings": 1
}
```

---

## 🚫 Failed Handover Example

**Day 1 - 5:00 PM**
```
Alice marks as complete
Status: COMPLETED
```

**Day 1 - 5:30 PM**
```
Bob waits at meeting point
Alice doesn't show up
Bob clicks "Not Received" button

POST /api/requests/1/mark-not-received/
{
  "feedback": "Donor didn't show up at the agreed meeting point."
}

Result:
- Status: NOT_RECEIVED ❌
- Material: Available again
- Charlie's request (on-hold): Restored to PENDING
- Alice's donation count: No change
- Alice can see Bob's feedback
```

**Day 1 - 6:00 PM**
```
Alice approves Charlie (next in queue)
Process continues...
```

---

## 💡 Frontend Integration

### React Component - Received/Not Received Buttons

```jsx
function ReceivedButtons({ requestId, onSuccess }) {
  const [showFeedbackModal, setShowFeedbackModal] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [rating, setRating] = useState(5);
  const [isReceived, setIsReceived] = useState(null);
  
  const handleReceived = async () => {
    setIsReceived(true);
    setShowFeedbackModal(true);
  };
  
  const handleNotReceived = async () => {
    setIsReceived(false);
    setShowFeedbackModal(true);
  };
  
  const submitFeedback = async () => {
    const endpoint = isReceived 
      ? `/api/requests/${requestId}/mark-received/`
      : `/api/requests/${requestId}/mark-not-received/`;
    
    const response = await fetch(endpoint, {
      method: 'POST',
      headers: {
        'Authorization': `Token ${authToken}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        feedback,
        rating: isReceived ? rating : undefined
      })
    });
    
    const data = await response.json();
    
    if (data.success) {
      alert(data.message);
      if (isReceived) {
        alert(`Donor's successful donations: ${data.donor_donations_count}`);
      }
      onSuccess();
    }
  };
  
  return (
    <div>
      <button onClick={handleReceived} className="btn-success">
        ✅ Received
      </button>
      
      <button onClick={handleNotReceived} className="btn-danger">
        ❌ Not Received
      </button>
      
      {showFeedbackModal && (
        <div className="modal">
          <h3>{isReceived ? 'Confirm Receipt' : 'Report Issue'}</h3>
          
          {isReceived && (
            <div>
              <label>Rating:</label>
              <select value={rating} onChange={(e) => setRating(e.target.value)}>
                <option value="5">⭐⭐⭐⭐⭐ Excellent</option>
                <option value="4">⭐⭐⭐⭐ Good</option>
                <option value="3">⭐⭐⭐ Average</option>
                <option value="2">⭐⭐ Poor</option>
                <option value="1">⭐ Very Poor</option>
              </select>
            </div>
          )}
          
          <textarea
            placeholder="Your feedback..."
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
          />
          
          <button onClick={submitFeedback}>Submit</button>
        </div>
      )}
    </div>
  );
}
```

### Display Donation Stats

```jsx
function UserProfile({ username }) {
  const [stats, setStats] = useState(null);
  
  useEffect(() => {
    fetchStats();
  }, [username]);
  
  const fetchStats = async () => {
    const response = await fetch(
      `/api/users/${username}/donation-stats/`,
      {
        headers: { 'Authorization': `Token ${authToken}` }
      }
    );
    const data = await response.json();
    setStats(data);
  };
  
  return (
    <div className="user-stats">
      <h3>{stats?.username}'s Donation Stats</h3>
      
      <div className="stat">
        <span>Successful Donations:</span>
        <strong>{stats?.successful_donations}</strong> 🎉
      </div>
      
      <div className="stat">
        <span>Average Rating:</span>
        <strong>{stats?.average_rating || 'N/A'}</strong> ⭐
      </div>
      
      <div className="stat">
        <span>Total Donations:</span>
        <strong>{stats?.total_donations}</strong>
      </div>
      
      <div className="stat">
        <span>Active Donations:</span>
        <strong>{stats?.active_donations}</strong>
      </div>
    </div>
  );
}
```

---

## 📊 Database Fields

### User Model (Updated)
```python
successful_donations_count = models.PositiveIntegerField(default=0)
current_semester = models.CharField(max_length=2, blank=True, null=True)
```

### MaterialRequest Model (Updated)
```python
received_at = models.DateTimeField(null=True, blank=True)
requester_feedback = models.TextField(blank=True)
requester_rating = models.PositiveSmallIntegerField(null=True, blank=True)
feedback_submitted_at = models.DateTimeField(null=True, blank=True)
```

---

## ✅ Summary

### What's New

1. **Received/Not Received Buttons**
   - Requester confirms receipt
   - Two-way verification system

2. **Donation Count**
   - Tracks successful donations
   - Starts at 0
   - Increments only on "Received"
   - Visible to all users

3. **Feedback System**
   - Written feedback
   - 1-5 star rating
   - Can update later
   - Visible to donor

4. **Statistics**
   - Total donations
   - Successful donations
   - Average rating
   - Public profile stats

### Benefits

✅ **Trust Building** - Verified donations build reputation
✅ **Accountability** - Both parties accountable
✅ **Quality Control** - Ratings encourage good behavior
✅ **Transparency** - Public stats visible to all
✅ **Recovery** - Failed handovers don't waste opportunities

---

## 🎯 Complete Feature List

Your material sharing system now has:

1. ✅ Location-based filtering (5km)
2. ✅ Smart request queue (first-come-first-served)
3. ✅ On-hold system (not auto-rejection)
4. ✅ Rejection recovery
5. ✅ Semester validation
6. ✅ Manual deletion
7. ✅ Dual role support
8. ✅ **Received/Not Received buttons**
9. ✅ **Feedback and ratings**
10. ✅ **Donation count tracking**
11. ✅ **Public donation statistics**

**The system is complete and production-ready! 🚀**
