"""
Telemetry (TM) decoder.

Decodes raw byte streams into calibrated TM messages.
"""

from typing import Any, Dict, List, Optional
import logging

from ..protocol import ProtocolDefinition, ProtocolLoader, MessageDefinition
from ..frame import FrameParser, Frame
from ..datatypes import Field, BitFieldByte, LengthReferencedField

logger = logging.getLogger(__name__)


class TMMessage:
    """
    Telemetry message with calibrated values.
    
    Provides dict-like access to fields.
    """
    
    def __init__(
        self,
        message_def: MessageDefinition,
        calibrated_values: Dict[str, Any],
        raw_values: Dict[str, Any],
        can_id: Optional[str] = None
    ):
        """
        Initialize TM message.
        
        Args:
            message_def: Message definition
            calibrated_values: Calibrated field values
            raw_values: Raw field values
            can_id: CAN ID if present
        """
        self.message_def = message_def
        self.name = message_def.name
        self.message_id = message_def.message_id
        self.calibrated_values = calibrated_values
        self.raw_values = raw_values
        self.can_id = can_id
    
    def __getitem__(self, field_name: str) -> Any:
        """Get calibrated value for field."""
        return self.calibrated_values.get(field_name)
    
    def get_raw(self, field_name: str) -> Any:
        """Get raw (uncalibrated) value for field."""
        return self.raw_values.get(field_name)
    
    def get(self, field_name: str, default=None) -> Any:
        """Get calibrated value with default."""
        return self.calibrated_values.get(field_name, default)
    
    def keys(self):
        """Get field names."""
        return self.calibrated_values.keys()
    
    def values(self):
        """Get calibrated values."""
        return self.calibrated_values.values()
    
    def items(self):
        """Get (field_name, calibrated_value) pairs."""
        return self.calibrated_values.items()
    
    def to_dict(self, include_raw: bool = False) -> Dict[str, Any]:
        """
        Convert to dictionary.
        
        Args:
            include_raw: Include raw values
            
        Returns:
            Dictionary representation
        """
        result = {
            'message_id': self.message_id,
            'name': self.name,
            'fields': self.calibrated_values.copy()
        }
        
        if self.can_id:
            result['can_id'] = self.can_id
        
        if include_raw:
            result['raw_fields'] = self.raw_values.copy()
        
        return result
    
    def __repr__(self) -> str:
        return f"TMMessage(name='{self.name}', fields={list(self.calibrated_values.keys())})"
    
    def __str__(self) -> str:
        lines = [f"TM Message: {self.name} ({self.message_id})"]
        if self.can_id:
            lines.append(f"  CAN ID: {self.can_id}")
        lines.append("  Fields:")
        for name, value in self.calibrated_values.items():
            raw = self.raw_values.get(name)
            lines.append(f"    {name}: {value} (raw: {raw})")
        return '\n'.join(lines)


class DecodeError:
    """Represents a decode error."""
    
    def __init__(self, message: str, frame_data: Optional[bytes] = None):
        self.message = message
        self.frame_data = frame_data
        self.timestamp = None  # Could add timestamp here
    
    def __repr__(self) -> str:
        return f"DecodeError('{self.message}')"


class TMDecoder:
    """
    Telemetry decoder.
    
    Decodes raw byte streams into TM messages with calibrated values.
    """
    
    def __init__(
        self,
        protocol: ProtocolDefinition,
        logger_instance: Optional[logging.Logger] = None
    ):
        """
        Initialize TM decoder.
        
        Args:
            protocol: Protocol definition
            logger_instance: Optional custom logger
        """
        self.protocol = protocol
        self.logger = logger_instance or logger
        self.frame_parser = FrameParser(protocol) if protocol.frame_config else None
        self.errors: List[DecodeError] = []
        self.max_stored_errors = 100
    
    @classmethod
    def from_file(cls, filepath: str) -> 'TMDecoder':
        """
        Create decoder from protocol file.
        
        Args:
            filepath: Path to JSON protocol file
            
        Returns:
            TMDecoder instance
        """
        protocol = ProtocolLoader.load_from_file(filepath)
        return cls(protocol)
    
    def decode_payload(
        self,
        message_def: MessageDefinition,
        payload: bytes,
        apply_calibration: bool = True
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Decode message payload.

        Args:
            message_def: Message definition
            payload: Payload bytes
            apply_calibration: Apply calibration to values

        Returns:
            Tuple of (calibrated_values, raw_values)
        """
        calibrated_values = {}
        raw_values = {}
        deferred_length_ref = []  # LengthReferencedField instances — decoded in second pass

        # First pass: all fixed-length fields
        for field in message_def.payload:
            if isinstance(field, LengthReferencedField):
                deferred_length_ref.append(field)
                continue

            try:
                if field.pos + field.length > len(payload):
                    self.logger.warning(
                        f"Field '{field.name}' extends beyond payload: "
                        f"pos={field.pos}, len={field.length}, payload_len={len(payload)}"
                    )
                    continue

                field_data = payload[field.pos:field.pos + field.length]

                if isinstance(field, BitFieldByte):
                    raw_value = field.decode(field_data, apply_calibration=False)
                    raw_values[field.name] = raw_value
                    calibrated_values[field.name] = raw_value
                    bitfield_values = field.decode_bitfields(field_data)
                    for bf_name, bf_value in bitfield_values.items():
                        calibrated_values[bf_name] = bf_value
                        raw_values[bf_name] = bf_value
                else:
                    raw_value = field.decode(field_data, apply_calibration=False)
                    raw_values[field.name] = raw_value
                    calibrated_values[field.name] = (
                        field.decode(field_data, apply_calibration=True)
                        if apply_calibration
                        else raw_value
                    )

            except Exception as e:
                error_msg = f"Failed to decode field '{field.name}': {e}"
                self.logger.error(error_msg)
                self._add_error(error_msg)
                raw_values[field.name] = None
                calibrated_values[field.name] = None

        # Second pass: variable-length fields whose byte count comes from a peer field
        for field in deferred_length_ref:
            try:
                actual_length = int(raw_values.get(field.length_from, field.max_length))
                field_data = payload[field.pos:field.pos + actual_length]
                raw_value = field.decode_with_length(field_data, actual_length)
                raw_values[field.name] = raw_value
                calibrated_values[field.name] = raw_value
            except Exception as e:
                error_msg = f"Failed to decode length-referenced field '{field.name}': {e}"
                self.logger.error(error_msg)
                self._add_error(error_msg)
                raw_values[field.name] = None
                calibrated_values[field.name] = None

        return calibrated_values, raw_values
    
    def _find_tm_message(self, message_id: str) -> Optional[MessageDefinition]:
        """Look up a TM MessageDefinition by ID string, name, or normalised hex value."""
        # Direct key lookup
        msg = self.protocol.get_tm_message(message_id)
        if msg:
            return msg
        # Name-based lookup
        for msg_def in self.protocol.tm_messages.values():
            if msg_def.name == message_id:
                return msg_def
        # Normalised hex lookup: "0x100" == "0x0100"
        try:
            target = int(message_id, 16)
            for key, msg_def in self.protocol.tm_messages.items():
                try:
                    if int(key, 16) == target:
                        return msg_def
                except (ValueError, TypeError):
                    pass
        except (ValueError, TypeError):
            pass
        return None

    def decode_raw(
        self,
        payload: bytes,
        message_id: str,
        apply_calibration: bool = True,
    ) -> Optional[TMMessage]:
        """
        Decode a raw payload directly against a message definition.

        Skips frame parsing entirely — useful for second-level decoding where
        the outer frame has already been stripped (e.g. CAN application data).

        Args:
            payload:           Raw payload bytes (no sync word, no CRC).
            message_id:        Message ID hex string (``'0x100'``), or message name.
            apply_calibration: Apply calibration to field values.

        Returns:
            TMMessage, or None if the message definition was not found or
            decoding failed.
        """
        message_def = self._find_tm_message(message_id)
        if not message_def:
            error_msg = f"No TM message definition for ID: {message_id}"
            self.logger.warning(error_msg)
            self._add_error(error_msg)
            return None
        try:
            calibrated, raw = self.decode_payload(message_def, payload, apply_calibration)
            return TMMessage(
                message_def=message_def,
                calibrated_values=calibrated,
                raw_values=raw,
            )
        except Exception as e:
            error_msg = f"Failed to decode raw payload for '{message_def.name}': {e}"
            self.logger.error(error_msg)
            self._add_error(error_msg, payload)
            return None

    def decode_frame(self, frame: Frame, apply_calibration: bool = True) -> Optional[TMMessage]:
        """
        Decode a single frame into TM message.
        
        Args:
            frame: Parsed frame
            apply_calibration: Apply calibration to values
            
        Returns:
            TMMessage or None if decode failed
        """
        # Get message definition
        message_def = self.protocol.get_tm_message(frame.message_id)
        
        if not message_def:
            error_msg = f"No TM message definition for ID: {frame.message_id}"
            self.logger.warning(error_msg)
            self._add_error(error_msg, frame.payload)
            return None
        
        # Decode payload
        try:
            calibrated_values, raw_values = self.decode_payload(
                message_def,
                frame.payload,
                apply_calibration
            )
            
            return TMMessage(
                message_def=message_def,
                calibrated_values=calibrated_values,
                raw_values=raw_values,
                can_id=frame.can_id
            )
        
        except Exception as e:
            error_msg = f"Failed to decode message '{message_def.name}': {e}"
            self.logger.error(error_msg)
            self._add_error(error_msg, frame.payload)
            return None
    
    def decode_stream(
        self,
        data: bytes,
        apply_calibration: bool = True
    ) -> List[TMMessage]:
        """
        Decode byte stream into TM messages.
        
        Args:
            data: Raw byte stream
            apply_calibration: Apply calibration to values
            
        Returns:
            List of decoded TM messages
        """
        messages = []

        if not self.frame_parser:
            self.logger.error("decode_stream() requires a frame config — use decode_raw() instead")
            return messages

        try:
            # Parse frames from stream
            frames = self.frame_parser.parse_stream(data)
            
            # Decode each frame
            for frame in frames:
                tm_message = self.decode_frame(frame, apply_calibration)
                if tm_message:
                    messages.append(tm_message)
        
        except Exception as e:
            error_msg = f"Stream decode error: {e}"
            self.logger.error(error_msg)
            self._add_error(error_msg)
        
        return messages
    
    def _add_error(self, message: str, frame_data: Optional[bytes] = None):
        """Add error to error list."""
        error = DecodeError(message, frame_data)
        self.errors.append(error)
        
        # Limit stored errors
        if len(self.errors) > self.max_stored_errors:
            self.errors = self.errors[-self.max_stored_errors:]
    
    def get_errors(self) -> List[DecodeError]:
        """Get list of recent errors."""
        return self.errors.copy()
    
    def clear_errors(self):
        """Clear error list."""
        self.errors.clear()
    
    def reset(self):
        """Reset decoder state."""
        if self.frame_parser:
            self.frame_parser.reset_buffer()
        self.clear_errors()
