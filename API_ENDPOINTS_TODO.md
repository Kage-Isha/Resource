# API Endpoints To-Do List

## 🔐 Authentication Endpoints

### User Registration
- **POST** `/api/auth/register/`
- Body: `{ "email", "username", "password", "password_confirm" }`
- Returns: User object + auth token

### User Login
- **POST** `/api/auth/login/`
- Body: `{ "email/username", "password" }`
- Returns: User object + auth token

### User Logout
- **POST** `/api/auth/logout/`
- Headers: `Authorization: Token {token}`
- Returns: Success message

### Get Current User
- **GET** `/api/auth/me/`
- Headers: `Authorization: Token {token}`
- Returns: Current user object

## 👤 User Profile Endpoints

### Get User Profile
- **GET** `/api/users/{username}/`
- Returns: User profile with posts, followers, following counts

### Update User Profile
- **PATCH** `/api/users/{username}/`
- Headers: `Authorization: Token {token}`
- Body: `{ "bio", "profile_picture", "location", etc. }`
- Returns: Updated user object

### Get User Posts
- **GET** `/api/users/{username}/posts/`
- Query params: `?page=1&limit=20`
- Returns: Paginated list of user's posts

### Get User Followers
- **GET** `/api/users/{username}/followers/`
- Returns: List of followers

### Get User Following
- **GET** `/api/users/{username}/following/`
- Returns: List of users being followed

## 📝 Post Endpoints

### Create Post
- **POST** `/api/posts/`
- Headers: `Authorization: Token {token}`, `Content-Type: multipart/form-data`
- Body: `{ "content", "media_file", "location" }`
- Returns: Created post object

### Get All Posts (Feed)
- **GET** `/api/posts/`
- Query params: `?page=1&limit=20&sort=latest`
- Returns: Paginated list of posts with like/comment counts

### Get Single Post
- **GET** `/api/posts/{slug}/`
- Returns: Post object with comments

### Update Post
- **PATCH** `/api/posts/{slug}/`
- Headers: `Authorization: Token {token}`
- Body: `{ "content", "location" }`
- Returns: Updated post object

### Delete Post
- **DELETE** `/api/posts/{slug}/`
- Headers: `Authorization: Token {token}`
- Returns: Success message

### Get User Feed (Following)
- **GET** `/api/posts/feed/`
- Headers: `Authorization: Token {token}`
- Query params: `?page=1&limit=20`
- Returns: Posts from users you follow

## ❤️ Like Endpoints

### Like Post
- **POST** `/api/posts/{slug}/like/`
- Headers: `Authorization: Token {token}`
- Returns: `{ "liked": true, "like_count": 42 }`

### Unlike Post
- **DELETE** `/api/posts/{slug}/like/`
- Headers: `Authorization: Token {token}`
- Returns: `{ "liked": false, "like_count": 41 }`

### Get Post Likes
- **GET** `/api/posts/{slug}/likes/`
- Returns: List of users who liked the post

### Check if User Liked Post
- **GET** `/api/posts/{slug}/like/check/`
- Headers: `Authorization: Token {token}`
- Returns: `{ "liked": true/false }`

## 💬 Comment Endpoints

### Create Comment
- **POST** `/api/posts/{slug}/comments/`
- Headers: `Authorization: Token {token}`
- Body: `{ "content", "parent": null }` (parent is optional for replies)
- Returns: Created comment object

### Get Post Comments
- **GET** `/api/posts/{slug}/comments/`
- Query params: `?page=1&limit=20`
- Returns: Paginated list of comments with replies

### Update Comment
- **PATCH** `/api/comments/{id}/`
- Headers: `Authorization: Token {token}`
- Body: `{ "content" }`
- Returns: Updated comment object

### Delete Comment
- **DELETE** `/api/comments/{id}/`
- Headers: `Authorization: Token {token}`
- Returns: Success message

### Get Comment Replies
- **GET** `/api/comments/{id}/replies/`
- Returns: List of replies to the comment

## 👥 Follow Endpoints

### Follow User
- **POST** `/api/users/{username}/follow/`
- Headers: `Authorization: Token {token}`
- Returns: `{ "following": true, "followers_count": 123 }`

### Unfollow User
- **DELETE** `/api/users/{username}/follow/`
- Headers: `Authorization: Token {token}`
- Returns: `{ "following": false, "followers_count": 122 }`

### Check if Following
- **GET** `/api/users/{username}/follow/check/`
- Headers: `Authorization: Token {token}`
- Returns: `{ "following": true/false }`

## 🔍 Search Endpoints

### Search Users
- **GET** `/api/search/users/`
- Query params: `?q=search_term&page=1&limit=20`
- Returns: List of matching users

### Search Posts
- **GET** `/api/search/posts/`
- Query params: `?q=search_term&page=1&limit=20`
- Returns: List of matching posts

## 📊 Statistics Endpoints

### Get Post Stats
- **GET** `/api/posts/{slug}/stats/`
- Returns: `{ "like_count", "comment_count", "views" }`

### Get User Stats
- **GET** `/api/users/{username}/stats/`
- Returns: `{ "posts_count", "followers_count", "following_count" }`

## 🔔 Notification Endpoints (Future)

### Get Notifications
- **GET** `/api/notifications/`
- Headers: `Authorization: Token {token}`
- Returns: List of notifications

### Mark Notification as Read
- **PATCH** `/api/notifications/{id}/read/`
- Headers: `Authorization: Token {token}`
- Returns: Updated notification

## 📱 Response Format

### Success Response
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation successful"
}
```

### Error Response
```json
{
  "success": false,
  "error": "Error message",
  "details": { ... }
}
```

### Paginated Response
```json
{
  "success": true,
  "data": {
    "results": [ ... ],
    "count": 100,
    "next": "http://api.example.com/posts/?page=2",
    "previous": null,
    "page": 1,
    "total_pages": 5
  }
}
```

## 🛠️ Implementation Tips

1. **Use Django REST Framework** for easy API creation
2. **Add pagination** to all list endpoints
3. **Implement rate limiting** to prevent abuse
4. **Add proper authentication** (Token or JWT)
5. **Use serializers** for data validation
6. **Add permission classes** for authorization
7. **Implement filtering** and **sorting** options
8. **Add CORS headers** for frontend access
9. **Use caching** for frequently accessed data
10. **Add API documentation** (Swagger/OpenAPI)

## 📦 Recommended Packages

```bash
pip install djangorestframework
pip install djangorestframework-simplejwt
pip install django-cors-headers
pip install django-filter
pip install drf-yasg  # For API documentation
```

## 🚀 Quick Start Example

### views.py
```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Post
from .serializers import PostSerializer

class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'slug'
    
    @action(detail=True, methods=['post'])
    def like(self, request, slug=None):
        post = self.get_object()
        # Implement like logic
        return Response({
            'liked': True,
            'like_count': post.like_count
        })
```

### urls.py
```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PostViewSet

router = DefaultRouter()
router.register(r'posts', PostViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
]
```

## ✅ Priority Order

1. **High Priority** (Core functionality)
   - User registration/login
   - Create/Read posts
   - Like posts
   - Comment on posts

2. **Medium Priority** (Social features)
   - Follow/unfollow users
   - User feed
   - Search functionality

3. **Low Priority** (Nice to have)
   - Notifications
   - Advanced statistics
   - Real-time updates (WebSockets)

---

**Note**: This is a comprehensive list. Start with the high-priority endpoints and build from there!
