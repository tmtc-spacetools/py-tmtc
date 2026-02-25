"""
Main serial handler with async support and reconnection.

Provides high-level interface for serial communication.
"""

import serial
import threading
import time
import logging
from typing import Callable, Optional, List
from enum import Enum

from .config import SerialConfig, ReconnectStrategy
from .buffer import RingBuffer
from .platform import SerialPlatform

logger = logging.getLogger(__name__)


class ConnectionState(str, Enum):
    """Connection state."""
    DISCONNECTED = 'disconnected'
    CONNECTING = 'connecting'
    CONNECTED = 'connected'
    RECONNECTING = 'reconnecting'
    ERROR = 'error'


class SerialHandler:
    """
    High-level serial port handler.
    
    Features:
    - Cross-platform (Windows, Linux)
    - Async/threaded reading with callbacks
    - Automatic reconnection
    - High-speed buffering (10+ Mbit/s)
    - Connection management
    - Comprehensive error handling
    """
    
    def __init__(self, config: SerialConfig):
        """
        Initialize serial handler.
        
        Args:
            config: Serial configuration
        """
        self.config = config
        self._serial: Optional[serial.Serial] = None
        self._state = ConnectionState.DISCONNECTED
        
        # Buffer for incoming data
        self._buffer = RingBuffer(
            config.buffer_size,
            config.buffer_overflow_strategy
        )
        
        # Threading
        self._read_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._state_lock = threading.Lock()
        
        # Callbacks
        self._data_callbacks: List[Callable[[bytes], None]] = []
        self._connection_callbacks: List[Callable[[ConnectionState], None]] = []
        self._error_callbacks: List[Callable[[Exception], None]] = []
        
        # Reconnection
        self._reconnect_attempts = 0
        self._last_error: Optional[Exception] = None
        
        # Statistics
        self._bytes_sent = 0
        self._bytes_received = 0
        self._connection_time: Optional[float] = None
    
    def connect(self) -> bool:
        """
        Connect to serial port.
        
        Returns:
            True if connection successful
            
        Raises:
            serial.SerialException: If connection fails
        """
        with self._state_lock:
            if self._state == ConnectionState.CONNECTED:
                logger.warning(f"Already connected to {self.config.port}")
                return True
            
            self._state = ConnectionState.CONNECTING
            self._notify_connection_state(ConnectionState.CONNECTING)
        
        try:
            logger.info(f"Connecting to {self.config.port} @ {self.config.baudrate} baud")
            
            # Validate port
            if not SerialPlatform.validate_port(self.config.port):
                raise serial.SerialException(
                    f"Port {self.config.port} not found. "
                    f"Available ports: {[p['port'] for p in SerialPlatform.list_ports()]}"
                )
            
            # Create serial connection
            self._serial = serial.Serial(
                port=self.config.port,
                baudrate=self.config.baudrate,
                bytesize=self.config.bytesize.value,
                parity=self.config.parity.value,
                stopbits=self.config.stopbits.value,
                timeout=self.config.timeout,
                write_timeout=self.config.write_timeout,
                xonxoff=self.config.xonxoff,
                rtscts=self.config.rtscts,
                dsrdtr=self.config.dsrdtr,
                inter_byte_timeout=self.config.inter_byte_timeout,
                exclusive=self.config.exclusive
            )
            
            with self._state_lock:
                self._state = ConnectionState.CONNECTED
                self._connection_time = time.time()
                self._reconnect_attempts = 0
            
            logger.info(f"Connected to {self.config.port}")
            self._notify_connection_state(ConnectionState.CONNECTED)
            
            return True
        
        except Exception as e:
            with self._state_lock:
                self._state = ConnectionState.ERROR
                self._last_error = e
            
            logger.error(f"Failed to connect to {self.config.port}: {e}")
            self._notify_connection_state(ConnectionState.ERROR)
            self._notify_error(e)
            
            raise
    
    def disconnect(self):
        """Disconnect from serial port."""
        self.stop_async_read()
        
        with self._state_lock:
            if self._serial and self._serial.is_open:
                try:
                    self._serial.close()
                    logger.info(f"Disconnected from {self.config.port}")
                except Exception as e:
                    logger.error(f"Error disconnecting: {e}")
                
                self._serial = None
            
            self._state = ConnectionState.DISCONNECTED
            self._connection_time = None
        
        self._notify_connection_state(ConnectionState.DISCONNECTED)
    
    def is_connected(self) -> bool:
        """Check if connected."""
        with self._state_lock:
            return (
                self._state == ConnectionState.CONNECTED and
                self._serial is not None and
                self._serial.is_open
            )
    
    def write(self, data: bytes) -> int:
        """
        Write data to serial port.
        
        Args:
            data: Data to write
            
        Returns:
            Number of bytes written
            
        Raises:
            serial.SerialException: If write fails
        """
        if not self.is_connected():
            raise serial.SerialException("Not connected")
        
        try:
            bytes_written = self._serial.write(data)
            self._bytes_sent += bytes_written
            return bytes_written
        
        except Exception as e:
            logger.error(f"Write error: {e}")
            self._notify_error(e)
            
            # Attempt reconnection if configured
            if self.config.auto_reconnect:
                self._attempt_reconnect()
            
            raise
    
    def read(self, size: int = 1) -> bytes:
        """
        Read data from serial port (blocking).
        
        Args:
            size: Number of bytes to read
            
        Returns:
            Data bytes
            
        Raises:
            serial.SerialException: If read fails
        """
        if not self.is_connected():
            raise serial.SerialException("Not connected")
        
        try:
            data = self._serial.read(size)
            self._bytes_received += len(data)
            return data
        
        except Exception as e:
            logger.error(f"Read error: {e}")
            self._notify_error(e)
            
            if self.config.auto_reconnect:
                self._attempt_reconnect()
            
            raise
    
    def read_all(self) -> bytes:
        """
        Read all available data from serial port.
        
        Returns:
            All available data
        """
        if not self.is_connected():
            raise serial.SerialException("Not connected")
        
        try:
            data = self._serial.read_all()
            self._bytes_received += len(data)
            return data
        
        except Exception as e:
            logger.error(f"Read error: {e}")
            self._notify_error(e)
            
            if self.config.auto_reconnect:
                self._attempt_reconnect()
            
            raise
    
    def start_async_read(self, callback: Optional[Callable[[bytes], None]] = None):
        """
        Start asynchronous reading in background thread.
        
        Args:
            callback: Optional callback for received data
        """
        if self._read_thread and self._read_thread.is_alive():
            logger.warning("Async read already running")
            return
        
        if callback:
            self.add_data_callback(callback)
        
        self._stop_event.clear()
        self._read_thread = threading.Thread(
            target=self._read_loop,
            name="SerialReadThread",
            daemon=True
        )
        self._read_thread.start()
        
        logger.info("Started async read thread")
    
    def stop_async_read(self):
        """Stop asynchronous reading."""
        if not self._read_thread:
            return
        
        self._stop_event.set()
        
        if self._read_thread.is_alive():
            self._read_thread.join(timeout=2.0)
        
        self._read_thread = None
        logger.info("Stopped async read thread")
    
    def _read_loop(self):
        """Background thread for reading data."""
        logger.info("Read loop started")
        
        while not self._stop_event.is_set():
            if not self.is_connected():
                time.sleep(0.1)
                continue
            
            try:
                # Read available data
                if self._serial.in_waiting > 0:
                    data = self._serial.read(self._serial.in_waiting or 1)
                    
                    if data:
                        self._bytes_received += len(data)
                        
                        # Write to buffer
                        self._buffer.write(data)
                        
                        # Notify callbacks
                        self._notify_data(data)
                else:
                    # Small sleep to avoid busy-waiting
                    time.sleep(0.001)  # 1ms
            
            except Exception as e:
                logger.error(f"Read loop error: {e}")
                self._notify_error(e)
                
                if self.config.auto_reconnect:
                    self._attempt_reconnect()
                else:
                    break
        
        logger.info("Read loop stopped")
    
    def _attempt_reconnect(self):
        """Attempt to reconnect to serial port."""
        if self.config.reconnect_strategy == ReconnectStrategy.NEVER:
            return
        
        with self._state_lock:
            if self._state == ConnectionState.RECONNECTING:
                return  # Already reconnecting
            
            self._state = ConnectionState.RECONNECTING
        
        self._notify_connection_state(ConnectionState.RECONNECTING)
        
        max_attempts = self.config.max_reconnect_attempts
        if max_attempts == 0:
            max_attempts = float('inf')
        
        while self._reconnect_attempts < max_attempts and not self._stop_event.is_set():
            self._reconnect_attempts += 1
            
            logger.info(
                f"Reconnection attempt {self._reconnect_attempts} "
                f"of {max_attempts if max_attempts != float('inf') else 'unlimited'}"
            )
            
            try:
                # Close existing connection
                if self._serial:
                    try:
                        self._serial.close()
                    except:
                        pass
                
                time.sleep(self.config.reconnect_delay)
                
                # Attempt reconnection
                self.connect()
                
                logger.info("Reconnection successful")
                return
            
            except Exception as e:
                logger.warning(f"Reconnection attempt failed: {e}")
        
        logger.error("Max reconnection attempts reached")
        with self._state_lock:
            self._state = ConnectionState.ERROR
    
    def read_from_buffer(self, size: Optional[int] = None, block: bool = False, timeout: Optional[float] = None) -> bytes:
        """
        Read data from internal buffer.
        
        Args:
            size: Number of bytes to read (None = all available)
            block: Block until data available
            timeout: Timeout for blocking read
            
        Returns:
            Data from buffer
        """
        return self._buffer.read(size, block, timeout)
    
    def buffer_available(self) -> int:
        """Get number of bytes available in buffer."""
        return self._buffer.available()
    
    def clear_buffer(self):
        """Clear internal buffer."""
        self._buffer.clear()
    
    def add_data_callback(self, callback: Callable[[bytes], None]):
        """Add callback for received data."""
        if callback not in self._data_callbacks:
            self._data_callbacks.append(callback)
    
    def remove_data_callback(self, callback: Callable[[bytes], None]):
        """Remove data callback."""
        if callback in self._data_callbacks:
            self._data_callbacks.remove(callback)
    
    def add_connection_callback(self, callback: Callable[[ConnectionState], None]):
        """Add callback for connection state changes."""
        if callback not in self._connection_callbacks:
            self._connection_callbacks.append(callback)
    
    def add_error_callback(self, callback: Callable[[Exception], None]):
        """Add callback for errors."""
        if callback not in self._error_callbacks:
            self._error_callbacks.append(callback)
    
    def _notify_data(self, data: bytes):
        """Notify data callbacks."""
        for callback in self._data_callbacks:
            try:
                callback(data)
            except Exception as e:
                logger.error(f"Error in data callback: {e}")
    
    def _notify_connection_state(self, state: ConnectionState):
        """Notify connection state callbacks."""
        for callback in self._connection_callbacks:
            try:
                callback(state)
            except Exception as e:
                logger.error(f"Error in connection callback: {e}")
    
    def _notify_error(self, error: Exception):
        """Notify error callbacks."""
        for callback in self._error_callbacks:
            try:
                callback(error)
            except Exception as e:
                logger.error(f"Error in error callback: {e}")
    
    def get_state(self) -> ConnectionState:
        """Get current connection state."""
        with self._state_lock:
            return self._state
    
    def get_stats(self) -> dict:
        """
        Get connection statistics.
        
        Returns:
            Statistics dictionary
        """
        stats = {
            'state': self.get_state().value,
            'bytes_sent': self._bytes_sent,
            'bytes_received': self._bytes_received,
            'reconnect_attempts': self._reconnect_attempts,
            'buffer_stats': self._buffer.get_stats()
        }
        
        if self._connection_time:
            stats['uptime'] = time.time() - self._connection_time
        
        if self._last_error:
            stats['last_error'] = str(self._last_error)
        
        return stats
    
    def reset_stats(self):
        """Reset statistics counters."""
        self._bytes_sent = 0
        self._bytes_received = 0
        self._reconnect_attempts = 0
        self._buffer.reset_stats()
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
    
    def __repr__(self) -> str:
        return (
            f"SerialHandler(port='{self.config.port}', "
            f"baudrate={self.config.baudrate}, state={self.get_state().value})"
        )
