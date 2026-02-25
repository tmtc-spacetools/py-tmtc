"""
CAN frame data structures.

Since CAN frames come via serial in tmtc-core frames, this module provides
CAN-specific data structures and utilities for working with CAN data.
"""

from dataclasses import dataclass
from typing import Optional, List
from enum import Enum
import struct


class CANIDType(str, Enum):
    """CAN ID type."""
    STANDARD = 'standard'  # 11-bit
    EXTENDED = 'extended'  # 29-bit


class CANFrameType(str, Enum):
    """CAN frame type."""
    DATA = 'data'
    REMOTE = 'remote'
    ERROR = 'error'


@dataclass
class CANFrame:
    """
    CAN frame representation.
    
    This represents a single CAN frame that is embedded in a serial/tmtc-core frame.
    The actual frame format is defined by the user in the JSON protocol.
    """
    
    can_id: int  # CAN identifier
    data: bytes  # CAN data (0-8 bytes for CAN 2.0, 0-64 for CAN-FD)
    dlc: int  # Data Length Code
    id_type: CANIDType = CANIDType.STANDARD
    frame_type: CANFrameType = CANFrameType.DATA
    timestamp: Optional[float] = None  # Optional timestamp
    
    def __post_init__(self):
        """Validate CAN frame."""
        # Validate CAN ID
        if self.id_type == CANIDType.STANDARD:
            if self.can_id > 0x7FF:
                raise ValueError(f"Standard CAN ID must be <= 0x7FF, got 0x{self.can_id:X}")
        else:  # EXTENDED
            if self.can_id > 0x1FFFFFFF:
                raise ValueError(f"Extended CAN ID must be <= 0x1FFFFFFF, got 0x{self.can_id:X}")
        
        # Validate DLC
        if self.dlc < 0 or self.dlc > 64:
            raise ValueError(f"DLC must be 0-64, got {self.dlc}")
        
        # Validate data length
        if len(self.data) > self.dlc:
            raise ValueError(f"Data length ({len(self.data)}) exceeds DLC ({self.dlc})")
    
    @classmethod
    def from_dict(cls, data: dict) -> 'CANFrame':
        """
        Create CAN frame from dictionary (e.g., from decoded TM message).
        
        Args:
            data: Dictionary with CAN frame fields
            
        Returns:
            CANFrame instance
        """
        can_id = data.get('can_id', 0)
        frame_data = data.get('data', b'')
        
        # Convert data if it's a list
        if isinstance(frame_data, list):
            frame_data = bytes(frame_data)
        
        dlc = data.get('dlc', len(frame_data))
        
        # Determine ID type
        id_type_str = data.get('id_type', 'standard')
        if isinstance(id_type_str, str):
            id_type = CANIDType(id_type_str)
        else:
            id_type = id_type_str
        
        # Determine frame type
        frame_type_str = data.get('frame_type', 'data')
        if isinstance(frame_type_str, str):
            frame_type = CANFrameType(frame_type_str)
        else:
            frame_type = frame_type_str
        
        timestamp = data.get('timestamp')
        
        return cls(
            can_id=can_id,
            data=frame_data,
            dlc=dlc,
            id_type=id_type,
            frame_type=frame_type,
            timestamp=timestamp
        )
    
    def to_dict(self) -> dict:
        """
        Convert CAN frame to dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            'can_id': self.can_id,
            'data': list(self.data),
            'dlc': self.dlc,
            'id_type': self.id_type.value,
            'frame_type': self.frame_type.value,
            'timestamp': self.timestamp
        }
    
    def __repr__(self) -> str:
        id_str = f"0x{self.can_id:03X}" if self.id_type == CANIDType.STANDARD else f"0x{self.can_id:08X}"
        data_str = self.data.hex().upper()
        return f"CANFrame(id={id_str}, dlc={self.dlc}, data={data_str})"
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        id_str = f"0x{self.can_id:03X}" if self.id_type == CANIDType.STANDARD else f"0x{self.can_id:08X}"
        data_str = ' '.join(f"{b:02X}" for b in self.data)
        type_str = self.id_type.value[0].upper()  # S or E
        return f"{id_str}  [{self.dlc}]  {data_str}  {type_str}"


@dataclass
class CANFilter:
    """
    CAN ID filter.
    
    Used to filter incoming CAN frames by ID.
    """
    
    can_id: int
    mask: int = 0x7FF  # Default mask for standard 11-bit IDs
    id_type: CANIDType = CANIDType.STANDARD
    
    def matches(self, frame: CANFrame) -> bool:
        """
        Check if frame matches this filter.
        
        Args:
            frame: CAN frame to check
            
        Returns:
            True if frame matches filter
        """
        if frame.id_type != self.id_type:
            return False
        
        return (frame.can_id & self.mask) == (self.can_id & self.mask)
    
    def __repr__(self) -> str:
        id_str = f"0x{self.can_id:03X}" if self.id_type == CANIDType.STANDARD else f"0x{self.can_id:08X}"
        mask_str = f"0x{self.mask:03X}" if self.id_type == CANIDType.STANDARD else f"0x{self.mask:08X}"
        return f"CANFilter(id={id_str}, mask={mask_str})"


class CANFilterList:
    """
    List of CAN filters.
    
    Manages multiple filters with accept/reject logic.
    """
    
    def __init__(self, mode: str = 'accept'):
        """
        Initialize filter list.
        
        Args:
            mode: 'accept' (whitelist) or 'reject' (blacklist)
        """
        self.mode = mode
        self.filters: List[CANFilter] = []
    
    def add_filter(self, can_filter: CANFilter):
        """Add a filter to the list."""
        self.filters.append(can_filter)
    
    def add_id(self, can_id: int, mask: int = 0x7FF, id_type: CANIDType = CANIDType.STANDARD):
        """
        Add a filter by CAN ID.
        
        Args:
            can_id: CAN identifier
            mask: Filter mask
            id_type: Standard or extended
        """
        self.add_filter(CANFilter(can_id, mask, id_type))
    
    def should_accept(self, frame: CANFrame) -> bool:
        """
        Check if frame should be accepted.
        
        Args:
            frame: CAN frame to check
            
        Returns:
            True if frame should be accepted
        """
        if not self.filters:
            # No filters = accept all
            return True
        
        matches_any = any(f.matches(frame) for f in self.filters)
        
        if self.mode == 'accept':
            # Whitelist: accept if matches any filter
            return matches_any
        else:  # reject
            # Blacklist: accept if doesn't match any filter
            return not matches_any
    
    def clear(self):
        """Clear all filters."""
        self.filters.clear()
    
    def __len__(self) -> int:
        return len(self.filters)
    
    def __repr__(self) -> str:
        return f"CANFilterList(mode='{self.mode}', filters={len(self.filters)})"


def dlc_to_length(dlc: int, is_can_fd: bool = False) -> int:
    """
    Convert DLC to actual data length.
    
    Args:
        dlc: Data Length Code
        is_can_fd: Whether this is CAN-FD
        
    Returns:
        Data length in bytes
    """
    if not is_can_fd:
        # Classic CAN: DLC 0-8 maps directly to length
        return min(dlc, 8)
    else:
        # CAN-FD: DLC 9-15 map to longer lengths
        if dlc <= 8:
            return dlc
        elif dlc == 9:
            return 12
        elif dlc == 10:
            return 16
        elif dlc == 11:
            return 20
        elif dlc == 12:
            return 24
        elif dlc == 13:
            return 32
        elif dlc == 14:
            return 48
        elif dlc == 15:
            return 64
        else:
            return 8


def length_to_dlc(length: int, is_can_fd: bool = False) -> int:
    """
    Convert data length to DLC.
    
    Args:
        length: Data length in bytes
        is_can_fd: Whether this is CAN-FD
        
    Returns:
        DLC value
    """
    if not is_can_fd:
        # Classic CAN: length 0-8 maps directly to DLC
        return min(length, 8)
    else:
        # CAN-FD: longer lengths map to DLC 9-15
        if length <= 8:
            return length
        elif length <= 12:
            return 9
        elif length <= 16:
            return 10
        elif length <= 20:
            return 11
        elif length <= 24:
            return 12
        elif length <= 32:
            return 13
        elif length <= 48:
            return 14
        elif length <= 64:
            return 15
        else:
            raise ValueError(f"CAN-FD data length must be <= 64, got {length}")


def encode_can_frame_binary(frame: CANFrame) -> bytes:
    """
    Encode CAN frame to binary format.

    Binary format: [4 byte CAN-ID (big-endian)][1 byte DLC][payload]

    Args:
        frame: CAN frame to encode

    Returns:
        Encoded bytes
    """
    result = bytearray()

    # CAN ID - 4 bytes big-endian
    result.extend(frame.can_id.to_bytes(4, byteorder='big'))

    # DLC - 1 byte
    result.append(frame.dlc)

    # Payload
    result.extend(frame.data)

    return bytes(result)


def decode_can_frame_binary(data: bytes) -> CANFrame:
    """
    Decode CAN frame from binary format.

    Binary format: [4 byte CAN-ID (big-endian)][1 byte DLC][payload]

    Args:
        data: Binary data to decode

    Returns:
        Decoded CAN frame

    Raises:
        ValueError: If data is too short or invalid
    """
    if len(data) < 5:
        raise ValueError(f"Data too short: {len(data)} bytes, minimum 5 required")

    # CAN ID - 4 bytes big-endian
    can_id = int.from_bytes(data[0:4], byteorder='big')

    # DLC - 1 byte
    dlc = data[4]

    if dlc > 64:
        raise ValueError(f"Invalid DLC: {dlc}, maximum 64")

    # Payload
    if len(data) < 5 + dlc:
        raise ValueError(f"Data too short for DLC={dlc}: {len(data)} bytes, expected {5 + dlc}")

    payload = data[5:5 + dlc]

    # Determine ID type
    id_type = CANIDType.EXTENDED if can_id > 0x7FF else CANIDType.STANDARD

    return CANFrame(
        can_id=can_id,
        data=payload,
        dlc=dlc,
        id_type=id_type
    )
