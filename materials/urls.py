from django.urls import path
from . import views

app_name = 'materials'

urlpatterns = [
    # Template pages
    path('donations/', views.donations_home_view, name='donations_home'),
    path('donations/browse/', views.browse_materials_view, name='browse'),
    path('donations/create/', views.create_donation_view, name='donate'),
    path('donations/my-donations/', views.my_donations_view, name='my_donations'),
    path('donations/my-requests/', views.my_requests_view, name='my_requests'),
    path('donations/<int:material_id>/', views.material_detail_view, name='detail'),
    path('donations/<int:material_id>/request/', views.request_material_view, name='request'),
    path('donations/<int:material_id>/download/', views.download_pdf_view, name='download'),
    path('donations/<int:material_id>/delete/', views.delete_material_view, name='delete'),
    path('donations/<int:material_id>/requests/', views.donation_requests_view, name='view_requests'),
    path('donations/<int:material_id>/edit/', views.donation_edit_view, name='edit'),
]
