"""
CAN Frame Stream Parser.

Parses CAN frames from a continuous byte stream with configurable frame format.

Default binary format: [4 byte CAN-ID (big-endian)][1 byte DLC][payload]

Example frame (hex):
  00 00 01 23  08  01 02 03 04 05 06 07 08
  |---------|  |   |----------------------|
   CAN-ID    DLC         Payload (8 bytes)
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from .frame import CANFrame, CANIDType


@dataclass
class FrameDefinition:
    """
    Configurable CAN frame format definition.

    Defines positions and sizes of CAN-ID, DLC, and payload fields.
    """
    # CAN-ID field
    can_id_pos: int = 0
    can_id_length: int = 4
    can_id_endianness: str = 'big'

    # DLC field
    dlc_pos: int = 4
    dlc_length: int = 1

    # Payload field
    payload_pos: int = 5
    # payload length is determined by DLC value

    @property
    def header_size(self) -> int:
        """Minimum bytes needed before payload (up to and including DLC)."""
        return self.payload_pos

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FrameDefinition':
        """Create from dictionary (e.g., YAML config)."""
        result = cls()

        if 'can_id' in data:
            can_id = data['can_id']
            result.can_id_pos = can_id.get('pos', result.can_id_pos)
            result.can_id_length = can_id.get('length', result.can_id_length)
            result.can_id_endianness = can_id.get('endianness', result.can_id_endianness)

        if 'dlc' in data:
            dlc = data['dlc']
            result.dlc_pos = dlc.get('pos', result.dlc_pos)
            result.dlc_length = dlc.get('length', result.dlc_length)

        if 'payload' in data:
            payload = data['payload']
            result.payload_pos = payload.get('pos', result.payload_pos)

        return result

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'can_id': {
                'pos': self.can_id_pos,
                'length': self.can_id_length,
                'endianness': self.can_id_endianness
            },
            'dlc': {
                'pos': self.dlc_pos,
                'length': self.dlc_length
            },
            'payload': {
                'pos': self.payload_pos
            }
        }


class CANParser:
    """
    Streaming parser for CAN frames with configurable format.

    Handles continuous byte streams and extracts complete CAN frames.
    """

    MAX_DLC = 64  # CAN-FD maximum

    def __init__(
        self,
        frame_def: Optional[FrameDefinition] = None,
        max_buffer_size: int = 4096
    ):
        """
        Initialize parser.

        Args:
            frame_def: Frame format definition (uses default if None)
            max_buffer_size: Maximum buffer size before truncation
        """
        self.frame_def = frame_def or FrameDefinition()
        self._buffer = bytearray()
        self._max_buffer_size = max_buffer_size
        self._frames_parsed = 0
        self._bytes_processed = 0

    @classmethod
    def from_config(cls, config: Dict[str, Any], max_buffer_size: int = 4096) -> 'CANParser':
        """
        Create parser from config dictionary.

        Args:
            config: Configuration dict with optional 'frame' key
            max_buffer_size: Maximum buffer size

        Returns:
            Configured CANParser instance
        """
        frame_def = None
        if 'frame' in config:
            frame_def = FrameDefinition.from_dict(config['frame'])
        return cls(frame_def=frame_def, max_buffer_size=max_buffer_size)

    def _extract_can_id(self, data: bytes) -> int:
        """Extract CAN-ID from frame data."""
        start = self.frame_def.can_id_pos
        end = start + self.frame_def.can_id_length
        id_bytes = data[start:end]
        return int.from_bytes(id_bytes, byteorder=self.frame_def.can_id_endianness)

    def _extract_dlc(self, data: bytes) -> int:
        """Extract DLC from frame data."""
        start = self.frame_def.dlc_pos
        end = start + self.frame_def.dlc_length
        dlc_bytes = data[start:end]
        return int.from_bytes(dlc_bytes, byteorder='big')

    def _extract_payload(self, data: bytes, dlc: int) -> bytes:
        """Extract payload from frame data."""
        start = self.frame_def.payload_pos
        return data[start:start + dlc]

    def feed(self, data: bytes) -> List[CANFrame]:
        """
        Feed raw bytes into the parser and return any complete frames.

        Args:
            data: Raw bytes from the serial/CAN interface

        Returns:
            List of complete CANFrame objects
        """
        self._buffer.extend(data)
        self._bytes_processed += len(data)

        frames = []
        header_size = self.frame_def.header_size

        while len(self._buffer) >= header_size:
            # Extract DLC to determine frame size
            dlc = self._extract_dlc(bytes(self._buffer))

            # Validate DLC
            if dlc > self.MAX_DLC:
                # Invalid DLC, skip one byte and try again
                self._buffer.pop(0)
                continue

            # Check if we have complete frame
            frame_size = self.frame_def.payload_pos + dlc
            if len(self._buffer) < frame_size:
                break  # Need more data

            # Extract frame data
            frame_data = bytes(self._buffer[:frame_size])

            try:
                can_id = self._extract_can_id(frame_data)
                payload = self._extract_payload(frame_data, dlc)

                # Determine ID type
                id_type = CANIDType.EXTENDED if can_id > 0x7FF else CANIDType.STANDARD

                frame = CANFrame(
                    can_id=can_id,
                    data=payload,
                    dlc=dlc,
                    id_type=id_type
                )
                frames.append(frame)
                self._frames_parsed += 1
            except (ValueError, IndexError):
                # Invalid frame, skip one byte
                self._buffer.pop(0)
                continue

            # Remove processed bytes
            del self._buffer[:frame_size]

        # Prevent buffer overflow
        if len(self._buffer) > self._max_buffer_size:
            self._buffer = self._buffer[-header_size:]

        return frames

    def parse_single(self, data: bytes) -> Optional[CANFrame]:
        """
        Parse a single complete frame from bytes.

        Args:
            data: Bytes containing exactly one CAN frame

        Returns:
            CANFrame if valid, None otherwise
        """
        header_size = self.frame_def.header_size

        if len(data) < header_size:
            return None

        try:
            dlc = self._extract_dlc(data)
            if dlc > self.MAX_DLC:
                return None

            frame_size = self.frame_def.payload_pos + dlc
            if len(data) < frame_size:
                return None

            can_id = self._extract_can_id(data)
            payload = self._extract_payload(data, dlc)
            id_type = CANIDType.EXTENDED if can_id > 0x7FF else CANIDType.STANDARD

            return CANFrame(
                can_id=can_id,
                data=payload,
                dlc=dlc,
                id_type=id_type
            )
        except (ValueError, IndexError):
            return None

    def build_frame(self, can_id: int, payload: bytes) -> bytes:
        """
        Build raw frame bytes from CAN ID and payload using current frame definition.

        Args:
            can_id: CAN identifier
            payload: Data payload (0-64 bytes)

        Returns:
            Raw bytes according to frame definition
        """
        dlc = len(payload)
        if dlc > self.MAX_DLC:
            raise ValueError(f"Payload too large: {dlc} > {self.MAX_DLC}")

        # Calculate frame size
        frame_size = self.frame_def.payload_pos + dlc
        frame = bytearray(frame_size)

        # Write CAN-ID
        id_bytes = can_id.to_bytes(
            self.frame_def.can_id_length,
            byteorder=self.frame_def.can_id_endianness
        )
        start = self.frame_def.can_id_pos
        frame[start:start + len(id_bytes)] = id_bytes

        # Write DLC
        dlc_bytes = dlc.to_bytes(self.frame_def.dlc_length, byteorder='big')
        start = self.frame_def.dlc_pos
        frame[start:start + len(dlc_bytes)] = dlc_bytes

        # Write payload
        start = self.frame_def.payload_pos
        frame[start:start + dlc] = payload

        return bytes(frame)

    def reset(self):
        """Clear the internal buffer."""
        self._buffer.clear()

    @property
    def stats(self) -> dict:
        """Return parser statistics."""
        return {
            "frames_parsed": self._frames_parsed,
            "bytes_processed": self._bytes_processed,
            "buffer_size": len(self._buffer)
        }
