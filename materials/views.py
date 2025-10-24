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
    search = request.GET.get('search')
    
    if material_type:
        materials = materials.filter(material_type=material_type)
    if semester:
        materials = materials.filter(semester=semester)
    if search:
        materials = materials.filter(title__icontains=search) | materials.filter(course__icontains=search) | materials.filter(subject__icontains=search)
    
    return render(request, 'materials/browse.html', {'materials': materials})


def material_detail_view(request, material_id):
    """Material detail page"""
    material = get_object_or_404(StudyMaterial, id=material_id)
    return render(request, 'materials/detail.html', {'material': material})


@login_required
def create_donation_view(request):
    """Create a new donation"""
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        material_type = request.POST.get('material_type')
        semester = request.POST.get('semester')
        course = request.POST.get('course')
        subject = request.POST.get('subject')
        book_image = request.FILES.get('book_image')
        pdf_file = request.FILES.get('pdf_file')
        
        material = StudyMaterial.objects.create(
            donor=request.user,
            title=title,
            description=description,
            material_type=material_type,
            semester=semester,
            course=course,
            subject=subject,
            book_image=book_image,
            pdf_file=pdf_file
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
