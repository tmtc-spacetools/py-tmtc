"""
Main network handler with unified interface.
"""

import logging
from typing import Callable, Optional, List, Tuple, Union

from .config import NetworkConfig, Protocol, Role
from .tcp_client import TCPClient, ConnectionState
from .tcp_server import TCPServer
from .udp_client import UDPClient
from .udp_server import UDPServer

logger = logging.getLogger(__name__)


class NetworkHandler:
    """
    Unified network handler.

    Provides a simple interface that works with any protocol/role combination.
    Automatically selects the appropriate implementation based on configuration.
    """

    def __init__(self, config: NetworkConfig):
        """
        Initialize network handler.

        Args:
            config: Network configuration
        """
        self.config = config

        # Select implementation based on protocol and role
        if config.protocol == Protocol.TCP:
            if config.role == Role.CLIENT:
                self._impl = TCPClient(config)
            else:
                self._impl = TCPServer(config)
        else:  # UDP
            if config.role == Role.CLIENT:
                self._impl = UDPClient(config)
            else:
                self._impl = UDPServer(config)

        logger.info(f"NetworkHandler initialized: {config}")

    def connect(self) -> bool:
        """
        Connect/start the network handler.

        Returns:
            True if successful
        """
        return self._impl.connect()

    def disconnect(self) -> bool:
        """
        Disconnect/stop the network handler.

        Returns:
            True if successful
        """
        return self._impl.disconnect()

    def send(self, data: bytes, addr: Optional[Tuple[str, int]] = None) -> bool:
        """
        Send data.

        Args:
            data: Data to send
            addr: Optional address (for servers to send to specific client)

        Returns:
            True if successful
        """
        return self._impl.send(data, addr) if addr else self._impl.send(data)

    def is_connected(self) -> bool:
        """Check if connected/running."""
        return self._impl.is_connected()

    def get_state(self) -> ConnectionState:
        """Get current connection state."""
        return self._impl.get_state()

    def add_data_callback(self, callback: Union[Callable[[bytes], None], Callable[[bytes, Tuple[str, int]], None]]):
        """
        Add data received callback.

        For clients: callback(data)
        For servers: callback(data, client_addr)
        """
        self._impl.add_data_callback(callback)

    def add_connection_callback(self, callback: Union[Callable[[ConnectionState], None], Callable[[Tuple[str, int]], None]]):
        """
        Add connection callback.

        For TCP clients: callback(state)
        For TCP servers: callback(client_addr)
        """
        if hasattr(self._impl, 'add_connection_callback'):
            self._impl.add_connection_callback(callback)

    def add_disconnection_callback(self, callback: Callable[[Tuple[str, int]], None]):
        """
        Add disconnection callback (TCP server only).

        Args:
            callback: Function(client_addr)
        """
        if hasattr(self._impl, 'add_disconnection_callback'):
            self._impl.add_disconnection_callback(callback)

    def add_error_callback(self, callback: Callable[[Exception], None]):
        """Add error callback."""
        self._impl.add_error_callback(callback)

    def get_statistics(self) -> dict:
        """Get connection statistics."""
        return self._impl.get_statistics()

    def get_clients(self) -> List[Tuple[str, int]]:
        """
        Get connected clients (server only).

        Returns:
            List of client addresses
        """
        if hasattr(self._impl, 'get_clients'):
            return self._impl.get_clients()
        return []

    def __repr__(self) -> str:
        return f"NetworkHandler({self.config})"
