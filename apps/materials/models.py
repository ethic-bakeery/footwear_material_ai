"""
Materials App - CORRECTED Models
Location: apps/materials/models.py

This version matches the ACTUAL Excel file structure from footwear_materials_complete.xlsx
Based on Data_Dictionary sheet column mapping
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _


class Material(models.Model):
    """
    Main material model - CORRECTED to match Excel structure
    """
    
    # ===== BASIC INFORMATION (Columns 0-6) =====
    material_id = models.CharField(
        max_length=20,
        unique=True,
        primary_key=True,
        verbose_name=_("Material ID")
    )
    
    material_code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name=_("Material Code")
    )
    
    material_name = models.CharField(
        max_length=200,
        verbose_name=_("Material Name")
    )
    
    CATEGORY_CHOICES = [
        ('Leather', _('Leather')),
        ('Fabric', _('Fabric')),
        ('Synthetic', _('Synthetic')),
        ('Rubber', _('Rubber')),
        ('Foam', _('Foam')),
        ('Sustainable Materials', _('Sustainable Materials')),
    ]
    
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        verbose_name=_("Category")
    )
    
    grade = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Grade")
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Description")
    )
    
    alternate_names = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Alternate Names")
    )
    
    # ===== THICKNESS PROPERTIES (Columns 7-10) =====
    thickness_range = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_("Thickness Range (mm)"),
        help_text=_("Text range e.g., '0.6–1.2'")
    )
    
    thickness_min = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Thickness (mm)")
    )
    
    thickness_max = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Thickness (mm)")
    )
    
    thickness_avg = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Thickness (mm)")
    )
    
    thickness_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Thickness Reference URL"),
        help_text=_("Source URL for thickness data")
    )
    
    # ===== TENSILE STRENGTH (Columns 11-13) =====
    tensile_strength_min = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Tensile Strength (N/mm²)")
    )
    
    tensile_strength_max = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Tensile Strength (N/mm²)")
    )
    
    tensile_strength_avg = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Tensile Strength (N/mm²)")
    )
    
    tensile_strength_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Tensile Strength Reference URL"),
        help_text=_("Source URL for tensile strength data")
    )
    
    # ===== FORCE (Columns 14-16) =====
    force_min = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Force (N)")
    )
    
    force_max = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Force (N)")
    )
    
    force_avg = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Force (N)")
    )
    
    force_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Force Reference URL"),
        help_text=_("Source URL for force data")
    )
    
    # ===== ELONGATION (Columns 17-19) =====
    elongation_min = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Elongation (%)")
    )
    
    elongation_max = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Elongation (%)")
    )
    
    elongation_avg = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Elongation (%)")
    )
    
    elongation_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Elongation Reference URL"),
        help_text=_("Source URL for elongation data")
    )
    
    # ===== FLEX CYCLES (Columns 20-22) =====
    flex_cycles_min = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Flex Cycles")
    )
    
    flex_cycles_max = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Flex Cycles")
    )
    
    flex_cycles_avg = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Flex Cycles")
    )
    
    flex_cycles_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Flex Cycles Reference URL"),
        help_text=_("Source URL for flex cycles data")
    )
    
    # ===== TEAR STRENGTH (Columns 23-25) =====
    tear_strength_min = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Tear Strength (N)")
    )
    
    tear_strength_max = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Tear Strength (N)")
    )
    
    tear_strength_avg = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Tear Strength (N)")
    )
    
    tear_strength_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Tear Strength Reference URL"),
        help_text=_("Source URL for tear strength data")
    )
    
    # ===== RATINGS (Columns 26-29) =====
    hand_feel_rating = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name=_("Hand Feel Rating (1-10)")
    )
    
    hand_feel_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Hand Feel Reference URL"),
        help_text=_("Source URL for hand feel rating")
    )
    
    durability_rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name=_("Durability Rating (1-10)")
    )
    
    durability_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Durability Reference URL"),
        help_text=_("Source URL for durability rating")
    )
    
    finish_quality_rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name=_("Finish Quality Rating (1-10)")
    )
    
    finish_quality_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Finish Quality Reference URL"),
        help_text=_("Source URL for finish quality rating")
    )
    
    overall_rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name=_("Overall Rating (1-10)")
    )
    
    overall_rating_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Overall Rating Reference URL"),
        help_text=_("Source URL for overall rating")
    )
    
    # ===== DENSITY (Columns 30-32) =====
    density_min = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Density (g/cm³)")
    )
    
    density_max = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Density (g/cm³)")
    )
    
    density_avg = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Density (g/cm³)")
    )
    
    density_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Density Reference URL"),
        help_text=_("Source URL for density data")
    )
    
    # ===== COST (Columns 33-35) =====
    cost_min = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Cost (USD/m²)")
    )
    
    cost_max = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Maximum Cost (USD/m²)")
    )
    
    cost_avg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Average Cost (USD/m²)")
    )
    
    cost_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Cost Reference URL"),
        help_text=_("Source URL for cost data")
    )
    
    # ===== CATEGORICAL PROPERTIES (Columns 36-41) =====
    surface_description = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Surface Description")
    )
    
    surface_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Surface Description Reference URL"),
        help_text=_("Source URL for surface characteristics")
    )
    
    BREATHABILITY_CHOICES = [
        ('Very Low', _('Very Low')),
        ('Low', _('Low')),
        ('Medium', _('Medium')),
        ('High', _('High')),
        ('Very High', _('Very High')),
    ]
    
    breathability = models.CharField(
        max_length=20,
        choices=BREATHABILITY_CHOICES,
        blank=True,
        null=True,
        verbose_name=_("Breathability")
    )
    
    breathability_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Breathability Reference URL"),
        help_text=_("Source URL for breathability data")
    )
    
    WATER_RESISTANCE_CHOICES = [
        ('Very Low', _('Very Low')),
        ('Low', _('Low')),
        ('Medium', _('Medium')),
        ('High', _('High')),
        ('Very High', _('Very High')),
    ]
    
    water_resistance = models.CharField(
        max_length=20,
        choices=WATER_RESISTANCE_CHOICES,
        blank=True,
        null=True,
        verbose_name=_("Water Resistance")
    )
    
    water_resistance_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Water Resistance Reference URL"),
        help_text=_("Source URL for water resistance data")
    )
    
    FLEXIBILITY_CHOICES = [
        ('Very Stiff', _('Very Stiff')),
        ('Stiff', _('Stiff')),
        ('Medium', _('Medium')),
        ('Soft', _('Soft')),
        ('Very Soft', _('Very Soft')),
    ]
    
    flexibility = models.CharField(
        max_length=20,
        choices=FLEXIBILITY_CHOICES,
        blank=True,
        null=True,
        verbose_name=_("Flexibility")
    )
    
    flexibility_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Flexibility Reference URL"),
        help_text=_("Source URL for flexibility data")
    )
    
    SUSTAINABILITY_CHOICES = [
        ('Very Low', _('Very Low')),
        ('Low', _('Low')),
        ('Medium', _('Medium')),
        ('High', _('High')),
        ('Very High', _('Very High')),
    ]
    
    sustainability_rating = models.CharField(
        max_length=20,
        choices=SUSTAINABILITY_CHOICES,
        blank=True,
        null=True,
        verbose_name=_("Sustainability Rating")
    )
    
    sustainability_ref_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Sustainability Reference URL"),
        help_text=_("Source URL for sustainability rating")
    )
    
    ECO_FRIENDLY_CHOICES = [
        ('Yes', _('Yes')),
        ('No', _('No')),
        ('Maybe', _('Maybe')),
    ]
    
    eco_friendly = models.CharField(
        max_length=10,
        choices=ECO_FRIENDLY_CHOICES,
        blank=True,
        null=True,
        verbose_name=_("Eco-Friendly")
    )
    
    # ===== ADDITIONAL INFORMATION (Columns 42-43) =====
    special_notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Special Notes")
    )
    
    reference_source = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Reference Source")
    )
    
    # Reference URL for linking to property sources (general / fallback)
    reference_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name=_("Reference URL")
    )
    
    # ===== METADATA =====
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )
    
    class Meta:
        verbose_name = _("Material")
        verbose_name_plural = _("Materials")
        ordering = ['material_id']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['material_name']),
            models.Index(fields=['eco_friendly']),
        ]
    
    def __str__(self):
        return f"{self.material_id} - {self.material_name}"
    
    def get_thickness_range_display(self):
        """Return formatted thickness range"""
        if self.thickness_min and self.thickness_max:
            return f"{self.thickness_min}–{self.thickness_max} mm"
        return self.thickness_range or "N/A"


class CategorySummary(models.Model):
    """
    Model for storing summary information about material categories
    """
    
    category = models.CharField(
        max_length=50,
        unique=True,
        primary_key=True,
        verbose_name=_("Category")
    )
    
    material_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name=_("Material Count")
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Description")
    )
    
    typical_applications = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Typical Applications")
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )
    
    class Meta:
        verbose_name = _("Category Summary")
        verbose_name_plural = _("Category Summaries")
        ordering = ['category']
    
    def __str__(self):
        return f"{self.category} ({self.material_count} materials)"
    
    def update_material_count(self):
        """Update the count of materials in this category"""
        self.material_count = Material.objects.filter(category=self.category).count()
        self.save(update_fields=['material_count'])