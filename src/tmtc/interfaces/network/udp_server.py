"""
UDP server implementation.
"""

import socket
import threading
import logging
from typing import Callable, Optional, List, Tuple, Set

from .config import NetworkConfig
from .tcp_client import ConnectionState

logger = logging.getLogger(__name__)


class UDPServer:
    """
    UDP server implementation.

    Features:
    - Receive UDP datagrams
    - Send replies to specific clients
    - Broadcast to known clients
    """

    def __init__(self, config: NetworkConfig):
        """
        Initialize UDP server.

        Args:
            config: Network configuration
        """
        self.config = config
        self._socket: Optional[socket.socket] = None
        self._state = ConnectionState.DISCONNECTED

        # Client tracking
        self._known_clients: Set[Tuple[str, int]] = set()
        self._clients_lock = threading.Lock()

        # Threading
        self._read_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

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
        Start UDP server.

        Returns:
            True if server started successfully
        """
        if self._state == ConnectionState.CONNECTED:
            logger.warning(f"UDP server already running on {self.config.host}:{self.config.port}")
            return True

        try:
            logger.info(f"Starting UDP server on {self.config.host}:{self.config.port}")

            # Create socket
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

            # Configure socket
            if self.config.reuse_address:
                self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            if self.config.udp_broadcast:
                self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

            if self.config.timeout is not None:
                self._socket.settimeout(self.config.timeout)

            # Bind to port
            self._socket.bind((self.config.host, self.config.port))

            # Join multicast group if configured
            if self.config.udp_multicast and self.config.multicast_group:
                mreq = socket.inet_aton(self.config.multicast_group) + socket.inet_aton('0.0.0.0')
                self._socket.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                logger.info(f"Joined multicast group {self.config.multicast_group}")

            self._state = ConnectionState.CONNECTED
            logger.info(f"UDP server listening on {self.config.host}:{self.config.port}")

            # Start read thread
            self._stop_event.clear()
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

            return True

        except Exception as e:
            logger.error(f"Failed to start UDP server: {e}")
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
        Stop UDP server.

        Returns:
            True if server stopped successfully
        """
        logger.info("Stopping UDP server")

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

        self._state = ConnectionState.DISCONNECTED
        logger.info("UDP server stopped")
        return True

    def send(self, data: bytes, addr: Optional[Tuple[str, int]] = None) -> bool:
        """
        Send UDP datagram.

        Args:
            data: Data to send
            addr: Client address (None = broadcast to all known clients)

        Returns:
            True if send successful
        """
        if not self.is_connected():
            logger.error("Cannot send: UDP server not running")
            return False

        if addr:
            # Send to specific client
            try:
                sent = self._socket.sendto(data, addr)
                self._bytes_sent += sent
                self._packets_sent += 1
                logger.debug(f"Sent {sent} bytes to {addr}")
                return True
            except Exception as e:
                logger.error(f"Failed to send to {addr}: {e}")
                self._notify_error(e)
                return False
        else:
            # Broadcast to all known clients
            success = True
            with self._clients_lock:
                clients = list(self._known_clients)

            for client_addr in clients:
                try:
                    sent = self._socket.sendto(data, client_addr)
                    self._bytes_sent += sent
                    self._packets_sent += 1
                except Exception as e:
                    logger.error(f"Failed to send to {client_addr}: {e}")
                    success = False

            logger.debug(f"Broadcast {len(data)} bytes to {len(clients)} clients")
            return success

    def is_connected(self) -> bool:
        """Check if server is running."""
        return self._state == ConnectionState.CONNECTED

    def get_state(self) -> ConnectionState:
        """Get server state."""
        return self._state

    def get_clients(self) -> List[Tuple[str, int]]:
        """Get list of known client addresses."""
        with self._clients_lock:
            return list(self._known_clients)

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

                # Track client
                with self._clients_lock:
                    if addr not in self._known_clients:
                        self._known_clients.add(addr)
                        logger.info(f"New client discovered: {addr}")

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
        """Get server statistics."""
        with self._clients_lock:
            client_count = len(self._known_clients)

        return {
            'bytes_sent': self._bytes_sent,
            'bytes_received': self._bytes_received,
            'packets_sent': self._packets_sent,
            'packets_received': self._packets_received,
            'known_clients': client_count
        }
