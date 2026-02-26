"""
AI Engine Forms
Location: apps/ai_engine/forms.py
"""

from django import forms
from apps.materials.models import Material


class ImageUploadForm(forms.Form):
    """
    Form for uploading material images
    """
    material_image = forms.ImageField(
        label='Material Image',
        required=True,
        help_text='Upload a clear photo of the material surface',
        widget=forms.FileInput(attrs={
            'accept': 'image/*',
            'class': 'hidden',
            'id': 'id_material_image'
        })
    )
    
    target_component = forms.ChoiceField(
        label='Target Component',
        required=False,
        choices=[
            ('', 'Select Component (Optional)'),
            ('upper', 'Upper'),
            ('lining', 'Lining'),
            ('sole', 'Sole'),
            ('insole', 'Insole'),
            ('midsole', 'Midsole'),
            ('heel', 'Heel'),
            ('toe_cap', 'Toe Cap'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    footwear_type = forms.ChoiceField(
        label='Footwear Type',
        required=False,
        choices=[
            ('', 'Select Type (Optional)'),
            ('formal', 'Formal'),
            ('casual', 'Casual'),
            ('athletic', 'Athletic'),
            ('boots', 'Boots'),
            ('safety', 'Safety'),
            ('sandal', 'Sandal'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    def clean_material_image(self):
        image = self.cleaned_data.get('material_image')
        
        if image:
            # Validate file size (max 10MB)
            if image.size > 10 * 1024 * 1024:
                raise forms.ValidationError('Image file too large (max 10MB)')
            
            # Validate file type
            if not image.content_type.startswith('image/'):
                raise forms.ValidationError('Please upload a valid image file')
        
        return image


class PropertySearchForm(forms.Form):
    """
    Form for property-based material search
    All fields are optional except the required ones marked with *
    """
    
    # Mechanical Properties (Required)
    tensile_strength = forms.DecimalField(
        label='Tensile Strength (N/mm²) *',
        required=True,
        min_value=0,
        max_digits=8,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 14.5',
            'step': '0.1'
        })
    )
    
    elongation = forms.IntegerField(
        label='Elongation (%) *',
        required=True,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 45'
        })
    )
    
    tear_strength = forms.IntegerField(
        label='Tear Strength (N) *',
        required=True,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 37'
        })
    )
    
    flex_cycles = forms.IntegerField(
        label='Flex Cycles *',
        required=True,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 175000'
        })
    )
    
    # Physical Properties (Required)
    thickness = forms.DecimalField(
        label='Thickness (mm) *',
        required=True,
        min_value=0,
        max_digits=5,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 1.25',
            'step': '0.1'
        })
    )
    
    # Optional Physical Properties
    density = forms.DecimalField(
        label='Density (g/cm³)',
        required=False,
        min_value=0,
        max_digits=6,
        decimal_places=3,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 0.95',
            'step': '0.01'
        })
    )
    
    durability_rating = forms.DecimalField(
        label='Durability Rating (1-10)',
        required=False,
        min_value=1,
        max_value=10,
        max_digits=3,
        decimal_places=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 8.5',
            'step': '0.1'
        })
    )
    
    # Qualitative Properties (Optional)
    breathability = forms.ChoiceField(
        label='Breathability',
        required=False,
        choices=[('', 'Any')] + Material.BREATHABILITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    water_resistance = forms.ChoiceField(
        label='Water Resistance',
        required=False,
        choices=[('', 'Any')] + Material.WATER_RESISTANCE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    flexibility = forms.ChoiceField(
        label='Flexibility',
        required=False,
        choices=[('', 'Any')] + Material.FLEXIBILITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    sustainability_rating = forms.ChoiceField(
        label='Sustainability Rating',
        required=False,
        choices=[('', 'Any')] + Material.SUSTAINABILITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    category = forms.ChoiceField(
        label='Category',
        required=False,
        choices=[('', 'Any')] + Material.CATEGORY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    eco_friendly = forms.ChoiceField(
        label='Eco-Friendly',
        required=False,
        choices=[('', 'Any')] + Material.ECO_FRIENDLY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    # Application Filters (Optional)
    target_component = forms.ChoiceField(
        label='Target Component',
        required=False,
        choices=[
            ('', 'Any Component'),
            ('upper', 'Upper'),
            ('lining', 'Lining'),
            ('sole', 'Sole'),
            ('insole', 'Insole'),
            ('midsole', 'Midsole'),
            ('heel', 'Heel'),
            ('toe_cap', 'Toe Cap'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    footwear_type = forms.ChoiceField(
        label='Footwear Type',
        required=False,
        choices=[
            ('', 'Any Type'),
            ('formal', 'Formal'),
            ('casual', 'Casual'),
            ('athletic', 'Athletic'),
            ('boots', 'Boots'),
            ('safety', 'Safety'),
            ('sandal', 'Sandal'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    def get_search_properties(self):
        """
        Extract cleaned properties for search
        Returns dict with only non-empty values
        """
        if not self.is_valid():
            return {}
        
        properties = {}
        
        # Numeric properties
        numeric_fields = [
            'tensile_strength', 'elongation', 'tear_strength', 'flex_cycles',
            'thickness', 'density', 'durability_rating'
        ]
        
        for field in numeric_fields:
            value = self.cleaned_data.get(field)
            if value is not None:
                properties[field] = float(value)
        
        # Qualitative properties
        qualitative_fields = [
            'breathability', 'water_resistance', 'flexibility',
            'sustainability_rating', 'category', 'eco_friendly'
        ]
        
        for field in qualitative_fields:
            value = self.cleaned_data.get(field)
            if value:
                properties[field] = value
        
        # Context fields
        for field in ['target_component', 'footwear_type']:
            value = self.cleaned_data.get(field)
            if value:
                properties[field] = value
        
        return properties