"""
AI Engine Views - Complete Implementation
Location: apps/ai_engine/views.py

Handles:
- Image-based material identification (CNN)
- Property-based material search
- Hybrid search (image + properties)
- Search history tracking
- Material detail views
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.core.files.storage import default_storage
from django.conf import settings
from django.http import JsonResponse
from django.db import transaction
from django.utils import timezone
from pathlib import Path
from datetime import datetime
import logging
import json
import time

# Forms
from .forms import ImageUploadForm, PropertySearchForm

# AI Engine modules
from .property_matcher import PropertyMatcher
from .cnn_service import (
    predict_material_from_image,
    is_cnn_available,
    validate_image_file,
    CNNPredictionService
)

# Models
from apps.users.models import SearchHistory, FavoriteMaterial, UserProfile
from apps.materials.models import Material

logger = logging.getLogger(__name__)


# ==============================================================================
# IMAGE UPLOAD & CNN PREDICTION
# ==============================================================================

@login_required
def image_upload_view(request):
    """
    Image upload and CNN prediction view
    Renders: templates/ai_engine/image_upload.html
    """
    model_available = is_cnn_available()
    
    if request.method == 'POST':
        form = ImageUploadForm(request.POST, request.FILES)
        
        if form.is_valid():
            uploaded_image = form.cleaned_data['material_image']
            target_component = form.cleaned_data.get('target_component')
            footwear_type = form.cleaned_data.get('footwear_type')
            
            # Validate image
            validation = validate_image_file(uploaded_image)
            
            if not validation['valid']:
                messages.error(request, validation['error'])
                return render(request, 'ai_engine/image_upload.html', {
                    'form': form,
                    'page_title': 'Image-Based Material Identification',
                    'user_name': _get_user_display_name(request.user),
                    'show_results': False,
                    'model_available': model_available,
                })
            
            # Check if CNN is available
            if not model_available:
                messages.error(
                    request,
                    'CNN model is not available. Please train the model first or use property-based search.'
                )
                return render(request, 'ai_engine/image_upload.html', {
                    'form': form,
                    'page_title': 'Image-Based Material Identification',
                    'user_name': _get_user_display_name(request.user),
                    'show_results': False,
                    'model_available': model_available,
                })
            
            # Save uploaded image
            try:
                saved_image_path = _save_uploaded_image(uploaded_image, request.user)
            except Exception as e:
                logger.error(f"Error saving image: {e}")
                messages.error(request, 'Error saving image. Please try again.')
                return redirect('ai_engine:image_upload')
            
            # Predict material using CNN
            start_time = time.time()
            
            prediction = predict_material_from_image(
                uploaded_image,
                top_k=5,
                use_tta=False
            )
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            if not prediction['success']:
                error_msg = prediction.get('error', 'Unknown error')
                logger.error(f"CNN prediction failed: {error_msg}")
                messages.error(request, f'Prediction failed: {error_msg}')
                
                return render(request, 'ai_engine/image_upload.html', {
                    'form': form,
                    'page_title': 'Image-Based Material Identification',
                    'user_name': _get_user_display_name(request.user),
                    'show_results': False,
                    'model_available': model_available,
                })
            
            # Map CNN classes to database Materials
            top_match_data, top_5_results = _map_predictions_to_materials(prediction)
            
            if not top_match_data['material']:
                messages.warning(
                    request,
                    f"Material '{top_match_data['class_name']}' not found in database. "
                    "Please add this material to continue."
                )
            
            # Save to search history
            search = _save_image_search_to_history(
                user=request.user,
                image_path=saved_image_path,
                image_filename=uploaded_image.name,
                prediction=prediction,
                top_match_data=top_match_data,
                top_5_results=top_5_results,
                target_component=target_component,
                footwear_type=footwear_type,
                duration_ms=duration_ms
            )
            
            # Render results
            context = {
                'form': form,
                'page_title': 'Image Identification Results',
                'user_name': _get_user_display_name(request.user),
                'show_results': True,
                'model_available': model_available,
                'results': {
                    'top_match': top_match_data,
                    'top_5_matches': top_5_results,
                    'uploaded_image_url': settings.MEDIA_URL + saved_image_path,
                },
                'target_component': target_component,
                'footwear_type': footwear_type,
                'search_id': search.id if search else None,
            }
            
            return render(request, 'ai_engine/image_upload.html', context)
        
        else:
            messages.error(request, 'Please correct the errors below.')
    
    else:
        form = ImageUploadForm()
    
    context = {
        'form': form,
        'page_title': 'Image-Based Material Identification',
        'user_name': _get_user_display_name(request.user),
        'show_results': False,
        'model_available': model_available,
    }
    
    return render(request, 'ai_engine/image_upload.html', context)


# ==============================================================================
# PROPERTY-BASED SEARCH
# ==============================================================================

@login_required
def property_search_view(request):
    """
    Property-based search view
    Renders: templates/ai_engine/property_search.html
    """
    if request.method == 'GET':
        form = PropertySearchForm()
        
        context = {
            'form': form,
            'page_title': 'Property-Based Material Search',
            'user_name': _get_user_display_name(request.user),
        }
        
        return render(request, 'ai_engine/property_search.html', context)
    
    # POST requests are handled by property_search_api below
    return redirect('ai_engine:property_search')


@require_http_methods(['POST'])
@login_required
def property_search_api(request):
    """
    AJAX API endpoint for property search
    Returns JSON results for the frontend to display
    """
    try:
        # Parse JSON request body
        data = json.loads(request.body)
        
        # Extract search properties
        properties = {}
        
        # Numeric properties
        numeric_fields = [
            'tensile_strength', 'elongation', 'tear_strength', 'flex_cycles',
            'thickness', 'density', 'durability_rating'
        ]
        
        for field in numeric_fields:
            if field in data and data[field] is not None:
                try:
                    properties[field] = float(data[field])
                except (ValueError, TypeError):
                    pass
        
        # Qualitative properties
        qualitative_fields = [
            'breathability', 'water_resistance', 'flexibility',
            'sustainability_rating', 'category', 'eco_friendly'
        ]
        
        for field in qualitative_fields:
            if field in data and data[field]:
                properties[field] = data[field]
        
        # Extract context
        target_component = data.get('target_component')
        footwear_type = data.get('footwear_type')
        max_results = int(data.get('max_results', 20))
        
        # Validate required fields
        required_fields = ['tensile_strength', 'elongation', 'tear_strength', 'flex_cycles', 'thickness']
        missing_fields = [f for f in required_fields if f not in properties]
        
        if missing_fields:
            return JsonResponse({
                'success': False,
                'error': f'Required fields missing: {", ".join(missing_fields)}'
            }, status=400)
        
        # Perform search
        start_time = time.time()
        
        matcher = PropertyMatcher()
        results = matcher.search(
            properties=properties,
            target_component=target_component,
            footwear_type=footwear_type,
            max_results=max_results
        )
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Save to search history
        if results:
            _save_property_search_to_history(
                user=request.user,
                properties=properties,
                results=results,
                target_component=target_component,
                footwear_type=footwear_type,
                duration_ms=duration_ms
            )
        
        # Format response
        response_data = {
            'success': True,
            'total_found': len(results),
            'duration_ms': duration_ms,
            'results': results,
        }
        
        return JsonResponse(response_data)
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)
    
    except Exception as e:
        logger.error(f"Property search error: {e}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@require_http_methods(['GET'])
@login_required
def material_detail_api(request, material_id):
    """
    Get detailed material information
    Used by the modal in property search results
    """
    try:
        material = get_object_or_404(Material, material_id=material_id)
        
        data = {
            'success': True,
            'material': {
                'material_id': material.material_id,
                'material_name': material.material_name,
                'material_code': material.material_code,
                'category': material.category,
                'grade': material.grade,
                'description': material.description,
                'alternate_names': material.alternate_names,
                
                # Properties grouped
                'properties': {
                    'thickness': {
                        'min': float(material.thickness_min) if material.thickness_min else None,
                        'max': float(material.thickness_max) if material.thickness_max else None,
                        'avg': float(material.thickness_avg) if material.thickness_avg else None,
                        'unit': 'mm'
                    },
                    'tensile_strength': {
                        'min': float(material.tensile_strength_min) if material.tensile_strength_min else None,
                        'max': float(material.tensile_strength_max) if material.tensile_strength_max else None,
                        'avg': float(material.tensile_strength_avg) if material.tensile_strength_avg else None,
                        'unit': 'N/mm²'
                    },
                    'elongation': {
                        'min': material.elongation_min,
                        'max': material.elongation_max,
                        'avg': material.elongation_avg,
                        'unit': '%'
                    },
                    'tear_strength': {
                        'min': material.tear_strength_min,
                        'max': material.tear_strength_max,
                        'avg': material.tear_strength_avg,
                        'unit': 'N'
                    },
                    'flex_cycles': {
                        'min': material.flex_cycles_min,
                        'max': material.flex_cycles_max,
                        'avg': material.flex_cycles_avg,
                        'unit': 'cycles'
                    },
                    'density': {
                        'min': float(material.density_min) if material.density_min else None,
                        'max': float(material.density_max) if material.density_max else None,
                        'avg': float(material.density_avg) if material.density_avg else None,
                        'unit': 'g/cm³'
                    },
                },
                
                'qualitative_properties': {
                    'breathability': material.breathability,
                    'water_resistance': material.water_resistance,
                    'flexibility': material.flexibility,
                    'sustainability_rating': material.sustainability_rating,
                    'eco_friendly': material.eco_friendly,
                },
                
                'ratings': {
                    'hand_feel_rating': float(material.hand_feel_rating) if material.hand_feel_rating else None,
                    'durability_rating': float(material.durability_rating) if material.durability_rating else None,
                    'finish_quality_rating': float(material.finish_quality_rating) if material.finish_quality_rating else None,
                    'overall_rating': float(material.overall_rating) if material.overall_rating else None,
                },
                
                'reference_source': material.reference_source,
                'reference_url': material.reference_url,
            }
        }
        
        return JsonResponse(data)
    
    except Material.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Material not found'
        }, status=404)
    
    except Exception as e:
        logger.error(f"Material detail error: {e}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ==============================================================================
# FAVORITES
# ==============================================================================

@require_http_methods(['POST'])
@login_required
def save_to_favorites(request, material_id):
    """
    Save material to user's favorites
    """
    try:
        material = get_object_or_404(Material, material_id=material_id)
        
        favorite, created = FavoriteMaterial.objects.get_or_create(
            user=request.user,
            material=material,
            defaults={'notes': request.POST.get('notes', '')}
        )
        
        if created:
            return JsonResponse({
                'success': True,
                'message': f'{material.material_name} added to favorites!'
            })
        else:
            return JsonResponse({
                'success': True,
                'message': f'{material.material_name} is already in your favorites.'
            })
    
    except Exception as e:
        logger.error(f"Save to favorites error: {e}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ==============================================================================
# MODEL STATUS & DEBUG
# ==============================================================================

@require_http_methods(['GET'])
def model_status_view(request):
    """
    View to check CNN model status - useful for debugging
    """
    model_available = is_cnn_available()
    
    if model_available:
        model_info = CNNPredictionService.get_model_info()
        
        context = {
            'model_available': True,
            'model_info': model_info,
        }
    else:
        error = CNNPredictionService.get_model_error()
        
        context = {
            'model_available': False,
            'error': error,
        }
    
    return render(request, 'ai_engine/model_status.html', context)


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def _save_uploaded_image(uploaded_file, user):
    """Save uploaded image to storage"""
    base_dir = 'material_images/user_uploads'
    date_path = datetime.now().strftime('%Y/%m/%d')
    upload_dir = f'{base_dir}/{date_path}'
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    file_extension = Path(uploaded_file.name).suffix
    
    if user.is_authenticated:
        filename = f"{user.username}_{timestamp}{file_extension}"
    else:
        filename = f"guest_{timestamp}{file_extension}"
    
    file_path = f'{upload_dir}/{filename}'
    saved_path = default_storage.save(file_path, uploaded_file)
    
    logger.info(f"Image saved: {saved_path}")
    
    return saved_path


def _map_predictions_to_materials(prediction):
    """Map CNN predictions to database Material objects"""
    top_pred = prediction['top_prediction']
    class_name = top_pred['class_name']
    
    # Try to find material in database
    material = _find_material_by_class_name(class_name)
    
    # Build top match data
    top_match_data = {
        'class_name': class_name,
        'material_name': material.material_name if material else class_name,
        'confidence': top_pred['confidence'],
        'probability': top_pred['probability'],
        'material': material,
        'material_id': material.material_id if material else None,
        'category': material.category if material else 'Unknown',
    }
    
    # Build top 5 results
    top_5_results = []
    for pred in prediction['top_k_predictions']:
        pred_class = pred['class_name']
        pred_material = _find_material_by_class_name(pred_class)
        
        top_5_results.append({
            'class_name': pred_class,
            'material_name': pred_material.material_name if pred_material else pred_class,
            'confidence': pred['confidence'],
            'probability': pred['probability'],
            'material': pred_material,
            'material_id': pred_material.material_id if pred_material else None,
            'category': pred_material.category if pred_material else 'Unknown',
        })
    
    return top_match_data, top_5_results


def _find_material_by_class_name(class_name):
    """Find Material object matching CNN class name"""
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
    
    # Try mapped name first
    mapped_name = CLASS_TO_MATERIAL_MAP.get(class_name, class_name)
    
    # Try exact match
    material = Material.objects.filter(material_name__iexact=mapped_name).first()
    
    if material:
        return material
    
    # Try contains match (case-insensitive)
    search_name = class_name.replace('_', ' ').replace('-', ' ')
    material = Material.objects.filter(
        material_name__icontains=search_name
    ).first()
    
    return material


@transaction.atomic
def _save_image_search_to_history(
    user,
    image_path,
    image_filename,
    prediction,
    top_match_data,
    top_5_results,
    target_component=None,
    footwear_type=None,
    duration_ms=None
):
    """Save image search to history"""
    try:
        # Create search history
        search = SearchHistory.objects.create(
            user=user,
            search_type='image',
            uploaded_image=image_path,
            image_filename=image_filename,
            identified_material=top_match_data['material'],
            confidence_score=top_match_data['confidence'],
            top_matches=[
                {
                    'class_name': r['class_name'],
                    'material_name': r['material_name'],
                    'material_id': r['material_id'],
                    'confidence': r['confidence'],
                    'category': r['category'],
                }
                for r in top_5_results
            ],
            target_component=target_component,
            footwear_type=footwear_type,
            search_duration_ms=duration_ms,
        )
        
        # Update user profile stats
        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.increment_search_count('image')
        
        logger.info(f"Image search saved to history: {search.id}")
        
        return search
        
    except Exception as e:
        logger.error(f"Error saving search history: {e}", exc_info=True)
        return None


@transaction.atomic
def _save_property_search_to_history(
    user,
    properties,
    results,
    target_component=None,
    footwear_type=None,
    duration_ms=None
):
    """Save property search to history"""
    try:
        if not results:
            return None
        
        top_result = results[0]
        
        # Get material object
        material = Material.objects.filter(
            material_id=top_result['material_id']
        ).first()
        
        # Create search history
        search = SearchHistory.objects.create(
            user=user,
            search_type='property',
            input_properties=properties,
            identified_material=material,
            confidence_score=top_result['match_percentage'],
            top_matches=[
                {
                    'material_id': r['material_id'],
                    'material_name': r['material_name'],
                    'category': r['category'],
                    'match_score': r['match_percentage'],
                }
                for r in results[:5]
            ],
            target_component=target_component,
            footwear_type=footwear_type,
            search_duration_ms=duration_ms,
        )
        
        # Update user profile stats
        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.increment_search_count('property')
        
        logger.info(f"Property search saved to history: {search.id}")
        
        return search
        
    except Exception as e:
        logger.error(f"Error saving property search history: {e}", exc_info=True)
        return None


def _get_user_display_name(user):
    """Get display name for user"""
    if user.is_authenticated:
        return user.get_full_name() or user.username
    return 'Guest'