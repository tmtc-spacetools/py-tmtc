"""
UDP client implementation.
"""

import socket
import threading
import logging
from typing import Callable, Optional, List, Tuple

from .config import NetworkConfig
from .tcp_client import ConnectionState

logger = logging.getLogger(__name__)


class UDPClient:
    """
    UDP client implementation.

    Features:
    - Send/receive UDP datagrams
    - Async/threaded reading with callbacks
    - Broadcast and multicast support
    """

    def __init__(self, config: NetworkConfig):
        """
        Initialize UDP client.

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
        self._data_callbacks: List[Callable[[bytes, Tuple[str, int]], None]] = []
        self._error_callbacks: List[Callable[[Exception], None]] = []

        # Statistics
        self._bytes_sent = 0
        self._bytes_received = 0
        self._packets_sent = 0
        self._packets_received = 0

    def connect(self) -> bool:
        """
        Initialize UDP socket.

        Returns:
            True if initialization successful
        """
        with self._state_lock:
            if self._state == ConnectionState.CONNECTED:
                logger.warning("UDP client already initialized")
                return True

            self._state = ConnectionState.CONNECTING

        try:
            logger.info(f"Initializing UDP client for {self.config.host}:{self.config.port}")

            # Create socket
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

            # Configure socket
            if self.config.reuse_address:
                self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            if self.config.udp_broadcast:
                self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

            if self.config.timeout is not None:
                self._socket.settimeout(self.config.timeout)

            # Bind to any port for receiving
            self._socket.bind(('', 0))

            # Join multicast group if configured
            if self.config.udp_multicast and self.config.multicast_group:
                mreq = socket.inet_aton(self.config.multicast_group) + socket.inet_aton('0.0.0.0')
                self._socket.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                logger.info(f"Joined multicast group {self.config.multicast_group}")

            with self._state_lock:
                self._state = ConnectionState.CONNECTED

            logger.info("UDP client initialized")

            # Start read thread
            self._stop_event.clear()
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

            return True

        except Exception as e:
            logger.error(f"Failed to initialize UDP client: {e}")
            with self._state_lock:
                self._state = ConnectionState.ERROR
            self._notify_error(e)

            if self._socket:
                try:
                    self._socket.close()
                except:
                    pass
                self._socket = None

            return False

    def disconnect(self) -> bool:
        """
        Close UDP socket.

        Returns:
            True if close successful
        """
        logger.info("Closing UDP client")

        # Stop read thread
        self._stop_event.set()
        if self._read_thread and self._read_thread.is_alive():
            self._read_thread.join(timeout=2.0)

        # Close socket
        if self._socket:
            try:
                self._socket.close()
            except:
                pass
            self._socket = None

        with self._state_lock:
            self._state = ConnectionState.DISCONNECTED

        logger.info("UDP client closed")
        return True

    def send(self, data: bytes) -> bool:
        """
        Send UDP datagram to configured host:port.

        Args:
            data: Data to send

        Returns:
            True if send successful
        """
        if not self.is_connected():
            logger.error("Cannot send: UDP client not initialized")
            return False

        try:
            sent = self._socket.sendto(data, (self.config.host, self.config.port))
            self._bytes_sent += sent
            self._packets_sent += 1
            logger.debug(f"Sent {sent} bytes to {self.config.host}:{self.config.port}")
            return True

        except Exception as e:
            logger.error(f"Failed to send data: {e}")
            self._notify_error(e)
            return False

    def send_to(self, data: bytes, host: str, port: int) -> bool:
        """
        Send UDP datagram to specific address.

        Args:
            data: Data to send
            host: Destination host
            port: Destination port

        Returns:
            True if send successful
        """
        if not self.is_connected():
            logger.error("Cannot send: UDP client not initialized")
            return False

        try:
            sent = self._socket.sendto(data, (host, port))
            self._bytes_sent += sent
            self._packets_sent += 1
            logger.debug(f"Sent {sent} bytes to {host}:{port}")
            return True

        except Exception as e:
            logger.error(f"Failed to send data: {e}")
            self._notify_error(e)
            return False

    def is_connected(self) -> bool:
        """Check if UDP client is initialized."""
        with self._state_lock:
            return self._state == ConnectionState.CONNECTED

    def get_state(self) -> ConnectionState:
        """Get current state."""
        with self._state_lock:
            return self._state

    def add_data_callback(self, callback: Callable[[bytes, Tuple[str, int]], None]):
        """
        Add data received callback.

        Args:
            callback: Function(data, (host, port))
        """
        self._data_callbacks.append(callback)

    def add_error_callback(self, callback: Callable[[Exception], None]):
        """Add error callback."""
        self._error_callbacks.append(callback)

    def _read_loop(self):
        """Background thread for reading datagrams."""
        logger.debug("Read loop started")

        while not self._stop_event.is_set():
            try:
                # Read datagram
                data, addr = self._socket.recvfrom(self.config.buffer_size)

                self._bytes_received += len(data)
                self._packets_received += 1
                logger.debug(f"Received {len(data)} bytes from {addr}")

                # Notify callbacks
                for callback in self._data_callbacks:
                    try:
                        callback(data, addr)
                    except Exception as e:
                        logger.error(f"Error in data callback: {e}")

            except socket.timeout:
                continue
            except Exception as e:
                if not self._stop_event.is_set():
                    logger.error(f"Error in read loop: {e}")
                    self._notify_error(e)
                break

        logger.debug("Read loop stopped")

    def _notify_error(self, error: Exception):
        """Notify error callbacks."""
        for callback in self._error_callbacks:
            try:
                callback(error)
            except Exception as e:
                logger.error(f"Error in error callback: {e}")

    def get_statistics(self) -> dict:
        """Get statistics."""
        return {
            'bytes_sent': self._bytes_sent,
            'bytes_received': self._bytes_received,
            'packets_sent': self._packets_sent,
            'packets_received': self._packets_received
        }
