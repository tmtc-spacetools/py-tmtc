"""Frame handling module for parsing and building frames."""

from .parser import FrameParser, Frame
from .builder import FrameBuilder
from .checksum import (
    ChecksumCalculator,
    CRC16CCITT,
    CRC16IBM,
    CRC32,
    XORChecksum,
    SimpleSum,
    get_checksum_calculator
)
from .synchronizer import FrameSynchronizer, SynchronizerStats

__all__ = [
    'FrameParser',
    'Frame',
    'FrameBuilder',
    'ChecksumCalculator',
    'CRC16CCITT',
    'CRC16IBM',
    'CRC32',
    'XORChecksum',
    'SimpleSum',
    'get_checksum_calculator',
    'FrameSynchronizer',
    'SynchronizerStats'
]
