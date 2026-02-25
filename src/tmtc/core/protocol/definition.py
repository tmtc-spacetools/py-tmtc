"""
Protocol definition classes.
"""

from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
import struct
import logging

from ..datatypes import Field

logger = logging.getLogger(__name__)


@dataclass
class SyncPattern:
    """Sync word pattern definition."""
    pattern: str  # Hex string like "0xABCD"
    length: int
    endianness: str = 'big'
    
    @property
    def bytes_value(self) -> bytes:
        """Get sync pattern as bytes."""
        # Remove 0x prefix if present
        hex_str = self.pattern.replace('0x', '').replace('0X', '')
        
        # Convert to bytes
        sync_bytes = bytes.fromhex(hex_str)
        
        # Reverse if little endian
        if self.endianness == 'little':
            sync_bytes = sync_bytes[::-1]
        
        return sync_bytes
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SyncPattern':
        """Create from dictionary."""
        return cls(
            pattern=data['pattern'],
            length=data['length'],
            endianness=data.get('endianness', 'big')
        )


@dataclass
class MessageIdConfig:
    """Message ID field configuration."""
    pos: int
    length: int
    type: str
    endianness: str = 'little'
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MessageIdConfig':
        """Create from dictionary."""
        return cls(
            pos=data['pos'],
            length=data['length'],
            type=data['type'],
            endianness=data.get('endianness', 'little')
        )


@dataclass
class LengthFieldConfig:
    """Wire-level length field configuration (payload byte count on the wire)."""
    pos: int          # offset from start of header (after sync word)
    length: int       # field size in bytes (typically 2)
    endianness: str = 'little'

    def parse(self, header_data: bytes) -> int:
        """Return the integer payload length encoded in *header_data*."""
        raw = header_data[self.pos:self.pos + self.length]
        endian = '<' if self.endianness == 'little' else '>'
        fmt = {1: 'B', 2: 'H', 4: 'I'}.get(self.length)
        if fmt is None:
            raise ValueError(f"Unsupported length field size: {self.length}")
        return struct.unpack(endian + fmt, raw)[0]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LengthFieldConfig':
        return cls(
            pos=data['pos'],
            length=data['length'],
            endianness=data.get('endianness', 'little'),
        )


@dataclass
class ChecksumConfig:
    """Checksum configuration."""
    type: str  # crc16_ccitt, crc32, etc.
    scope: str = 'full_frame'  # full_frame, payload_only, header_and_payload
    position: str = 'end'  # end or specific byte position
    initial_value: Optional[str] = None  # Hex string
    final_xor: Optional[str] = None  # Hex string
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChecksumConfig':
        """Create from dictionary."""
        return cls(
            type=data['type'],
            scope=data.get('scope', 'full_frame'),
            position=data.get('position', 'end'),
            initial_value=data.get('initial_value'),
            final_xor=data.get('final_xor')
        )


@dataclass
class FrameConfig:
    """Frame structure configuration."""
    sync_patterns: List[SyncPattern] = field(default_factory=list)
    message_id: Optional[MessageIdConfig] = None
    length_field: Optional[LengthFieldConfig] = None  # wire payload-length field
    header_fields: List[Field] = field(default_factory=list)
    checksum: Optional[ChecksumConfig] = None
    use_can_id_as_message_id: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any], default_endianness: str = 'little') -> 'FrameConfig':
        """Create from dictionary."""
        # Parse sync patterns
        sync_patterns = []
        if 'sync_patterns' in data:
            for sp_data in data['sync_patterns']:
                sync_patterns.append(SyncPattern.from_dict(sp_data))
        elif 'sync_word' in data:
            # Legacy single sync word support
            sync_patterns.append(SyncPattern(
                pattern=data['sync_word'],
                length=len(data['sync_word'].replace('0x', '')) // 2,
                endianness='big'
            ))
        
        # Parse message ID config
        message_id = None
        if 'message_id' in data:
            message_id = MessageIdConfig.from_dict(data['message_id'])

        # Parse wire length field config
        length_field = None
        if 'length' in data:
            length_field = LengthFieldConfig.from_dict(data['length'])

        # Parse header fields (if any)
        header_fields = []
        if 'header' in data and isinstance(data['header'], list):
            for field_data in data['header']:
                header_fields.append(Field.from_dict(field_data, default_endianness))
        
        # Parse checksum config
        checksum = None
        if 'checksum' in data:
            checksum = ChecksumConfig.from_dict(data['checksum'])
        
        return cls(
            sync_patterns=sync_patterns,
            message_id=message_id,
            length_field=length_field,
            header_fields=header_fields,
            checksum=checksum,
            use_can_id_as_message_id=data.get('use_can_id_as_message_id', False)
        )


@dataclass
class MessageDefinition:
    """Message definition (TM or TC)."""
    message_id: str  # Hex string like "0x0100" or CAN ID
    name: str
    length: int       # max payload length (after message_id byte)
    payload: List[Field]
    can_id: Optional[str] = None  # Optional CAN ID for non-CAN protocols
    description: Optional[str] = None
    variable_length: bool = False  # True → use wire length field instead of msg.length

    @classmethod
    def from_dict(cls, message_id: str, data: Dict[str, Any], default_endianness: str = 'little') -> 'MessageDefinition':
        """Create from dictionary."""
        # Parse payload fields
        payload_fields = []
        for field_data in data.get('payload', []):
            payload_fields.append(Field.from_dict(field_data, default_endianness))

        return cls(
            message_id=message_id,
            name=data['name'],
            length=data['length'],
            payload=payload_fields,
            can_id=data.get('can_id'),
            description=data.get('description'),
            variable_length=data.get('variable_length', False),
        )
    
    def get_field(self, field_name: str) -> Optional[Field]:
        """Get field by name."""
        for field in self.payload:
            if field.name == field_name:
                return field
        return None


@dataclass
class ProtocolDefinition:
    """Complete protocol definition."""
    protocol_name: str
    version: str
    endianness: str = 'little'
    frame_config: Optional[FrameConfig] = None
    tm_messages: Dict[str, MessageDefinition] = field(default_factory=dict)
    tc_messages: Dict[str, MessageDefinition] = field(default_factory=dict)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProtocolDefinition':
        """Create from dictionary (loaded JSON)."""
        protocol_name = data.get('protocol_name', 'unnamed')
        version = data.get('version', '1.0')
        endianness = data.get('endianness', 'little')
        
        # Parse frame config
        frame_config = None
        if 'frame' in data:
            frame_config = FrameConfig.from_dict(data['frame'], endianness)
        
        # Parse TM messages
        tm_messages = {}
        if 'messages' in data and 'tm' in data['messages']:
            for msg_id, msg_data in data['messages']['tm'].items():
                tm_messages[msg_id] = MessageDefinition.from_dict(msg_id, msg_data, endianness)
        
        # Parse TC messages
        tc_messages = {}
        if 'messages' in data and 'tc' in data['messages']:
            for msg_id, msg_data in data['messages']['tc'].items():
                tc_messages[msg_id] = MessageDefinition.from_dict(msg_id, msg_data, endianness)
        
        return cls(
            protocol_name=protocol_name,
            version=version,
            endianness=endianness,
            frame_config=frame_config,
            tm_messages=tm_messages,
            tc_messages=tc_messages
        )
    
    def get_tm_message(self, message_id: str) -> Optional[MessageDefinition]:
        """Get TM message definition by ID."""
        return self.tm_messages.get(message_id)
    
    def get_tc_message(self, message_id: str) -> Optional[MessageDefinition]:
        """Get TC message definition by ID."""
        return self.tc_messages.get(message_id)
