# Quick Start Guide - Follow System & Real-Time Chat

## 🚀 Installation Steps

### 1. Install Python Packages

```bash
cd c:\Users\Acer\Desktop\new\bim_resource_share
pip install -r requirements.txt
```

This will install:
- Django Channels (WebSocket support)
- Django REST Framework (API)
- Redis support
- CORS headers
- And all other dependencies

### 2. Install Redis (Required for Real-Time Chat)

**Option A: Using Docker (Recommended)**
```bash
docker run -d -p 6379:6379 --name redis redis:latest
```

**Option B: Windows Native**
1. Download Redis from: https://github.com/microsoftarchive/redis/releases
2. Extract and run `redis-server.exe`

**Option C: WSL (Windows Subsystem for Linux)**
```bash
wsl
sudo apt-get update
sudo apt-get install redis-server
redis-server
```

### 3. Verify Redis is Running

```bash
redis-cli ping
# Should return: PONG
```

### 4. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create a Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 6. Start the Server

**For Development (with WebSocket support):**
```bash
daphne -b 0.0.0.0 -p 8000 bim_resource_share.asgi:application
```

**Or use Django's runserver:**
```bash
python manage.py runserver
```

---

## 📝 Quick Test

### 1. Create Two Users

```bash
# Using Django shell
python manage.py shell
```

```python
from accounts.models import CustomUser

# Create User 1
user1 = CustomUser.objects.create_user(
    email='alice@example.com',
    username='alice',
    password='password123'
)

# Create User 2
user2 = CustomUser.objects.create_user(
    email='bob@example.com',
    username='bob',
    password='password123'
)
```

### 2. Get Authentication Tokens

```bash
# Using Django shell
python manage.py shell
```

```python
from rest_framework.authtoken.models import Token
from accounts.models import CustomUser

user1 = CustomUser.objects.get(username='alice')
user2 = CustomUser.objects.get(username='bob')

token1 = Token.objects.create(user=user1)
token2 = Token.objects.create(user=user2)

print(f"Alice's token: {token1.key}")
print(f"Bob's token: {token2.key}")
```

### 3. Test Follow System

**Alice follows Bob:**
```bash
curl -X POST http://localhost:8000/api/users/bob/follow/ \
  -H "Authorization: Token ALICE_TOKEN"
```

**Bob follows Alice back:**
```bash
curl -X POST http://localhost:8000/api/users/alice/follow/ \
  -H "Authorization: Token BOB_TOKEN"
```

**Check if they can chat:**
```bash
curl -X GET http://localhost:8000/api/users/bob/following-status/ \
  -H "Authorization: Token ALICE_TOKEN"
```

Response should show:
```json
{
  "following": true,
  "is_mutual": true,
  "can_chat": true
}
```

### 4. Create Conversation

```bash
curl -X POST http://localhost:8000/api/conversations/bob/create/ \
  -H "Authorization: Token ALICE_TOKEN"
```

### 5. Send Message via REST API

```bash
curl -X POST http://localhost:8000/api/conversations/1/send/ \
  -H "Authorization: Token ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content": "Hello Bob!"}'
```

### 6. Test WebSocket Chat

Open browser console and run:

```javascript
// Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/chat/1/');

// Listen for messages
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Received:', data);
};

// Send a message
ws.send(JSON.stringify({
  type: 'chat_message',
  message: 'Hello from WebSocket!'
}));

// Send typing indicator
ws.send(JSON.stringify({
  type: 'typing',
  is_typing: true
}));
```

---

## 🎯 API Endpoints Summary

### Follow System
- `POST /api/users/{username}/follow/` - Follow a user
- `DELETE /api/users/{username}/unfollow/` - Unfollow a user
- `GET /api/users/{username}/following-status/` - Check follow status
- `GET /api/users/{username}/followers/` - Get followers list
- `GET /api/users/{username}/following/` - Get following list
- `GET /api/users/mutual-followers/` - Get users you can chat with

### Chat System
- `GET /api/conversations/` - Get all conversations
- `POST /api/conversations/{username}/create/` - Create/get conversation
- `GET /api/conversations/{id}/messages/` - Get messages
- `POST /api/conversations/{id}/send/` - Send message
- `PATCH /api/conversations/{id}/mark-read/` - Mark as read
- `GET /api/messages/unread-count/` - Get unread count

### WebSocket
- `ws://localhost:8000/ws/chat/{conversation_id}/` - Real-time chat
- `ws://localhost:8000/ws/notifications/` - Real-time notifications

---

## 🔧 Configuration

### CORS Settings (for Frontend)

In `settings.py`, CORS is already configured for:
- `http://localhost:3000` (React default)
- `http://localhost:5173` (Vite default)

To add more origins:
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://your-frontend-url.com",
]
```

### Redis Configuration

Default Redis connection: `127.0.0.1:6379`

To change:
```python
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [('your-redis-host', 6379)],
        },
    },
}
```

---

## 📚 Documentation Files

1. **CHAT_AND_FOLLOW_SYSTEM.md** - Complete API documentation
2. **BACKEND_SETUP_SUMMARY.md** - Initial backend setup
3. **API_ENDPOINTS_TODO.md** - All available endpoints
4. **requirements.txt** - Python dependencies

---

## ✅ Verification Checklist

- [ ] Redis is running (`redis-cli ping` returns `PONG`)
- [ ] All packages installed (`pip install -r requirements.txt`)
- [ ] Migrations applied (`python manage.py migrate`)
- [ ] Server running (`daphne` or `python manage.py runserver`)
- [ ] Can create users
- [ ] Can get authentication tokens
- [ ] Follow/unfollow works
- [ ] Can create conversations
- [ ] Can send messages via REST API
- [ ] WebSocket connection works
- [ ] Real-time messages appear

---

## 🐛 Common Issues

### Issue: Redis Connection Error
**Solution:** Make sure Redis is running
```bash
redis-cli ping  # Should return PONG
```

### Issue: WebSocket Connection Refused
**Solution:** Use `daphne` instead of `runserver`
```bash
daphne -b 0.0.0.0 -p 8000 bim_resource_share.asgi:application
```

### Issue: CORS Error in Frontend
**Solution:** Add your frontend URL to `CORS_ALLOWED_ORIGINS` in `settings.py`

### Issue: "Cannot chat with this user"
**Solution:** Make sure both users follow each other (mutual followers)

### Issue: Import Error for Channels
**Solution:** Reinstall channels
```bash
pip install --upgrade channels channels-redis daphne
```

---

## 🎉 You're Ready!

Your backend now supports:
- ✅ User follow/unfollow system
- ✅ Mutual follower detection
- ✅ Real-time WebSocket chat
- ✅ Message read receipts
- ✅ Typing indicators
- ✅ REST API for all operations
- ✅ Unread message counts
- ✅ Conversation management

Start building your frontend and connect to these APIs!

For detailed API documentation, see **CHAT_AND_FOLLOW_SYSTEM.md**
