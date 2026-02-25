"""Platform-specific serial port utilities."""

import sys
import platform

# Detect platform
if sys.platform.startswith('win'):
    from .windows import WindowsSerialPlatform as SerialPlatform
    PLATFORM_NAME = 'Windows'
elif sys.platform.startswith('linux'):
    from .linux import LinuxSerialPlatform as SerialPlatform
    PLATFORM_NAME = 'Linux'
else:
    raise RuntimeError(f"Unsupported platform: {sys.platform}")

__all__ = ['SerialPlatform', 'PLATFORM_NAME', 'get_platform_info']


def get_platform_info() -> dict:
    """
    Get platform information.
    
    Returns:
        Dictionary with platform details
    """
    return {
        'system': platform.system(),
        'release': platform.release(),
        'version': platform.version(),
        'machine': platform.machine(),
        'processor': platform.processor(),
        'python_version': platform.python_version(),
        'platform_name': PLATFORM_NAME
    }
