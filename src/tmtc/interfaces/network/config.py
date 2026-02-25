"""
Network configuration module.

Defines configuration options for network connections.
"""

from dataclasses import dataclass
from typing import Optional, Literal
from enum import Enum


class Protocol(str, Enum):
    """Network protocol."""
    TCP = 'tcp'
    UDP = 'udp'


class Role(str, Enum):
    """Network role."""
    CLIENT = 'client'
    SERVER = 'server'


class BufferOverflowStrategy(str, Enum):
    """Strategy for handling buffer overflow."""
    DROP_OLDEST = 'drop_oldest'
    DROP_NEWEST = 'drop_newest'
    BLOCK = 'block'


class ReconnectStrategy(str, Enum):
    """Reconnection strategy."""
    NEVER = 'never'
    ALWAYS = 'always'
    ON_ERROR = 'on_error'


@dataclass
class NetworkConfig:
    """
    Network configuration.

    Comprehensive configuration for network connections.
    """

    # Connection parameters
    protocol: Protocol  # TCP or UDP
    host: str  # IP address or hostname
    port: int  # Port number
    role: Role = Role.CLIENT  # Client or Server

    # Socket settings
    timeout: Optional[float] = 5.0  # Socket timeout in seconds (None = blocking)
    buffer_size: int = 8192  # Receive buffer size
    max_buffer_size: int = 10 * 1024 * 1024  # 10MB hard limit
    buffer_overflow_strategy: BufferOverflowStrategy = BufferOverflowStrategy.DROP_OLDEST

    # TCP-specific settings
    tcp_nodelay: bool = True  # Disable Nagle's algorithm (lower latency)
    tcp_keepalive: bool = True  # Enable TCP keepalive
    tcp_keepalive_idle: int = 60  # Seconds before sending keepalive probes
    tcp_keepalive_interval: int = 10  # Interval between keepalive probes
    tcp_keepalive_count: int = 3  # Number of failed probes before closing

    # Server settings
    listen_backlog: int = 5  # Server listen backlog
    max_clients: int = 10  # Maximum concurrent clients (TCP server)

    # UDP-specific settings
    udp_broadcast: bool = False  # Enable UDP broadcast
    udp_multicast: bool = False  # Enable UDP multicast
    multicast_group: Optional[str] = None  # Multicast group address

    # Connection management
    auto_reconnect: bool = False  # Auto-reconnect on disconnect (client only)
    reconnect_strategy: ReconnectStrategy = ReconnectStrategy.NEVER
    reconnect_delay: float = 1.0  # Seconds between reconnect attempts
    max_reconnect_attempts: int = 3  # 0 = infinite

    # Advanced settings
    reuse_address: bool = True  # Enable SO_REUSEADDR
    reuse_port: bool = False  # Enable SO_REUSEPORT (Linux only)

    def __post_init__(self):
        """Validate configuration."""
        # Convert string enums to proper types
        if isinstance(self.protocol, str):
            self.protocol = Protocol(self.protocol)

        if isinstance(self.role, str):
            self.role = Role(self.role)

        if isinstance(self.buffer_overflow_strategy, str):
            self.buffer_overflow_strategy = BufferOverflowStrategy(self.buffer_overflow_strategy)

        if isinstance(self.reconnect_strategy, str):
            self.reconnect_strategy = ReconnectStrategy(self.reconnect_strategy)

        # Validate port
        if not 1 <= self.port <= 65535:
            raise ValueError(f"Port must be between 1 and 65535, got {self.port}")

        # Validate buffer sizes
        if self.buffer_size <= 0:
            raise ValueError("buffer_size must be positive")

        if self.buffer_size > self.max_buffer_size:
            raise ValueError(
                f"buffer_size ({self.buffer_size}) exceeds "
                f"max_buffer_size ({self.max_buffer_size})"
            )

        # Validate multicast settings
        if self.udp_multicast and not self.multicast_group:
            raise ValueError("multicast_group required when udp_multicast is enabled")

    @classmethod
    def from_dict(cls, config_dict: dict) -> 'NetworkConfig':
        """
        Create configuration from dictionary.

        Args:
            config_dict: Configuration dictionary

        Returns:
            NetworkConfig instance
        """
        return cls(**config_dict)

    def to_dict(self) -> dict:
        """
        Convert configuration to dictionary.

        Returns:
            Configuration dictionary
        """
        return {
            'protocol': self.protocol.value,
            'host': self.host,
            'port': self.port,
            'role': self.role.value,
            'timeout': self.timeout,
            'buffer_size': self.buffer_size,
            'max_buffer_size': self.max_buffer_size,
            'buffer_overflow_strategy': self.buffer_overflow_strategy.value,
            'tcp_nodelay': self.tcp_nodelay,
            'tcp_keepalive': self.tcp_keepalive,
            'tcp_keepalive_idle': self.tcp_keepalive_idle,
            'tcp_keepalive_interval': self.tcp_keepalive_interval,
            'tcp_keepalive_count': self.tcp_keepalive_count,
            'listen_backlog': self.listen_backlog,
            'max_clients': self.max_clients,
            'udp_broadcast': self.udp_broadcast,
            'udp_multicast': self.udp_multicast,
            'multicast_group': self.multicast_group,
            'auto_reconnect': self.auto_reconnect,
            'reconnect_strategy': self.reconnect_strategy.value,
            'reconnect_delay': self.reconnect_delay,
            'max_reconnect_attempts': self.max_reconnect_attempts,
            'reuse_address': self.reuse_address,
            'reuse_port': self.reuse_port
        }

    def __repr__(self) -> str:
        return (
            f"NetworkConfig(protocol={self.protocol.value}, "
            f"role={self.role.value}, host='{self.host}', port={self.port})"
        )
