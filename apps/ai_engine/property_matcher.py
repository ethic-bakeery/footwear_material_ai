"""
Property-Based Material Search Engine
Location: apps/ai_engine/property_matcher.py

Matches materials based on physical and mechanical properties
using Django ORM queries with intelligent ranking
"""

from django.db.models import QuerySet, Q
from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any
import logging
from dataclasses import dataclass
from django.core.serializers import serialize

from apps.materials.models import Material

logger = logging.getLogger(__name__)


@dataclass
class MatchResult:
    """Data class for match results"""
    material: Material
    match_score: float
    match_percentage: float
    score_breakdown: Dict
    matched_properties: int
    total_properties: int
    property_comparisons: Dict


class PropertyMatcher:
    """
    Property-based material matching using weighted scoring
    Fetches real data from database and performs mathematical matching
    """
    
    # Property importance weights (higher = more important)
    PROPERTY_WEIGHTS = {
        # Mechanical properties (most critical for performance)
        'tensile_strength': 0.30,
        'tear_strength': 0.25,
        'elongation': 0.15,
        'flex_cycles': 0.10,
        
        # Physical properties
        'thickness': 0.10,
        'density': 0.05,
        
        # Qualitative properties
        'breathability': 0.03,
        'water_resistance': 0.02,
        'flexibility': 0.02,
        'sustainability_rating': 0.03,
    }
    
    # Tolerance ranges for numeric properties (percentage)
    TOLERANCE_RANGES = {
        'tensile_strength': 20,  # ±20%
        'tear_strength': 20,
        'elongation': 30,
        'flex_cycles': 25,
        'thickness': 15,
        'density': 10,
        'force': 20,
        'durability_rating': 15,
    }
    
    # Qualitative property rankings (for scoring)
    QUALITATIVE_RANKS = {
        'breathability': {
            'Very Low': 1, 'Low': 2, 'Medium': 3, 'High': 4, 'Very High': 5,
        },
        'water_resistance': {
            'Very Low': 1, 'Low': 2, 'Medium': 3, 'High': 4, 'Very High': 5,
        },
        'flexibility': {
            'Very Stiff': 1, 'Stiff': 2, 'Medium': 3, 'Soft': 4, 'Very Soft': 5,
        },
        'sustainability_rating': {
            'Very Low': 1, 'Low': 2, 'Medium': 3, 'High': 4, 'Very High': 5,
        }
    }
    
    # Field mappings for database columns
    FIELD_MAPPINGS = {
        'tensile_strength': 'tensile_strength_avg',
        'tear_strength': 'tear_strength_avg',
        'elongation': 'elongation_avg',
        'flex_cycles': 'flex_cycles_avg',
        'thickness': 'thickness_avg',
        'density': 'density_avg',
        'force': 'force_avg',
        'durability_rating': 'durability_rating',
        'breathability': 'breathability',
        'water_resistance': 'water_resistance',
        'flexibility': 'flexibility',
        'sustainability_rating': 'sustainability_rating',
        'category': 'category',
        'eco_friendly': 'eco_friendly',
    }
    
    def __init__(self):
        """Initialize the property matcher"""
        self.queryset = Material.objects.all()
    
    def search(
        self,
        properties: Dict[str, Any],
        target_component: Optional[str] = None,
        footwear_type: Optional[str] = None,
        max_results: int = 10,
        min_score_threshold: float = 30.0
    ) -> List[Dict]:
        """
        Main search function that finds and ranks materials
        
        Args:
            properties: Dict of property values to match
            target_component: Optional component filter
            footwear_type: Optional footwear type filter
            max_results: Maximum number of results
            min_score_threshold: Minimum match score to include
        
        Returns:
            List of dicts containing material and match score
        """
        logger.info(f"Starting property search with {len(properties)} properties")
        
        # Clean and validate input properties
        cleaned_properties = self._clean_properties(properties)
        
        if not cleaned_properties:
            logger.warning("No valid properties provided for search")
            return []
        
        # Build base queryset with filters
        queryset = self._apply_base_filters(cleaned_properties)
        
        # Apply component/footwear filters if provided
        if target_component or footwear_type:
            queryset = self._apply_component_filters(
                queryset, target_component, footwear_type
            )
        
        # Calculate match scores for all materials
        results = self._calculate_match_scores(queryset, cleaned_properties)
        
        # Filter by minimum score and sort
        results = [
            r for r in results 
            if r['match_score'] >= min_score_threshold
        ]
        results = sorted(results, key=lambda x: x['match_score'], reverse=True)
        
        logger.info(f"Found {len(results)} matching materials above threshold")
        
        # Prepare results with detailed comparisons
        formatted_results = self._format_results(results[:max_results])
        
        return formatted_results
    
    def _clean_properties(self, properties: Dict) -> Dict:
        """Clean and validate input properties"""
        cleaned = {}
        
        for key, value in properties.items():
            if value is None or value == '':
                continue
            
            # Handle numeric values
            if key in ['tensile_strength', 'tear_strength', 'elongation', 
                      'flex_cycles', 'thickness', 'density', 'force', 
                      'durability_rating']:
                try:
                    cleaned[key] = Decimal(str(value))
                except (ValueError, TypeError, Decimal.InvalidOperation):
                    logger.warning(f"Invalid numeric value for {key}: {value}")
                    continue
            
            # Handle qualitative values
            elif key in ['breathability', 'water_resistance', 'flexibility', 
                        'sustainability_rating', 'category', 'eco_friendly']:
                if value in self._get_valid_choices(key):
                    cleaned[key] = value
                else:
                    logger.warning(f"Invalid choice for {key}: {value}")
            
            # Handle other properties
            else:
                cleaned[key] = value
        
        return cleaned
    
    def _get_valid_choices(self, property_name: str) -> List[str]:
        """Get valid choices for qualitative properties"""
        if property_name == 'category':
            return [choice[0] for choice in Material.CATEGORY_CHOICES]
        elif property_name == 'breathability':
            return [choice[0] for choice in Material.BREATHABILITY_CHOICES]
        elif property_name == 'water_resistance':
            return [choice[0] for choice in Material.WATER_RESISTANCE_CHOICES]
        elif property_name == 'flexibility':
            return [choice[0] for choice in Material.FLEXIBILITY_CHOICES]
        elif property_name == 'sustainability_rating':
            return [choice[0] for choice in Material.SUSTAINABILITY_CHOICES]
        elif property_name == 'eco_friendly':
            return [choice[0] for choice in Material.ECO_FRIENDLY_CHOICES]
        return []
    
    def _apply_base_filters(self, properties: Dict) -> QuerySet:
        """Apply broad filters using tolerance ranges"""
        queryset = self.queryset
        
        # Apply numeric property filters with tolerance
        numeric_properties = {
            'tensile_strength': 'tensile_strength_avg',
            'tear_strength': 'tear_strength_avg',
            'elongation': 'elongation_avg',
            'flex_cycles': 'flex_cycles_avg',
            'thickness': 'thickness_avg',
            'density': 'density_avg',
            'force': 'force_avg',
            'durability_rating': 'durability_rating',
        }
        
        for prop_name, field_name in numeric_properties.items():
            if prop_name in properties:
                value = properties[prop_name]
                tolerance = self.TOLERANCE_RANGES.get(prop_name, 25)
                
                # Create a broad filter to reduce the search space
                range_percent = Decimal(str(tolerance)) / Decimal('100')
                min_val = value * (Decimal('1') - range_percent * Decimal('2'))  # Wider filter
                max_val = value * (Decimal('1') + range_percent * Decimal('2'))
                
                queryset = queryset.filter(
                    Q(**{f'{field_name}__isnull': False}) &
                    Q(**{f'{field_name}__gte': min_val, 
                        f'{field_name}__lte': max_val})
                )
        
        # Apply qualitative filters
        qualitative_properties = ['breathability', 'water_resistance', 
                                 'flexibility', 'sustainability_rating', 
                                 'category', 'eco_friendly']
        
        for prop_name in qualitative_properties:
            if prop_name in properties:
                queryset = queryset.filter(
                    Q(**{prop_name: properties[prop_name]}) |
                    Q(**{f'{prop_name}__isnull': True})
                )
        
        return queryset.distinct()
    
    def _apply_component_filters(
        self, queryset: QuerySet, target_component: str, footwear_type: str
    ) -> QuerySet:
        """Filter by component requirements"""
        try:
            from apps.core.models import ComponentRequirement
            
            requirement = ComponentRequirement.objects.filter(
                component=target_component,
                footwear_type=footwear_type
            ).first()
            
            if requirement and requirement.recommended_categories:
                categories = [
                    cat.strip() 
                    for cat in requirement.recommended_categories.split(',')
                ]
                queryset = queryset.filter(category__in=categories)
        
        except ImportError:
            logger.warning("ComponentRequirement model not available")
        except Exception as e:
            logger.error(f"Error applying component filters: {e}")
        
        return queryset
    
    def _calculate_match_scores(self, queryset: QuerySet, properties: Dict) -> List[Dict]:
        """Calculate scores for each material"""
        results = []
        
        for material in queryset:
            score_details = self._score_material(material, properties)
            
            # Only include if we have at least one matched property
            if score_details['matched_count'] > 0:
                # Create property comparisons for display
                property_comparisons = self._create_property_comparisons(
                    material, properties
                )
                
                results.append({
                    'material': material,
                    'material_id': material.material_id,
                    'material_name': material.material_name,
                    'category': material.category,
                    'match_score': score_details['total_score'],
                    'match_percentage': round(score_details['total_score'], 2),
                    'score_breakdown': score_details['breakdown'],
                    'matched_properties': score_details['matched_count'],
                    'total_properties': score_details['total_count'],
                    'property_comparisons': property_comparisons,
                })
        
        return results
    
    def _score_material(self, material: Material, properties: Dict) -> Dict:
        """Calculate detailed scoring for a single material"""
        breakdown = {}
        total_score = 0
        total_weight = 0
        matched_count = 0
        total_count = 0
        
        for prop_name, input_value in properties.items():
            if prop_name not in self.PROPERTY_WEIGHTS:
                continue
                
            total_count += 1
            
            score_result = self._score_property(material, prop_name, input_value)
            
            if score_result and score_result['score'] is not None:
                weight = self.PROPERTY_WEIGHTS.get(prop_name, 0.05)
                
                breakdown[prop_name] = {
                    'score': round(score_result['score'], 2),
                    'weight': weight,
                    'weighted_score': round(score_result['score'] * weight, 2),
                    'input_value': str(input_value),
                    'material_value': score_result['material_value'],
                    'difference': score_result.get('difference', 'N/A'),
                }
                
                total_score += score_result['score'] * weight
                total_weight += weight
                matched_count += 1
        
        if total_weight > 0:
            final_score = (total_score / total_weight) * 100
        else:
            final_score = 0
        
        return {
            'total_score': final_score,
            'breakdown': breakdown,
            'matched_count': matched_count,
            'total_count': total_count,
        }
    
    def _score_property(self, material: Material, prop_name: str, input_value: Any) -> Optional[Dict]:
        """Score a single property match"""
        field_name = self.FIELD_MAPPINGS.get(prop_name)
        if not field_name:
            return None
        
        material_value = getattr(material, field_name, None)
        
        if material_value is None:
            return None
        
        # Numeric properties
        if prop_name in ['tensile_strength', 'tear_strength', 'elongation', 
                        'flex_cycles', 'thickness', 'density', 'force', 
                        'durability_rating']:
            score, diff = self._score_numeric_property(
                material_value, input_value, prop_name
            )
            return {
                'score': score,
                'material_value': str(material_value),
                'difference': f"{diff:.1f}%" if diff is not None else 'N/A'
            }
        
        # Qualitative properties
        elif prop_name in self.QUALITATIVE_RANKS:
            score = self._score_qualitative_property(
                material_value, input_value, prop_name
            )
            return {
                'score': score,
                'material_value': material_value,
                'difference': None
            }
        
        # Exact match properties
        elif prop_name in ['category', 'eco_friendly']:
            score = 100 if material_value == input_value else 0
            return {
                'score': score,
                'material_value': material_value,
                'difference': 'Match' if score == 100 else 'No Match'
            }
        
        return None
    
    def _score_numeric_property(self, material_value: Decimal, input_value: Decimal, 
                               prop_name: str) -> Tuple[float, Optional[float]]:
        """Score numeric property based on closeness"""
        try:
            input_val = Decimal(str(input_value))
            mat_val = Decimal(str(material_value))
            
            if input_val == 0:
                return (100 if mat_val == 0 else 0), None
            
            # Calculate percentage difference
            diff_percent = abs(float((mat_val - input_val) / input_val)) * 100
            
            # Apply scoring curve based on tolerance
            tolerance = self.TOLERANCE_RANGES.get(prop_name, 25)
            
            if diff_percent <= tolerance:
                # Within tolerance: high score
                score = 100 - (diff_percent / tolerance * 30)  # Max 30% reduction
            elif diff_percent <= tolerance * 2:
                # Within 2x tolerance: medium score
                score = 70 - ((diff_percent - tolerance) / tolerance * 40)
            else:
                # Outside 2x tolerance: low score
                score = max(0, 30 - ((diff_percent - tolerance * 2) / 10))
            
            return max(0, min(100, score)), diff_percent
            
        except (ValueError, TypeError, ZeroDivisionError) as e:
            logger.error(f"Error scoring numeric property: {e}")
            return None, None
    
    def _score_qualitative_property(self, material_value: str, input_value: str, 
                                   prop_name: str) -> float:
        """Score qualitative property using ranking"""
        rank_map = self.QUALITATIVE_RANKS.get(prop_name)
        if not rank_map:
            return None
        
        input_rank = rank_map.get(input_value)
        material_rank = rank_map.get(material_value)
        
        if input_rank is None or material_rank is None:
            return None
        
        max_diff = max(rank_map.values()) - min(rank_map.values())
        if max_diff == 0:
            return 100
        
        rank_diff = abs(input_rank - material_rank)
        score = 100 - (rank_diff / max_diff * 100)
        
        return max(0, min(100, score))
    
    def _create_property_comparisons(self, material: Material, properties: Dict) -> Dict:
        """Create detailed property comparisons for display"""
        comparisons = {}
        
        for prop_name, input_value in properties.items():
            field_name = self.FIELD_MAPPINGS.get(prop_name)
            if not field_name:
                continue
            
            material_value = getattr(material, field_name, None)
            
            if material_value is not None:
                comparisons[prop_name] = {
                    'input': str(input_value),
                    'material': str(material_value),
                    'unit': self._get_property_unit(prop_name),
                }
        
        return comparisons
    
    def _get_property_unit(self, prop_name: str) -> str:
        """Get unit for property display"""
        units = {
            'tensile_strength': 'N/mm²',
            'tear_strength': 'N',
            'elongation': '%',
            'flex_cycles': 'cycles',
            'thickness': 'mm',
            'density': 'g/cm³',
            'force': 'N',
            'durability_rating': '1-10',
        }
        return units.get(prop_name, '')
    
    def _format_results(self, results: List[Dict]) -> List[Dict]:
        """Format results for API response"""
        formatted = []
        
        for result in results:
            material = result['material']
            
            formatted.append({
                'material_id': material.material_id,
                'material_name': material.material_name,
                'category': material.category,
                'match_percentage': result['match_percentage'],
                'match_score': result['match_score'],
                'score_breakdown': result['score_breakdown'],
                'matched_properties': result['matched_properties'],
                'total_properties': result['total_properties'],
                'property_comparisons': result['property_comparisons'],
                'material_details': {
                    'thickness': material.thickness_avg,
                    'thickness_range': material.get_thickness_range_display(),
                    'tensile_strength': material.tensile_strength_avg,
                    'tear_strength': material.tear_strength_avg,
                    'elongation': material.elongation_avg,
                    'flex_cycles': material.flex_cycles_avg,
                    'density': material.density_avg,
                    'breathability': material.breathability,
                    'water_resistance': material.water_resistance,
                    'flexibility': material.flexibility,
                    'sustainability_rating': material.sustainability_rating,
                    'eco_friendly': material.eco_friendly,
                    'reference_source': material.reference_source,
                }
            })
        
        return formatted


# Utility function for easy access
def find_matching_materials(properties: Dict, **kwargs) -> List[Dict]:
    """
    Convenience function to find matching materials
    
    Example:
        properties = {
            'tensile_strength': 5.2,
            'thickness': 1.5,
            'breathability': 'High'
        }
        results = find_matching_materials(properties, max_results=5)
    """
    matcher = PropertyMatcher()
    return matcher.search(properties, **kwargs)