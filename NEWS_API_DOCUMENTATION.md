# News API Documentation

This document describes the REST API endpoints for the News system that can be consumed by your Next.js frontend.

## Base URL
```
http://localhost:8000/api/news/
```

## Authentication

The API uses JWT (JSON Web Token) authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your_jwt_token>
```

To obtain a token:
```
POST /api/token/
{
  "username": "your_username",
  "password": "your_password"
}
```

## API Endpoints

### News Articles

#### 1. List All News Articles
```
GET /api/news/articles/
```

**Query Parameters:**
- `status` - Filter by status (draft, published, archived)
- `category` - Filter by category slug
- `author` - Filter by author ID
- `tags` - Filter by tags (comma-separated)
- `featured` - Filter featured articles (true/false)
- `search` - Search in title, summary, content, tags
- `ordering` - Order by field (created_at, updated_at, published_at, views_count)
- `page` - Page number for pagination

**Response:**
```json
{
  "count": 100,
  "next": "http://localhost:8000/api/news/articles/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "Breaking News Title",
      "slug": "breaking-news-title",
      "summary": "Brief summary of the news",
      "author": {
        "id": 1,
        "username": "john_doe",
        "email": "john@example.com",
        "first_name": "John",
        "last_name": "Doe",
        "profile_picture": "http://localhost:8000/media/profile_pics/user.jpg"
      },
      "category": {
        "id": 1,
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news and updates",
        "created_at": "2025-10-26T10:00:00Z",
        "news_count": 15
      },
      "featured_image": "/media/news/images/2025/10/26/image.jpg",
      "featured_image_url": "http://localhost:8000/media/news/images/2025/10/26/image.jpg",
      "status": "published",
      "is_featured": true,
      "views_count": 150,
      "tags": "technology, innovation, ai",
      "tags_list": ["technology", "innovation", "ai"],
      "created_at": "2025-10-26T10:00:00Z",
      "updated_at": "2025-10-26T10:30:00Z",
      "published_at": "2025-10-26T10:15:00Z",
      "comments_count": 5
    }
  ]
}
```

#### 2. Get Single News Article
```
GET /api/news/articles/{slug}/
```

**Response:**
```json
{
  "id": 1,
  "title": "Breaking News Title",
  "slug": "breaking-news-title",
  "summary": "Brief summary of the news",
  "content": "Full content of the news article...",
  "author": { ... },
  "category": { ... },
  "featured_image": "/media/news/images/2025/10/26/image.jpg",
  "featured_image_url": "http://localhost:8000/media/news/images/2025/10/26/image.jpg",
  "status": "published",
  "is_featured": true,
  "views_count": 150,
  "tags": "technology, innovation, ai",
  "tags_list": ["technology", "innovation", "ai"],
  "meta_description": "SEO meta description",
  "created_at": "2025-10-26T10:00:00Z",
  "updated_at": "2025-10-26T10:30:00Z",
  "published_at": "2025-10-26T10:15:00Z",
  "additional_images": [
    {
      "id": 1,
      "image": "/media/news/images/2025/10/26/additional1.jpg",
      "image_url": "http://localhost:8000/media/news/images/2025/10/26/additional1.jpg",
      "caption": "Image caption",
      "order": 0,
      "uploaded_at": "2025-10-26T10:00:00Z"
    }
  ],
  "comments": [
    {
      "id": 1,
      "news": 1,
      "author": { ... },
      "content": "Great article!",
      "parent": null,
      "is_approved": true,
      "created_at": "2025-10-26T11:00:00Z",
      "updated_at": "2025-10-26T11:00:00Z",
      "replies": []
    }
  ]
}
```

#### 3. Create News Article
```
POST /api/news/articles/
Content-Type: multipart/form-data
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "title": "New Article Title",
  "summary": "Brief summary",
  "content": "Full content of the article",
  "category_id": 1,
  "featured_image": <file>,
  "status": "draft",
  "is_featured": false,
  "tags": "tag1, tag2, tag3",
  "meta_description": "SEO description"
}
```

**Response:** Returns the created news article object

#### 4. Update News Article
```
PUT /api/news/articles/{slug}/
PATCH /api/news/articles/{slug}/
Content-Type: multipart/form-data
Authorization: Bearer <token>
```

**Request Body:** Same as create (partial for PATCH)

#### 5. Delete News Article
```
DELETE /api/news/articles/{slug}/
Authorization: Bearer <token>
```

#### 6. Get Featured News
```
GET /api/news/articles/featured/
```

Returns the top 5 featured and published news articles.

#### 7. Get My News Articles
```
GET /api/news/articles/my_news/
Authorization: Bearer <token>
```

Returns all news articles created by the authenticated user.

#### 8. Publish News Article
```
POST /api/news/articles/{slug}/publish/
Authorization: Bearer <token>
```

Changes status from draft to published and sets published_at timestamp.

#### 9. Archive News Article
```
POST /api/news/articles/{slug}/archive/
Authorization: Bearer <token>
```

Changes status to archived.

#### 10. Increment Views
```
POST /api/news/articles/{slug}/increment_views/
```

Increments the view count for the article.

**Response:**
```json
{
  "views_count": 151
}
```

#### 11. Upload Additional Images
```
POST /api/news/articles/{slug}/upload_images/
Content-Type: multipart/form-data
Authorization: Bearer <token>
```

**Request Body:**
```
images: [<file1>, <file2>, ...]
captions: ["Caption 1", "Caption 2", ...]
```

#### 12. Delete Additional Image
```
DELETE /api/news/articles/{slug}/delete_image/
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "image_id": 1
}
```

---

### News Categories

#### 1. List All Categories
```
GET /api/news/categories/
```

**Response:**
```json
[
  {
    "id": 1,
    "name": "Technology",
    "slug": "technology",
    "description": "Tech news and updates",
    "created_at": "2025-10-26T10:00:00Z",
    "news_count": 15
  }
]
```

#### 2. Get Single Category
```
GET /api/news/categories/{slug}/
```

#### 3. Create Category
```
POST /api/news/categories/
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "name": "Category Name",
  "description": "Category description"
}
```

#### 4. Update Category
```
PUT /api/news/categories/{slug}/
PATCH /api/news/categories/{slug}/
Authorization: Bearer <token>
```

#### 5. Delete Category
```
DELETE /api/news/categories/{slug}/
Authorization: Bearer <token>
```

---

### News Comments

#### 1. List Comments
```
GET /api/news/comments/?news={news_slug}
```

**Response:**
```json
[
  {
    "id": 1,
    "news": 1,
    "author": {
      "id": 1,
      "username": "john_doe",
      "email": "john@example.com",
      "first_name": "John",
      "last_name": "Doe",
      "profile_picture": "http://localhost:8000/media/profile_pics/user.jpg"
    },
    "content": "Great article!",
    "parent": null,
    "is_approved": true,
    "created_at": "2025-10-26T11:00:00Z",
    "updated_at": "2025-10-26T11:00:00Z",
    "replies": [
      {
        "id": 2,
        "news": 1,
        "author": { ... },
        "content": "Thanks!",
        "parent": 1,
        "is_approved": true,
        "created_at": "2025-10-26T11:30:00Z",
        "updated_at": "2025-10-26T11:30:00Z",
        "replies": []
      }
    ]
  }
]
```

#### 2. Create Comment
```
POST /api/news/comments/
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "news": 1,
  "content": "My comment",
  "parent": null  // or parent comment ID for replies
}
```

#### 3. Update Comment
```
PUT /api/news/comments/{id}/
PATCH /api/news/comments/{id}/
Authorization: Bearer <token>
```

#### 4. Delete Comment
```
DELETE /api/news/comments/{id}/
Authorization: Bearer <token>
```

---

## Next.js Integration Example

### Setting up API client

```typescript
// lib/api/newsApi.ts
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const newsApi = {
  // Get all news
  async getNews(params?: {
    status?: string;
    category?: string;
    featured?: boolean;
    page?: number;
  }) {
    const queryParams = new URLSearchParams();
    if (params?.status) queryParams.append('status', params.status);
    if (params?.category) queryParams.append('category', params.category);
    if (params?.featured) queryParams.append('featured', 'true');
    if (params?.page) queryParams.append('page', params.page.toString());

    const response = await fetch(
      `${API_BASE_URL}/api/news/articles/?${queryParams}`,
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );
    return response.json();
  },

  // Get single news article
  async getNewsArticle(slug: string) {
    const response = await fetch(
      `${API_BASE_URL}/api/news/articles/${slug}/`,
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );
    return response.json();
  },

  // Create news article
  async createNews(data: FormData, token: string) {
    const response = await fetch(
      `${API_BASE_URL}/api/news/articles/`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
        },
        body: data,
      }
    );
    return response.json();
  },

  // Update news article
  async updateNews(slug: string, data: FormData, token: string) {
    const response = await fetch(
      `${API_BASE_URL}/api/news/articles/${slug}/`,
      {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${token}`,
        },
        body: data,
      }
    );
    return response.json();
  },

  // Increment views
  async incrementViews(slug: string) {
    const response = await fetch(
      `${API_BASE_URL}/api/news/articles/${slug}/increment_views/`,
      {
        method: 'POST',
      }
    );
    return response.json();
  },

  // Get categories
  async getCategories() {
    const response = await fetch(
      `${API_BASE_URL}/api/news/categories/`,
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );
    return response.json();
  },
};
```

### Example Next.js Page Component

```typescript
// app/news/[slug]/page.tsx
import { newsApi } from '@/lib/api/newsApi';

export default async function NewsArticlePage({ 
  params 
}: { 
  params: { slug: string } 
}) {
  const article = await newsApi.getNewsArticle(params.slug);

  return (
    <div>
      <h1>{article.title}</h1>
      <p>{article.summary}</p>
      <div dangerouslySetInnerHTML={{ __html: article.content }} />
      {/* Add more components */}
    </div>
  );
}
```

---

## Database Migration

To set up the database, run:

```bash
python manage.py makemigrations news
python manage.py migrate
```

## CORS Configuration

The backend is already configured to accept requests from:
- http://localhost:3000
- http://localhost:5173
- http://127.0.0.1:3000
- http://127.0.0.1:5173

If you need to add more origins, update `CORS_ALLOWED_ORIGINS` in `settings.py`.

## Notes

1. All authenticated endpoints require a valid JWT token
2. Only article authors can update/delete their own articles
3. Non-authenticated users can only see published articles
4. Images are automatically served from the media directory
5. Pagination is enabled by default (20 items per page)
6. Search functionality works across title, summary, content, and tags
