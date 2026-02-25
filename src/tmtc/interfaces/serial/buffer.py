"""
Ring buffer implementation for high-speed serial data buffering.

Supports 10+ Mbit/s throughput with efficient memory usage.
"""

import threading
from typing import Optional
import logging

from .config import BufferOverflowStrategy

logger = logging.getLogger(__name__)


class RingBuffer:
    """
    Thread-safe ring buffer for serial data.
    
    Efficient circular buffer with configurable overflow handling.
    Designed for high-speed data streams (10+ Mbit/s).
    """
    
    def __init__(
        self,
        size: int,
        overflow_strategy: BufferOverflowStrategy = BufferOverflowStrategy.DROP_OLDEST
    ):
        """
        Initialize ring buffer.
        
        Args:
            size: Buffer size in bytes
            overflow_strategy: How to handle buffer overflow
        """
        self.size = size
        self.overflow_strategy = overflow_strategy
        self._buffer = bytearray(size)
        self._write_pos = 0
        self._read_pos = 0
        self._available = 0
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
        self._not_full = threading.Condition(self._lock)
        
        # Statistics
        self._bytes_written = 0
        self._bytes_read = 0
        self._overflow_count = 0
        self._bytes_dropped = 0
    
    def write(self, data: bytes, block: bool = False) -> int:
        """
        Write data to buffer.
        
        Args:
            data: Data to write
            block: If True, block until space available (only for BLOCK strategy)
            
        Returns:
            Number of bytes written
        """
        if not data:
            return 0
        
        data_len = len(data)
        
        with self._lock:
            # Check for overflow
            available_space = self.size - self._available
            
            if data_len > available_space:
                if self.overflow_strategy == BufferOverflowStrategy.DROP_NEWEST:
                    # Drop new data
                    self._overflow_count += 1
                    self._bytes_dropped += data_len
                    logger.warning(
                        f"Buffer overflow: dropping {data_len} bytes (DROP_NEWEST)"
                    )
                    return 0
                
                elif self.overflow_strategy == BufferOverflowStrategy.BLOCK:
                    # Block until space available
                    if block:
                        while data_len > (self.size - self._available):
                            self._not_full.wait()
                    else:
                        # Non-blocking mode with BLOCK strategy: drop data
                        self._overflow_count += 1
                        self._bytes_dropped += data_len
                        return 0
                
                elif self.overflow_strategy == BufferOverflowStrategy.DROP_OLDEST:
                    # Drop old data to make room
                    bytes_to_drop = data_len - available_space
                    self._read_pos = (self._read_pos + bytes_to_drop) % self.size
                    self._available -= bytes_to_drop
                    self._overflow_count += 1
                    self._bytes_dropped += bytes_to_drop
                    logger.warning(
                        f"Buffer overflow: dropped {bytes_to_drop} bytes (DROP_OLDEST)"
                    )
            
            # Write data to buffer
            bytes_written = 0
            for byte in data:
                self._buffer[self._write_pos] = byte
                self._write_pos = (self._write_pos + 1) % self.size
                bytes_written += 1
            
            self._available += bytes_written
            self._bytes_written += bytes_written
            
            # Notify waiting readers
            self._not_empty.notify_all()
        
        return bytes_written
    
    def read(self, size: Optional[int] = None, block: bool = True, timeout: Optional[float] = None) -> bytes:
        """
        Read data from buffer.
        
        Args:
            size: Number of bytes to read (None = all available)
            block: If True, block until data available
            timeout: Timeout for blocking read in seconds
            
        Returns:
            Data bytes
        """
        with self._lock:
            # Wait for data if blocking
            if block and self._available == 0:
                if not self._not_empty.wait(timeout):
                    return b''  # Timeout
            
            # Determine how many bytes to read
            if size is None:
                bytes_to_read = self._available
            else:
                bytes_to_read = min(size, self._available)
            
            if bytes_to_read == 0:
                return b''
            
            # Read data from buffer
            result = bytearray(bytes_to_read)
            for i in range(bytes_to_read):
                result[i] = self._buffer[self._read_pos]
                self._read_pos = (self._read_pos + 1) % self.size
            
            self._available -= bytes_to_read
            self._bytes_read += bytes_to_read
            
            # Notify waiting writers
            self._not_full.notify_all()
        
        return bytes(result)
    
    def peek(self, size: Optional[int] = None) -> bytes:
        """
        Read data without removing from buffer.
        
        Args:
            size: Number of bytes to peek (None = all available)
            
        Returns:
            Data bytes
        """
        with self._lock:
            if size is None:
                bytes_to_peek = self._available
            else:
                bytes_to_peek = min(size, self._available)
            
            if bytes_to_peek == 0:
                return b''
            
            result = bytearray(bytes_to_peek)
            read_pos = self._read_pos
            for i in range(bytes_to_peek):
                result[i] = self._buffer[read_pos]
                read_pos = (read_pos + 1) % self.size
            
            return bytes(result)
    
    def clear(self):
        """Clear all data from buffer."""
        with self._lock:
            self._write_pos = 0
            self._read_pos = 0
            self._available = 0
            self._not_full.notify_all()
    
    def available(self) -> int:
        """Get number of bytes available to read."""
        with self._lock:
            return self._available
    
    def space_available(self) -> int:
        """Get number of bytes available for writing."""
        with self._lock:
            return self.size - self._available
    
    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        with self._lock:
            return self._available == 0
    
    def is_full(self) -> bool:
        """Check if buffer is full."""
        with self._lock:
            return self._available == self.size
    
    def get_stats(self) -> dict:
        """
        Get buffer statistics.
        
        Returns:
            Dictionary with statistics
        """
        with self._lock:
            return {
                'size': self.size,
                'available': self._available,
                'space_available': self.size - self._available,
                'utilization': (self._available / self.size) * 100,
                'bytes_written': self._bytes_written,
                'bytes_read': self._bytes_read,
                'overflow_count': self._overflow_count,
                'bytes_dropped': self._bytes_dropped
            }
    
    def reset_stats(self):
        """Reset statistics counters."""
        with self._lock:
            self._bytes_written = 0
            self._bytes_read = 0
            self._overflow_count = 0
            self._bytes_dropped = 0
    
    def __len__(self) -> int:
        """Return number of bytes available."""
        return self.available()
    
    def __repr__(self) -> str:
        return f"RingBuffer(size={self.size}, available={self.available()})"
