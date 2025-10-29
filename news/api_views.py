from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.utils import timezone
from django.db.models import Q
from .models import News, NewsCategory, NewsComment, NewsImage
from .serializers import (
    NewsListSerializer, NewsDetailSerializer, NewsCategorySerializer,
    NewsCommentSerializer, NewsImageSerializer, NewsCreateUpdateSerializer
)


class IsAdminUser(permissions.BasePermission):
    """Custom permission to only allow admin users"""
    def has_permission(self, request, view):
        return request.user and request.user.is_staff


class NewsPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class NewsViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing news articles
    Admin users can create, update, delete
    Regular users can only read published news
    """
    queryset = News.objects.all()
    pagination_class = NewsPagination
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return NewsDetailSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return NewsCreateUpdateSerializer
        return NewsListSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'publish', 'unpublish']:
            return [IsAdminUser()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        queryset = News.objects.select_related('author', 'category').prefetch_related('additional_images')
        
        # Admin users can see all news
        if self.request.user.is_staff:
            status_filter = self.request.query_params.get('status', None)
            if status_filter:
                queryset = queryset.filter(status=status_filter)
        else:
            # Regular users only see published news
            queryset = queryset.filter(status='published', published_at__lte=timezone.now())
            
            # Filter by validity period
            now = timezone.now()
            queryset = queryset.filter(
                Q(valid_from__isnull=True) | Q(valid_from__lte=now),
                Q(valid_until__isnull=True) | Q(valid_until__gte=now)
            )
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(summary__icontains=search) |
                Q(content__icontains=search) |
                Q(tags__icontains=search)
            )
        
        # Category filter
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category__slug=category)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def publish(self, request, pk=None):
        """Publish a news article"""
        news = self.get_object()
        news.status = 'published'
        news.published_at = timezone.now()
        news.save()
        serializer = self.get_serializer(news)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def unpublish(self, request, pk=None):
        """Unpublish a news article"""
        news = self.get_object()
        news.status = 'draft'
        news.save()
        serializer = self.get_serializer(news)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def archive(self, request, pk=None):
        """Archive a news article"""
        news = self.get_object()
        news.status = 'archived'
        news.save()
        serializer = self.get_serializer(news)
        return Response(serializer.data)


class NewsCategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for managing news categories"""
    queryset = NewsCategory.objects.all()
    serializer_class = NewsCategorySerializer
    lookup_field = 'slug'
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [permissions.AllowAny()]


class NewsCommentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing news comments"""
    queryset = NewsComment.objects.all()
    serializer_class = NewsCommentSerializer
    
    def get_permissions(self):
        if self.action in ['update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated()]
        elif self.action == 'create':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        queryset = NewsComment.objects.select_related('author', 'news')
        
        # Filter by news article
        news_id = self.request.query_params.get('news', None)
        if news_id:
            queryset = queryset.filter(news_id=news_id)
        
        # Only show approved comments to non-staff users
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_approved=True)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class NewsImageViewSet(viewsets.ModelViewSet):
    """ViewSet for managing additional news images"""
    queryset = NewsImage.objects.all()
    serializer_class = NewsImageSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        queryset = NewsImage.objects.select_related('news')
        
        # Filter by news article
        news_id = self.request.query_params.get('news', None)
        if news_id:
            queryset = queryset.filter(news_id=news_id)
        
        return queryset.order_by('order', 'uploaded_at')
