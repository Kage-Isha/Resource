# Real-Time Updates Setup Guide

## What Was Implemented

I've added real-time updates for likes and comments using Django Channels and WebSockets. When one user likes or comments on a post, all other users viewing that post will see the update instantly without refreshing.

## Requirements

For real-time updates to work, you need:

1. **Redis Server** - Running on localhost:6379
2. **ASGI Server** - Using Daphne (already configured)
3. **WebSocket Connection** - Browser must support WebSockets

## Setup Steps

### Step 1: Install and Start Redis

**On Windows:**
1. Download Redis from: https://github.com/microsoftarchive/redis/releases
2. Extract and run `redis-server.exe`
3. Keep the Redis window open while testing

**Alternative - Using WSL (Windows Subsystem for Linux):**
```bash
wsl
sudo apt update
sudo apt install redis-server
redis-server
```

**On Mac:**
```bash
brew install redis
redis-server
```

**On Linux:**
```bash
sudo apt install redis-server
sudo systemctl start redis
```

### Step 2: Verify Redis is Running

Open a new terminal and run:
```bash
redis-cli ping
```

You should see: `PONG`

### Step 3: Start the Server with ASGI Support

**Important:** You must use Daphne (ASGI server) instead of the regular Django development server.

```bash
cd c:\Users\Acer\Desktop\new\bim_resource_share
python manage.py runserver
```

OR explicitly use Daphne:
```bash
daphne -b 0.0.0.0 -p 8000 bim_resource_share.asgi:application
```

### Step 4: Test the WebSocket Connection

1. Open your browser and go to: http://localhost:8000/feed/ or http://localhost:8000/explore/
2. Open the browser console (F12 → Console tab)
3. Look for these messages:
   - `Connecting to WebSocket: ws://localhost:8000/ws/post-updates/`
   - `✅ Post updates WebSocket connected successfully`

If you see these, WebSocket is working!

### Step 5: Test Real-Time Updates

1. Open two browser windows side by side (or use two different browsers)
2. Log in as different users in each window
3. Navigate to the feed or explore page in both windows
4. In one window, like or comment on a post
5. **The other window should update instantly** without refreshing

## Troubleshooting

### Issue: WebSocket shows "❌ Post updates WebSocket closed"

**Cause:** Redis is not running or ASGI server is not being used

**Solution:**
1. Make sure Redis is running: `redis-cli ping`
2. Restart your Django server
3. Check the console for connection errors

### Issue: "Connection refused" in browser console

**Cause:** Server is running with WSGI instead of ASGI

**Solution:**
- Make sure you're using `python manage.py runserver` (Daphne is configured as default)
- Or explicitly use: `daphne -b 0.0.0.0 -p 8000 bim_resource_share.asgi:application`

### Issue: Updates still require refresh

**Possible causes:**
1. Redis is not running
2. WebSocket is not connected (check browser console)
3. Multiple users are not logged in (you need 2+ users to see real-time updates)

**Debug steps:**
1. Open browser console (F12)
2. Check for WebSocket connection messages
3. Try liking a post and watch the console for messages
4. You should see: `📨 Received WebSocket message: {type: 'like_update', ...}`

### Issue: Redis connection error

**Error:** `Error 10061: No connection could be made because the target machine actively refused it`

**Solution:**
- Redis is not running. Start Redis server first.
- On Windows: Run `redis-server.exe`
- On Linux/Mac: Run `redis-server` or `sudo systemctl start redis`

## How It Works

1. **WebSocket Connection**: When you load the feed/explore page, your browser connects to `ws://localhost:8000/ws/post-updates/`
2. **Broadcasting**: When a user likes/comments, the server broadcasts the update to all connected WebSocket clients
3. **Real-Time Update**: All users receive the update and their UI updates instantly

## Testing Checklist

- [ ] Redis is installed and running
- [ ] Server started with ASGI support (Daphne)
- [ ] Browser console shows WebSocket connected
- [ ] Two users logged in different browsers
- [ ] Like from User 1 appears instantly for User 2
- [ ] Comment from User 1 appears instantly for User 2

## Files Modified

1. `core/consumers.py` - Added `PostUpdateConsumer` for WebSocket handling
2. `core/routing.py` - Added WebSocket route
3. `core/views.py` - Modified like/unlike/comment views to broadcast updates
4. `templates/base.html` - Added WebSocket connection script
5. `templates/core/partials/post_card.html` - Simplified to use global WebSocket

## Quick Test Command

Run this to check if everything is configured:
```bash
python test_websocket.py
```

This will verify:
- Redis connection
- Channels configuration
- ASGI setup

## Need Help?

If real-time updates still don't work:
1. Check browser console for errors
2. Verify Redis is running: `redis-cli ping`
3. Make sure you're testing with 2+ different users
4. Ensure server is running with Daphne (ASGI)
