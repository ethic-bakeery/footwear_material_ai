"""
Users App - Views
Location: apps/users/views.py

Views for user authentication, profile management, search history, and favorites
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from django.db import models
from django.http import HttpResponse, JsonResponse
from datetime import timedelta
import csv
import json

from .forms import (
    UserRegistrationForm,
    UserLoginForm,
    UserProfileForm,
    SearchHistoryFilterForm,
    SearchHistoryNoteForm
)
from .models import UserProfile, SearchHistory, FavoriteMaterial
from apps.materials.models import Material


def register_view(request):
    """
    User registration view
    
    Context:
        form: UserRegistrationForm instance
        page_title: Page title
    """
    if request.user.is_authenticated:
        return redirect('users:profile')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Log the user in after registration
            login(request, user)
            messages.success(
                request,
                f'Welcome {user.first_name}! Your account has been created successfully.'
            )
            return redirect('users:profile')
        else:
            messages.error(
                request,
                'Please correct the errors below.'
            )
    else:
        form = UserRegistrationForm()
    
    context = {
        'form': form,
        'page_title': 'Register',
    }
    return render(request, 'users/register.html', context)


def login_view(request):
    """
    User login view
    
    Context:
        form: UserLoginForm instance
        page_title: Page title
        next: URL to redirect after login
    """
    if request.user.is_authenticated:
        return redirect('users:profile')
    
    # Get the 'next' parameter from URL
    next_url = request.GET.get('next', 'users:profile')
    
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            remember_me = form.cleaned_data.get('remember_me', False)
            
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                
                # Set session expiry based on remember_me
                if not remember_me:
                    # Session expires when browser closes
                    request.session.set_expiry(0)
                else:
                    # Session expires after 30 days
                    request.session.set_expiry(2592000)  # 30 days in seconds
                
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                
                # Redirect to next URL if provided
                next_page = request.POST.get('next', next_url)
                return redirect(next_page)
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm()
    
    context = {
        'form': form,
        'page_title': 'Login',
        'next': next_url,
    }
    return render(request, 'users/login.html', context)


def logout_view(request):
    """
    User logout view
    """
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('users:login')


@login_required
def profile_view(request):
    """
    User profile view and edit
    
    Context:
        profile: UserProfile instance
        form: UserProfileForm instance
        page_title: Page title
        stats: Dictionary with user statistics
    """
    profile = request.user.profile
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('users:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileForm(instance=profile)
    
    # Calculate user statistics - FIXED: Use request.user.search_history instead of profile.search_history
    total_searches = request.user.search_history.count()
    image_searches = request.user.search_history.filter(search_type='image').count()
    property_searches = request.user.search_history.filter(search_type='property').count()
    hybrid_searches = request.user.search_history.filter(search_type='hybrid').count()
    
    # Get searches from last 7 days
    week_ago = timezone.now() - timedelta(days=7)
    recent_searches = request.user.search_history.filter(created_at__gte=week_ago).count()
    
    stats = {
        'total_searches': total_searches,
        'image_searches': image_searches,
        'property_searches': property_searches,
        'hybrid_searches': hybrid_searches,
        'recent_searches': recent_searches,
        'member_since': request.user.date_joined,
    }
    
    context = {
        'profile': profile,
        'form': form,
        'page_title': 'My Profile',
        'stats': stats,
    }
    return render(request, 'users/profile.html', context)


@login_required
def history_view(request):
    """
    Main history page with filtering and pagination
    
    Template expects:
        searches: Paginated SearchHistory objects
        filter_type: Current filter (all/image/property/hybrid)
        filter_date: Current date filter
        stats: Search statistics
        page_obj: Pagination object
    """
    user = request.user
    
    # Get filter parameters
    filter_type = request.GET.get('type', 'all')
    filter_date = request.GET.get('date', 'all')
    search_query = request.GET.get('q', '')
    
    # Base queryset
    searches = user.search_history.filter(is_deleted=False)
    
    # Apply type filter
    if filter_type != 'all':
        searches = searches.filter(search_type=filter_type)
    
    # Apply date filter
    now = timezone.now()
    if filter_date == 'today':
        searches = searches.filter(created_at__date=now.date())
    elif filter_date == 'week':
        week_ago = now - timedelta(days=7)
        searches = searches.filter(created_at__gte=week_ago)
    elif filter_date == 'month':
        month_ago = now - timedelta(days=30)
        searches = searches.filter(created_at__gte=month_ago)
    
    # Apply search query
    if search_query:
        searches = searches.filter(
            Q(identified_material__material_name__icontains=search_query) |
            Q(image_filename__icontains=search_query) |
            Q(user_notes__icontains=search_query)
        )
    
    # Get statistics
    stats = {
        'total': SearchHistory.objects.filter(user=user, is_deleted=False).count(),
        'image': SearchHistory.objects.filter(user=user, search_type='image', is_deleted=False).count(),
        'property': SearchHistory.objects.filter(user=user, search_type='property', is_deleted=False).count(),
        'hybrid': SearchHistory.objects.filter(user=user, search_type='hybrid', is_deleted=False).count(),
        'today': SearchHistory.objects.filter(
            user=user,
            is_deleted=False,
            created_at__date=now.date()
        ).count(),
        'this_week': SearchHistory.objects.filter(
            user=user,
            is_deleted=False,
            created_at__gte=now - timedelta(days=7)
        ).count(),
    }
    
    # Calculate summary statistics for filtered results
    if searches.exists():
        avg_confidence = searches.aggregate(avg=models.Avg('confidence_score'))['avg']
        summary_stats = {
            'avg_confidence': avg_confidence,
            'search_types': searches.values('search_type').annotate(count=Count('id')).order_by('-count'),
            'most_common_component': searches.values('target_component').annotate(
                count=Count('id')
            ).order_by('-count').first() if searches.filter(target_component__isnull=False).exists() else None,
        }
    else:
        summary_stats = {}
    
    # Pagination
    paginator = Paginator(searches, 20)  # 20 per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'search_history': page_obj,
        'searches': page_obj,
        'page_obj': page_obj,
        'filter_type': filter_type,
        'filter_date': filter_date,
        'search_query': search_query,
        'stats': stats,
        'has_filters': filter_type != 'all' or filter_date != 'all' or search_query,
        'total_count': stats['total'],
        'filtered_count': searches.count(),
        'summary_stats': summary_stats,
        'page_title': 'Search History',
    }
    
    return render(request, 'users/history.html', context)


@login_required
def history_detail_view(request, search_id):
    """
    Detailed view of single search history entry
    
    Template expects:
        search: SearchHistory object with all details
        top_matches: List of matched materials
        has_image: bool
        has_properties: bool
        properties_display: Formatted properties for display
        note_form: SearchHistoryNoteForm instance
    """
    user = request.user
    
    search = get_object_or_404(
        SearchHistory,
        id=search_id,
        user=user
    )
    
    # Handle note editing
    if request.method == 'POST':
        note_form = SearchHistoryNoteForm(request.POST, instance=search)
        if note_form.is_valid():
            note_form.save()
            messages.success(request, 'Notes updated successfully.')
            return redirect('users:history_detail', search_id=search_id)
    else:
        note_form = SearchHistoryNoteForm(instance=search)
    
    # Get top matches with Material objects
    top_matches = search.get_matches_for_display() if hasattr(search, 'get_matches_for_display') else []
    
    # Format properties for display
    properties_display = []
    if search.input_properties:
        for key, value in search.input_properties.items():
            # Convert key to readable label
            label = key.replace('_', ' ').title()
            properties_display.append({
                'label': label,
                'value': value
            })
    
    context = {
        'search': search,
        'note_form': note_form,
        'top_matches': top_matches,
        'has_image': bool(search.uploaded_image),
        'has_properties': bool(search.input_properties),
        'properties_display': properties_display,
        'can_delete': True,
        'page_title': f'Search Details - {search.created_at.strftime("%Y-%m-%d %H:%M")}',
    }
    
    return render(request, 'users/history_detail.html', context)


@login_required
def history_delete_view(request, search_id):
    """
    Soft delete a search history entry
    """
    if request.method == 'POST':
        search = get_object_or_404(
            SearchHistory,
            id=search_id,
            user=request.user
        )
        
        search.soft_delete()
        messages.success(request, 'Search history entry deleted.')
        
        return redirect('users:history')
    
    # If GET request, show confirmation page
    search = get_object_or_404(
        SearchHistory,
        id=search_id,
        user=request.user
    )
    
    context = {
        'search': search,
        'page_title': 'Delete Search History',
    }
    return render(request, 'users/history_delete_confirm.html', context)


@login_required
def history_restore_view(request, history_id):
    """
    Restore a soft-deleted search history entry
    """
    if request.method == 'POST':
        search = get_object_or_404(
            SearchHistory,
            id=history_id,
            user=request.user
        )
        
        search.restore()
        messages.success(request, 'Search history entry restored.')
        
        return redirect('users:history')
    
    return redirect('users:history')


@login_required
def history_add_note_view(request, history_id):
    """
    Add or update notes for a search history entry
    """
    if request.method == 'POST':
        search = get_object_or_404(
            SearchHistory,
            id=history_id,
            user=request.user
        )
        
        notes = request.POST.get('notes', '')
        search.user_notes = notes
        search.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True})
        
        messages.success(request, 'Notes updated successfully.')
        return redirect('users:history_detail', search_id=history_id)
    
    return redirect('users:history')


@login_required
def history_export_view(request):
    """
    Export search history as CSV or JSON
    """
    user = request.user
    export_format = request.GET.get('format', 'csv')
    
    searches = SearchHistory.objects.filter(
        user=user,
        is_deleted=False
    ).order_by('-created_at')
    
    if export_format == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="search_history_{user.username}.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Date',
            'Type',
            'Material',
            'Confidence',
            'Component',
            'Footwear Type',
            'Notes'
        ])
        
        for search in searches:
            writer.writerow([
                search.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                search.get_search_type_display(),
                search.identified_material.material_name if search.identified_material else 'N/A',
                f"{search.confidence_score}%" if search.confidence_score else 'N/A',
                search.target_component or 'N/A',
                search.footwear_type or 'N/A',
                search.user_notes or ''
            ])
        
        return response
    
    elif export_format == 'json':
        data = []
        for search in searches:
            data.append({
                'id': search.id,
                'date': search.created_at.isoformat(),
                'type': search.search_type,
                'material': search.identified_material.material_name if search.identified_material else None,
                'material_id': search.identified_material.material_id if search.identified_material else None,
                'confidence': float(search.confidence_score) if search.confidence_score else None,
                'component': search.target_component,
                'footwear_type': search.footwear_type,
                'properties': search.input_properties,
                'top_matches': search.top_matches,
                'notes': search.user_notes,
            })
        
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = f'attachment; filename="search_history_{user.username}.json"'
        
        return response
    
    messages.error(request, 'Invalid export format')
    return redirect('users:history')


@login_required
def favorites_view(request):
    """
    Display user's favorite materials
    
    Template expects:
        favorites: List of FavoriteMaterial objects
        total_favorites: int
    """
    user = request.user
    
    favorites = FavoriteMaterial.objects.filter(
        user=user
    ).select_related('material')
    
    # Pagination
    paginator = Paginator(favorites, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'favorites': page_obj,
        'page_obj': page_obj,
        'total_favorites': favorites.count(),
        'page_title': 'My Favorites',
    }
    
    return render(request, 'users/favorites.html', context)


@login_required
def favorite_add_view(request, material_id):
    """
    Add material to favorites
    """
    if request.method == 'POST':
        material = get_object_or_404(Material, material_id=material_id)
        
        favorite, created = FavoriteMaterial.objects.get_or_create(
            user=request.user,
            material=material
        )
        
        if created:
            messages.success(request, f'{material.material_name} added to favorites.')
        else:
            messages.info(request, f'{material.material_name} is already in favorites.')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'created': created
            })
        
        return redirect(request.META.get('HTTP_REFERER', 'users:favorites'))
    
    return redirect('users:favorites')


@login_required
def favorite_remove_view(request, favorite_id):
    """
    Remove material from favorites
    """
    if request.method == 'POST':
        favorite = get_object_or_404(
            FavoriteMaterial,
            id=favorite_id,
            user=request.user
        )
        
        material_name = favorite.material.material_name
        favorite.delete()
        
        messages.success(request, f'{material_name} removed from favorites.')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True})
        
        return redirect('users:favorites')
    
    return redirect('users:favorites')


# ============================================================================
# Helper functions for creating history entries
# ============================================================================

def create_search_history(
    user,
    search_type,
    identified_material=None,
    confidence_score=None,
    top_matches=None,
    uploaded_image=None,
    image_filename=None,
    input_properties=None,
    target_component=None,
    footwear_type=None,
    search_duration_ms=None,
    used_tta=False
):
    """
    Helper function to create search history entry atomically
    
    Args:
        user: User instance
        search_type: 'image', 'property', or 'hybrid'
        identified_material: Material instance (top match)
        confidence_score: Decimal (0-100)
        top_matches: List of dicts with match data
        uploaded_image: ImageField or file path
        image_filename: Original filename
        input_properties: Dict of properties
        target_component: Component name
        footwear_type: Footwear type
        search_duration_ms: Duration in milliseconds
        used_tta: Boolean
    
    Returns:
        SearchHistory instance
    """
    from django.utils import timezone
    
    # Create entry
    search = SearchHistory.objects.create(
        user=user,
        search_type=search_type,
        identified_material=identified_material,
        confidence_score=confidence_score,
        top_matches=top_matches,
        uploaded_image=uploaded_image,
        image_filename=image_filename,
        input_properties=input_properties,
        target_component=target_component,
        footwear_type=footwear_type,
        search_duration_ms=search_duration_ms,
        used_tta=used_tta,
        created_at=timezone.now()
    )
    
    # Update user stats (atomic)
    # FIX: Check if increment_search_count method exists, otherwise use profile fields directly
    if hasattr(user.profile, 'increment_search_count'):
        user.profile.increment_search_count(search_type)
    else:
        # Manual increment if method doesn't exist
        profile = user.profile
        profile.total_searches += 1
        if search_type == 'image':
            profile.image_searches += 1
        elif search_type == 'property':
            profile.property_searches += 1
        elif search_type == 'hybrid':
            profile.hybrid_searches += 1
        profile.save()
    
    return search