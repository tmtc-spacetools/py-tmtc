"""
CAN-Interface: CAN bus communication using tmtc-core protocol definitions

Provides CAN frame handling where CAN data comes via serial stream in
tmtc-core defined frames. The CAN frame structure is user-defined in the
JSON protocol.

Key Features:
- CAN frames embedded in tmtc-core protocol
- Standard (11-bit) and Extended (29-bit) CAN IDs
- CAN and CAN-FD support
- ID-based filtering
- Callback-based frame routing
- Integration with serial-interface and tmtc-core
"""

__version__ = "0.1.0"

from .frame import (
    CANFrame,
    CANFilter,
    CANFilterList,
    CANIDType,
    CANFrameType,
    dlc_to_length,
    length_to_dlc,
    encode_can_frame_binary,
    decode_can_frame_binary
)

from .handler import (
    CANHandler,
    CANBus
)

from .parser import CANParser, FrameDefinition

__all__ = [
    # Version
    '__version__',
    
    # Frame structures
    'CANFrame',
    'CANFilter',
    'CANFilterList',
    'CANIDType',
    'CANFrameType',
    
    # Utilities
    'dlc_to_length',
    'length_to_dlc',
    'encode_can_frame_binary',
    'decode_can_frame_binary',
    
    # Handlers
    'CANHandler',
    'CANBus',

    # Parser
    'CANParser',
    'FrameDefinition'
]
