"""
Checksum calculation module.

Supports various checksum algorithms for frame validation.
"""

from typing import Optional
import struct
import logging

logger = logging.getLogger(__name__)


class ChecksumCalculator:
    """Base class for checksum calculators."""
    
    def calculate(self, data: bytes) -> int:
        """
        Calculate checksum for data.
        
        Args:
            data: Input bytes
            
        Returns:
            Checksum value as integer
        """
        raise NotImplementedError("Subclasses must implement calculate()")
    
    def verify(self, data: bytes, expected: int) -> bool:
        """
        Verify checksum.
        
        Args:
            data: Input bytes
            expected: Expected checksum value
            
        Returns:
            True if checksum matches
        """
        calculated = self.calculate(data)
        return calculated == expected


class CRC16CCITT(ChecksumCalculator):
    """
    CRC-16-CCITT calculator.
    
    Polynomial: 0x1021
    Initial value: 0xFFFF (configurable)
    Final XOR: 0x0000 (configurable)
    """
    
    def __init__(self, initial_value: int = 0xFFFF, final_xor: int = 0x0000):
        """
        Initialize CRC-16-CCITT calculator.
        
        Args:
            initial_value: Initial CRC value (default 0xFFFF)
            final_xor: Final XOR value (default 0x0000)
        """
        self.initial_value = initial_value
        self.final_xor = final_xor
        self._table = self._generate_table()
    
    def _generate_table(self) -> list:
        """Generate CRC lookup table."""
        table = []
        poly = 0x1021
        
        for i in range(256):
            crc = i << 8
            for _ in range(8):
                if crc & 0x8000:
                    crc = (crc << 1) ^ poly
                else:
                    crc = crc << 1
                crc &= 0xFFFF
            table.append(crc)
        
        return table
    
    def calculate(self, data: bytes) -> int:
        """Calculate CRC-16-CCITT."""
        crc = self.initial_value
        
        for byte in data:
            tbl_idx = ((crc >> 8) ^ byte) & 0xFF
            crc = ((crc << 8) ^ self._table[tbl_idx]) & 0xFFFF
        
        return crc ^ self.final_xor


class CRC16IBM(ChecksumCalculator):
    """
    CRC-16-IBM (also known as CRC-16-ANSI).
    
    Polynomial: 0x8005
    Initial value: 0x0000
    """
    
    def __init__(self, initial_value: int = 0x0000, final_xor: int = 0x0000):
        self.initial_value = initial_value
        self.final_xor = final_xor
        self._table = self._generate_table()
    
    def _generate_table(self) -> list:
        """Generate CRC lookup table."""
        table = []
        poly = 0x8005
        
        for i in range(256):
            crc = i
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ poly
                else:
                    crc = crc >> 1
            table.append(crc)
        
        return table
    
    def calculate(self, data: bytes) -> int:
        """Calculate CRC-16-IBM."""
        crc = self.initial_value
        
        for byte in data:
            tbl_idx = (crc ^ byte) & 0xFF
            crc = (crc >> 8) ^ self._table[tbl_idx]
        
        return crc ^ self.final_xor


class CRC32(ChecksumCalculator):
    """
    CRC-32 calculator (IEEE 802.3).
    
    Polynomial: 0xEDB88320 (reversed)
    Initial value: 0xFFFFFFFF
    Final XOR: 0xFFFFFFFF
    """
    
    def __init__(self, initial_value: int = 0xFFFFFFFF, final_xor: int = 0xFFFFFFFF):
        self.initial_value = initial_value
        self.final_xor = final_xor
        self._table = self._generate_table()
    
    def _generate_table(self) -> list:
        """Generate CRC lookup table."""
        table = []
        poly = 0xEDB88320
        
        for i in range(256):
            crc = i
            for _ in range(8):
                if crc & 0x00000001:
                    crc = (crc >> 1) ^ poly
                else:
                    crc = crc >> 1
            table.append(crc)
        
        return table
    
    def calculate(self, data: bytes) -> int:
        """Calculate CRC-32."""
        crc = self.initial_value
        
        for byte in data:
            tbl_idx = (crc ^ byte) & 0xFF
            crc = (crc >> 8) ^ self._table[tbl_idx]
        
        return (crc ^ self.final_xor) & 0xFFFFFFFF


class XORChecksum(ChecksumCalculator):
    """Simple XOR checksum."""
    
    def calculate(self, data: bytes) -> int:
        """Calculate XOR checksum."""
        result = 0
        for byte in data:
            result ^= byte
        return result


class SimpleSum(ChecksumCalculator):
    """Simple 8-bit sum checksum."""
    
    def calculate(self, data: bytes) -> int:
        """Calculate simple sum (8-bit)."""
        return sum(data) & 0xFF


def get_checksum_calculator(
    checksum_type: str,
    initial_value: Optional[str] = None,
    final_xor: Optional[str] = None
) -> ChecksumCalculator:
    """
    Get appropriate checksum calculator.
    
    Args:
        checksum_type: Type of checksum (crc16_ccitt, crc16_ibm, crc32, xor, sum8)
        initial_value: Initial value as hex string (e.g., "0xFFFF")
        final_xor: Final XOR value as hex string
        
    Returns:
        ChecksumCalculator instance
        
    Raises:
        ValueError: If checksum type is unsupported
    """
    # Parse hex values
    init_val = None
    if initial_value:
        init_val = int(initial_value, 16)
    
    final_xor_val = None
    if final_xor:
        final_xor_val = int(final_xor, 16)
    
    checksum_type = checksum_type.lower()
    
    if checksum_type == 'crc16_ccitt':
        kwargs = {}
        if init_val is not None:
            kwargs['initial_value'] = init_val
        if final_xor_val is not None:
            kwargs['final_xor'] = final_xor_val
        return CRC16CCITT(**kwargs)
    
    elif checksum_type == 'crc16_ibm':
        kwargs = {}
        if init_val is not None:
            kwargs['initial_value'] = init_val
        if final_xor_val is not None:
            kwargs['final_xor'] = final_xor_val
        return CRC16IBM(**kwargs)
    
    elif checksum_type == 'crc32':
        kwargs = {}
        if init_val is not None:
            kwargs['initial_value'] = init_val
        if final_xor_val is not None:
            kwargs['final_xor'] = final_xor_val
        return CRC32(**kwargs)
    
    elif checksum_type == 'xor':
        return XORChecksum()
    
    elif checksum_type == 'sum8':
        return SimpleSum()
    
    else:
        raise ValueError(f"Unsupported checksum type: {checksum_type}")
