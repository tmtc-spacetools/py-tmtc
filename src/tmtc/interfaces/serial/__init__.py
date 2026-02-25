"""
Serial-Interface: Cross-platform serial communication library

Provides high-level interface for serial port communication with:
- Cross-platform support (Windows 10/11, Linux/Ubuntu)
- High-speed buffering (10+ Mbit/s)
- Async/threaded reading
- Automatic reconnection
- Comprehensive error handling
- Connection management
"""

__version__ = "0.1.0"

from .config import (
    SerialConfig,
    BaudRate,
    Parity,
    StopBits,
    ByteSize,
    FlowControl,
    BufferOverflowStrategy,
    ReconnectStrategy
)
from .handler import SerialHandler, ConnectionState
from .buffer import RingBuffer
from .platform import SerialPlatform, PLATFORM_NAME, get_platform_info

__all__ = [
    # Version
    '__version__',
    
    # Main classes
    'SerialHandler',
    'SerialConfig',
    'RingBuffer',
    
    # Enums
    'ConnectionState',
    'BaudRate',
    'Parity',
    'StopBits',
    'ByteSize',
    'FlowControl',
    'BufferOverflowStrategy',
    'ReconnectStrategy',
    
    # Platform utilities
    'SerialPlatform',
    'PLATFORM_NAME',
    'get_platform_info'
]


# Convenience function
def list_ports():
    """
    List available serial ports.
    
    Returns:
        List of port information dictionaries
    """
    return SerialPlatform.list_ports()


__all__.append('list_ports')
