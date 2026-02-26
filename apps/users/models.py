"""
Users App - Models
Location: apps/users/models.py

User profile and activity tracking models
"""

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import F


class UserProfile(models.Model):
    """
    Extended user profile with search statistics and preferences
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Statistics
    total_searches = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    image_searches = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    property_searches = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    hybrid_searches = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    
    # Preferences
    default_component = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text='Default footwear component'
    )
    default_footwear_type = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text='Default footwear type'
    )
    
    # Profile Information
    organization = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text='Organization or institution'
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text='Phone number'
    )
    
    # Metadata
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}'s profile"
    
    def increment_search_count(self, search_type='image'):
        """
        Increment search counters atomically
        
        Args:
            search_type: 'image', 'property', or 'hybrid'
        """
        self.total_searches = F('total_searches') + 1
        
        if search_type == 'image':
            self.image_searches = F('image_searches') + 1
        elif search_type == 'property':
            self.property_searches = F('property_searches') + 1
        elif search_type == 'hybrid':
            self.hybrid_searches = F('hybrid_searches') + 1
        
        self.save()
        self.refresh_from_db()


class SearchHistory(models.Model):
    """
    Complete search history tracking with image preview and result snapshots
    """
    
    SEARCH_TYPE_CHOICES = [
        ('image', 'Image-Based'),
        ('property', 'Property-Based'),
        ('hybrid', 'Hybrid (Image + Properties)'),
    ]
    
    # Core Fields
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='search_history',
        db_index=True
    )
    
    search_type = models.CharField(
        max_length=20,
        choices=SEARCH_TYPE_CHOICES,
        db_index=True
    )
    
    created_at = models.DateTimeField(
        default=timezone.now,
        db_index=True
    )
    
    # Image Data (for image/hybrid searches)
    uploaded_image = models.ImageField(
        upload_to='search_history/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text='Uploaded material image'
    )
    
    image_filename = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text='Original filename'
    )
    
    image_thumbnail = models.ImageField(
        upload_to='search_history/thumbnails/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text='Auto-generated thumbnail'
    )
    
    # Property Data (for property/hybrid searches)
    input_properties = models.JSONField(
        blank=True,
        null=True,
        help_text='Input properties as JSON'
    )
    
    # Results
    identified_material = models.ForeignKey(
        'materials.Material',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='search_results',
        help_text='Top matched material'
    )
    
    confidence_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Confidence score (0-100)'
    )
    
    top_matches = models.JSONField(
        blank=True,
        null=True,
        help_text='Top 5-10 matches with scores'
    )
    
    # Context
    target_component = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text='Target footwear component'
    )
    
    footwear_type = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text='Target footwear type'
    )
    
    # User Notes
    user_notes = models.TextField(
        blank=True,
        null=True,
        help_text='User notes about this search'
    )
    
    # Metadata
    search_duration_ms = models.IntegerField(
        blank=True,
        null=True,
        help_text='Search duration in milliseconds'
    )
    
    used_tta = models.BooleanField(
        default=False,
        help_text='Whether Test-Time Augmentation was used'
    )
    
    is_deleted = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Soft delete flag'
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Search History'
        verbose_name_plural = 'Search Histories'
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'search_type', '-created_at']),
            models.Index(fields=['identified_material', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.get_search_type_display()} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    def save(self, *args, **kwargs):
        """Auto-generate thumbnail on save"""
        if self.uploaded_image and not self.image_thumbnail:
            self._generate_thumbnail()
        super().save(*args, **kwargs)
    
    def _generate_thumbnail(self):
        """Generate thumbnail from uploaded image"""
        try:
            from PIL import Image
            from io import BytesIO
            from django.core.files.uploadedfile import InMemoryUploadedFile
            import sys
            
            img = Image.open(self.uploaded_image)
            
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            img.thumbnail((300, 300), Image.Resampling.LANCZOS)
            
            thumb_io = BytesIO()
            img.save(thumb_io, format='JPEG', quality=85)
            thumb_io.seek(0)
            
            thumbnail_file = InMemoryUploadedFile(
                thumb_io,
                None,
                f'thumb_{self.image_filename}',
                'image/jpeg',
                sys.getsizeof(thumb_io),
                None
            )
            
            self.image_thumbnail.save(
                f'thumb_{self.image_filename}',
                thumbnail_file,
                save=False
            )
        except Exception as e:
            print(f"Error generating thumbnail: {e}")
    
    @property
    def thumbnail_url(self):
        """Get thumbnail URL or fallback"""
        if self.image_thumbnail:
            return self.image_thumbnail.url
        elif self.uploaded_image:
            return self.uploaded_image.url
        return None
    
    @property
    def image_url(self):
        """Get full image URL"""
        return self.uploaded_image.url if self.uploaded_image else None
    
    @property
    def has_image(self):
        """Check if search has an image"""
        return bool(self.uploaded_image)
    
    @property
    def has_properties(self):
        """Check if search has properties"""
        return bool(self.input_properties)
    
    @property
    def properties_summary(self):
        """Get human-readable property summary"""
        if not self.input_properties:
            return "No properties"
        
        summaries = []
        key_props = {
            'thickness': 'Thickness',
            'tensile_strength': 'Tensile',
            'elongation': 'Elongation',
            'tear_strength': 'Tear',
            'density': 'Density',
        }
        
        for key, label in key_props.items():
            if key in self.input_properties:
                summaries.append(f"{label}: {self.input_properties[key]}")
        
        return ", ".join(summaries[:3]) if summaries else "Various properties"
    
    @property
    def time_ago(self):
        """Get human-readable time ago"""
        from django.utils.timesince import timesince
        return timesince(self.created_at) + " ago"
    
    def get_matches_for_display(self):
        """Get top matches with Material objects"""
        if not self.top_matches:
            return []
        
        from apps.materials.models import Material
        
        results = []
        for match_data in self.top_matches:
            material_id = match_data.get('material_id')
            
            try:
                material = Material.objects.get(material_id=material_id)
            except Material.DoesNotExist:
                material = None
            
            results.append({
                'material': material,
                'material_id': material_id,
                'material_name': match_data.get('material_name', 'Unknown'),
                'category': match_data.get('category', 'Unknown'),
                'confidence': match_data.get('confidence', 0),
                'from_snapshot': material is None
            })
        
        return results
    
    def soft_delete(self):
        """Soft delete"""
        self.is_deleted = True
        self.save()
    
    def restore(self):
        """Restore soft-deleted search"""
        self.is_deleted = False
        self.save()


class FavoriteMaterial(models.Model):
    """
    User's favorite materials
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='favorite_materials'
    )
    
    material = models.ForeignKey(
        'materials.Material',
        on_delete=models.CASCADE,
        related_name='favorited_by'
    )
    
    added_at = models.DateTimeField(default=timezone.now)
    
    notes = models.TextField(
        blank=True,
        null=True,
        help_text='User notes'
    )
    
    class Meta:
        unique_together = ['user', 'material']
        ordering = ['-added_at']
        verbose_name = 'Favorite Material'
        verbose_name_plural = 'Favorite Materials'
    
    def __str__(self):
        return f"{self.user.username} - {self.material.material_name}"