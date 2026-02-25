"""
Telecommand (TC) encoder.

Encodes command values into byte streams.
"""

from typing import Any, Dict, Optional, Union
import logging

from ..protocol import ProtocolDefinition, ProtocolLoader, MessageDefinition
from ..frame import FrameBuilder
from ..datatypes import LengthReferencedField

logger = logging.getLogger(__name__)


class TCMessage:
    """
    Telecommand message.
    
    Represents a TC message with field values.
    """
    
    def __init__(
        self,
        message_def: MessageDefinition,
        field_values: Dict[str, Any],
        can_id: Optional[str] = None
    ):
        """
        Initialize TC message.
        
        Args:
            message_def: Message definition
            field_values: Field name to value mapping
            can_id: Optional CAN ID
        """
        self.message_def = message_def
        self.name = message_def.name
        self.message_id = message_def.message_id
        self.field_values = field_values
        self.can_id = can_id or message_def.can_id
    
    def __getitem__(self, field_name: str) -> Any:
        """Get value for field."""
        return self.field_values.get(field_name)
    
    def __setitem__(self, field_name: str, value: Any):
        """Set value for field."""
        self.field_values[field_name] = value
    
    def get(self, field_name: str, default=None) -> Any:
        """Get value with default."""
        return self.field_values.get(field_name, default)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {
            'message_id': self.message_id,
            'name': self.name,
            'fields': self.field_values.copy()
        }
        
        if self.can_id:
            result['can_id'] = self.can_id
        
        return result
    
    def __repr__(self) -> str:
        return f"TCMessage(name='{self.name}', fields={self.field_values})"


class EncodeError(Exception):
    """Encoding error."""
    pass


class TCEncoder:
    """
    Telecommand encoder.
    
    Encodes TC messages into byte streams for transmission.
    """
    
    def __init__(
        self,
        protocol: ProtocolDefinition,
        logger_instance: Optional[logging.Logger] = None
    ):
        """
        Initialize TC encoder.
        
        Args:
            protocol: Protocol definition
            logger_instance: Optional custom logger
        """
        self.protocol = protocol
        self.logger = logger_instance or logger
        self.frame_builder = FrameBuilder(protocol) if protocol.frame_config else None
    
    @classmethod
    def from_file(cls, filepath: str) -> 'TCEncoder':
        """
        Create encoder from protocol file.
        
        Args:
            filepath: Path to JSON protocol file
            
        Returns:
            TCEncoder instance
        """
        protocol = ProtocolLoader.load_from_file(filepath)
        return cls(protocol)
    
    def create_message(
        self,
        message_name_or_id: str,
        field_values: Dict[str, Any],
        can_id: Optional[str] = None
    ) -> TCMessage:
        """
        Create TC message.
        
        Args:
            message_name_or_id: Message name or ID (e.g., "set_mode" or "0x0200")
            field_values: Field values
            can_id: Optional CAN ID
            
        Returns:
            TCMessage instance
            
        Raises:
            ValueError: If message not found
        """
        # Find message definition
        message_def = None
        
        # Try as message ID first
        if message_name_or_id.startswith('0x') or message_name_or_id.startswith('0X'):
            message_def = self.protocol.get_tc_message(message_name_or_id)
        
        # Try as message name
        if not message_def:
            for msg_id, msg_def in self.protocol.tc_messages.items():
                if msg_def.name == message_name_or_id:
                    message_def = msg_def
                    break
        
        if not message_def:
            raise ValueError(f"TC message not found: {message_name_or_id}")
        
        return TCMessage(
            message_def=message_def,
            field_values=field_values,
            can_id=can_id
        )
    
    def encode_payload(
        self,
        message_def: MessageDefinition,
        field_values: Dict[str, Any],
        values_are_calibrated: bool = True
    ) -> bytes:
        """
        Encode message payload.
        
        Args:
            message_def: Message definition
            field_values: Field values
            values_are_calibrated: Whether values are in engineering units
            
        Returns:
            Encoded payload bytes
            
        Raises:
            EncodeError: If encoding fails
        """
        # For variable-length messages, build the actual payload size from field values
        # rather than pre-allocating the declared max length.
        if message_def.variable_length:
            # Compute actual payload size: sum of fixed fields + actual data bytes
            actual_size = 0
            for field in message_def.payload:
                if isinstance(field, LengthReferencedField):
                    data_value = field_values.get(field.name, b'')
                    if isinstance(data_value, (list, tuple)):
                        data_value = bytes(data_value)
                    actual_size = max(actual_size, field.pos + len(data_value))
                else:
                    actual_size = max(actual_size, field.pos + field.length)
            payload = bytearray(actual_size)
        else:
            payload = bytearray(message_def.length)

        for field in message_def.payload:
            try:
                if field.name not in field_values:
                    if isinstance(field, LengthReferencedField):
                        continue  # omit entirely if no data provided
                    self.logger.warning(
                        f"Field '{field.name}' not provided, using default (0)"
                    )
                    value = 0
                else:
                    value = field_values[field.name]

                field_bytes = field.encode(value, is_calibrated=values_are_calibrated)

                if field.pos + len(field_bytes) > len(payload):
                    raise EncodeError(
                        f"Field '{field.name}' extends beyond payload: "
                        f"pos={field.pos}, len={len(field_bytes)}, payload_len={len(payload)}"
                    )

                payload[field.pos:field.pos + len(field_bytes)] = field_bytes

            except EncodeError:
                raise
            except Exception as e:
                raise EncodeError(f"Failed to encode field '{field.name}': {e}")

        return bytes(payload)
    
    def encode(
        self,
        tc_message: Union[TCMessage, Dict[str, Any]],
        values_are_calibrated: bool = True
    ) -> bytes:
        """
        Encode TC message to complete frame.
        
        Args:
            tc_message: TCMessage instance or dict with message info
            values_are_calibrated: Whether values are in engineering units
            
        Returns:
            Complete frame as bytes
            
        Raises:
            EncodeError: If encoding fails
        """
        # Handle dict input
        if isinstance(tc_message, dict):
            message_name_or_id = tc_message.get('name') or tc_message.get('message_id')
            if not message_name_or_id:
                raise EncodeError("Message dict must have 'name' or 'message_id'")
            
            field_values = tc_message.get('fields', {})
            can_id = tc_message.get('can_id')
            
            tc_message = self.create_message(message_name_or_id, field_values, can_id)
        
        if not self.frame_builder:
            raise EncodeError("encode() requires a frame config — use encode_raw() instead")

        try:
            # Encode payload
            payload = self.encode_payload(
                tc_message.message_def,
                tc_message.field_values,
                values_are_calibrated
            )

            # Build complete frame
            frame = self.frame_builder.build_frame(
                tc_message.message_def,
                payload,
                tc_message.can_id
            )
            
            return frame
        
        except Exception as e:
            raise EncodeError(f"Failed to encode TC message: {e}")
    
    def encode_message(
        self,
        message_name_or_id: str,
        field_values: Dict[str, Any],
        can_id: Optional[str] = None,
        values_are_calibrated: bool = True
    ) -> bytes:
        """
        Create and encode TC message in one step.
        
        Args:
            message_name_or_id: Message name or ID
            field_values: Field values
            can_id: Optional CAN ID
            values_are_calibrated: Whether values are in engineering units
            
        Returns:
            Complete frame as bytes
            
        Raises:
            EncodeError: If encoding fails
        """
        tc_message = self.create_message(message_name_or_id, field_values, can_id)
        return self.encode(tc_message, values_are_calibrated)

    def encode_raw(
        self,
        message_name_or_id: str,
        field_values: Dict[str, Any],
        values_are_calibrated: bool = True,
    ) -> bytes:
        """
        Encode TC payload bytes only — no frame wrapping.

        Use this for second-level encoding where the outer frame is handled
        separately (e.g. the ``data`` argument of ``send_can_frame``).

        Args:
            message_name_or_id: Message name or ID hex string.
            field_values:        Field values to encode.
            values_are_calibrated: Whether values are in engineering units.

        Returns:
            Raw payload bytes.

        Raises:
            EncodeError: If encoding fails.
        """
        tc_message = self.create_message(message_name_or_id, field_values)
        return self.encode_payload(
            tc_message.message_def, tc_message.field_values, values_are_calibrated
        )
