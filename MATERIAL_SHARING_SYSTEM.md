# Study Material Sharing System Documentation

## 🎓 Overview

A comprehensive study material sharing system where users can donate and request educational materials (physical books and PDFs) with intelligent location-based filtering.

---

## ✨ Key Features

### For Donors
- ✅ Donate physical books with photos
- ✅ Share PDF documents
- ✅ Specify semester, course, and subject
- ✅ Location automatically taken from profile
- ✅ Manage multiple donations separately
- ✅ View and manage requests (first-come-first-served)
- ✅ Approve/reject requests
- ✅ Chat with approved requesters
- ✅ Mark handover as complete

### For Receivers
- ✅ Search materials by semester, course, subject
- ✅ **Books**: Only see donations within 5km radius
- ✅ **PDFs**: See all available PDFs (no location limit)
- ✅ Filter by material type (book/PDF)
- ✅ Request books (creates chat after approval)
- ✅ Download PDFs instantly
- ✅ Location automatically detected from profile
- ✅ Track request status

### Smart Features
- 🎯 **5km Radius Filter**: Books only shown if within 5km
- 📍 **Automatic Location**: Uses user's profile location
- ⏱️ **First-Come-First-Served**: Requests shown in order received
- 💬 **1v1 Chat**: Created only after donor approves
- 🚫 **Auto-Rejection**: Other requests rejected when one is approved
- 📊 **Separate Lists**: Each donation managed independently

---

## 📊 Database Models

### StudyMaterial
```python
{
    "id": 1,
    "donor": User,
    "title": "Data Structures and Algorithms",
    "description": "Comprehensive guide with examples",
    "material_type": "book" | "pdf",
    "semester": "3",
    "course": "Computer Science",
    "subject": "Data Structures",
    "book_image": "/media/materials/book_images/...",  # For books
    "pdf_file": "/media/materials/pdfs/...",           # For PDFs
    "latitude": 27.7172,
    "longitude": 85.3240,
    "location_address": "Kathmandu, Nepal",
    "is_available": true,
    "is_active": true,
    "created_at": "2025-10-22T10:00:00Z"
}
```

### MaterialRequest
```python
{
    "id": 1,
    "material": StudyMaterial,
    "requester": User,
    "message": "I need this book for my exams",
    "status": "pending" | "approved" | "rejected" | "completed" | "cancelled",
    "requested_at": "2025-10-22T10:30:00Z",
    "responded_at": "2025-10-22T11:00:00Z",
    "conversation": Conversation  # Created when approved
}
```

---

## 🔌 API Endpoints

### 1. Create Donation

**Donate a Book:**
```http
POST /api/materials/
Authorization: Token {your_token}
Content-Type: multipart/form-data

{
  "title": "Data Structures and Algorithms",
  "description": "Well-maintained book with notes",
  "material_type": "book",
  "semester": "3",
  "course": "Computer Science",
  "subject": "Data Structures",
  "book_image": <file>,
  "is_available": true
}
```

**Donate a PDF:**
```http
POST /api/materials/
Authorization: Token {your_token}
Content-Type: multipart/form-data

{
  "title": "Introduction to Algorithms",
  "material_type": "pdf",
  "semester": "3",
  "course": "Computer Science",
  "subject": "Algorithms",
  "pdf_file": <file>
}
```

**Response:**
```json
{
  "id": 1,
  "donor": {
    "id": 1,
    "username": "alice",
    "profile_picture": "/media/profile_pics/alice.jpg"
  },
  "title": "Data Structures and Algorithms",
  "material_type": "book",
  "semester": "3",
  "course": "Computer Science",
  "latitude": 27.7172,
  "longitude": 85.3240,
  "is_available": true,
  "created_at": "2025-10-22T10:00:00Z"
}
```

---

### 2. Browse Materials (Receiver)

**Get All Materials (with filters):**
```http
GET /api/materials/?semester=3&course=Computer&type=book
Authorization: Token {your_token}
```

**Query Parameters:**
- `semester` - Filter by semester (1-8)
- `course` - Filter by course name (partial match)
- `type` - Filter by type (`book` or `pdf`)
- `available` - Only available materials (default: true)
- `exclude_own` - Exclude own donations (default: true)

**Response:**
```json
{
  "count": 15,
  "next": "http://api.example.com/api/materials/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "donor": {...},
      "title": "Data Structures",
      "material_type": "book",
      "semester": "3",
      "course": "Computer Science",
      "book_image": "/media/materials/book_images/abc123.jpg",
      "distance_km": 2.5,  // Distance from your location
      "is_available": true,
      "has_requested": false
    }
  ]
}
```

**Important:** 
- Books are automatically filtered to show only those within 5km
- PDFs are shown regardless of location
- Your location is taken from your profile automatically

---

### 3. Search Materials

```http
GET /api/materials/search/?q=algorithms
Authorization: Token {your_token}
```

**Response:**
```json
{
  "count": 5,
  "results": [...]
}
```

---

### 4. Request Material

```http
POST /api/materials/{material_id}/request/
Authorization: Token {your_token}
Content-Type: application/json

{
  "message": "I need this book for my semester exams. Can we meet at college?"
}
```

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 1,
    "material": {...},
    "requester": {...},
    "message": "I need this book...",
    "status": "pending",
    "requested_at": "2025-10-22T10:30:00Z"
  },
  "message": "Request sent successfully"
}
```

**Validation:**
- ❌ Cannot request own material
- ❌ Cannot request if already requested
- ❌ Cannot request unavailable material
- ❌ Books: Must be within 5km (automatic check)
- ❌ Must have location set in profile for books

---

### 5. View Requests (Donor)

```http
GET /api/materials/{material_id}/requests/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "total": 5,
  "pending": [
    {
      "id": 1,
      "requester": {
        "id": 2,
        "username": "bob",
        "profile_picture": "/media/profile_pics/bob.jpg"
      },
      "message": "I need this book...",
      "status": "pending",
      "requested_at": "2025-10-22T10:30:00Z"  // First request
    },
    {
      "id": 2,
      "requester": {...},
      "requested_at": "2025-10-22T10:30:01Z"  // Second request (0.01s later)
    }
  ],
  "approved": [...],
  "rejected": [...]
}
```

**Note:** Requests are ordered by `requested_at` (first-come-first-served)

---

### 6. Approve Request (Donor)

```http
POST /api/requests/{request_id}/approve/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 1,
    "status": "approved",
    "responded_at": "2025-10-22T11:00:00Z",
    "conversation_id": 5
  },
  "conversation_id": 5,
  "message": "Request approved. Chat conversation created."
}
```

**What Happens:**
1. ✅ Request status changed to "approved"
2. ✅ Chat conversation created between donor and requester
3. ✅ Material marked as unavailable (for books)
4. ✅ All other pending requests automatically rejected

---

### 7. Reject Request (Donor)

```http
POST /api/requests/{request_id}/reject/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 2,
    "status": "rejected",
    "responded_at": "2025-10-22T11:00:00Z"
  },
  "message": "Request rejected"
}
```

**What Happens:**
- ❌ Requester cannot message donor (unless mutual followers)
- ✅ Donor can approve another request
- ✅ Material remains available

---

### 8. Complete Handover (Donor)

```http
POST /api/requests/{request_id}/complete/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "success": true,
  "request": {
    "id": 1,
    "status": "completed",
    "completed_at": "2025-10-22T15:00:00Z"
  },
  "message": "Request marked as completed"
}
```

**What Happens:**
- ✅ Material marked as unavailable
- ✅ Transaction complete

---

### 9. Download PDF

```http
GET /api/materials/{material_id}/download/
Authorization: Token {your_token}
```

**Response:** PDF file download

**What Happens:**
- ✅ Download tracked in database
- ✅ File sent to user
- ✅ No approval needed for PDFs

---

### 10. My Donations

```http
GET /api/materials/my-donations/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "count": 3,
  "materials": [
    {
      "id": 1,
      "title": "Data Structures",
      "material_type": "book",
      "is_available": false,
      "request_count": 5,
      "download_count": 0
    },
    {
      "id": 2,
      "title": "Algorithms PDF",
      "material_type": "pdf",
      "is_available": true,
      "download_count": 42
    }
  ]
}
```

---

### 11. My Requests

```http
GET /api/requests/my-requests/
Authorization: Token {your_token}
```

**Response:**
```json
{
  "count": 3,
  "requests": [
    {
      "id": 1,
      "material": {...},
      "status": "approved",
      "conversation_id": 5,
      "requested_at": "2025-10-22T10:30:00Z"
    },
    {
      "id": 2,
      "material": {...},
      "status": "pending"
    }
  ]
}
```

---

## 🎯 Complete User Flow

### Donor Flow (Book)

1. **Create Donation**
   ```
   POST /api/materials/
   - Upload book image
   - Specify semester, course, subject
   - Location auto-filled from profile
   ```

2. **Receive Requests**
   ```
   GET /api/materials/{id}/requests/
   - See all requests in order
   - First request at 10:30:00
   - Second request at 10:30:01
   ```

3. **Approve First Request**
   ```
   POST /api/requests/1/approve/
   - Chat created automatically
   - Other requests auto-rejected
   - Book marked unavailable
   ```

4. **Chat with Requester**
   ```
   Connect to: ws://localhost:8000/ws/chat/{conversation_id}/
   - Coordinate meetup
   - Discuss handover details
   ```

5. **Complete Handover**
   ```
   POST /api/requests/1/complete/
   - Mark as completed
   ```

---

### Receiver Flow (Book)

1. **Browse Books**
   ```
   GET /api/materials/?semester=3&type=book
   - Only books within 5km shown
   - Location auto-detected
   ```

2. **Request Book**
   ```
   POST /api/materials/1/request/
   - Send message to donor
   - Wait for approval
   ```

3. **Get Approved**
   ```
   - Notification received
   - Chat conversation created
   ```

4. **Chat with Donor**
   ```
   ws://localhost:8000/ws/chat/{conversation_id}/
   - Coordinate meetup
   - Get book location
   ```

5. **Receive Book**
   ```
   - Meet donor
   - Get book
   - Transaction complete
   ```

---

### PDF Flow (Much Simpler)

**Donor:**
```
1. POST /api/materials/ (upload PDF)
2. Done! Users can download
```

**Receiver:**
```
1. GET /api/materials/?type=pdf
2. GET /api/materials/{id}/download/
3. Done! PDF downloaded
```

---

## 📍 Location System

### How It Works

1. **User Profile Location**
   ```python
   user.latitude = 27.7172
   user.longitude = 85.3240
   user.address = "Kathmandu, Nepal"
   ```

2. **Automatic Location for Donations**
   - When creating donation, location auto-filled from profile
   - No need to manually enter location

3. **5km Radius Calculation**
   ```python
   # Haversine formula used
   distance = calculate_distance(
       donor_lat, donor_lon,
       receiver_lat, receiver_lon
   )
   
   if distance <= 5:
       show_book()
   ```

4. **Filter Books by Location**
   ```
   GET /api/materials/?type=book
   
   Backend automatically:
   - Gets your location from profile
   - Calculates distance to each book
   - Only returns books within 5km
   ```

---

## 🔐 Security & Validation

### Donation Validation
- ✅ Books must have image
- ✅ PDFs must have PDF file
- ✅ Cannot mix book image with PDF file
- ✅ Location required for books

### Request Validation
- ✅ Cannot request own material
- ✅ Cannot duplicate requests
- ✅ Books: Must be within 5km
- ✅ Must have location in profile for books
- ✅ Material must be available

### Approval Logic
- ✅ Only donor can approve/reject
- ✅ Only pending requests can be processed
- ✅ Approving one rejects all others
- ✅ Chat created only after approval

---

## 📱 Frontend Integration Example

### React Component - Browse Materials

```jsx
import { useState, useEffect } from 'react';

function MaterialBrowser() {
  const [materials, setMaterials] = useState([]);
  const [filters, setFilters] = useState({
    semester: '3',
    type: 'book',
    course: ''
  });
  
  useEffect(() => {
    fetchMaterials();
  }, [filters]);
  
  const fetchMaterials = async () => {
    const params = new URLSearchParams(filters);
    const response = await fetch(
      `http://localhost:8000/api/materials/?${params}`,
      {
        headers: {
          'Authorization': `Token ${authToken}`
        }
      }
    );
    const data = await response.json();
    setMaterials(data.results);
  };
  
  const requestMaterial = async (materialId) => {
    const response = await fetch(
      `http://localhost:8000/api/materials/${materialId}/request/`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Token ${authToken}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: 'I need this for my exams'
        })
      }
    );
    
    if (response.ok) {
      alert('Request sent!');
    }
  };
  
  return (
    <div>
      {/* Filters */}
      <select onChange={(e) => setFilters({...filters, semester: e.target.value})}>
        <option value="1">Semester 1</option>
        <option value="2">Semester 2</option>
        {/* ... */}
      </select>
      
      <select onChange={(e) => setFilters({...filters, type: e.target.value})}>
        <option value="">All Types</option>
        <option value="book">Books Only</option>
        <option value="pdf">PDFs Only</option>
      </select>
      
      {/* Materials List */}
      {materials.map(material => (
        <div key={material.id}>
          <h3>{material.title}</h3>
          <p>{material.course} - Semester {material.semester}</p>
          
          {material.material_type === 'book' && (
            <>
              <img src={material.book_image} alt={material.title} />
              <p>Distance: {material.distance_km} km</p>
              <button onClick={() => requestMaterial(material.id)}>
                Request Book
              </button>
            </>
          )}
          
          {material.material_type === 'pdf' && (
            <a href={`/api/materials/${material.id}/download/`}>
              Download PDF
            </a>
          )}
        </div>
      ))}
    </div>
  );
}
```

### Donor - Manage Requests

```jsx
function DonationRequests({ materialId }) {
  const [requests, setRequests] = useState([]);
  
  useEffect(() => {
    fetchRequests();
  }, []);
  
  const fetchRequests = async () => {
    const response = await fetch(
      `http://localhost:8000/api/materials/${materialId}/requests/`,
      {
        headers: { 'Authorization': `Token ${authToken}` }
      }
    );
    const data = await response.json();
    setRequests(data.pending);
  };
  
  const approveRequest = async (requestId) => {
    const response = await fetch(
      `http://localhost:8000/api/requests/${requestId}/approve/`,
      {
        method: 'POST',
        headers: { 'Authorization': `Token ${authToken}` }
      }
    );
    
    const data = await response.json();
    
    if (data.success) {
      // Redirect to chat
      window.location.href = `/chat/${data.conversation_id}`;
    }
  };
  
  const rejectRequest = async (requestId) => {
    await fetch(
      `http://localhost:8000/api/requests/${requestId}/reject/`,
      {
        method: 'POST',
        headers: { 'Authorization': `Token ${authToken}` }
      }
    );
    fetchRequests(); // Refresh
  };
  
  return (
    <div>
      <h2>Requests (First-Come-First-Served)</h2>
      {requests.map((req, index) => (
        <div key={req.id}>
          <span>#{index + 1}</span>
          <h4>{req.requester.username}</h4>
          <p>{req.message}</p>
          <small>{new Date(req.requested_at).toLocaleString()}</small>
          
          <button onClick={() => approveRequest(req.id)}>
            Approve & Chat
          </button>
          <button onClick={() => rejectRequest(req.id)}>
            Reject
          </button>
        </div>
      ))}
    </div>
  );
}
```

---

## 🎓 Semester & Course Options

```python
SEMESTER_CHOICES = [
    ('1', 'Semester 1'),
    ('2', 'Semester 2'),
    ('3', 'Semester 3'),
    ('4', 'Semester 4'),
    ('5', 'Semester 5'),
    ('6', 'Semester 6'),
    ('7', 'Semester 7'),
    ('8', 'Semester 8'),
]

# Course examples:
- Computer Science
- Engineering
- Business Administration
- Medicine
- etc.
```

---

## 📊 Statistics & Analytics

### Get Download Stats (PDF)

```http
GET /api/materials/{material_id}/stats/
```

**Response:**
```json
{
  "total_downloads": 42,
  "unique_users": 35,
  "recent_downloads": [
    {
      "user": {...},
      "downloaded_at": "2025-10-22T15:00:00Z"
    }
  ]
}
```

---

## ✅ Summary

### What's Implemented

1. ✅ **Donation System**
   - Books with images
   - PDFs with files
   - Automatic location from profile
   - Semester/course/subject categorization

2. ✅ **Request System**
   - First-come-first-served ordering
   - Approve/reject functionality
   - Auto-rejection of other requests
   - Chat creation on approval

3. ✅ **Location System**
   - 5km radius for books
   - Automatic location detection
   - Haversine distance calculation
   - No location limit for PDFs

4. ✅ **Chat Integration**
   - 1v1 chat after approval
   - Coordinate meetup
   - Complete button in chat

5. ✅ **Separate Management**
   - Each donation managed independently
   - Multiple donations per user
   - Individual request lists

### Ready to Use!

Your material sharing system is complete and ready for production use!

