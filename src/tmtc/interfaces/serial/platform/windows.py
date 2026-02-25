"""
Windows-specific serial port handling.

Supports Windows 10 and 11.
"""

import serial
import serial.tools.list_ports
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class WindowsSerialPlatform:
    """Windows-specific serial port utilities."""
    
    @staticmethod
    def list_ports() -> List[dict]:
        """
        List available COM ports on Windows.
        
        Returns:
            List of dictionaries with port information
        """
        ports = []
        
        for port_info in serial.tools.list_ports.comports():
            port_dict = {
                'port': port_info.device,
                'description': port_info.description,
                'hwid': port_info.hwid,
                'vid': port_info.vid,
                'pid': port_info.pid,
                'serial_number': port_info.serial_number,
                'manufacturer': port_info.manufacturer,
                'product': port_info.product,
                'interface': port_info.interface
            }
            ports.append(port_dict)
        
        return ports
    
    @staticmethod
    def find_port_by_vid_pid(vid: int, pid: int) -> Optional[str]:
        """
        Find COM port by USB VID/PID.
        
        Args:
            vid: Vendor ID
            pid: Product ID
            
        Returns:
            Port name (e.g., "COM3") or None
        """
        for port_info in serial.tools.list_ports.comports():
            if port_info.vid == vid and port_info.pid == pid:
                return port_info.device
        
        return None
    
    @staticmethod
    def find_port_by_description(description: str) -> Optional[str]:
        """
        Find COM port by description (partial match).
        
        Args:
            description: Description string to search for
            
        Returns:
            Port name or None
        """
        description_lower = description.lower()
        
        for port_info in serial.tools.list_ports.comports():
            if description_lower in port_info.description.lower():
                return port_info.device
        
        return None
    
    @staticmethod
    def validate_port(port: str) -> bool:
        """
        Validate if a COM port exists.
        
        Args:
            port: Port name (e.g., "COM3")
            
        Returns:
            True if port exists
        """
        # Check if port follows COM pattern
        if not port.upper().startswith('COM'):
            return False
        
        # Check if port is in available ports
        available_ports = [p.device for p in serial.tools.list_ports.comports()]
        return port.upper() in [p.upper() for p in available_ports]
    
    @staticmethod
    def get_port_info(port: str) -> Optional[dict]:
        """
        Get detailed information about a COM port.
        
        Args:
            port: Port name
            
        Returns:
            Port information dictionary or None
        """
        for port_info in serial.tools.list_ports.comports():
            if port_info.device.upper() == port.upper():
                return {
                    'port': port_info.device,
                    'description': port_info.description,
                    'hwid': port_info.hwid,
                    'vid': port_info.vid,
                    'pid': port_info.pid,
                    'serial_number': port_info.serial_number,
                    'manufacturer': port_info.manufacturer,
                    'product': port_info.product,
                    'interface': port_info.interface
                }
        
        return None
    
    @staticmethod
    def get_recommended_buffer_size() -> int:
        """
        Get recommended buffer size for Windows.
        
        Returns:
            Buffer size in bytes
        """
        # Windows typically handles larger buffers well
        return 1024 * 1024  # 1MB
