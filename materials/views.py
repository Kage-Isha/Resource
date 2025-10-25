from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from core.material_models import StudyMaterial, MaterialRequest


def donations_home_view(request):
    """Donations landing page"""
    return render(request, 'materials/donations_home.html')


def browse_materials_view(request):
    """Browse all materials with filters"""
    materials = StudyMaterial.objects.filter(is_available=True).select_related('donor')
    
    # Apply filters
    material_type = request.GET.get('type')
    semester = request.GET.get('semester')
    course_code = request.GET.get('course_code')
    chapter_search = request.GET.get('chapter_search', '').strip()
    
    if material_type:
        materials = materials.filter(material_type=material_type)
    if semester:
        materials = materials.filter(semester=semester)
    if course_code:
        materials = materials.filter(course_code=course_code)
    
    # Chapter search only for PDFs
    if chapter_search and material_type == 'pdf':
        materials = materials.filter(title__icontains=chapter_search)
    
    # Filter physical books by 5km radius if user has location
    if request.user.is_authenticated and hasattr(request.user, 'user_location'):
        try:
            user_location = request.user.user_location
            if user_location.latitude and user_location.longitude:
                print(f"DEBUG: User {request.user.username} location: {user_location.latitude}, {user_location.longitude}")
                # Filter books within 5km radius
                filtered_materials = []
                for material in materials:
                    # PDFs are always available (digital)
                    if material.material_type == 'pdf':
                        filtered_materials.append(material)
                    # Books must be within 5km
                    elif material.material_type == 'book':
                        print(f"DEBUG: Book '{material.title}' location: {material.latitude}, {material.longitude}")
                        # Only show books that have location data
                        if material.latitude and material.longitude:
                            distance = material.get_distance_from(user_location.latitude, user_location.longitude)
                            print(f"DEBUG: Distance: {distance:.2f} km")
                            if material.is_within_radius(user_location.latitude, user_location.longitude, 5):
                                # Add distance for display
                                material.distance_km = distance
                                filtered_materials.append(material)
                                print(f"DEBUG: Book INCLUDED (within 5km)")
                            else:
                                print(f"DEBUG: Book EXCLUDED (too far)")
                        else:
                            print(f"DEBUG: Book EXCLUDED (no location data)")
                materials = filtered_materials
                print(f"DEBUG: Total materials after filtering: {len(filtered_materials)}")
        except Exception as e:
            # If user has no location, show all materials
            print(f"DEBUG: Exception in location filtering: {e}")
            pass
    
    return render(request, 'materials/browse.html', {'materials': materials})


def material_detail_view(request, material_id):
    """Material detail page"""
    material = get_object_or_404(StudyMaterial, id=material_id)
    return render(request, 'materials/detail.html', {'material': material})


@login_required
def create_donation_view(request):
    """Create a new donation"""
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '')
        material_type = request.POST.get('material_type')
        semester = request.POST.get('semester')
        course_code = request.POST.get('course_code', '')
        course_name = request.POST.get('course_name', '')
        # Legacy fields
        course = request.POST.get('course', '')
        subject = request.POST.get('subject', '')
        book_image = request.FILES.get('book_image')
        pdf_file = request.FILES.get('pdf_file')
        
        # For books, use course name as title if title is empty
        if material_type == 'book' and not title:
            title = course_name if course_name else 'Book Material'
        
        # Get donor's location for physical books
        latitude = None
        longitude = None
        if material_type == 'book' and hasattr(request.user, 'user_location'):
            try:
                user_location = request.user.user_location
                latitude = user_location.latitude
                longitude = user_location.longitude
            except Exception:
                pass
        
        material = StudyMaterial.objects.create(
            donor=request.user,
            title=title,
            description=description,
            material_type=material_type,
            semester=semester,
            course_code=course_code,
            course_name=course_name,
            course=course,
            subject=subject,
            book_image=book_image,
            pdf_file=pdf_file,
            latitude=latitude,
            longitude=longitude
        )
        
        messages.success(request, 'Material donated successfully!')
        return redirect('materials:my_donations')
    
    return render(request, 'materials/create.html')


@login_required
def my_donations_view(request):
    """User's donations"""
    materials = StudyMaterial.objects.filter(donor=request.user).order_by('-created_at')
    return render(request, 'materials/my_donations.html', {'materials': materials})


@login_required
def my_requests_view(request):
    """User's material requests"""
    requests = MaterialRequest.objects.filter(requester=request.user).select_related('material', 'material__donor').order_by('-requested_at')
    return render(request, 'materials/my_requests.html', {'requests': requests})


@login_required
def request_material_view(request, material_id):
    """Request a material"""
    material = get_object_or_404(StudyMaterial, id=material_id)
    
    if request.method == 'POST':
        message = request.POST.get('message', '')
        
        MaterialRequest.objects.create(
            material=material,
            requester=request.user,
            message=message
        )
        
        messages.success(request, 'Request sent successfully!')
        return redirect('materials:detail', material_id=material_id)
    
    return redirect('materials:detail', material_id=material_id)


@login_required
def download_pdf_view(request, material_id):
    """Download PDF file"""
    material = get_object_or_404(StudyMaterial, id=material_id, material_type='pdf')
    
    if material.pdf_file:
        response = HttpResponse(material.pdf_file, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{material.title}.pdf"'
        return response
    
    messages.error(request, 'PDF file not found')
    return redirect('materials:detail', material_id=material_id)


@login_required
def delete_material_view(request, material_id):
    """Delete a material"""
    material = get_object_or_404(StudyMaterial, id=material_id, donor=request.user)
    
    if request.method == 'POST':
        material.delete()
        messages.success(request, 'Material deleted successfully!')
        return redirect('materials:my_donations')
    
    return redirect('materials:detail', material_id=material_id)
