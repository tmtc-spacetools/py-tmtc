"""
CAN-over-serial protocol.

Handles encoding/decoding CAN frames for serial transport.
"""

import struct
from typing import List, Optional, Tuple
import logging

from .frame import CANFrame, encode_can_frame_binary, decode_can_frame_binary

logger = logging.getLogger(__name__)


class CANProtocol:
    """
    CAN-over-serial protocol handler.
    
    Frames are transmitted over serial with:
    - Sync word (optional)
    - Frame length
    - CAN frame (ID + extended flag + data)
    - Checksum (optional)
    """
    
    DEFAULT_SYNC_WORD = b'\xAA\x55'
    
    def __init__(
        self,
        use_sync_word: bool = True,
        sync_word: bytes = DEFAULT_SYNC_WORD,
        use_checksum: bool = True
    ):
        """
        Initialize CAN protocol.
        
        Args:
            use_sync_word: Whether to use sync word
            sync_word: Sync word bytes (default: 0xAA55)
            use_checksum: Whether to use checksum
        """
        self.use_sync_word = use_sync_word
        self.sync_word = sync_word
        self.use_checksum = use_checksum
        
        # Buffer for incomplete frames
        self._buffer = b''
    
    def encode_frame(self, frame: CANFrame) -> bytes:
        """
        Encode CAN frame for serial transmission.
        
        Frame format:
        - [Sync word] (2 bytes, optional)
        - Frame length (1 byte)
        - CAN ID (4 bytes, little endian)
        - Flags (1 byte: bit 0 = extended)
        - DLC (1 byte)
        - Data (0-64 bytes)
        - [Checksum] (1 byte, optional)
        
        Args:
            frame: CAN frame to encode
            
        Returns:
            Encoded bytes for serial transmission
        """
        # Encode CAN frame to binary
        can_binary = encode_can_frame_binary(frame)
        
        # Calculate frame length (CAN binary data)
        frame_length = len(can_binary)
        
        # Build frame
        result = b''
        
        # Add sync word if enabled
        if self.use_sync_word:
            result += self.sync_word
        
        # Add frame length
        result += struct.pack('B', frame_length)
        
        # Add CAN frame data
        result += can_binary
        
        # Add checksum if enabled
        if self.use_checksum:
            checksum = self._calculate_checksum(can_binary)
            result += struct.pack('B', checksum)
        
        return result
    
    def decode_stream(self, data: bytes) -> List[CANFrame]:
        """
        Decode CAN frames from serial data stream.
        
        Args:
            data: Serial data bytes
            
        Returns:
            List of decoded CAN frames
        """
        # Add new data to buffer
        self._buffer += data
        
        frames = []
        
        while len(self._buffer) > 0:
            # Try to decode a frame
            frame, consumed = self._try_decode_frame()
            
            if frame:
                frames.append(frame)
                self._buffer = self._buffer[consumed:]
            else:
                # Not enough data or sync not found
                if consumed > 0:
                    # Skip bad data
                    self._buffer = self._buffer[consumed:]
                else:
                    # Wait for more data
                    break
        
        # Limit buffer size to prevent memory issues
        if len(self._buffer) > 10000:
            logger.warning("Buffer overflow, clearing old data")
            self._buffer = self._buffer[-1000:]
        
        return frames
    
    def _try_decode_frame(self) -> Tuple[Optional[CANFrame], int]:
        """
        Try to decode a single frame from buffer.
        
        Returns:
            Tuple of (frame, bytes_consumed)
            - frame: Decoded frame or None
            - bytes_consumed: Number of bytes to remove from buffer
        """
        pos = 0
        
        # Look for sync word if enabled
        if self.use_sync_word:
            sync_pos = self._buffer.find(self.sync_word)
            
            if sync_pos == -1:
                # No sync word found, keep last few bytes
                if len(self._buffer) > len(self.sync_word):
                    return None, len(self._buffer) - len(self.sync_word) + 1
                else:
                    return None, 0
            
            pos = sync_pos + len(self.sync_word)
        
        # Check if we have frame length byte
        if pos >= len(self._buffer):
            return None, 0
        
        # Read frame length
        frame_length = self._buffer[pos]
        pos += 1
        
        # Check if we have complete frame data
        checksum_size = 1 if self.use_checksum else 0
        required_length = pos + frame_length + checksum_size
        
        if len(self._buffer) < required_length:
            # Not enough data yet
            return None, 0
        
        # Extract frame data
        frame_data = self._buffer[pos:pos + frame_length]
        pos += frame_length
        
        # Verify checksum if enabled
        if self.use_checksum:
            expected_checksum = self._buffer[pos]
            calculated_checksum = self._calculate_checksum(frame_data)
            
            if expected_checksum != calculated_checksum:
                logger.warning(
                    f"Checksum mismatch: expected 0x{expected_checksum:02X}, "
                    f"got 0x{calculated_checksum:02X}"
                )
                # Skip this frame
                return None, pos + 1
            
            pos += 1
        
        # Decode CAN frame
        try:
            frame = decode_can_frame_binary(frame_data)
            return frame, pos
        
        except Exception as e:
            logger.error(f"Failed to decode CAN frame: {e}")
            return None, pos
    
    def _calculate_checksum(self, data: bytes) -> int:
        """
        Calculate simple XOR checksum.
        
        Args:
            data: Data to checksum
            
        Returns:
            Checksum byte
        """
        checksum = 0
        for byte in data:
            checksum ^= byte
        return checksum & 0xFF
    
    def clear_buffer(self):
        """Clear internal buffer."""
        self._buffer = b''
    
    def get_buffer_size(self) -> int:
        """Get current buffer size."""
        return len(self._buffer)


class CANProtocolStats:
    """Statistics for CAN protocol."""
    
    def __init__(self):
        self.frames_encoded = 0
        self.frames_decoded = 0
        self.bytes_sent = 0
        self.bytes_received = 0
        self.decode_errors = 0
        self.checksum_errors = 0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'frames_encoded': self.frames_encoded,
            'frames_decoded': self.frames_decoded,
            'bytes_sent': self.bytes_sent,
            'bytes_received': self.bytes_received,
            'decode_errors': self.decode_errors,
            'checksum_errors': self.checksum_errors
        }
    
    def reset(self):
        """Reset all statistics."""
        self.frames_encoded = 0
        self.frames_decoded = 0
        self.bytes_sent = 0
        self.bytes_received = 0
        self.decode_errors = 0
        self.checksum_errors = 0
