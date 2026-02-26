"""
Core App - Models
Location: apps/core/models.py

Contains:
- ComponentRequirement: Specifications for footwear components
  Used by AI engine, materials app, and recommendations app
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _


class ComponentRequirement(models.Model):
    """
    Model for storing component-specific material requirements
    Used across the application for material matching and recommendations
    """
    
    COMPONENT_CHOICES = [
        ('Upper', _('Upper')),
        ('Lining', _('Lining')),
        ('Insole', _('Insole')),
        ('Midsole', _('Midsole')),
        ('Outsole', _('Outsole')),
    ]
    
    FOOTWEAR_TYPE_CHOICES = [
        ('Formal', _('Formal')),
        ('Athletic', _('Athletic')),
        ('Casual', _('Casual')),
        ('Boots', _('Boots')),
        ('All Types', _('All Types')),
    ]
    
    component = models.CharField(
        max_length=50,
        choices=COMPONENT_CHOICES,
        verbose_name=_("Component")
    )
    
    footwear_type = models.CharField(
        max_length=50,
        choices=FOOTWEAR_TYPE_CHOICES,
        verbose_name=_("Footwear Type")
    )
    
    # Minimum Requirements
    tensile_min = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Tensile Strength (N/mm²)")
    )
    
    elongation_min = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Elongation (%)")
    )
    
    tear_min = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        verbose_name=_("Minimum Tear Resistance (N/mm)")
    )
    
    durability_min = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        blank=True,
        null=True,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        verbose_name=_("Minimum Durability Rating")
    )
    
    breathability = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_("Breathability Requirement")
    )
    
    water_resistance = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_("Water Resistance Requirement")
    )
    
    recommended_categories = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Recommended Categories"),
        help_text=_("Comma-separated list of suitable material categories")
    )
    
    priority_properties = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Priority Properties"),
        help_text=_("Most important properties for this component/type combination")
    )
    
    # Metadata
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created At")
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated At")
    )
    
    class Meta:
        verbose_name = _("Component Requirement")
        verbose_name_plural = _("Component Requirements")
        ordering = ['component', 'footwear_type']
        unique_together = ['component', 'footwear_type']
        indexes = [
            models.Index(fields=['component']),
            models.Index(fields=['footwear_type']),
        ]
    
    def __str__(self):
        return f"{self.component} - {self.footwear_type}"
    
    def get_recommended_categories_list(self):
        """Return recommended categories as a list"""
        if self.recommended_categories:
            return [cat.strip() for cat in self.recommended_categories.split(',')]
        return []
    
    def matches_requirements(self, material):
        """
        Check if a material meets the minimum requirements
        
        Args:
            material: Material instance to check
            
        Returns:
            tuple: (bool: meets_requirements, dict: failures)
        """
        failures = {}
        
        # Check tensile strength
        if self.tensile_min and material.tensile_strength_avg:
            if material.tensile_strength_avg < self.tensile_min:
                failures['tensile_strength'] = f"Required: {self.tensile_min}, Got: {material.tensile_strength_avg}"
        
        # Check elongation
        if self.elongation_min and material.elongation_avg:
            if material.elongation_avg < self.elongation_min:
                failures['elongation'] = f"Required: {self.elongation_min}, Got: {material.elongation_avg}"
        
        # Check tear resistance
        if self.tear_min and material.tear_resistance_avg:
            if material.tear_resistance_avg < self.tear_min:
                failures['tear_resistance'] = f"Required: {self.tear_min}, Got: {material.tear_resistance_avg}"
        
        # Check durability
        if self.durability_min and material.durability_rating_avg:
            if material.durability_rating_avg < self.durability_min:
                failures['durability'] = f"Required: {self.durability_min}, Got: {material.durability_rating_avg}"
        
        return (len(failures) == 0, failures)