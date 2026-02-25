"""
Configuration management for TMTC Application.
"""

import yaml
from typing import Dict, Any, Optional
from pathlib import Path


class TMTCConfig:
    """Configuration container for TMTC Application."""

    def __init__(self, data: Dict[str, Any]):
        """
        Initialize configuration from dictionary.

        Args:
            data: Configuration dictionary from YAML
        """
        self.data = data

        # Extract main sections
        self.protocol = data.get('protocol', {})
        self.serial = data.get('serial', {})
        self.can = data.get('can', {})
        self.api = data.get('api', {})
        self.logging = data.get('logging', {})
        self.middleware = data.get('middleware', {})

    @property
    def protocol_file(self) -> Optional[str]:
        """Get protocol file path."""
        return self.protocol.get('file')

    @property
    def serial_port(self) -> Optional[str]:
        """Get serial port."""
        return self.serial.get('port')

    @property
    def serial_baudrate(self) -> int:
        """Get serial baudrate."""
        return self.serial.get('baudrate', 115200)

    @property
    def serial_auto_connect(self) -> bool:
        """Get serial auto-connect setting."""
        return self.serial.get('auto_connect', False)

    @property
    def can_enabled(self) -> bool:
        """Check if CAN is enabled."""
        return self.can.get('enabled', False)

    @property
    def can_rx_message_name(self) -> Optional[str]:
        """Get CAN RX message name."""
        return self.can.get('rx_message_name', 'can_rx')

    @property
    def can_tx_message_name(self) -> Optional[str]:
        """Get CAN TX message name."""
        return self.can.get('tx_message_name', 'can_tx')

    @property
    def api_enabled(self) -> bool:
        """Check if API is enabled."""
        return self.api.get('enabled', True)

    @property
    def api_host(self) -> str:
        """Get API host."""
        return self.api.get('host', '0.0.0.0')

    @property
    def api_port(self) -> int:
        """Get API port."""
        return self.api.get('port', 5000)

    @property
    def api_debug(self) -> bool:
        """Get API debug mode."""
        return self.api.get('debug', False)

    @property
    def log_level(self) -> str:
        """Get log level."""
        return self.logging.get('level', 'INFO')

    @property
    def log_file(self) -> Optional[str]:
        """Get log file path."""
        return self.logging.get('file')

    @property
    def middleware_config(self) -> Dict[str, Any]:
        """Get middleware configuration."""
        return self.middleware


def load_config(config_path: str) -> TMTCConfig:
    """
    Load configuration from YAML file.

    Args:
        config_path: Path to YAML configuration file

    Returns:
        TMTCConfig object

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is invalid
    """
    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(path, 'r') as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError("Configuration file must contain a YAML dictionary")

    return TMTCConfig(data)


def get_default_config() -> Dict[str, Any]:
    """
    Get default configuration dictionary.

    Returns:
        Default configuration as dictionary
    """
    return {
        'protocol': {
            'file': 'protocol.json'
        },
        'serial': {
            'port': None,
            'baudrate': 115200,
            'auto_connect': False
        },
        'can': {
            'enabled': False,
            'rx_message_name': 'can_rx',
            'tx_message_name': 'can_tx'
        },
        'api': {
            'enabled': True,
            'host': '0.0.0.0',
            'port': 5000,
            'debug': False
        },
        'logging': {
            'level': 'INFO',
            'file': None
        },
        'middleware': {
            'mqtt': {
                'enabled': False
            },
            'links_and_nodes': {
                'enabled': False
            }
        }
    }
