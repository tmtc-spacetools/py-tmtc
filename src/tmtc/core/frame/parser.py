"""
Frame parser for detecting and extracting frames from byte stream.

Handles sync word detection, header extraction, and checksum validation.
"""

from typing import List, Optional, Tuple, Dict, Any
import struct
import logging

from ..protocol import ProtocolDefinition, FrameConfig, SyncPattern
from .checksum import get_checksum_calculator

logger = logging.getLogger(__name__)


class Frame:
    """Represents a parsed frame."""
    
    def __init__(
        self,
        message_id: Optional[str] = None,
        payload: bytes = b'',
        header_data: Optional[Dict[str, Any]] = None,
        can_id: Optional[str] = None,
        raw_frame: bytes = b''
    ):
        """
        Initialize frame.
        
        Args:
            message_id: Message ID (hex string)
            payload: Payload bytes
            header_data: Parsed header fields
            can_id: CAN ID if present (hex string)
            raw_frame: Complete raw frame bytes
        """
        self.message_id = message_id
        self.payload = payload
        self.header_data = header_data or {}
        self.can_id = can_id
        self.raw_frame = raw_frame
    
    def __repr__(self) -> str:
        return (
            f"Frame(message_id={self.message_id}, payload_len={len(self.payload)}, "
            f"can_id={self.can_id})"
        )


class FrameParser:
    """
    Frame parser for extracting frames from byte stream.
    
    Handles:
    - Sync word detection
    - Header extraction
    - Message ID extraction
    - Checksum validation
    - CAN ID extraction
    """
    
    def __init__(self, protocol: ProtocolDefinition):
        """
        Initialize frame parser.
        
        Args:
            protocol: Protocol definition
        """
        self.protocol = protocol
        self.frame_config = protocol.frame_config
        
        if not self.frame_config:
            raise ValueError("Protocol must have frame configuration")
        
        # Initialize checksum calculator if needed
        self.checksum_calculator = None
        if self.frame_config.checksum:
            self.checksum_calculator = get_checksum_calculator(
                self.frame_config.checksum.type,
                self.frame_config.checksum.initial_value,
                self.frame_config.checksum.final_xor
            )
        
        # Buffer for incomplete data
        self._buffer = b''
    
    def find_sync_pattern(self, data: bytes) -> Optional[Tuple[int, SyncPattern]]:
        """
        Find sync pattern in data.
        
        Args:
            data: Input bytes
            
        Returns:
            Tuple of (position, sync_pattern) or None if not found
        """
        if not self.frame_config.sync_patterns:
            return (0, None)  # No sync pattern required
        
        for sync_pattern in self.frame_config.sync_patterns:
            sync_bytes = sync_pattern.bytes_value
            pos = data.find(sync_bytes)
            if pos != -1:
                return (pos, sync_pattern)
        
        return None
    
    def extract_message_id(self, header_data: bytes) -> Optional[str]:
        """
        Extract message ID from header.
        
        Args:
            header_data: Header bytes
            
        Returns:
            Message ID as hex string or None
        """
        if not self.frame_config.message_id:
            return None
        
        msg_id_config = self.frame_config.message_id
        
        # Check if we have enough data
        if len(header_data) < msg_id_config.pos + msg_id_config.length:
            return None
        
        # Extract message ID bytes
        msg_id_bytes = header_data[msg_id_config.pos:msg_id_config.pos + msg_id_config.length]
        
        # Decode based on type and endianness
        endian_prefix = '<' if msg_id_config.endianness == 'little' else '>'
        
        if msg_id_config.length == 1:
            fmt = 'B'
        elif msg_id_config.length == 2:
            fmt = 'H'
        elif msg_id_config.length == 4:
            fmt = 'I'
        elif msg_id_config.length == 8:
            fmt = 'Q'
        else:
            logger.error(f"Unsupported message ID length: {msg_id_config.length}")
            return None
        
        try:
            msg_id_value = struct.unpack(endian_prefix + fmt, msg_id_bytes)[0]
            return f"0x{msg_id_value:04X}"
        except struct.error as e:
            logger.error(f"Failed to unpack message ID: {e}")
            return None
    
    def parse_header_fields(self, header_data: bytes) -> Dict[str, Any]:
        """
        Parse header fields.
        
        Args:
            header_data: Header bytes
            
        Returns:
            Dictionary of field_name: value
        """
        result = {}
        
        for field in self.frame_config.header_fields:
            try:
                if field.pos + field.length <= len(header_data):
                    field_data = header_data[field.pos:field.pos + field.length]
                    value = field.decode(field_data, apply_calibration=False)
                    result[field.name] = value
            except Exception as e:
                logger.warning(f"Failed to parse header field '{field.name}': {e}")
        
        return result
    
    def _validate_split_xor(self, part_a: bytes, part_b: bytes, checksum_bytes: bytes) -> bool:
        """Validate CRC computed as CRC(part_a) XOR CRC(part_b)."""
        if not self.checksum_calculator:
            return True
        crc_a = self.checksum_calculator.calculate(part_a)
        crc_b = self.checksum_calculator.calculate(part_b)
        calculated = (crc_a ^ crc_b) & 0xFFFFFFFF
        checksum_config = self.frame_config.checksum
        if 'crc32' in checksum_config.type.lower():
            expected = struct.unpack('<I', checksum_bytes[:4])[0]
        elif 'crc16' in checksum_config.type.lower():
            expected = struct.unpack('<H', checksum_bytes[:2])[0]
        else:
            expected = checksum_bytes[0]
        if calculated != expected:
            logger.warning(
                f"Split-XOR checksum mismatch: expected 0x{expected:X}, calculated 0x{calculated:X}"
            )
            return False
        return True

    def validate_checksum(self, frame_data: bytes, checksum_bytes: bytes) -> bool:
        """
        Validate frame checksum.
        
        Args:
            frame_data: Frame data to check
            checksum_bytes: Checksum bytes from frame
            
        Returns:
            True if valid
        """
        if not self.checksum_calculator:
            return True  # No checksum validation needed
        
        # Decode checksum bytes
        checksum_config = self.frame_config.checksum
        
        # Determine checksum length based on type
        if 'crc16' in checksum_config.type.lower():
            expected_checksum = struct.unpack('<H', checksum_bytes[:2])[0]
        elif 'crc32' in checksum_config.type.lower():
            expected_checksum = struct.unpack('<I', checksum_bytes[:4])[0]
        else:
            expected_checksum = checksum_bytes[0]
        
        # Calculate checksum
        calculated = self.checksum_calculator.calculate(frame_data)
        
        is_valid = calculated == expected_checksum
        
        if not is_valid:
            logger.warning(
                f"Checksum mismatch: expected 0x{expected_checksum:X}, "
                f"calculated 0x{calculated:X}"
            )
        
        return is_valid
    
    def parse_frame(self, data: bytes, start_pos: int = 0) -> Optional[Frame]:
        """
        Parse a single frame from data.
        
        Args:
            data: Input bytes
            start_pos: Start position in data
            
        Returns:
            Frame object or None if parsing failed
        """
        # Find sync pattern
        sync_result = self.find_sync_pattern(data[start_pos:])
        
        if sync_result is None:
            return None
        
        sync_pos, sync_pattern = sync_result
        frame_start = start_pos + sync_pos
        
        # Calculate sync length
        sync_len = sync_pattern.length if sync_pattern else 0
        
        # Position after sync word
        current_pos = frame_start + sync_len
        
        # Ensure we have enough data for message ID
        if self.frame_config.message_id:
            required_len = self.frame_config.message_id.pos + self.frame_config.message_id.length
            if len(data) < current_pos + required_len:
                return None  # Not enough data
            
            header_data = data[current_pos:current_pos + required_len]
            message_id = self.extract_message_id(header_data)
            
            if not message_id:
                logger.warning("Failed to extract message ID")
                return None
        else:
            message_id = None
            header_data = b''
        
        # Parse header fields if any
        header_dict = {}
        if self.frame_config.header_fields:
            header_dict = self.parse_header_fields(header_data)
        
        # Get message definition to determine payload length
        msg_def = None
        if message_id:
            msg_def = (
                self.protocol.get_tm_message(message_id) or
                self.protocol.get_tc_message(message_id)
            )

        if not msg_def:
            logger.warning(f"Unknown message ID: {message_id}")
            return None

        # Determine payload length: use the wire length field when the message
        # declares variable_length=True, otherwise fall back to msg_def.length.
        if msg_def.variable_length and self.frame_config.length_field:
            wire_length = self.frame_config.length_field.parse(header_data)
            # wire_length counts all payload bytes including the message-ID byte(s)
            msg_id_size = self.frame_config.message_id.length if self.frame_config.message_id else 0
            payload_length = max(0, wire_length - msg_id_size)
        else:
            payload_length = msg_def.length
        
        # Position of payload start
        payload_start = current_pos + len(header_data)
        
        # Check if we have full payload
        if len(data) < payload_start + payload_length:
            return None  # Not enough data
        
        payload = data[payload_start:payload_start + payload_length]
        
        # Handle checksum if present
        checksum_valid = True
        if self.frame_config.checksum:
            checksum_len = 2 if 'crc16' in self.frame_config.checksum.type.lower() else 4
            checksum_pos = payload_start + payload_length

            if len(data) < checksum_pos + checksum_len:
                return None  # Not enough data for checksum

            checksum_bytes = data[checksum_pos:checksum_pos + checksum_len]
            scope = self.frame_config.checksum.scope

            if scope == 'split_sync_payload_xor':
                # CRC32(sync + length_field_bytes) XOR CRC32(message_id_byte(s) + payload)
                msg_id_pos = self.frame_config.message_id.pos if self.frame_config.message_id else 0
                part_a = data[frame_start:frame_start + sync_len] + header_data[:msg_id_pos]
                part_b = header_data[msg_id_pos:] + payload
                checksum_valid = self._validate_split_xor(part_a, part_b, checksum_bytes)
            elif scope == 'payload_only':
                checksum_valid = self.validate_checksum(payload, checksum_bytes)
            elif scope == 'header_and_payload':
                checksum_valid = self.validate_checksum(header_data + payload, checksum_bytes)
            else:  # full_frame (default)
                checksum_valid = self.validate_checksum(data[frame_start:checksum_pos], checksum_bytes)
        
        if not checksum_valid:
            return None
        
        # Extract CAN ID if present
        can_id = None
        if 'can_id' in header_dict:
            can_id = f"0x{header_dict['can_id']:08X}"
        
        # Create frame
        frame = Frame(
            message_id=message_id,
            payload=payload,
            header_data=header_dict,
            can_id=can_id,
            raw_frame=data[frame_start:payload_start + payload_length]
        )
        
        return frame
    
    def parse_stream(self, data: bytes) -> List[Frame]:
        """
        Parse multiple frames from byte stream.
        
        Args:
            data: Input byte stream
            
        Returns:
            List of parsed frames
        """
        # Add new data to buffer
        self._buffer += data
        
        frames = []
        pos = 0
        
        while pos < len(self._buffer):
            frame = self.parse_frame(self._buffer, pos)
            
            if frame:
                frames.append(frame)
                # Move position past this frame
                pos += len(frame.raw_frame)
            else:
                # Try next byte
                pos += 1
                
                # If we're far into the buffer, discard old data
                if pos > 10000:  # Keep last 10KB
                    self._buffer = self._buffer[pos:]
                    pos = 0
                    break
        
        # Keep unparsed data in buffer
        self._buffer = self._buffer[pos:]
        
        return frames
    
    def reset_buffer(self):
        """Clear internal buffer."""
        self._buffer = b''
