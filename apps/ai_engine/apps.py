"""
AI Engine App Configuration
Location: apps/ai_engine/apps.py

Loads CNN model once when Django starts
"""

from django.apps import AppConfig
import logging
import os

logger = logging.getLogger(__name__)


class AiEngineConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ai_engine'
    verbose_name = 'AI Engine'
    
    # Class variable to store loaded predictor
    cnn_predictor = None
    cnn_loaded = False
    cnn_error = None
    
    def ready(self):
        """
        Called when Django starts
        Load CNN model here (happens once)
        """
        # Only load in main process (not in runserver reloader)
        import os
        if os.environ.get('RUN_MAIN') != 'true':
            return
        
        logger.info("=" * 80)
        logger.info("Initializing AI Engine...")
        logger.info("=" * 80)
        
        # Load CNN model
        self._load_cnn_model()
    
    def _load_cnn_model(self):
        """
        Load CNN model with error handling
        """
        try:
            from ml_models.model_utils import get_predictor
            
            logger.info("Loading CNN model...")
            
            # Load model
            AiEngineConfig.cnn_predictor = get_predictor()
            AiEngineConfig.cnn_loaded = True
            
            # Get model info
            info = AiEngineConfig.cnn_predictor.get_model_info()
            
            logger.info("✓ CNN model loaded successfully")
            logger.info(f"  Architecture: {info.get('model_architecture', 'Unknown')}")
            logger.info(f"  Classes: {info.get('num_classes', 'Unknown')}")
            
            performance = info.get('performance', {})
            if performance:
                best_acc = performance.get('best_val_accuracy')
                if best_acc:
                    logger.info(f"  Best validation accuracy: {best_acc:.4f}")
            
            logger.info("=" * 80)
            
        except FileNotFoundError as e:
            AiEngineConfig.cnn_loaded = False
            AiEngineConfig.cnn_error = str(e)
            logger.warning("⚠ CNN model not found - Image prediction disabled")
            logger.warning(f"  Error: {e}")
            logger.warning("  Please train the model: python ml_models/train_cnn.py")
            logger.warning("=" * 80)
            
        except ImportError as e:
            AiEngineConfig.cnn_loaded = False
            AiEngineConfig.cnn_error = f"Import error: {e}"
            logger.warning("⚠ Could not import model utilities")
            logger.warning(f"  Error: {e}")
            logger.warning("=" * 80)
            
        except Exception as e:
            AiEngineConfig.cnn_loaded = False
            AiEngineConfig.cnn_error = str(e)
            logger.error("✗ Error loading CNN model")
            logger.error(f"  Error: {e}")
            logger.error("=" * 80)
            import traceback
            traceback.print_exc()