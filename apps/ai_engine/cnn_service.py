"""
CNN Prediction Service
Location: apps/ai_engine/cnn_service.py

Safe wrapper for CNN predictions with error handling
"""

import logging
from typing import Dict, Optional, Any
from django.apps import apps
from django.core.files.uploadedfile import UploadedFile


logger = logging.getLogger(__name__)


class CNNPredictionService:
    """
    Service class for CNN predictions
    Handles model loading, prediction, and error cases safely
    """
    
    @staticmethod
    def is_model_loaded() -> bool:
        """
        Check if CNN model is loaded and ready
        
        Returns:
            bool: True if model is loaded
        """
        try:
            config = apps.get_app_config('ai_engine')
            return config.cnn_loaded
        except Exception:
            return False
    
    @staticmethod
    def get_model_error() -> Optional[str]:
        """
        Get error message if model failed to load
        
        Returns:
            str or None: Error message if model failed to load
        """
        try:
            config = apps.get_app_config('ai_engine')
            return config.cnn_error
        except Exception:
            return "Could not access app config"
    
    @staticmethod
    def get_predictor():
        """
        Get loaded CNN predictor instance
        
        Returns:
            MaterialCNNPredictor or None: Predictor if loaded
        
        Raises:
            RuntimeError: If model is not loaded
        """
        try:
            config = apps.get_app_config('ai_engine')
            
            if not config.cnn_loaded:
                error_msg = config.cnn_error or "Model not loaded"
                raise RuntimeError(f"CNN model not available: {error_msg}")
            
            return config.cnn_predictor
            
        except LookupError:
            raise RuntimeError("AI Engine app not found")
    
    @staticmethod
    def predict(
        image_input: Any,
        top_k: int = 5,
        use_tta: bool = False
    ) -> Dict:
        """
        Make CNN prediction on image
        
        Args:
            image_input: Image (UploadedFile, path, PIL Image, or bytes)
            top_k: Number of top predictions to return
            use_tta: Whether to use Test-Time Augmentation
        
        Returns:
            dict: Prediction results
            {
                'success': bool,
                'top_prediction': {
                    'class_name': str,
                    'confidence': float,
                    'probability': float
                },
                'top_k_predictions': [...],
                'error': str (if success=False)
            }
        """
        try:
            # Get predictor
            predictor = CNNPredictionService.get_predictor()
            
            # Validate input
            if image_input is None:
                return {
                    'success': False,
                    'error': 'No image provided'
                }
            
            # For UploadedFile, ensure it's been read
            if isinstance(image_input, UploadedFile):
                # Reset file pointer to start
                image_input.seek(0)
            
            # Make prediction
            if use_tta:
                result = predictor.predict_with_tta(
                    image_input,
                    top_k=top_k,
                    n_augmentations=5
                )
            else:
                result = predictor.predict(
                    image_input,
                    top_k=top_k,
                    return_probabilities=False
                )
            
            # Add success flag
            result['success'] = True
            
            logger.info(
                f"CNN prediction: {result['top_prediction']['class_name']} "
                f"({result['top_prediction']['confidence']:.2f}%)"
            )
            
            return result
            
        except RuntimeError as e:
            logger.error(f"CNN model not available: {e}")
            return {
                'success': False,
                'error': str(e),
                'model_available': False
            }
            
        except Exception as e:
            logger.error(f"Error during CNN prediction: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                'success': False,
                'error': f'Prediction error: {str(e)}',
                'model_available': True
            }
    
    @staticmethod
    def validate_image(image_file: UploadedFile) -> Dict:
        """
        Validate uploaded image before prediction
        
        Args:
            image_file: Django UploadedFile
        
        Returns:
            dict: Validation result
            {
                'valid': bool,
                'error': str (if invalid),
                'size_mb': float,
                'content_type': str
            }
        """
        try:
            # Check if file exists
            if not image_file:
                return {
                    'valid': False,
                    'error': 'No image file provided'
                }
            
            # Check content type
            content_type = image_file.content_type
            allowed_types = [
                'image/jpeg',
                'image/jpg',
                'image/png',
                'image/webp'
            ]
            
            if content_type not in allowed_types:
                return {
                    'valid': False,
                    'error': f'Invalid file type: {content_type}. '
                            f'Allowed: JPG, PNG, WEBP',
                    'content_type': content_type
                }
            
            # Check file size (max 10MB)
            max_size_mb = 10
            size_mb = image_file.size / (1024 * 1024)
            
            if size_mb > max_size_mb:
                return {
                    'valid': False,
                    'error': f'File too large: {size_mb:.1f}MB. '
                            f'Maximum: {max_size_mb}MB',
                    'size_mb': size_mb,
                    'content_type': content_type
                }
            
            # Try to open and validate as image
            try:
                from PIL import Image
                from io import BytesIO
                
                # Read and validate
                image_file.seek(0)
                img = Image.open(BytesIO(image_file.read()))
                img.verify()
                
                # Reset file pointer
                image_file.seek(0)
                
                # Check dimensions
                width, height = img.size
                
                if width < 224 or height < 224:
                    return {
                        'valid': False,
                        'error': f'Image too small: {width}x{height}. '
                                f'Minimum: 224x224',
                        'size_mb': size_mb,
                        'content_type': content_type
                    }
                
            except Exception as e:
                return {
                    'valid': False,
                    'error': f'Invalid or corrupted image: {str(e)}',
                    'size_mb': size_mb,
                    'content_type': content_type
                }
            
            # All checks passed
            return {
                'valid': True,
                'size_mb': size_mb,
                'content_type': content_type,
                'dimensions': f'{width}x{height}'
            }
            
        except Exception as e:
            return {
                'valid': False,
                'error': f'Validation error: {str(e)}'
            }
    
    @staticmethod
    def get_model_info() -> Dict:
        """
        Get information about loaded model
        
        Returns:
            dict: Model information
        """
        try:
            predictor = CNNPredictionService.get_predictor()
            return predictor.get_model_info()
        except Exception as e:
            return {
                'error': str(e),
                'model_loaded': False
            }


# Convenience functions for direct use

def predict_material_from_image(
    image_input: Any,
    top_k: int = 5,
    use_tta: bool = False
) -> Dict:
    """
    Convenience function for material prediction
    
    Args:
        image_input: Image (UploadedFile, path, PIL Image, or bytes)
        top_k: Number of top predictions
        use_tta: Use Test-Time Augmentation
    
    Returns:
        dict: Prediction results
    """
    return CNNPredictionService.predict(image_input, top_k, use_tta)


def is_cnn_available() -> bool:
    """
    Check if CNN model is available
    
    Returns:
        bool: True if model is loaded
    """
    return CNNPredictionService.is_model_loaded()


def validate_image_file(image_file: UploadedFile) -> Dict:
    """
    Validate uploaded image
    
    Args:
        image_file: Django UploadedFile
    
    Returns:
        dict: Validation result
    """
    return CNNPredictionService.validate_image(image_file)