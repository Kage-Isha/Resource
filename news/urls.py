from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import NewsViewSet, NewsCategoryViewSet, NewsCommentViewSet, NewsImageViewSet

app_name = 'news'

router = DefaultRouter()
router.register(r'articles', NewsViewSet, basename='news')
router.register(r'categories', NewsCategoryViewSet, basename='news-category')
router.register(r'comments', NewsCommentViewSet, basename='news-comment')
router.register(r'images', NewsImageViewSet, basename='news-image')

urlpatterns = [
    path('', include(router.urls)),
]
