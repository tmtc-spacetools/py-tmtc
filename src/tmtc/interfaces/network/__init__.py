"""
Network Interface for TM/TC Communication.

High-performance network interface supporting TCP and UDP protocols.
"""

from .config import (
    NetworkConfig,
    Protocol,
    Role,
    BufferOverflowStrategy,
    ReconnectStrategy
)
from .handler import NetworkHandler
from .tcp_client import TCPClient, ConnectionState
from .tcp_server import TCPServer
from .udp_client import UDPClient
from .udp_server import UDPServer

__version__ = '0.1.0'

__all__ = [
    'NetworkConfig',
    'NetworkHandler',
    'Protocol',
    'Role',
    'BufferOverflowStrategy',
    'ReconnectStrategy',
    'ConnectionState',
    'TCPClient',
    'TCPServer',
    'UDPClient',
    'UDPServer',
]
