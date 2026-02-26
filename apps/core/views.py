"""
Complete Django Views matching HTML templates
Location: apps/core/views.py (or create new app)

Views for dashboard, property search, results display
Matches exact context expectations from HTML templates
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta

from apps.users.models import SearchHistory, UserProfile
from apps.materials.models import Material
from apps.ai_engine.property_matcher import PropertyMatcher
from apps.ai_engine.cnn_service import is_cnn_available
from django.contrib.auth.models import User


@login_required
def dashboard_view(request):
    """
    Dashboard matching dashboard.html
    
    Template expects:
        user: User object
        user_initials: str (e.g., "JD")
        user_full_name: str
        total_searches: int
        recent_searches: QuerySet[SearchHistory] (last 3)
        stats: dict with image_searches, property_searches, hybrid_searches
    """
    user = request.user
    profile = user.profile
    
    # Get stats
    recent_searches = SearchHistory.objects.filter(
        user=user
    ).order_by('-created_at')[:3]
    
    # Calculate stats
    all_searches = SearchHistory.objects.filter(user=user)
    image_searches = all_searches.filter(search_type='image').count()
    property_searches = all_searches.filter(search_type='property').count()
    hybrid_searches = all_searches.filter(search_type='hybrid').count()
    
    # Get user initials (e.g., "John Doe" -> "JD")
    full_name = user.get_full_name() or user.username
    name_parts = full_name.split()
    if len(name_parts) >= 2:
        initials = f"{name_parts[0][0]}{name_parts[1][0]}".upper()
    else:
        initials = user.username[:2].upper()
    
    context = {
        'user': user,
        'user_full_name': full_name,
        'user_initials': initials,
        'total_searches': all_searches.count(),
        'recent_searches': recent_searches,
        'stats': {
            'image_searches': image_searches,
            'property_searches': property_searches,
            'hybrid_searches': hybrid_searches,
            'total': all_searches.count(),
        },
        'cnn_available': is_cnn_available(),
    }
    
    return render(request, 'core/dashboard.html', context)


@login_required
def property_search_view(request):
    """
    Property search matching property-search.html
    
    HTML uses inline JavaScript for search
    Django provides form validation and backend search
    
    Template expects:
        user: User object
        user_full_name: str
        user_initials: str
        results: list (if search performed)
        has_results: bool
    """
    user = request.user
    results = []
    has_results = False
    
    if request.method == 'POST':
        # Get form data
        properties = {}
        
        # Mechanical properties
        if request.POST.get('tensile'):
            properties['tensile_strength'] = float(request.POST['tensile'])
        if request.POST.get('elongation'):
            properties['elongation'] = float(request.POST['elongation'])
        if request.POST.get('tear'):
            properties['tear_strength'] = float(request.POST['tear'])
        if request.POST.get('flex'):
            properties['flex_cycles'] = int(request.POST['flex'])
        
        # Physical properties
        if request.POST.get('thickness'):
            properties['thickness'] = float(request.POST['thickness'])
        if request.POST.get('density'):
            properties['density'] = float(request.POST['density'])
        
        # Qualitative properties
        if request.POST.get('breathability'):
            properties['breathability'] = request.POST['breathability']
        if request.POST.get('waterResistance'):
            properties['water_resistance'] = request.POST['waterResistance']
        if request.POST.get('flexibility'):
            properties['flexibility'] = request.POST['flexibility']
        
        # Search using property matcher
        if properties:
            matcher = PropertyMatcher()
            search_results = matcher.search(
                properties=properties,
                max_results=10
            )
            
            # Format for template (matches HTML JavaScript format)
            results = [
                {
                    'name': r['material_name'],
                    'category': r['material'].category if r['material'] else 'Unknown',
                    'score': int(r['match_percentage']),
                    'id': r['material_id'],
                }
                for r in search_results
            ]
            
            has_results = True
            
            # Save to history
            if results:
                SearchHistory.objects.create(
                    user=user,
                    search_type='property',
                    input_properties=properties,
                    identified_material=search_results[0]['material'],
                    confidence_score=search_results[0]['match_percentage'],
                    top_matches=[
                        {
                            'material_id': r['material_id'],
                            'material_name': r['material_name'],
                            'match_score': r['match_percentage'],
                        }
                        for r in search_results[:5]
                    ]
                )
    
    # Get user display info
    full_name = user.get_full_name() or user.username
    name_parts = full_name.split()
    if len(name_parts) >= 2:
        initials = f"{name_parts[0][0]}{name_parts[1][0]}".upper()
    else:
        initials = user.username[:2].upper()
    
    context = {
        'user': user,
        'user_full_name': full_name,
        'user_initials': initials,
        'results': results,
        'has_results': has_results,
    }
    
    return render(request, 'core/property_search.html', context)


@login_required
def results_display_view(request, search_id=None):
    """
    Results display matching results-display.html
    
    Template expects:
        user: User object
        user_full_name: str
        user_initials: str
        search: SearchHistory object
        top_match: dict with material and confidence
        top_5_matches: list of top 5 results
        search_method: str (e.g., "Image-Based Identification")
        search_date: datetime
    """
    user = request.user
    
    # Get search history or use most recent
    if search_id:
        search = get_object_or_404(SearchHistory, id=search_id, user=user)
    else:
        search = SearchHistory.objects.filter(user=user).order_by('-created_at').first()
    
    if not search:
        messages.error(request, 'No search history found')
        return redirect('core:dashboard')
    
    # Get material
    material = search.identified_material
    
    if not material:
        messages.error(request, 'Material not found')
        return redirect('core:dashboard')
    
    # Format top match (matches HTML expectations)
    top_match = {
        'material': material,
        'material_name': material.material_name,
        'category': material.category,
        'confidence': search.confidence_score,
        'description': material.description or 'No description available',
        # Key properties
        'tensile_strength': material.tensile_strength_avg,
        'elongation': material.elongation_avg,
        'tear_strength': material.tear_strength_avg,
        'flex_cycles': material.flex_cycles_avg,
        'thickness': material.thickness_avg,
        'density': material.density_avg,
        # Ranges
        'tensile_min': material.tensile_strength_min,
        'tensile_max': material.tensile_strength_max,
        'elongation_min': material.elongation_min,
        'elongation_max': material.elongation_max,
        'tear_min': material.tear_strength_min,
        'tear_max': material.tear_strength_max,
        'flex_min': material.flex_cycles_min,
        'flex_max': material.flex_cycles_max,
        'thickness_min': material.thickness_min,
        'thickness_max': material.thickness_max,
        'density_min': material.density_min,
        'density_max': material.density_max,
        # Qualitative
        'breathability': material.breathability,
        'water_resistance': material.water_resistance,
        'flexibility': material.flexibility,
        # Application
        'applications': material.application or 'Multiple footwear applications',
        'suitable_components': material.suitable_components or 'Various components',
    }
    
    # Format top 5 matches from search.top_matches
    top_5_matches = []
    if search.top_matches:
        for match_data in search.top_matches[:5]:
            try:
                match_material = Material.objects.get(
                    material_id=match_data.get('material_id')
                )
                top_5_matches.append({
                    'material': match_material,
                    'material_name': match_material.material_name,
                    'category': match_material.category,
                    'confidence': match_data.get('confidence') or match_data.get('match_score', 0),
                    'material_id': match_material.material_id,
                })
            except Material.DoesNotExist:
                continue
    
    # Search method display
    search_method_map = {
        'image': 'Image-Based Identification',
        'property': 'Property-Based Search',
        'hybrid': 'Hybrid Search (Image + Properties)',
    }
    search_method = search_method_map.get(search.search_type, 'Unknown Method')
    
    # User display info
    full_name = user.get_full_name() or user.username
    name_parts = full_name.split()
    if len(name_parts) >= 2:
        initials = f"{name_parts[0][0]}{name_parts[1][0]}".upper()
    else:
        initials = user.username[:2].upper()
    
    context = {
        'user': user,
        'user_full_name': full_name,
        'user_initials': initials,
        'search': search,
        'top_match': top_match,
        'top_5_matches': top_5_matches,
        'search_method': search_method,
        'search_date': search.created_at,
        'uploaded_image_url': search.uploaded_image.url if search.uploaded_image else None,
    }
    
    return render(request, 'core/results_display.html', context)

