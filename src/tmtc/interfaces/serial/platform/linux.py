"""
Linux-specific serial port handling.

Supports Ubuntu and other Linux distributions.
"""

import serial
import serial.tools.list_ports
import os
import stat
import glob
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class LinuxSerialPlatform:
    """Linux-specific serial port utilities."""
    
    @staticmethod
    def list_ports(include_pty: bool = True) -> List[dict]:
        """
        List available serial ports on Linux.

        Args:
            include_pty: If True, also include accessible PTY devices

        Returns:
            List of dictionaries with port information
        """
        ports = []

        # Get hardware serial ports from PySerial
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
                'interface': port_info.interface,
                'location': port_info.location if hasattr(port_info, 'location') else None
            }
            ports.append(port_dict)

        # Also include PTY devices (pseudo-terminals) for virtual serial ports
        if include_pty:
            pty_ports = LinuxSerialPlatform.list_pty_devices()
            for pty_path in pty_ports:
                ports.append({
                    'port': pty_path,
                    'description': 'Pseudo-terminal (PTY)',
                    'hwid': None,
                    'vid': None,
                    'pid': None,
                    'serial_number': None,
                    'manufacturer': None,
                    'product': None,
                    'interface': None,
                    'location': None
                })

        return ports

    @staticmethod
    def list_pty_devices() -> List[str]:
        """
        List accessible PTY (pseudo-terminal) devices.

        These are virtual serial ports often created by tools like socat,
        or used for testing purposes.

        Returns:
            List of accessible PTY device paths
        """
        pty_devices = []

        # Check /dev/pts/* devices
        pts_pattern = '/dev/pts/*'
        for pty_path in glob.glob(pts_pattern):
            # Skip ptmx (master device)
            if pty_path == '/dev/pts/ptmx':
                continue
            # Only include if accessible
            if os.access(pty_path, os.R_OK | os.W_OK):
                pty_devices.append(pty_path)

        return sorted(pty_devices)
    
    @staticmethod
    def list_tty_devices() -> List[str]:
        """
        List all TTY devices (including non-USB).
        
        Returns:
            List of device paths
        """
        devices = []
        
        # Common TTY device patterns
        patterns = [
            '/dev/ttyUSB*',
            '/dev/ttyACM*',
            '/dev/ttyS*',
            '/dev/ttyAMA*',
            '/dev/rfcomm*'
        ]
        
        for pattern in patterns:
            devices.extend(glob.glob(pattern))
        
        return sorted(devices)
    
    @staticmethod
    def find_port_by_vid_pid(vid: int, pid: int) -> Optional[str]:
        """
        Find serial port by USB VID/PID.
        
        Args:
            vid: Vendor ID
            pid: Product ID
            
        Returns:
            Port path (e.g., "/dev/ttyUSB0") or None
        """
        for port_info in serial.tools.list_ports.comports():
            if port_info.vid == vid and port_info.pid == pid:
                return port_info.device
        
        return None
    
    @staticmethod
    def find_port_by_serial_number(serial_number: str) -> Optional[str]:
        """
        Find port by USB serial number.
        
        Args:
            serial_number: USB serial number
            
        Returns:
            Port path or None
        """
        for port_info in serial.tools.list_ports.comports():
            if port_info.serial_number == serial_number:
                return port_info.device
        
        return None
    
    @staticmethod
    def find_port_by_description(description: str) -> Optional[str]:
        """
        Find port by description (partial match).
        
        Args:
            description: Description string to search for
            
        Returns:
            Port path or None
        """
        description_lower = description.lower()
        
        for port_info in serial.tools.list_ports.comports():
            if description_lower in port_info.description.lower():
                return port_info.device
        
        return None
    
    @staticmethod
    def validate_port(port: str) -> bool:
        """
        Validate if a serial port exists and is accessible.
        
        Args:
            port: Port path (e.g., "/dev/ttyUSB0")
            
        Returns:
            True if port exists and is accessible
        """
        # Check if file exists
        if not os.path.exists(port):
            return False
        
        # Check if it's a character device
        try:
            mode = os.stat(port).st_mode
            return stat.S_ISCHR(mode)
        except (OSError, IOError):
            return False
    
    @staticmethod
    def check_permissions(port: str) -> dict:
        """
        Check permissions for a serial port.
        
        Args:
            port: Port path
            
        Returns:
            Dictionary with permission information
        """
        result = {
            'exists': False,
            'readable': False,
            'writable': False,
            'user_in_dialout': False,
            'recommendations': []
        }
        
        if not os.path.exists(port):
            result['recommendations'].append(f"Port {port} does not exist")
            return result
        
        result['exists'] = True
        result['readable'] = os.access(port, os.R_OK)
        result['writable'] = os.access(port, os.W_OK)
        
        # Check if user is in dialout group (common on Linux)
        try:
            import grp
            import pwd
            
            current_user = pwd.getpwuid(os.getuid()).pw_name
            
            try:
                dialout_group = grp.getgrnam('dialout')
                result['user_in_dialout'] = current_user in dialout_group.gr_mem
                
                if not result['user_in_dialout']:
                    result['recommendations'].append(
                        f"Add user '{current_user}' to 'dialout' group: "
                        f"sudo usermod -a -G dialout {current_user}"
                    )
            except KeyError:
                # dialout group doesn't exist
                pass
        
        except ImportError:
            pass
        
        if not result['readable'] or not result['writable']:
            result['recommendations'].append(
                f"Check permissions: ls -l {port}"
            )
            result['recommendations'].append(
                "You may need to run with sudo or add your user to the appropriate group"
            )
        
        return result
    
    @staticmethod
    def get_port_info(port: str) -> Optional[dict]:
        """
        Get detailed information about a serial port.
        
        Args:
            port: Port path
            
        Returns:
            Port information dictionary or None
        """
        for port_info in serial.tools.list_ports.comports():
            if port_info.device == port:
                return {
                    'port': port_info.device,
                    'description': port_info.description,
                    'hwid': port_info.hwid,
                    'vid': port_info.vid,
                    'pid': port_info.pid,
                    'serial_number': port_info.serial_number,
                    'manufacturer': port_info.manufacturer,
                    'product': port_info.product,
                    'interface': port_info.interface,
                    'location': port_info.location if hasattr(port_info, 'location') else None
                }
        
        return None
    
    @staticmethod
    def get_recommended_buffer_size() -> int:
        """
        Get recommended buffer size for Linux.
        
        Returns:
            Buffer size in bytes
        """
        # Linux can handle large buffers efficiently
        return 1024 * 1024  # 1MB
    
    @staticmethod
    def set_low_latency(port: str) -> bool:
        """
        Attempt to set low latency mode for FTDI devices.
        
        Args:
            port: Port path
            
        Returns:
            True if successful
        """
        try:
            import fcntl
            import array
            
            # FTDI low latency flag
            TIOCGSERIAL = 0x541E
            TIOCSSERIAL = 0x541F
            ASYNC_LOW_LATENCY = 0x2000
            
            with open(port, 'r') as f:
                buf = array.array('i', [0] * 32)
                fcntl.ioctl(f.fileno(), TIOCGSERIAL, buf)
                buf[4] |= ASYNC_LOW_LATENCY
                fcntl.ioctl(f.fileno(), TIOCSSERIAL, buf)
            
            logger.info(f"Set low latency mode for {port}")
            return True
        
        except Exception as e:
            logger.warning(f"Failed to set low latency mode: {e}")
            return False
