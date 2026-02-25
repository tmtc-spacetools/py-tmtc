"""
Frame synchronization module for raw byte streams.

Provides length-field based frame synchronization for protocols where:
- Frames have sync markers
- Length field indicates payload size
- Fixed header structure
"""

from typing import List
from dataclasses import dataclass


@dataclass
class SynchronizerStats:
    """Statistics for frame synchronization."""
    frames_found: int = 0
    sync_errors: int = 0
    buffer_size: int = 0


class FrameSynchronizer:
    """
    Length-field based frame synchronizer.

    Extracts complete frames from raw byte stream using:
    - Sync marker pattern
    - Length field (big or little endian)
    - Fixed header structure

    State machine: SEARCHING → SYNCED → frame extraction → SEARCHING

    Example:
        >>> sync = FrameSynchronizer(
        ...     sync_marker=b'\\xEB\\x90',
        ...     length_offset=0,
        ...     length_size=2,
        ...     length_endian='big',
        ...     header_size=4
        ... )
        >>> frames = sync.add_data(raw_data)
        >>> for frame in frames:
        ...     process_frame(frame)
    """

    def __init__(
        self,
        sync_marker: bytes = b'\xEB\x90',
        length_offset: int = 0,
        length_size: int = 2,
        length_endian: str = 'big',
        header_size: int = 4
    ):
        """
        Initialize frame synchronizer.

        Args:
            sync_marker: Frame sync pattern
            length_offset: Offset of length field after sync (bytes)
            length_size: Size of length field (bytes)
            length_endian: Endianness of length field ('big' or 'little')
            header_size: Total header size after sync (sync not included)
        """
        self.sync_marker = sync_marker
        self.length_offset = length_offset
        self.length_size = length_size
        self.length_endian = length_endian
        self.header_size = header_size

        self.buffer = bytearray()
        self.sync_state = 'SEARCHING'
        self.frames_found = 0
        self.sync_errors = 0

    def add_data(self, data: bytes) -> List[bytes]:
        """
        Add received data and extract synchronized frames.

        Args:
            data: Received raw data

        Returns:
            List of synchronized frames (including sync marker)
        """
        self.buffer.extend(data)
        frames = []

        while len(self.buffer) > 0:
            if self.sync_state == 'SEARCHING':
                idx = self.buffer.find(self.sync_marker)

                if idx == -1:
                    # No sync found, keep last few bytes
                    if len(self.buffer) > 1000:
                        discarded = len(self.buffer) - len(self.sync_marker)
                        self.buffer = self.buffer[-len(self.sync_marker):]
                        self.sync_errors += discarded
                    break

                if idx > 0:
                    self.sync_errors += idx
                    self.buffer = self.buffer[idx:]

                self.sync_state = 'SYNCED'

            if self.sync_state == 'SYNCED':
                sync_len = len(self.sync_marker)
                min_header = sync_len + self.length_offset + self.length_size

                if len(self.buffer) < min_header:
                    break

                # Extract frame length
                length_start = sync_len + self.length_offset
                length_end = length_start + self.length_size
                length_bytes = self.buffer[length_start:length_end]
                frame_length = int.from_bytes(length_bytes, byteorder=self.length_endian)

                # Total frame size
                total_size = sync_len + self.header_size + frame_length

                if len(self.buffer) < total_size:
                    break

                # Extract frame
                frame = bytes(self.buffer[:total_size])
                frames.append(frame)
                self.frames_found += 1

                self.buffer = self.buffer[total_size:]
                self.sync_state = 'SEARCHING'

        return frames

    def get_stats(self) -> SynchronizerStats:
        """
        Get synchronization statistics.

        Returns:
            SynchronizerStats with current statistics
        """
        return SynchronizerStats(
            frames_found=self.frames_found,
            sync_errors=self.sync_errors,
            buffer_size=len(self.buffer)
        )

    def reset(self):
        """Reset synchronizer state and clear buffer."""
        self.buffer.clear()
        self.sync_state = 'SEARCHING'
        self.frames_found = 0
        self.sync_errors = 0
