"""
Serial configuration module.

Defines configuration options for serial connections.
"""

from dataclasses import dataclass, field
from typing import Optional, Literal
from enum import Enum


class BaudRate(int, Enum):
    """Standard baud rates."""
    BAUD_110 = 110
    BAUD_300 = 300
    BAUD_600 = 600
    BAUD_1200 = 1200
    BAUD_2400 = 2400
    BAUD_4800 = 4800
    BAUD_9600 = 9600
    BAUD_14400 = 14400
    BAUD_19200 = 19200
    BAUD_38400 = 38400
    BAUD_57600 = 57600
    BAUD_115200 = 115200
    BAUD_128000 = 128000
    BAUD_230400 = 230400
    BAUD_256000 = 256000
    BAUD_460800 = 460800
    BAUD_500000 = 500000
    BAUD_576000 = 576000
    BAUD_921600 = 921600
    BAUD_1000000 = 1000000
    BAUD_1152000 = 1152000
    BAUD_1500000 = 1500000
    BAUD_2000000 = 2000000
    BAUD_2500000 = 2500000
    BAUD_3000000 = 3000000
    BAUD_3500000 = 3500000
    BAUD_4000000 = 4000000


class Parity(str, Enum):
    """Serial parity options."""
    NONE = 'N'
    EVEN = 'E'
    ODD = 'O'
    MARK = 'M'
    SPACE = 'S'


class StopBits(float, Enum):
    """Serial stop bits options."""
    ONE = 1.0
    ONE_POINT_FIVE = 1.5
    TWO = 2.0


class ByteSize(int, Enum):
    """Serial byte size options."""
    FIVEBITS = 5
    SIXBITS = 6
    SEVENBITS = 7
    EIGHTBITS = 8


class FlowControl(str, Enum):
    """Flow control options."""
    NONE = 'none'
    HARDWARE = 'hardware'  # RTS/CTS
    SOFTWARE = 'software'  # XON/XOFF


class BufferOverflowStrategy(str, Enum):
    """Strategy for handling buffer overflow."""
    DROP_OLDEST = 'drop_oldest'  # Drop oldest data, keep newest
    DROP_NEWEST = 'drop_newest'  # Keep old data, drop new
    BLOCK = 'block'  # Block until space available (may cause slowdown)


class ReconnectStrategy(str, Enum):
    """Reconnection strategy."""
    NEVER = 'never'  # Don't auto-reconnect
    ALWAYS = 'always'  # Always try to reconnect
    ON_ERROR = 'on_error'  # Reconnect only on errors


@dataclass
class SerialConfig:
    """
    Serial port configuration.
    
    Comprehensive configuration for serial port connections.
    """
    
    # Connection parameters
    port: str  # e.g., "COM3" or "/dev/ttyUSB0"
    baudrate: int = 115200
    bytesize: ByteSize = ByteSize.EIGHTBITS
    parity: Parity = Parity.NONE
    stopbits: StopBits = StopBits.ONE
    
    # Timeout settings
    timeout: Optional[float] = 1.0  # Read timeout in seconds (None = blocking)
    write_timeout: Optional[float] = 1.0  # Write timeout in seconds
    
    # Flow control
    flow_control: FlowControl = FlowControl.NONE
    xonxoff: bool = False  # Software flow control
    rtscts: bool = False  # Hardware flow control
    dsrdtr: bool = False  # DSR/DTR flow control
    
    # Buffer settings
    buffer_size: int = 1024 * 1024  # 1MB default
    max_buffer_size: int = 10 * 1024 * 1024  # 10MB hard limit
    buffer_overflow_strategy: BufferOverflowStrategy = BufferOverflowStrategy.DROP_OLDEST
    
    # Connection management
    auto_reconnect: bool = False
    reconnect_strategy: ReconnectStrategy = ReconnectStrategy.NEVER
    reconnect_delay: float = 1.0  # Seconds between reconnect attempts
    max_reconnect_attempts: int = 3  # 0 = infinite
    
    # Advanced settings
    exclusive: bool = False  # Exclusive access (Linux only)
    inter_byte_timeout: Optional[float] = None  # Timeout between bytes
    
    def __post_init__(self):
        """Validate configuration."""
        # Validate buffer sizes
        if self.buffer_size <= 0:
            raise ValueError("buffer_size must be positive")
        
        if self.buffer_size > self.max_buffer_size:
            raise ValueError(
                f"buffer_size ({self.buffer_size}) exceeds "
                f"max_buffer_size ({self.max_buffer_size})"
            )
        
        # Set flow control flags based on flow_control setting
        if self.flow_control == FlowControl.HARDWARE:
            self.rtscts = True
            self.xonxoff = False
        elif self.flow_control == FlowControl.SOFTWARE:
            self.xonxoff = True
            self.rtscts = False
        else:  # NONE
            self.rtscts = False
            self.xonxoff = False
    
    @classmethod
    def from_dict(cls, config_dict: dict) -> 'SerialConfig':
        """
        Create configuration from dictionary.
        
        Args:
            config_dict: Configuration dictionary
            
        Returns:
            SerialConfig instance
        """
        # Convert string enums to proper types
        if 'parity' in config_dict and isinstance(config_dict['parity'], str):
            config_dict['parity'] = Parity(config_dict['parity'])
        
        if 'stopbits' in config_dict:
            config_dict['stopbits'] = StopBits(config_dict['stopbits'])
        
        if 'bytesize' in config_dict:
            config_dict['bytesize'] = ByteSize(config_dict['bytesize'])
        
        if 'flow_control' in config_dict and isinstance(config_dict['flow_control'], str):
            config_dict['flow_control'] = FlowControl(config_dict['flow_control'])
        
        if 'buffer_overflow_strategy' in config_dict:
            config_dict['buffer_overflow_strategy'] = BufferOverflowStrategy(
                config_dict['buffer_overflow_strategy']
            )
        
        if 'reconnect_strategy' in config_dict:
            config_dict['reconnect_strategy'] = ReconnectStrategy(
                config_dict['reconnect_strategy']
            )
        
        return cls(**config_dict)
    
    def to_dict(self) -> dict:
        """
        Convert configuration to dictionary.
        
        Returns:
            Configuration dictionary
        """
        return {
            'port': self.port,
            'baudrate': self.baudrate,
            'bytesize': self.bytesize.value,
            'parity': self.parity.value,
            'stopbits': self.stopbits.value,
            'timeout': self.timeout,
            'write_timeout': self.write_timeout,
            'flow_control': self.flow_control.value,
            'xonxoff': self.xonxoff,
            'rtscts': self.rtscts,
            'dsrdtr': self.dsrdtr,
            'buffer_size': self.buffer_size,
            'max_buffer_size': self.max_buffer_size,
            'buffer_overflow_strategy': self.buffer_overflow_strategy.value,
            'auto_reconnect': self.auto_reconnect,
            'reconnect_strategy': self.reconnect_strategy.value,
            'reconnect_delay': self.reconnect_delay,
            'max_reconnect_attempts': self.max_reconnect_attempts,
            'exclusive': self.exclusive,
            'inter_byte_timeout': self.inter_byte_timeout
        }
    
    def __repr__(self) -> str:
        return (
            f"SerialConfig(port='{self.port}', baudrate={self.baudrate}, "
            f"buffer_size={self.buffer_size})"
        )
