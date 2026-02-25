"""
TMTC-Application: Main application integrating all TM/TC packages

Provides:
- YAML-based configuration
- Automatic component initialization and wiring
- REST API mode with Swagger UI
- Console mode for testing
"""

__version__ = "0.1.0"

from .application import TMTCApplication
from .config import load_config

__all__ = ['TMTCApplication', 'load_config', '__version__']
