"""
Hybrid Material Matching System
Location: apps/ai_engine/hybrid_predictor.py

Combines CNN image predictions with property-based ORM matching
Uses deterministic, explainable scoring (no black-box ML)
"""

import logging
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
import numpy as np

from apps.materials.models import Material
from .cnn_service import predict_material_from_image, is_cnn_available
from .property_matcher import PropertyMatcher

logger = logging.getLogger(__name__)


class HybridMaterialPredictor:
    """
    Combines CNN image-based prediction with property-based ORM matching
    
    Scoring Strategy:
    ----------------
    1. Get CNN predictions (confidence scores for each class)
    2. Get property matches (similarity scores from ORM)
    3. Combine scores using weighted formula
    4. Re-rank materials based on hybrid score
    
    Score Formula:
    -------------
    Hybrid Score = (α × CNN_Score) + (β × Property_Score) + (γ × Agreement_Bonus)
    
    Where:
    - α (image_weight): Weight for CNN prediction (default: 0.6)
    - β (property_weight): Weight for property matching (default: 0.4)
    - γ (agreement_bonus): Bonus when both methods agree (default: 0.1)
    - CNN_Score: Confidence from CNN (0-100)
    - Property_Score: Similarity from property matching (0-100)
    - Agreement_Bonus: Applied when both rank material in top 5
    """
    
    def __init__(
        self,
        image_weight: float = 0.6,
        property_weight: float = 0.4,
        agreement_bonus: float = 0.1,
        use_tta: bool = False
    ):
        """
        Initialize hybrid predictor
        
        Args:
            image_weight: Weight for CNN predictions (0-1)
            property_weight: Weight for property matching (0-1)
            agreement_bonus: Bonus for agreement between methods (0-1)
            use_tta: Use Test-Time Augmentation for CNN
        """
        self.image_weight = image_weight
        self.property_weight = property_weight
        self.agreement_bonus = agreement_bonus
        self.use_tta = use_tta
        
        # Normalize weights to sum to 1.0
        total_weight = image_weight + property_weight
        self.normalized_image_weight = image_weight / total_weight
        self.normalized_property_weight = property_weight / total_weight
        
        logger.info(
            f"HybridPredictor initialized: "
            f"image={self.normalized_image_weight:.2f}, "
            f"property={self.normalized_property_weight:.2f}, "
            f"agreement_bonus={self.agreement_bonus:.2f}"
        )
    
    def predict(
        self,
        image_input,
        properties: Dict,
        target_component: Optional[str] = None,
        footwear_type: Optional[str] = None,
        top_k: int = 10
    ) -> Dict:
        """
        Hybrid prediction combining image and properties
        
        Args:
            image_input: Image (UploadedFile, path, PIL Image, or bytes)
            properties: Dict of material properties
            target_component: Optional component filter
            footwear_type: Optional footwear type filter
            top_k: Number of results to return
        
        Returns:
            dict: Hybrid prediction results with scores and explanations
        """
        logger.info("Starting hybrid prediction...")
        
        # === STEP 1: Get CNN predictions ===
        cnn_available = is_cnn_available()
        
        if cnn_available:
            cnn_results = predict_material_from_image(
                image_input,
                top_k=top_k,
                use_tta=self.use_tta
            )
            
            if not cnn_results['success']:
                logger.warning(f"CNN prediction failed: {cnn_results.get('error')}")
                cnn_results = None
        else:
            logger.warning("CNN not available, using property matching only")
            cnn_results = None
        
        # === STEP 2: Get property-based matches ===
        property_results = None
        
        if properties:
            try:
                matcher = PropertyMatcher()
                property_results = matcher.search(
                    properties=properties,
                    target_component=target_component,
                    footwear_type=footwear_type,
                    max_results=top_k
                )
                logger.info(f"Property matching found {len(property_results)} results")
            except Exception as e:
                logger.error(f"Property matching failed: {e}")
                property_results = None
        
        # === STEP 3: Combine results ===
        if cnn_results and property_results:
            # Both available - hybrid scoring
            hybrid_results = self._combine_predictions(
                cnn_results,
                property_results,
                top_k
            )
            prediction_type = 'hybrid'
            
        elif cnn_results:
            # Only CNN available
            hybrid_results = self._format_cnn_only(cnn_results, top_k)
            prediction_type = 'image_only'
            
        elif property_results:
            # Only properties available
            hybrid_results = self._format_property_only(property_results, top_k)
            prediction_type = 'property_only'
            
        else:
            # Nothing available
            logger.error("Neither CNN nor property matching available")
            return {
                'success': False,
                'error': 'No prediction methods available',
                'prediction_type': 'none'
            }
        
        # === STEP 4: Build response ===
        response = {
            'success': True,
            'prediction_type': prediction_type,
            'top_prediction': hybrid_results[0] if hybrid_results else None,
            'top_k_predictions': hybrid_results[:top_k],
            'scoring_explanation': self._get_scoring_explanation(prediction_type),
            'weights': {
                'image_weight': self.normalized_image_weight,
                'property_weight': self.normalized_property_weight,
                'agreement_bonus': self.agreement_bonus
            }
        }
        
        logger.info(
            f"Hybrid prediction complete: {prediction_type}, "
            f"top match = {response['top_prediction']['material_name'] if response['top_prediction'] else 'None'}"
        )
        
        return response
    
    def _combine_predictions(
        self,
        cnn_results: Dict,
        property_results: List[Dict],
        top_k: int
    ) -> List[Dict]:
        """
        Combine CNN and property predictions using hybrid scoring
        
        Args:
            cnn_results: CNN prediction results
            property_results: Property matching results
            top_k: Number of results to return
        
        Returns:
            List of hybrid scored results
        """
        logger.info("Combining CNN and property predictions...")
        
        # Create lookup for CNN scores by class name
        cnn_scores = {}
        for pred in cnn_results['top_k_predictions']:
            cnn_scores[pred['class_name']] = pred['confidence']
        
        # Create lookup for property scores by material ID
        property_scores = {}
        for result in property_results:
            material_id = result['material_id']
            property_scores[material_id] = result['match_percentage']
        
        # Get all unique materials from both sources
        all_materials = {}
        
        # Add from CNN results
        for pred in cnn_results['top_k_predictions']:
            class_name = pred['class_name']
            # Find material in database
            material = self._find_material_by_class_name(class_name)
            if material:
                all_materials[material.material_id] = material
        
        # Add from property results
        for result in property_results:
            material = result['material']
            if material:
                all_materials[material.material_id] = material
        
        # Calculate hybrid scores for each material
        hybrid_results = []
        
        for material_id, material in all_materials.items():
            # Get CNN score
            cnn_score = self._get_cnn_score_for_material(material, cnn_scores)
            
            # Get property score
            property_score = property_scores.get(material_id, 0)
            
            # Calculate base hybrid score
            hybrid_score = (
                self.normalized_image_weight * cnn_score +
                self.normalized_property_weight * property_score
            )
            
            # Calculate agreement bonus
            cnn_in_top5 = cnn_score > 0  # CNN had this material
            property_in_top5 = property_score > 0  # Property matching had this
            
            if cnn_in_top5 and property_in_top5:
                agreement = self.agreement_bonus * min(cnn_score, property_score)
                hybrid_score += agreement
            else:
                agreement = 0
            
            # Build result
            hybrid_results.append({
                'material': material,
                'material_id': material.material_id,
                'material_name': material.material_name,
                'category': material.category,
                'hybrid_score': round(hybrid_score, 2),
                'cnn_score': round(cnn_score, 2),
                'property_score': round(property_score, 2),
                'agreement_bonus': round(agreement, 2),
                'score_breakdown': {
                    'cnn_contribution': round(self.normalized_image_weight * cnn_score, 2),
                    'property_contribution': round(self.normalized_property_weight * property_score, 2),
                    'agreement_bonus': round(agreement, 2),
                    'total': round(hybrid_score, 2)
                },
                'confidence': round(hybrid_score, 2)  # Alias for compatibility
            })
        
        # Sort by hybrid score (descending)
        hybrid_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        logger.info(f"Combined {len(hybrid_results)} unique materials")
        
        return hybrid_results
    
    def _find_material_by_class_name(self, class_name: str) -> Optional[Material]:
        """
        Find Material object matching CNN class name
        
        Args:
            class_name: CNN predicted class
        
        Returns:
            Material or None
        """
        # Manual mapping for special cases
        CLASS_TO_MATERIAL_MAP = {
            'Full-Grain': 'Full-Grain Leather',
            'Top-Grain': 'Top-Grain Leather',
            'Cotton_Lining': 'Cotton Lining',
            'Eva_Foam': 'EVA Foam',
            'Neppa': 'Nappa Leather',
            'Pigski': 'Pig Skin',
            'ballistic_nylon': 'Ballistic Nylon',
            'Organic_catton': 'Organic Cotton',
        }
        
        # Try mapped name
        mapped_name = CLASS_TO_MATERIAL_MAP.get(class_name, class_name)
        
        # Try exact match
        material = Material.objects.filter(material_name__iexact=mapped_name).first()
        
        if material:
            return material
        
        # Try contains match
        search_name = class_name.replace('_', ' ').replace('-', ' ')
        material = Material.objects.filter(
            material_name__icontains=search_name
        ).first()
        
        return material
    
    def _get_cnn_score_for_material(
        self,
        material: Material,
        cnn_scores: Dict[str, float]
    ) -> float:
        """
        Get CNN confidence score for a material
        
        Args:
            material: Material instance
            cnn_scores: Dict mapping class names to confidence scores
        
        Returns:
            float: Confidence score (0-100)
        """
        # Try to find score by matching material name to CNN class names
        material_name = material.material_name.lower()
        
        for class_name, score in cnn_scores.items():
            class_name_clean = class_name.lower().replace('_', ' ').replace('-', ' ')
            material_name_clean = material_name.replace('-', ' ')
            
            # Check if class name is in material name or vice versa
            if (class_name_clean in material_name_clean or 
                material_name_clean in class_name_clean):
                return score
        
        return 0  # Not found in CNN predictions
    
    def _format_cnn_only(self, cnn_results: Dict, top_k: int) -> List[Dict]:
        """
        Format CNN-only results
        
        Args:
            cnn_results: CNN prediction results
            top_k: Number of results
        
        Returns:
            List of formatted results
        """
        results = []
        
        for pred in cnn_results['top_k_predictions'][:top_k]:
            material = self._find_material_by_class_name(pred['class_name'])
            
            results.append({
                'material': material,
                'material_id': material.material_id if material else None,
                'material_name': material.material_name if material else pred['class_name'],
                'category': material.category if material else 'Unknown',
                'hybrid_score': pred['confidence'],
                'cnn_score': pred['confidence'],
                'property_score': 0,
                'agreement_bonus': 0,
                'confidence': pred['confidence'],
                'score_breakdown': {
                    'cnn_contribution': pred['confidence'],
                    'property_contribution': 0,
                    'agreement_bonus': 0,
                    'total': pred['confidence']
                }
            })
        
        return results
    
    def _format_property_only(
        self,
        property_results: List[Dict],
        top_k: int
    ) -> List[Dict]:
        """
        Format property-only results
        
        Args:
            property_results: Property matching results
            top_k: Number of results
        
        Returns:
            List of formatted results
        """
        results = []
        
        for result in property_results[:top_k]:
            material = result['material']
            
            results.append({
                'material': material,
                'material_id': material.material_id,
                'material_name': material.material_name,
                'category': material.category,
                'hybrid_score': result['match_percentage'],
                'cnn_score': 0,
                'property_score': result['match_percentage'],
                'agreement_bonus': 0,
                'confidence': result['match_percentage'],
                'score_breakdown': {
                    'cnn_contribution': 0,
                    'property_contribution': result['match_percentage'],
                    'agreement_bonus': 0,
                    'total': result['match_percentage']
                }
            })
        
        return results
    
    def _get_scoring_explanation(self, prediction_type: str) -> Dict:
        """
        Get explanation of scoring method
        
        Args:
            prediction_type: Type of prediction used
        
        Returns:
            Dict with scoring explanation
        """
        if prediction_type == 'hybrid':
            return {
                'method': 'Hybrid (Image + Properties)',
                'formula': 'Hybrid = (α × CNN) + (β × Properties) + (γ × Agreement)',
                'weights': {
                    'α (image)': f'{self.normalized_image_weight:.2f}',
                    'β (property)': f'{self.normalized_property_weight:.2f}',
                    'γ (agreement)': f'{self.agreement_bonus:.2f}'
                },
                'description': (
                    'Combines CNN image recognition with property-based matching. '
                    'Adds bonus when both methods agree on the same material.'
                )
            }
        elif prediction_type == 'image_only':
            return {
                'method': 'Image Recognition (CNN)',
                'formula': 'Score = CNN Confidence',
                'description': (
                    'Uses ResNet-50 CNN trained on material images. '
                    'Confidence represents similarity to training images.'
                )
            }
        elif prediction_type == 'property_only':
            return {
                'method': 'Property Matching (ORM)',
                'formula': 'Score = Σ(weighted_property_similarities)',
                'description': (
                    'Matches based on physical/mechanical properties. '
                    'Uses weighted similarity scoring with tolerance ranges.'
                )
            }
        else:
            return {
                'method': 'Unknown',
                'formula': 'N/A',
                'description': 'No prediction method available'
            }


# Convenience function for direct use
def hybrid_predict(
    image_input,
    properties: Dict,
    target_component: Optional[str] = None,
    footwear_type: Optional[str] = None,
    image_weight: float = 0.6,
    property_weight: float = 0.4,
    agreement_bonus: float = 0.1,
    top_k: int = 10,
    use_tta: bool = False
) -> Dict:
    """
    Convenience function for hybrid prediction
    
    Args:
        image_input: Image (UploadedFile, path, PIL Image, bytes)
        properties: Dict of material properties
        target_component: Optional component filter
        footwear_type: Optional footwear type filter
        image_weight: Weight for CNN predictions (0-1)
        property_weight: Weight for property matching (0-1)
        agreement_bonus: Bonus for agreement (0-1)
        top_k: Number of results to return
        use_tta: Use Test-Time Augmentation
    
    Returns:
        Dict with hybrid prediction results
    """
    predictor = HybridMaterialPredictor(
        image_weight=image_weight,
        property_weight=property_weight,
        agreement_bonus=agreement_bonus,
        use_tta=use_tta
    )
    
    return predictor.predict(
        image_input=image_input,
        properties=properties,
        target_component=target_component,
        footwear_type=footwear_type,
        top_k=top_k
    )