# Social Media Backend Setup Summary

## ✅ Successfully Completed

### 1. Database Models Created

#### **User Model** (`accounts.CustomUser`)
- Email-based authentication
- Username support
- Profile fields: bio, profile picture, location (latitude/longitude)
- Social media links
- Phone number with validation
- Verification status

#### **Post Model** (`core.Post`)
- **Content**: Text content for posts
- **Media Support**: Both images and videos
  - Supported image formats: jpg, jpeg, png, gif, webp, bmp
  - Supported video formats: mp4, mov, avi, webm, mkv, flv
- **Cached Counts**: `like_count` and `comment_count` for instant display
- **Location**: Optional location tagging
- **Slug**: Unique URL-friendly identifier
- **Timestamps**: Created and updated timestamps
- **Indexes**: Optimized for performance on created_at, author, like_count, comment_count

#### **Like Model** (`core.Like`)
- User-to-post relationship
- Prevents duplicate likes (unique constraint)
- Automatically updates post like count
- Timestamp tracking

#### **Comment Model** (`core.Comment`)
- Nested comments support (replies)
- User-to-post relationship
- Automatically updates post comment count
- Edit tracking with updated_at timestamp
- Methods to check if it's a reply and get all replies

#### **UserFollowing Model** (`core.UserFollowing`)
- Follow/unfollow functionality
- Prevents duplicate follows
- Timestamp tracking

### 2. Real-Time Count Updates

**Implemented automatic count updates using Django signals:**
- When a like is added/removed → Post.like_count updates instantly
- When a comment is added/removed → Post.comment_count updates instantly
- Counts are cached in the database for fast retrieval
- Error handling prevents crashes if count updates fail

### 3. File Upload Configuration

**Settings configured for media uploads:**
- `MEDIA_URL`: `/media/`
- `MEDIA_ROOT`: `{BASE_DIR}/media`
- `MAX_UPLOAD_SIZE`: 50MB (suitable for videos)
- `FILE_UPLOAD_MAX_MEMORY_SIZE`: 50MB
- `DATA_UPLOAD_MAX_MEMORY_SIZE`: 50MB

**Upload paths:**
- Posts: `posts/{user_id}/{unique_filename}.{ext}`
- Profile images: `profile_pics/{filename}`

### 4. Error Handling

**Comprehensive error handling added:**
- File upload path generation with fallback
- Post save operations with try-except
- Like/Comment save/delete with error logging
- Count update methods with graceful degradation

### 5. Database Migrations

**Successfully created and applied migrations:**
```bash
✅ python manage.py makemigrations
✅ python manage.py migrate
```

All models are now in the database and ready to use.

### 6. Settings Configuration

**Fixed issues:**
- ✅ Removed duplicate configurations
- ✅ Added Allauth middleware
- ✅ Updated to modern Allauth settings (v65+)
- ✅ Removed GIS dependency (was causing GDAL errors)
- ✅ Configured proper AUTH_USER_MODEL
- ✅ Added security settings for production

## 📁 File Structure

```
bim_resource_share/
├── accounts/
│   ├── models.py          # CustomUser, UserLocation
│   └── migrations/
├── core/
│   ├── models.py          # Post, Like, Comment, UserFollowing
│   ├── signals.py         # Auto-update counts
│   ├── apps.py            # Signal registration
│   └── migrations/
├── bim_resource_share/
│   └── settings.py        # Clean, professional configuration
└── media/                 # User uploads (created automatically)
    ├── posts/
    └── profile_pics/
```

## 🔧 Key Features

### For Frontend Integration

1. **Instant Like/Comment Counts**
   ```python
   post.like_count  # Direct database field, no query needed
   post.comment_count  # Direct database field, no query needed
   ```

2. **Media Type Detection**
   ```python
   post.is_image()  # Returns True if image
   post.is_video()  # Returns True if video
   post.media_type  # 'image' or 'video'
   ```

3. **Nested Comments**
   ```python
   comment.is_reply()  # Check if it's a reply
   comment.get_replies()  # Get all replies to this comment
   ```

4. **User Following**
   ```python
   user.following.all()  # Users this user follows
   user.followers.all()  # Users following this user
   ```

## 🚀 Next Steps

### 1. Create API Endpoints (Views)
You'll need to create views for:
- User registration/login
- Post CRUD operations (Create, Read, Update, Delete)
- Like/Unlike posts
- Comment on posts
- Follow/Unfollow users
- User profile management

### 2. URL Configuration
Set up URL routing for all API endpoints

### 3. Serializers (if using Django REST Framework)
Create serializers for:
- User
- Post
- Comment
- Like

### 4. Frontend Integration
- Use the cached counts for instant display
- Implement WebSockets or polling for real-time updates
- Handle file uploads (images/videos)

### 5. Admin Panel
Register models in admin.py for easy management

## 📝 Usage Examples

### Creating a Post
```python
from core.models import Post
from accounts.models import CustomUser

user = CustomUser.objects.get(email='user@example.com')
post = Post.objects.create(
    author=user,
    content="Check out this amazing view!",
    media_file=uploaded_file,  # From request.FILES
    location="Kathmandu, Nepal"
)
# media_type is automatically set based on file extension
```

### Liking a Post
```python
from core.models import Like

like = Like.objects.create(user=user, post=post)
# post.like_count is automatically updated
```

### Adding a Comment
```python
from core.models import Comment

comment = Comment.objects.create(
    post=post,
    author=user,
    content="Beautiful!"
)
# post.comment_count is automatically updated
```

### Replying to a Comment
```python
reply = Comment.objects.create(
    post=post,
    author=another_user,
    content="I agree!",
    parent=comment  # This makes it a reply
)
```

## ⚠️ Important Notes

1. **User Model**: The project uses `accounts.CustomUser` as the user model, not `core.User`
2. **Media Files**: Make sure to serve media files in development by adding to urls.py:
   ```python
   from django.conf import settings
   from django.conf.urls.static import static
   
   urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
   ```
3. **Production**: Update security settings in settings.py before deploying
4. **File Size**: Current limit is 50MB, adjust if needed
5. **Allauth**: Using modern v65+ configuration, no deprecation warnings

## 🐛 Troubleshooting

### If migrations fail:
```bash
python manage.py makemigrations --empty core
python manage.py migrate --fake-initial
```

### If counts are incorrect:
```bash
python manage.py shell
>>> from core.models import Post
>>> for post in Post.objects.all():
...     post.update_like_count()
...     post.update_comment_count()
```

### If media files don't upload:
- Check MEDIA_ROOT exists and is writable
- Verify FILE_UPLOAD_MAX_MEMORY_SIZE is sufficient
- Ensure form has `enctype="multipart/form-data"`

## 📚 Dependencies Installed

- ✅ django-allauth
- ✅ django-crispy-forms
- ✅ crispy-bootstrap5
- ✅ django-widget-tweaks
- ✅ python-dotenv

## 🎉 Status: READY FOR DEVELOPMENT

Your backend is now fully set up and ready for API development and frontend integration!
