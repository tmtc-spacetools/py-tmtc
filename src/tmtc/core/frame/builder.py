"""
Frame builder for constructing complete frames.

Handles adding sync word, header, payload, and checksum.
"""

from typing import Optional, Dict, Any
import struct
import logging

from ..protocol import ProtocolDefinition, MessageDefinition
from .checksum import get_checksum_calculator

logger = logging.getLogger(__name__)


class FrameBuilder:
    """
    Frame builder for encoding messages into complete frames.
    
    Constructs frames with:
    - Sync word
    - Header (message ID, CAN ID, etc.)
    - Payload
    - Checksum
    """
    
    def __init__(self, protocol: ProtocolDefinition):
        """
        Initialize frame builder.
        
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
    
    def build_sync_word(self) -> bytes:
        """
        Build sync word bytes.
        
        Returns:
            Sync word as bytes (uses first sync pattern)
        """
        if not self.frame_config.sync_patterns:
            return b''
        
        # Use first sync pattern
        sync_pattern = self.frame_config.sync_patterns[0]
        return sync_pattern.bytes_value
    
    def build_message_id(self, message_id: str) -> bytes:
        """
        Build message ID bytes.
        
        Args:
            message_id: Message ID as hex string (e.g., "0x0100")
            
        Returns:
            Message ID as bytes
        """
        if not self.frame_config.message_id:
            return b''
        
        msg_id_config = self.frame_config.message_id
        
        # Convert hex string to integer
        msg_id_value = int(message_id, 16)
        
        # Pack based on length and endianness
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
            raise ValueError(f"Unsupported message ID length: {msg_id_config.length}")
        
        return struct.pack(endian_prefix + fmt, msg_id_value)
    
    def build_header(
        self,
        message_id: str,
        payload_length: int,
        can_id: Optional[str] = None,
        extra_fields: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """
        Build complete header.
        
        Args:
            message_id: Message ID
            payload_length: Length of payload
            can_id: Optional CAN ID
            extra_fields: Optional extra header fields
            
        Returns:
            Complete header as bytes
        """
        header = b''
        
        # Add message ID at configured position
        msg_id_bytes = self.build_message_id(message_id)
        
        # Build header based on header fields configuration
        if self.frame_config.header_fields:
            # Create a buffer for the header
            max_pos = max(f.pos + f.length for f in self.frame_config.header_fields)
            header_buffer = bytearray(max_pos)
            
            for field in self.frame_config.header_fields:
                # Determine value for this field
                value = None
                
                if field.name == 'message_id' or field.name == self.frame_config.message_id:
                    value = int(message_id, 16)
                elif field.name == 'payload_length' or field.name == 'length':
                    value = payload_length
                elif field.name == 'can_id' and can_id:
                    value = int(can_id, 16)
                elif extra_fields and field.name in extra_fields:
                    value = extra_fields[field.name]
                else:
                    value = 0  # Default to 0
                
                # Encode field
                try:
                    field_bytes = field.encode(value, is_calibrated=False)
                    header_buffer[field.pos:field.pos + field.length] = field_bytes
                except Exception as e:
                    logger.warning(f"Failed to encode header field '{field.name}': {e}")
            
            header = bytes(header_buffer)
        else:
            # Simple case: just message ID
            # Pad to message_id position if needed
            if self.frame_config.message_id:
                header = b'\x00' * self.frame_config.message_id.pos
                header += msg_id_bytes
        
        return header
    
    def calculate_checksum(self, data: bytes) -> bytes:
        """
        Calculate and return checksum bytes.
        
        Args:
            data: Data to checksum
            
        Returns:
            Checksum as bytes
        """
        if not self.checksum_calculator:
            return b''
        
        checksum_value = self.checksum_calculator.calculate(data)
        
        # Pack checksum based on type
        checksum_type = self.frame_config.checksum.type.lower()
        
        if 'crc16' in checksum_type:
            return struct.pack('<H', checksum_value & 0xFFFF)
        elif 'crc32' in checksum_type:
            return struct.pack('<I', checksum_value & 0xFFFFFFFF)
        else:
            return struct.pack('B', checksum_value & 0xFF)
    
    def build_frame(
        self,
        message_def: MessageDefinition,
        payload: bytes,
        can_id: Optional[str] = None,
        extra_header_fields: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """
        Build complete frame.
        
        Args:
            message_def: Message definition
            payload: Payload bytes
            can_id: Optional CAN ID
            extra_header_fields: Optional extra header fields
            
        Returns:
            Complete frame as bytes
        """
        # Validate payload length (skip check for variable-length messages)
        if not message_def.variable_length and len(payload) != message_def.length:
            logger.warning(
                f"Payload length mismatch: expected {message_def.length}, "
                f"got {len(payload)}"
            )
        
        # Build components
        sync_word = self.build_sync_word()
        header = self.build_header(
            message_def.message_id,
            len(payload),
            can_id or message_def.can_id,
            extra_header_fields
        )

        # Assemble frame (without checksum yet)
        frame = sync_word + header + payload

        # Add checksum if configured
        if self.frame_config.checksum:
            scope = self.frame_config.checksum.scope
            if scope == 'split_sync_payload_xor':
                # CRC32(sync + length_field_bytes) XOR CRC32(message_id_byte(s) + payload)
                msg_id_pos = self.frame_config.message_id.pos if self.frame_config.message_id else 0
                part_a = sync_word + header[:msg_id_pos]
                part_b = header[msg_id_pos:] + payload
                crc_a = self.checksum_calculator.calculate(part_a)
                crc_b = self.checksum_calculator.calculate(part_b)
                crc_val = (crc_a ^ crc_b) & 0xFFFFFFFF
                if 'crc32' in self.frame_config.checksum.type.lower():
                    frame += struct.pack('<I', crc_val)
                elif 'crc16' in self.frame_config.checksum.type.lower():
                    frame += struct.pack('<H', crc_val & 0xFFFF)
                else:
                    frame += struct.pack('B', crc_val & 0xFF)
            elif scope == 'payload_only':
                frame += self.calculate_checksum(payload)
            elif scope == 'header_and_payload':
                frame += self.calculate_checksum(header + payload)
            else:  # full_frame
                frame += self.calculate_checksum(frame)

        return frame
