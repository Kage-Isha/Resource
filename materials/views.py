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
    
    # Check if user has location set
    user_has_location = False
    needs_location_prompt = False
    
    # Filter physical books by 5km radius if user has location
    if request.user.is_authenticated:
        # First check CustomUser model for location
        if request.user.latitude and request.user.longitude:
            user_has_location = True
            lat = request.user.latitude
            lon = request.user.longitude
            print(f"DEBUG: User {request.user.username} location from CustomUser: {lat}, {lon}")
        # Then check UserLocation model
        elif hasattr(request.user, 'user_location'):
            try:
                user_location = request.user.user_location
                if user_location.latitude and user_location.longitude:
                    user_has_location = True
                    lat = user_location.latitude
                    lon = user_location.longitude
                    print(f"DEBUG: User {request.user.username} location from UserLocation: {lat}, {lon}")
            except Exception as e:
                print(f"DEBUG: Exception accessing user_location: {e}")
        
        if user_has_location:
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
                        distance = material.get_distance_from(lat, lon, use_real_world=True)
                        print(f"="*60)
                        print(f"DEBUG BROWSE: Book '{material.title}'")
                        print(f"DEBUG BROWSE: Material location: ({material.latitude}, {material.longitude})")
                        print(f"DEBUG BROWSE: User location: ({lat}, {lon})")
                        print(f"DEBUG BROWSE: Calculated distance: {distance:.2f} km")
                        print(f"="*60)
                        if material.is_within_radius(lat, lon, 1.9, use_real_world=True):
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
        else:
            # Only prompt for location if there are physical books to show
            has_physical_books = materials.filter(material_type='book').exists()
            if has_physical_books:
                needs_location_prompt = True
    
    return render(request, 'materials/browse.html', {
        'materials': materials,
        'user_has_location': user_has_location,
        'needs_location_prompt': needs_location_prompt
    })


def material_detail_view(request, material_id):
    """Material detail page"""
    material = get_object_or_404(StudyMaterial, id=material_id)
    
    # Check if user has an existing request for this material
    user_request = None
    if request.user.is_authenticated:
        user_request = MaterialRequest.objects.filter(
            material=material,
            requester=request.user
        ).first()
    
    return render(request, 'materials/detail.html', {
        'material': material,
        'user_request': user_request
    })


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
    """User's donations with request counts"""
    # Only show active donations (exclude completed/inactive ones)
    materials = StudyMaterial.objects.filter(
        donor=request.user,
        is_active=True
    ).order_by('-created_at')
    
    # Add request count for each material
    for material in materials:
        material.request_count = MaterialRequest.objects.filter(
            material=material
        ).exclude(status__in=['rejected', 'cancelled']).count()
    
    return render(request, 'materials/my_donations.html', {'materials': materials})


@login_required
def my_requests_view(request):
    """User's material requests"""
    requests = MaterialRequest.objects.filter(requester=request.user).select_related('material', 'material__donor', 'conversation').order_by('-requested_at')
    return render(request, 'materials/my_requests.html', {'requests': requests})


@login_required
def request_material_view(request, material_id):
    """Request a material"""
    material = get_object_or_404(StudyMaterial, id=material_id)
    
    if request.method == 'POST':
        message = request.POST.get('message', '')
        
        # Check if user already has a request for this material
        existing_request = MaterialRequest.objects.filter(
            material=material,
            requester=request.user
        ).first()
        
        if existing_request:
            if existing_request.status == 'rejected':
                messages.error(request, 'Your previous request for this material was rejected. You cannot request it again.')
            elif existing_request.status == 'pending':
                messages.info(request, 'You already have a pending request for this material.')
            elif existing_request.status == 'approved':
                messages.info(request, 'Your request has already been approved. Check your requests page.')
            elif existing_request.status == 'on_hold':
                messages.info(request, 'Your request is on hold while another request is being processed.')
            else:
                messages.info(request, f'You already have a {existing_request.status} request for this material.')
            return redirect('materials:detail', material_id=material_id)
        
        # Create new request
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


@login_required
def donation_requests_view(request, material_id):
    """View all requests for a specific donation (donor only)"""
    from core.material_models import SEMESTER_CHOICES
    
    material = get_object_or_404(StudyMaterial, id=material_id, donor=request.user)
    
    # Get all requests for this material
    requests = MaterialRequest.objects.filter(
        material=material
    ).select_related('requester', 'conversation').order_by('requested_at')
    
    # Count requests by status
    pending_count = requests.filter(status='pending').count()
    approved_count = requests.filter(status='approved').count()
    on_hold_count = requests.filter(status='on_hold').count()
    completed_count = requests.filter(status='completed').count()
    rejected_count = requests.filter(status='rejected').count()
    
    context = {
        'material': material,
        'requests': requests,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'on_hold_count': on_hold_count,
        'completed_count': completed_count,
        'rejected_count': rejected_count,
    }
    
    return render(request, 'materials/donation_requests.html', context)


@login_required
def donation_edit_view(request, material_id):
    """Edit donation details (donor only)"""
    from core.material_models import SEMESTER_CHOICES
    
    material = get_object_or_404(StudyMaterial, id=material_id, donor=request.user)
    
    if request.method == 'POST':
        # Update material details
        material.title = request.POST.get('title', '').strip()
        material.description = request.POST.get('description', '')
        material.semester = request.POST.get('semester')
        material.course_code = request.POST.get('course_code', '')
        material.course_name = request.POST.get('course_name', '')
        material.is_available = 'is_available' in request.POST
        
        # Handle file uploads
        if 'book_image' in request.FILES:
            material.book_image = request.FILES['book_image']
        if 'pdf_file' in request.FILES:
            material.pdf_file = request.FILES['pdf_file']
        
        # For books, use course name as title if title is empty
        if material.material_type == 'book' and not material.title:
            material.title = material.course_name if material.course_name else 'Book Material'
        
        try:
            material.save()
            messages.success(request, 'Donation updated successfully!')
            return redirect('materials:my_donations')
        except Exception as e:
            messages.error(request, f'Error updating donation: {str(e)}')
    
    context = {
        'material': material,
        'semester_choices': SEMESTER_CHOICES,
    }
    
    return render(request, 'materials/donation_edit.html', context)
