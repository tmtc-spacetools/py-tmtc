"""
TMTC-Core: Universal TM/TC Protocol Handling Library

A flexible library for telemetry and telecommand processing with:
- JSON-based protocol definitions
- Calibration support (slope, offset, exponent)
- Multiple data types (primitives, select/enum, strings, arrays)
- Frame parsing with sync word, header, and checksum
- CAN ID support
- Error handling with continued operation
"""

__version__ = "0.1.0"

# Protocol loading
from .protocol import (
    ProtocolDefinition,
    ProtocolLoader,
    MessageDefinition,
    FrameConfig
)

# Telemetry decoding
from .tm import TMDecoder, TMMessage, DecodeError

# Telecommand encoding
from .tc import TCEncoder, TCMessage, EncodeError

# Calibration
from .calibration import Calibration, NoCalibration

# Data types
from .datatypes import Field, FieldType

# Frame handling
from .frame import FrameParser, FrameBuilder, Frame, FrameSynchronizer, SynchronizerStats

# Public API
__all__ = [
    # Version
    '__version__',
    
    # Protocol
    'ProtocolDefinition',
    'ProtocolLoader',
    'MessageDefinition',
    'FrameConfig',
    
    # TM
    'TMDecoder',
    'TMMessage',
    'DecodeError',
    
    # TC
    'TCEncoder',
    'TCMessage',
    'EncodeError',
    
    # Calibration
    'Calibration',
    'NoCalibration',
    
    # Types
    'Field',
    'FieldType',
    
    # Frame
    'FrameParser',
    'FrameBuilder',
    'Frame',
    'FrameSynchronizer',
    'SynchronizerStats'
]


# Convenience class for combined TM/TC handling
class TMTCHandler:
    """
    Combined TM/TC handler.
    
    Provides unified interface for both telemetry and telecommand processing.
    """
    
    def __init__(self, protocol: ProtocolDefinition):
        """
        Initialize handler.
        
        Args:
            protocol: Protocol definition
        """
        self.protocol = protocol
        self.tm_decoder = TMDecoder(protocol)
        self.tc_encoder = TCEncoder(protocol)
    
    @classmethod
    def from_file(cls, filepath: str) -> 'TMTCHandler':
        """
        Create handler from protocol file.
        
        Args:
            filepath: Path to JSON protocol file
            
        Returns:
            TMTCHandler instance
        """
        protocol = ProtocolLoader.load_from_file(filepath)
        return cls(protocol)
    
    def decode_tm(self, data: bytes):
        """Decode a framed byte stream into TM messages."""
        return self.tm_decoder.decode_stream(data)

    def decode_tm_raw(
        self,
        payload: bytes,
        message_id: str,
        apply_calibration: bool = True,
    ):
        """Decode a raw payload directly — no frame parsing.

        Use this for second-level decoding where the outer frame has already
        been stripped (e.g. the ``data`` field of a CAN bridge TM message).

        Args:
            payload:           Raw payload bytes (no sync word, no CRC).
            message_id:        Message ID hex string (``'0x100'``), or message name.
            apply_calibration: Apply calibration to field values.

        Returns:
            TMMessage, or None if the definition was not found or decoding failed.
        """
        return self.tm_decoder.decode_raw(payload, message_id, apply_calibration)
    
    def encode_tc(self, message_name_or_id: str, field_values: dict):
        """Encode telecommand into a complete framed byte stream."""
        return self.tc_encoder.encode_message(message_name_or_id, field_values)

    def encode_tc_raw(
        self,
        message_name_or_id: str,
        field_values: dict,
        values_are_calibrated: bool = True,
    ) -> bytes:
        """Encode TC payload bytes only — no frame wrapping.

        Use this for second-level encoding where the outer frame is handled
        separately (e.g. the ``data`` argument of ``send_can_frame``).

        Args:
            message_name_or_id: Message name or ID hex string.
            field_values:        Field values to encode.
            values_are_calibrated: Whether values are in engineering units.

        Returns:
            Raw payload bytes.
        """
        return self.tc_encoder.encode_raw(message_name_or_id, field_values, values_are_calibrated)
    
    def get_errors(self):
        """Get decoder errors."""
        return self.tm_decoder.get_errors()
    
    def reset(self):
        """Reset both decoder and encoder."""
        self.tm_decoder.reset()


# Add to exports
__all__.append('TMTCHandler')
