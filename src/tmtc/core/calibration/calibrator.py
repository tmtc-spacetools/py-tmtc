"""
Calibration module for raw value to engineering units conversion.

Formula: calibrated = raw * slope * 10^exp + offset
"""

from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class Calibration:
    """
    Calibration handler for converting raw values to/from engineering units.
    
    Formula: calibrated = raw * slope * 10^exp + offset
    Inverse: raw = (calibrated - offset) / (slope * 10^exp)
    """
    
    def __init__(
        self,
        slope: float = 1.0,
        offset: float = 0.0,
        exp: int = 0,
        signed: bool = False,
        decimal: int = 2
    ):
        """
        Initialize calibration.
        
        Args:
            slope: Multiplication factor
            offset: Additive offset (applied after slope and exp)
            exp: Power of 10 exponent
            signed: Whether raw value is signed
            decimal: Number of decimal places for display (formatting only)
        """
        self.slope = slope
        self.offset = offset
        self.exp = exp
        self.signed = signed
        self.decimal = decimal
        self._scale_factor = slope * (10 ** exp)
    
    def raw_to_eng(self, raw_value: int) -> float:
        """
        Convert raw value to engineering units.
        
        Args:
            raw_value: Raw integer value from telemetry
            
        Returns:
            Calibrated floating point value
        """
        # calibrated = raw * slope * 10^exp + offset
        calibrated = raw_value * self._scale_factor + self.offset
        return calibrated
    
    def eng_to_raw(self, eng_value: float) -> int:
        """
        Convert engineering value to raw units (for telecommands).
        
        Args:
            eng_value: Engineering units value
            
        Returns:
            Raw integer value
        """
        # raw = (calibrated - offset) / (slope * 10^exp)
        if self._scale_factor == 0:
            logger.warning("Scale factor is zero, cannot convert eng to raw")
            return 0
        
        raw = (eng_value - self.offset) / self._scale_factor
        return int(round(raw))
    
    def format_value(self, calibrated_value: float) -> str:
        """
        Format calibrated value with specified decimal places.
        
        Args:
            calibrated_value: Calibrated value
            
        Returns:
            Formatted string
        """
        return f"{calibrated_value:.{self.decimal}f}"
    
    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> Optional['Calibration']:
        """
        Create calibration from dictionary (JSON).
        
        Args:
            config: Dictionary with calibration parameters
            
        Returns:
            Calibration instance or None if config is empty
        """
        if not config:
            return None
        
        return cls(
            slope=config.get('slope', 1.0),
            offset=config.get('offset', 0.0),
            exp=config.get('exp', 0),
            signed=config.get('signed', False),
            decimal=config.get('decimal', 2)
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert calibration to dictionary.
        
        Returns:
            Dictionary with calibration parameters
        """
        return {
            'slope': self.slope,
            'offset': self.offset,
            'exp': self.exp,
            'signed': self.signed,
            'decimal': self.decimal
        }
    
    def __repr__(self) -> str:
        return (
            f"Calibration(slope={self.slope}, offset={self.offset}, "
            f"exp={self.exp}, signed={self.signed}, decimal={self.decimal})"
        )


class NoCalibration(Calibration):
    """No-op calibration that returns raw values unchanged."""
    
    def __init__(self):
        super().__init__(slope=1.0, offset=0.0, exp=0, signed=False, decimal=0)
    
    def raw_to_eng(self, raw_value: int) -> float:
        return float(raw_value)
    
    def eng_to_raw(self, eng_value: float) -> int:
        return int(eng_value)
