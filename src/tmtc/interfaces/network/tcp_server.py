"""
TCP server implementation.
"""

import socket
import threading
import logging
from typing import Callable, Optional, List, Dict, Tuple

from .config import NetworkConfig
from .tcp_client import ConnectionState

logger = logging.getLogger(__name__)


class TCPServer:
    """
    TCP server implementation.

    Features:
    - Multiple concurrent client connections
    - Async/threaded handling
    - Broadcast to all clients
    """

    def __init__(self, config: NetworkConfig):
        """
        Initialize TCP server.

        Args:
            config: Network configuration
        """
        self.config = config
        self._server_socket: Optional[socket.socket] = None
        self._state = ConnectionState.DISCONNECTED

        # Client management
        self._clients: Dict[Tuple[str, int], socket.socket] = {}
        self._client_threads: Dict[Tuple[str, int], threading.Thread] = {}
        self._clients_lock = threading.Lock()

        # Threading
        self._accept_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Callbacks
        self._data_callbacks: List[Callable[[bytes, Tuple[str, int]], None]] = []
        self._connection_callbacks: List[Callable[[Tuple[str, int]], None]] = []
        self._disconnection_callbacks: List[Callable[[Tuple[str, int]], None]] = []
        self._error_callbacks: List[Callable[[Exception], None]] = []

        # Statistics
        self._total_clients = 0
        self._bytes_sent = 0
        self._bytes_received = 0

    def connect(self) -> bool:
        """
        Start TCP server.

        Returns:
            True if server started successfully
        """
        if self._state == ConnectionState.CONNECTED:
            logger.warning(f"Server already running on {self.config.host}:{self.config.port}")
            return True

        try:
            logger.info(f"Starting TCP server on {self.config.host}:{self.config.port}")

            # Create server socket
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            # Configure socket
            if self.config.reuse_address:
                self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            if self.config.timeout is not None:
                self._server_socket.settimeout(self.config.timeout)

            # Bind and listen
            self._server_socket.bind((self.config.host, self.config.port))
            self._server_socket.listen(self.config.listen_backlog)

            self._state = ConnectionState.CONNECTED
            logger.info(f"TCP server listening on {self.config.host}:{self.config.port}")

            # Start accept thread
            self._stop_event.clear()
            self._accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
            self._accept_thread.start()

            return True

        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            self._state = ConnectionState.ERROR
            self._notify_error(e)

            if self._server_socket:
                try:
                    self._server_socket.close()
                except:
                    pass
                self._server_socket = None

            return False

    def disconnect(self) -> bool:
        """
        Stop TCP server.

        Returns:
            True if server stopped successfully
        """
        logger.info("Stopping TCP server")

        # Stop accept thread
        self._stop_event.set()
        if self._accept_thread and self._accept_thread.is_alive():
            self._accept_thread.join(timeout=2.0)

        # Disconnect all clients
        with self._clients_lock:
            for addr, client_socket in list(self._clients.items()):
                try:
                    client_socket.close()
                except:
                    pass
            self._clients.clear()
            self._client_threads.clear()

        # Close server socket
        if self._server_socket:
            try:
                self._server_socket.close()
            except:
                pass
            self._server_socket = None

        self._state = ConnectionState.DISCONNECTED
        logger.info("TCP server stopped")
        return True

    def send(self, data: bytes, addr: Optional[Tuple[str, int]] = None) -> bool:
        """
        Send data to client(s).

        Args:
            data: Data to send
            addr: Client address (None = broadcast to all)

        Returns:
            True if send successful
        """
        if addr:
            # Send to specific client
            with self._clients_lock:
                client_socket = self._clients.get(addr)
                if not client_socket:
                    logger.error(f"Client {addr} not found")
                    return False

            try:
                client_socket.sendall(data)
                self._bytes_sent += len(data)
                logger.debug(f"Sent {len(data)} bytes to {addr}")
                return True
            except Exception as e:
                logger.error(f"Failed to send to {addr}: {e}")
                self._handle_client_disconnect(addr)
                return False
        else:
            # Broadcast to all clients
            success = True
            with self._clients_lock:
                for client_addr, client_socket in list(self._clients.items()):
                    try:
                        client_socket.sendall(data)
                        self._bytes_sent += len(data)
                    except Exception as e:
                        logger.error(f"Failed to send to {client_addr}: {e}")
                        success = False
                        self._handle_client_disconnect(client_addr)

            logger.debug(f"Broadcast {len(data)} bytes to {len(self._clients)} clients")
            return success

    def is_connected(self) -> bool:
        """Check if server is running."""
        return self._state == ConnectionState.CONNECTED

    def get_state(self) -> ConnectionState:
        """Get server state."""
        return self._state

    def get_clients(self) -> List[Tuple[str, int]]:
        """Get list of connected client addresses."""
        with self._clients_lock:
            return list(self._clients.keys())

    def add_data_callback(self, callback: Callable[[bytes, Tuple[str, int]], None]):
        """Add data received callback (receives client address)."""
        self._data_callbacks.append(callback)

    def add_connection_callback(self, callback: Callable[[Tuple[str, int]], None]):
        """Add client connection callback."""
        self._connection_callbacks.append(callback)

    def add_disconnection_callback(self, callback: Callable[[Tuple[str, int]], None]):
        """Add client disconnection callback."""
        self._disconnection_callbacks.append(callback)

    def add_error_callback(self, callback: Callable[[Exception], None]):
        """Add error callback."""
        self._error_callbacks.append(callback)

    def _accept_loop(self):
        """Background thread for accepting connections."""
        logger.debug("Accept loop started")

        while not self._stop_event.is_set():
            try:
                # Accept connection
                client_socket, addr = self._server_socket.accept()

                # Check max clients
                with self._clients_lock:
                    if len(self._clients) >= self.config.max_clients:
                        logger.warning(f"Max clients ({self.config.max_clients}) reached, rejecting {addr}")
                        client_socket.close()
                        continue

                    self._clients[addr] = client_socket
                    self._total_clients += 1

                logger.info(f"Client connected: {addr}")
                self._notify_connection(addr)

                # Start client handler thread
                thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, addr),
                    daemon=True
                )
                self._client_threads[addr] = thread
                thread.start()

            except socket.timeout:
                continue
            except Exception as e:
                if not self._stop_event.is_set():
                    logger.error(f"Error accepting connection: {e}")
                    self._notify_error(e)

        logger.debug("Accept loop stopped")

    def _handle_client(self, client_socket: socket.socket, addr: Tuple[str, int]):
        """Handle client connection."""
        logger.debug(f"Client handler started for {addr}")

        try:
            while not self._stop_event.is_set():
                # Read data
                data = client_socket.recv(self.config.buffer_size)

                if not data:
                    # Client disconnected
                    logger.info(f"Client disconnected: {addr}")
                    break

                self._bytes_received += len(data)
                logger.debug(f"Received {len(data)} bytes from {addr}")

                # Notify callbacks
                for callback in self._data_callbacks:
                    try:
                        callback(data, addr)
                    except Exception as e:
                        logger.error(f"Error in data callback: {e}")

        except Exception as e:
            logger.error(f"Error handling client {addr}: {e}")
            self._notify_error(e)

        finally:
            self._handle_client_disconnect(addr)

        logger.debug(f"Client handler stopped for {addr}")

    def _handle_client_disconnect(self, addr: Tuple[str, int]):
        """Handle client disconnection."""
        with self._clients_lock:
            client_socket = self._clients.pop(addr, None)
            self._client_threads.pop(addr, None)

            if client_socket:
                try:
                    client_socket.close()
                except:
                    pass

        self._notify_disconnection(addr)

    def _notify_connection(self, addr: Tuple[str, int]):
        """Notify connection callbacks."""
        for callback in self._connection_callbacks:
            try:
                callback(addr)
            except Exception as e:
                logger.error(f"Error in connection callback: {e}")

    def _notify_disconnection(self, addr: Tuple[str, int]):
        """Notify disconnection callbacks."""
        for callback in self._disconnection_callbacks:
            try:
                callback(addr)
            except Exception as e:
                logger.error(f"Error in disconnection callback: {e}")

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
            client_count = len(self._clients)

        return {
            'bytes_sent': self._bytes_sent,
            'bytes_received': self._bytes_received,
            'total_clients': self._total_clients,
            'active_clients': client_count
        }
