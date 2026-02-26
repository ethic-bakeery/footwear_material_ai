# apps/materials/forms.py
from django import forms
from .models import Material

class MaterialSearchForm(forms.Form):
    """Form for searching materials"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search by name, code, or description...',
            'class': 'form-input'
        })
    )
    
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'All Categories')] + Material.CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    eco_friendly = forms.ChoiceField(
        required=False,
        choices=[('', 'Any')] + Material.ECO_FRIENDLY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    min_tensile_strength = forms.DecimalField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'placeholder': 'Min tensile strength',
            'class': 'form-input'
        })
    )
    
    max_cost = forms.DecimalField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'placeholder': 'Max cost/m²',
            'class': 'form-input'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        min_tensile = cleaned_data.get('min_tensile_strength')
        max_cost = cleaned_data.get('max_cost')
        
        if min_tensile is not None and min_tensile < 0:
            self.add_error('min_tensile_strength', 'Tensile strength cannot be negative')
        
        if max_cost is not None and max_cost < 0:
            self.add_error('max_cost', 'Cost cannot be negative')
        
        return cleaned_data