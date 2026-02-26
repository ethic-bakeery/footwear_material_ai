"""
Optimized Database Queries for History Tracking
Location: apps/users/queries.py

High-performance queries with prefetching and aggregation
Atomic operations for consistency
"""

from django.db.models import (
    Q, F, Count, Avg, Max, Min, 
    Prefetch, Case, When, Value, CharField
)
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth
from django.utils import timezone
from datetime import timedelta

from .models import SearchHistory, FavoriteMaterial, UserProfile
from apps.materials.models import Material


class HistoryQuerySet:
    """
    Optimized queries for search history
    """
    
    @staticmethod
    def get_user_history(user, search_type=None, date_filter=None, search_query=None):
        """
        Get user's search history with optimized prefetching
        
        Args:
            user: User instance
            search_type: Filter by type ('image', 'property', 'hybrid', or None for all)
            date_filter: Filter by date ('today', 'week', 'month', or None for all)
            search_query: Text search query
        
        Returns:
            QuerySet with prefetched relations
        """
        # Base query with select_related for identified_material
        queryset = SearchHistory.objects.filter(
            user=user,
            is_deleted=False
        ).select_related(
            'identified_material'  # Join to avoid N+1
        ).order_by('-created_at')
        
        # Apply type filter
        if search_type and search_type != 'all':
            queryset = queryset.filter(search_type=search_type)
        
        # Apply date filter
        if date_filter:
            now = timezone.now()
            
            if date_filter == 'today':
                queryset = queryset.filter(created_at__date=now.date())
            
            elif date_filter == 'week':
                week_ago = now - timedelta(days=7)
                queryset = queryset.filter(created_at__gte=week_ago)
            
            elif date_filter == 'month':
                month_ago = now - timedelta(days=30)
                queryset = queryset.filter(created_at__gte=month_ago)
        
        # Apply search query
        if search_query:
            queryset = queryset.filter(
                Q(identified_material__material_name__icontains=search_query) |
                Q(image_filename__icontains=search_query) |
                Q(user_notes__icontains=search_query) |
                Q(target_component__icontains=search_query) |
                Q(footwear_type__icontains=search_query)
            )
        
        return queryset
    
    @staticmethod
    def get_history_stats(user):
        """
        Get aggregated statistics for user's history
        
        Args:
            user: User instance
        
        Returns:
            dict with statistics
        """
        now = timezone.now()
        
        # Get all searches (single query)
        all_searches = SearchHistory.objects.filter(
            user=user,
            is_deleted=False
        )
        
        # Aggregate by type (single query with aggregation)
        type_counts = all_searches.values('search_type').annotate(
            count=Count('id')
        )
        
        # Convert to dict
        stats = {
            'total': all_searches.count(),
            'image': 0,
            'property': 0,
            'hybrid': 0,
        }
        
        for item in type_counts:
            stats[item['search_type']] = item['count']
        
        # Date-based stats (optimized with single query)
        stats['today'] = all_searches.filter(
            created_at__date=now.date()
        ).count()
        
        stats['this_week'] = all_searches.filter(
            created_at__gte=now - timedelta(days=7)
        ).count()
        
        stats['this_month'] = all_searches.filter(
            created_at__gte=now - timedelta(days=30)
        ).count()
        
        return stats
    
    @staticmethod
    def get_recent_searches(user, limit=5):
        """
        Get most recent searches with minimal queries
        
        Args:
            user: User instance
            limit: Number of results
        
        Returns:
            QuerySet
        """
        return SearchHistory.objects.filter(
            user=user,
            is_deleted=False
        ).select_related(
            'identified_material'
        ).order_by('-created_at')[:limit]
    
    @staticmethod
    def get_history_by_material(user, material):
        """
        Get all searches that identified a specific material
        
        Args:
            user: User instance
            material: Material instance
        
        Returns:
            QuerySet
        """
        return SearchHistory.objects.filter(
            user=user,
            identified_material=material,
            is_deleted=False
        ).order_by('-created_at')
    
    @staticmethod
    def get_popular_materials(user, limit=10):
        """
        Get most frequently identified materials for user
        
        Args:
            user: User instance
            limit: Number of results
        
        Returns:
            QuerySet with annotated counts
        """
        return Material.objects.filter(
            search_results__user=user,
            search_results__is_deleted=False
        ).annotate(
            search_count=Count('search_results')
        ).order_by('-search_count')[:limit]
    
    @staticmethod
    def get_timeline_data(user, period='week'):
        """
        Get search activity timeline
        
        Args:
            user: User instance
            period: 'day', 'week', or 'month'
        
        Returns:
            QuerySet grouped by time period
        """
        searches = SearchHistory.objects.filter(
            user=user,
            is_deleted=False
        )
        
        if period == 'day':
            # Last 7 days, grouped by date
            week_ago = timezone.now() - timedelta(days=7)
            return searches.filter(
                created_at__gte=week_ago
            ).annotate(
                date=TruncDate('created_at')
            ).values('date').annotate(
                count=Count('id')
            ).order_by('date')
        
        elif period == 'week':
            # Last 8 weeks, grouped by week
            weeks_ago = timezone.now() - timedelta(weeks=8)
            return searches.filter(
                created_at__gte=weeks_ago
            ).annotate(
                week=TruncWeek('created_at')
            ).values('week').annotate(
                count=Count('id')
            ).order_by('week')
        
        elif period == 'month':
            # Last 12 months, grouped by month
            year_ago = timezone.now() - timedelta(days=365)
            return searches.filter(
                created_at__gte=year_ago
            ).annotate(
                month=TruncMonth('created_at')
            ).values('month').annotate(
                count=Count('id')
            ).order_by('month')
    
    @staticmethod
    def bulk_delete(user, search_ids):
        """
        Soft delete multiple searches atomically
        
        Args:
            user: User instance
            search_ids: List of search IDs
        
        Returns:
            int: Number of searches deleted
        """
        return SearchHistory.objects.filter(
            user=user,
            id__in=search_ids
        ).update(is_deleted=True)
    
    @staticmethod
    def get_history_with_snapshots(user, limit=20):
        """
        Get history with full result snapshots
        Optimized for result display page
        
        Args:
            user: User instance
            limit: Number of results
        
        Returns:
            QuerySet with prefetched data
        """
        return SearchHistory.objects.filter(
            user=user,
            is_deleted=False
        ).select_related(
            'identified_material'
        ).prefetch_related(
            # Prefetch related materials from top_matches JSON
            Prefetch(
                'identified_material__category',
                queryset=Material.objects.all()
            )
        ).order_by('-created_at')[:limit]


class FavoriteQuerySet:
    """
    Optimized queries for favorite materials
    """
    
    @staticmethod
    def get_user_favorites(user):
        """
        Get user's favorites with material data
        
        Args:
            user: User instance
        
        Returns:
            QuerySet with prefetched materials
        """
        return FavoriteMaterial.objects.filter(
            user=user
        ).select_related(
            'material'
        ).order_by('-added_at')
    
    @staticmethod
    def is_favorited(user, material):
        """
        Check if material is favorited by user
        
        Args:
            user: User instance
            material: Material instance or material_id
        
        Returns:
            bool
        """
        if isinstance(material, str):
            return FavoriteMaterial.objects.filter(
                user=user,
                material__material_id=material
            ).exists()
        else:
            return FavoriteMaterial.objects.filter(
                user=user,
                material=material
            ).exists()
    
    @staticmethod
    def toggle_favorite(user, material):
        """
        Toggle favorite status atomically
        
        Args:
            user: User instance
            material: Material instance
        
        Returns:
            tuple: (FavoriteMaterial or None, created: bool)
        """
        favorite, created = FavoriteMaterial.objects.get_or_create(
            user=user,
            material=material
        )
        
        if not created:
            # Already exists, remove it
            favorite.delete()
            return None, False
        
        return favorite, True


class ProfileQuerySet:
    """
    Optimized queries for user profiles
    """
    
    @staticmethod
    def get_or_create_profile(user):
        """
        Get or create user profile atomically
        
        Args:
            user: User instance
        
        Returns:
            UserProfile instance
        """
        profile, created = UserProfile.objects.get_or_create(
            user=user
        )
        return profile
    
    @staticmethod
    def increment_search_counter(user, search_type):
        """
        Increment search counter atomically using F expressions
        
        Args:
            user: User instance
            search_type: 'image', 'property', or 'hybrid'
        
        Returns:
            UserProfile instance
        """
        profile = user.profile
        
        # Use F expressions for atomic updates
        profile.total_searches = F('total_searches') + 1
        
        if search_type == 'image':
            profile.image_searches = F('image_searches') + 1
        elif search_type == 'property':
            profile.property_searches = F('property_searches') + 1
        elif search_type == 'hybrid':
            profile.hybrid_searches = F('hybrid_searches') + 1
        
        profile.save(update_fields=[
            'total_searches',
            f'{search_type}_searches'
        ])
        
        # Refresh to get actual values
        profile.refresh_from_db()
        
        return profile
    
    @staticmethod
    def get_profile_with_stats(user):
        """
        Get profile with aggregated statistics
        
        Args:
            user: User instance
        
        Returns:
            dict with profile and stats
        """
        profile = user.profile
        
        # Get search stats
        search_stats = SearchHistory.objects.filter(
            user=user,
            is_deleted=False
        ).aggregate(
            total=Count('id'),
            avg_confidence=Avg('confidence_score'),
            max_confidence=Max('confidence_score'),
            recent_count=Count(
                'id',
                filter=Q(created_at__gte=timezone.now() - timedelta(days=30))
            )
        )
        
        # Get favorite count
        favorite_count = FavoriteMaterial.objects.filter(user=user).count()
        
        return {
            'profile': profile,
            'search_stats': search_stats,
            'favorite_count': favorite_count,
        }


# ============================================================================
# Atomic Helper Functions
# ============================================================================

def create_search_history_atomic(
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
    used_tta=False,
    user_notes=None
):
    """
    Create search history entry with atomic transaction
    
    This ensures:
    1. SearchHistory is created
    2. UserProfile counters are incremented
    3. Both succeed or both fail (no partial state)
    
    Args:
        user: User instance
        ... (all SearchHistory fields)
    
    Returns:
        SearchHistory instance
    """
    from django.db import transaction
    
    with transaction.atomic():
        # Create search history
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
            user_notes=user_notes,
        )
        
        # Update user profile counters atomically
        ProfileQuerySet.increment_search_counter(user, search_type)
    
    return search


def bulk_export_history(user, format='csv'):
    """
    Export history with optimized single query
    
    Args:
        user: User instance
        format: 'csv' or 'json'
    
    Returns:
        List of dicts ready for export
    """
    searches = SearchHistory.objects.filter(
        user=user,
        is_deleted=False
    ).select_related(
        'identified_material'
    ).order_by('-created_at')
    
    data = []
    
    for search in searches:
        item = {
            'id': search.id,
            'date': search.created_at.isoformat(),
            'type': search.get_search_type_display(),
            'material': search.identified_material.material_name if search.identified_material else None,
            'material_id': search.identified_material.material_id if search.identified_material else None,
            'confidence': float(search.confidence_score) if search.confidence_score else None,
            'component': search.target_component,
            'footwear_type': search.footwear_type,
            'has_image': search.has_image,
            'notes': search.user_notes,
        }
        
        if format == 'json':
            # Include full data for JSON
            item['properties'] = search.input_properties
            item['top_matches'] = search.top_matches
        
        data.append(item)
    
    return data