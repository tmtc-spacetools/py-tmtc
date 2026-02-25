"""
TCP client implementation.
"""

import socket
import threading
import time
import logging
from typing import Callable, Optional, List
from enum import Enum

from .config import NetworkConfig

logger = logging.getLogger(__name__)


class ConnectionState(str, Enum):
    """Connection state."""
    DISCONNECTED = 'disconnected'
    CONNECTING = 'connecting'
    CONNECTED = 'connected'
    RECONNECTING = 'reconnecting'
    ERROR = 'error'


class TCPClient:
    """
    TCP client implementation.

    Features:
    - Async/threaded reading with callbacks
    - Automatic reconnection
    - Thread-safe operations
    """

    def __init__(self, config: NetworkConfig):
        """
        Initialize TCP client.

        Args:
            config: Network configuration
        """
        self.config = config
        self._socket: Optional[socket.socket] = None
        self._state = ConnectionState.DISCONNECTED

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
        Connect to TCP server.

        Returns:
            True if connection successful
        """
        with self._state_lock:
            if self._state == ConnectionState.CONNECTED:
                logger.warning(f"Already connected to {self.config.host}:{self.config.port}")
                return True

            self._state = ConnectionState.CONNECTING
            self._notify_connection_state(ConnectionState.CONNECTING)

        try:
            logger.info(f"Connecting to {self.config.host}:{self.config.port} (TCP)")

            # Create socket
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            # Configure socket
            if self.config.tcp_nodelay:
                self._socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

            if self.config.tcp_keepalive:
                self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)

            if self.config.timeout is not None:
                self._socket.settimeout(self.config.timeout)

            # Connect
            self._socket.connect((self.config.host, self.config.port))

            with self._state_lock:
                self._state = ConnectionState.CONNECTED
                self._connection_time = time.time()
                self._reconnect_attempts = 0

            logger.info(f"Connected to {self.config.host}:{self.config.port}")
            self._notify_connection_state(ConnectionState.CONNECTED)

            # Start read thread
            self._stop_event.clear()
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

            return True

        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            self._last_error = e
            with self._state_lock:
                self._state = ConnectionState.ERROR
            self._notify_connection_state(ConnectionState.ERROR)
            self._notify_error(e)

            if self._socket:
                try:
                    self._socket.close()
                except:
                    pass
                self._socket = None

            # Attempt reconnection if configured
            if self.config.auto_reconnect:
                self._attempt_reconnect()

            return False

    def disconnect(self) -> bool:
        """
        Disconnect from server.

        Returns:
            True if disconnection successful
        """
        logger.info("Disconnecting from TCP server")

        # Stop read thread
        self._stop_event.set()
        if self._read_thread and self._read_thread.is_alive():
            self._read_thread.join(timeout=2.0)

        # Close socket
        if self._socket:
            try:
                self._socket.shutdown(socket.SHUT_RDWR)
                self._socket.close()
            except:
                pass
            self._socket = None

        with self._state_lock:
            self._state = ConnectionState.DISCONNECTED
            self._connection_time = None

        self._notify_connection_state(ConnectionState.DISCONNECTED)
        logger.info("Disconnected from TCP server")
        return True

    def send(self, data: bytes) -> bool:
        """
        Send data to server.

        Args:
            data: Data to send

        Returns:
            True if send successful
        """
        if not self.is_connected():
            logger.error("Cannot send: not connected")
            return False

        try:
            self._socket.sendall(data)
            self._bytes_sent += len(data)
            logger.debug(f"Sent {len(data)} bytes")
            return True

        except Exception as e:
            logger.error(f"Failed to send data: {e}")
            self._notify_error(e)
            self._handle_connection_lost(e)
            return False

    def is_connected(self) -> bool:
        """Check if connected."""
        with self._state_lock:
            return self._state == ConnectionState.CONNECTED

    def get_state(self) -> ConnectionState:
        """Get current connection state."""
        with self._state_lock:
            return self._state

    def add_data_callback(self, callback: Callable[[bytes], None]):
        """Add data received callback."""
        self._data_callbacks.append(callback)

    def add_connection_callback(self, callback: Callable[[ConnectionState], None]):
        """Add connection state change callback."""
        self._connection_callbacks.append(callback)

    def add_error_callback(self, callback: Callable[[Exception], None]):
        """Add error callback."""
        self._error_callbacks.append(callback)

    def _read_loop(self):
        """Background thread for reading data."""
        logger.debug("Read loop started")

        while not self._stop_event.is_set():
            try:
                # Read data
                data = self._socket.recv(self.config.buffer_size)

                if not data:
                    # Connection closed by peer
                    logger.info("Connection closed by peer")
                    self._handle_connection_lost(Exception("Connection closed by peer"))
                    break

                self._bytes_received += len(data)
                logger.debug(f"Received {len(data)} bytes")

                # Notify callbacks
                for callback in self._data_callbacks:
                    try:
                        callback(data)
                    except Exception as e:
                        logger.error(f"Error in data callback: {e}")

            except socket.timeout:
                continue
            except Exception as e:
                if not self._stop_event.is_set():
                    logger.error(f"Error in read loop: {e}")
                    self._handle_connection_lost(e)
                break

        logger.debug("Read loop stopped")

    def _handle_connection_lost(self, error: Exception):
        """Handle connection lost."""
        with self._state_lock:
            if self._state == ConnectionState.DISCONNECTED:
                return
            self._state = ConnectionState.ERROR

        self._last_error = error
        self._notify_connection_state(ConnectionState.ERROR)
        self._notify_error(error)

        if self.config.auto_reconnect:
            self._attempt_reconnect()

    def _attempt_reconnect(self):
        """Attempt to reconnect."""
        if self.config.reconnect_strategy == self.config.reconnect_strategy.NEVER:
            return

        max_attempts = self.config.max_reconnect_attempts
        if max_attempts > 0 and self._reconnect_attempts >= max_attempts:
            logger.error(f"Max reconnection attempts ({max_attempts}) reached")
            return

        with self._state_lock:
            self._state = ConnectionState.RECONNECTING
        self._notify_connection_state(ConnectionState.RECONNECTING)

        self._reconnect_attempts += 1
        logger.info(f"Reconnection attempt {self._reconnect_attempts}/{max_attempts if max_attempts > 0 else 'unlimited'}")

        time.sleep(self.config.reconnect_delay)
        self.connect()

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

    def get_statistics(self) -> dict:
        """Get connection statistics."""
        return {
            'bytes_sent': self._bytes_sent,
            'bytes_received': self._bytes_received,
            'connection_time': self._connection_time,
            'reconnect_attempts': self._reconnect_attempts
        }
