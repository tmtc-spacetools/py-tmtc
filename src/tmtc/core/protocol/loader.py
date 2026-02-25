"""
Protocol loader for reading JSON/YAML protocol definitions.
"""

import json
import logging
from pathlib import Path
from typing import Union

from .definition import ProtocolDefinition

logger = logging.getLogger(__name__)


class ProtocolLoader:
    """Loader for JSON/YAML protocol definitions."""

    @staticmethod
    def load_from_file(filepath: Union[str, Path]) -> ProtocolDefinition:
        """
        Load protocol from JSON or YAML file.

        File format is auto-detected based on extension:
        - .json: JSON format
        - .yaml, .yml: YAML format

        Args:
            filepath: Path to protocol file

        Returns:
            ProtocolDefinition instance

        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If JSON is invalid
            ValueError: If protocol definition is invalid or YAML not available
        """
        filepath = Path(filepath)

        if not filepath.exists():
            raise FileNotFoundError(f"Protocol file not found: {filepath}")

        logger.info(f"Loading protocol from: {filepath}")

        suffix = filepath.suffix.lower()

        with open(filepath, 'r', encoding='utf-8') as f:
            if suffix in ('.yaml', '.yml'):
                try:
                    import yaml
                except ImportError:
                    raise ValueError(
                        "PyYAML is required for YAML protocol files. "
                        "Install with: pip install pyyaml"
                    )
                data = yaml.safe_load(f)
            else:
                # Default to JSON
                data = json.load(f)

        protocol = ProtocolDefinition.from_dict(data)

        logger.info(
            f"Loaded protocol '{protocol.protocol_name}' v{protocol.version} "
            f"with {len(protocol.tm_messages)} TM and {len(protocol.tc_messages)} TC messages"
        )

        return protocol
    
    @staticmethod
    def load_from_string(json_string: str) -> ProtocolDefinition:
        """
        Load protocol from JSON string.
        
        Args:
            json_string: JSON protocol definition as string
            
        Returns:
            ProtocolDefinition instance
            
        Raises:
            json.JSONDecodeError: If JSON is invalid
            ValueError: If protocol definition is invalid
        """
        data = json.loads(json_string)
        return ProtocolDefinition.from_dict(data)
    
    @staticmethod
    def load_from_dict(data: dict) -> ProtocolDefinition:
        """
        Load protocol from dictionary.
        
        Args:
            data: Protocol definition dictionary
            
        Returns:
            ProtocolDefinition instance
            
        Raises:
            ValueError: If protocol definition is invalid
        """
        return ProtocolDefinition.from_dict(data)
