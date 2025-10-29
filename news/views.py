from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Q
from django.utils import timezone
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator

from .models import News, NewsCategory, NewsImage, NewsComment
from .serializers import (
    NewsListSerializer,
    NewsDetailSerializer,
    NewsCreateUpdateSerializer,
    NewsCategorySerializer,
    NewsImageSerializer,
    NewsImageUploadSerializer,
    NewsCommentSerializer
)
from .permissions import IsAuthorOrReadOnly


class NewsCategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for news categories
    
    list: Get all categories
    create: Create a new category (admin only)
    retrieve: Get a specific category
    update: Update a category (admin only)
    destroy: Delete a category (admin only)
    """
    queryset = NewsCategory.objects.all()
    serializer_class = NewsCategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated()]
        return [IsAuthenticatedOrReadOnly()]


class NewsViewSet(viewsets.ModelViewSet):
    """
    ViewSet for news articles
    
    list: Get all published news (or all for authenticated users)
    create: Create a new news article (authenticated users)
    retrieve: Get a specific news article
    update: Update a news article (author only)
    destroy: Delete a news article (author only)
    
    Additional actions:
    - featured: Get featured news articles
    - my_news: Get current user's news articles
    - publish: Publish a draft news article
    - archive: Archive a news article
    - increment_views: Increment view count
    - upload_images: Upload additional images
    """
    queryset = News.objects.all()
    permission_classes = [IsAuthenticatedOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'summary', 'content', 'tags']
    ordering_fields = ['created_at', 'updated_at', 'published_at', 'views_count']
    ordering = ['-created_at']
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.action == 'list':
            return NewsListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return NewsCreateUpdateSerializer
        return NewsDetailSerializer
    
    def get_permissions(self):
        if self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['update', 'partial_update', 'destroy', 'publish', 'archive']:
            return [IsAuthenticated(), IsAuthorOrReadOnly()]
        return [IsAuthenticatedOrReadOnly()]
    
    def get_queryset(self):
        queryset = News.objects.select_related('author', 'category').prefetch_related(
            'additional_images', 'comments'
        )
        
        # Filter by status
        status_param = self.request.query_params.get('status', None)
        if status_param:
            queryset = queryset.filter(status=status_param)
        elif not self.request.user.is_authenticated:
            # Non-authenticated users only see published news
            queryset = queryset.filter(status='published')
        
        # Filter by category
        category_slug = self.request.query_params.get('category', None)
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        # Filter by author
        author_id = self.request.query_params.get('author', None)
        if author_id:
            queryset = queryset.filter(author_id=author_id)
        
        # Filter by tags
        tags = self.request.query_params.get('tags', None)
        if tags:
            tag_list = [tag.strip() for tag in tags.split(',')]
            query = Q()
            for tag in tag_list:
                query |= Q(tags__icontains=tag)
            queryset = queryset.filter(query)
        
        # Filter by featured
        is_featured = self.request.query_params.get('featured', None)
        if is_featured and is_featured.lower() == 'true':
            queryset = queryset.filter(is_featured=True)
        
        return queryset
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured news articles"""
        featured_news = self.get_queryset().filter(
            is_featured=True, 
            status='published'
        )[:5]
        serializer = NewsListSerializer(featured_news, many=True, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_news(self, request):
        """Get current user's news articles"""
        my_news = self.get_queryset().filter(author=request.user)
        
        # Apply pagination
        page = self.paginate_queryset(my_news)
        if page is not None:
            serializer = NewsListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        
        serializer = NewsListSerializer(my_news, many=True, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAuthorOrReadOnly])
    def publish(self, request, slug=None):
        """Publish a draft news article"""
        news = self.get_object()
        
        if news.status == 'published':
            return Response(
                {'detail': 'News is already published.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        news.status = 'published'
        news.published_at = timezone.now()
        news.save()
        
        serializer = self.get_serializer(news)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAuthorOrReadOnly])
    def archive(self, request, slug=None):
        """Archive a news article"""
        news = self.get_object()
        news.status = 'archived'
        news.save()
        
        serializer = self.get_serializer(news)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def increment_views(self, request, slug=None):
        """Increment view count for a news article"""
        news = self.get_object()
        news.views_count += 1
        news.save(update_fields=['views_count'])
        return Response({'views_count': news.views_count})
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAuthorOrReadOnly])
    def upload_images(self, request, slug=None):
        """Upload additional images to a news article"""
        news = self.get_object()
        
        images_data = request.FILES.getlist('images')
        captions = request.data.getlist('captions', [])
        
        if not images_data:
            return Response(
                {'detail': 'No images provided.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        created_images = []
        for idx, image in enumerate(images_data):
            caption = captions[idx] if idx < len(captions) else ''
            news_image = NewsImage.objects.create(
                news=news,
                image=image,
                caption=caption,
                order=idx
            )
            created_images.append(news_image)
        
        serializer = NewsImageSerializer(created_images, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['delete'], permission_classes=[IsAuthenticated, IsAuthorOrReadOnly])
    def delete_image(self, request, slug=None):
        """Delete an additional image from a news article"""
        news = self.get_object()
        image_id = request.data.get('image_id')
        
        if not image_id:
            return Response(
                {'detail': 'Image ID is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            image = NewsImage.objects.get(id=image_id, news=news)
            image.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except NewsImage.DoesNotExist:
            return Response(
                {'detail': 'Image not found.'},
                status=status.HTTP_404_NOT_FOUND
            )


class NewsCommentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for news comments
    
    list: Get all comments for a news article
    create: Create a new comment (authenticated users)
    update: Update a comment (author only)
    destroy: Delete a comment (author only)
    """
    queryset = NewsComment.objects.all()
    serializer_class = NewsCommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_permissions(self):
        if self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsAuthorOrReadOnly()]
        return [IsAuthenticatedOrReadOnly()]
    
    def get_queryset(self):
        queryset = NewsComment.objects.select_related('author', 'news').prefetch_related('replies')
        
        # Filter by news article
        news_slug = self.request.query_params.get('news', None)
        if news_slug:
            queryset = queryset.filter(news__slug=news_slug)
        
        # Only show approved comments to non-authenticated users
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(is_approved=True)
        
        # Filter top-level comments only (no parent)
        if self.action == 'list':
            queryset = queryset.filter(parent=None)
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


# Template-based views for users
def news_list_view(request):
    """View for displaying all published news articles"""
    news_list = News.objects.filter(status='published').select_related('author', 'category').order_by('-published_at', '-created_at')
    
    # Filter by category if provided
    category_slug = request.GET.get('category')
    if category_slug:
        news_list = news_list.filter(category__slug=category_slug)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        news_list = news_list.filter(
            Q(title__icontains=search_query) |
            Q(summary__icontains=search_query) |
            Q(content__icontains=search_query)
        )
    
    # Pagination - Show 3 articles per page
    paginator = Paginator(news_list, 3)  # 3 news per page
    page_number = request.GET.get('page')
    news = paginator.get_page(page_number)
    
    # Get all categories for filter
    categories = NewsCategory.objects.all()
    
    # Get featured news
    featured_news = News.objects.filter(status='published', is_featured=True).order_by('-published_at')[:3]
    
    context = {
        'news': news,
        'categories': categories,
        'featured_news': featured_news,
        'search_query': search_query,
        'selected_category': category_slug,
    }
    
    return render(request, 'news/news_list.html', context)


def news_detail_view(request, slug):
    """View for displaying a single news article"""
    news = get_object_or_404(News, slug=slug, status='published')
    
    # Increment view count
    news.views_count += 1
    news.save(update_fields=['views_count'])
    
    # Get related news (same category)
    related_news = News.objects.filter(
        status='published',
        category=news.category
    ).exclude(id=news.id).order_by('-published_at')[:4]
    
    context = {
        'news': news,
        'related_news': related_news,
    }
    
    return render(request, 'news/news_detail.html', context)
