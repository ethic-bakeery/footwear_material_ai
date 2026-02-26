# apps/materials/views.py
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Avg, Min, Max
from .models import Material, CategorySummary
from .forms import MaterialSearchForm

@login_required
def material_list(request):
    """Display list of materials with filtering and pagination"""
    materials = Material.objects.all()
    form = MaterialSearchForm(request.GET or None)
    
    # Apply filters if form is valid
    if form.is_valid():
        search = form.cleaned_data.get('search')
        category = form.cleaned_data.get('category')
        eco_friendly = form.cleaned_data.get('eco_friendly')
        min_tensile_strength = form.cleaned_data.get('min_tensile_strength')
        max_cost = form.cleaned_data.get('max_cost')
        
        if search:
            materials = materials.filter(
                Q(material_name__icontains=search) |
                Q(material_code__icontains=search) |
                Q(description__icontains=search) |
                Q(alternate_names__icontains=search)
            )
        
        if category:
            materials = materials.filter(category=category)
        
        if eco_friendly:
            materials = materials.filter(eco_friendly=eco_friendly)
        
        if min_tensile_strength:
            materials = materials.filter(tensile_strength_avg__gte=min_tensile_strength)
        
        if max_cost:
            materials = materials.filter(cost_avg__lte=max_cost)
    
    # Get category statistics
    category_stats = CategorySummary.objects.all()
    
    # Get material statistics
    total_materials = materials.count()
    avg_tensile = materials.aggregate(avg=Avg('tensile_strength_avg'))['avg']
    avg_cost = materials.aggregate(avg=Avg('cost_avg'))['avg']
    
    # Order by material_id
    materials = materials.order_by('material_id')
    
    # Pagination
    paginator = Paginator(materials, 12)  # 12 items per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'materials': page_obj,
        'form': form,
        'total_materials': total_materials,
        'avg_tensile': avg_tensile,
        'avg_cost': avg_cost,
        'category_stats': category_stats,
        'page_obj': page_obj,
    }
    
    return render(request, 'materials/list.html', context)

@login_required
def material_detail(request, material_id):
    """Display detailed view of a single material"""
    material = get_object_or_404(Material, material_id=material_id)
    
    # Get similar materials (same category)
    similar_materials = Material.objects.filter(
        category=material.category
    ).exclude(
        material_id=material_id
    )[:4]
    
    context = {
        'material': material,
        'similar_materials': similar_materials,
    }
    
    return render(request, 'materials/detail.html', context)

@login_required
def material_category(request, category):
    """Display materials by category"""
    materials = Material.objects.filter(category=category).order_by('material_id')
    category_summary = get_object_or_404(CategorySummary, category=category)
    
    # Pagination
    paginator = Paginator(materials, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'materials': page_obj,
        'category': category,
        'category_summary': category_summary,
        'page_obj': page_obj,
    }
    
    return render(request, 'materials/category.html', context)