"""
Base field classes for protocol definition.
"""

from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from enum import Enum
import struct
import logging

from ..calibration import Calibration, NoCalibration

logger = logging.getLogger(__name__)


@dataclass
class BitFieldDefinition:
    """Definition of a single bitfield within a byte."""
    name: str
    bit_offset: int
    bit_length: int
    field_type: str = 'uint'  # 'uint' or 'bool'
    enum_values: Optional[Dict[int, str]] = None
    description: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BitFieldDefinition':
        """Create from dictionary."""
        enum_values = None
        if 'enum' in data:
            # Convert string keys to int
            enum_values = {int(k): v for k, v in data['enum'].items()}

        return cls(
            name=data['name'],
            bit_offset=data.get('bit_offset', 0),
            bit_length=data.get('bit_length', 1),
            field_type=data.get('type', 'uint'),
            enum_values=enum_values,
            description=data.get('description')
        )

    def extract(self, byte_value: int) -> Any:
        """Extract this bitfield's value from a byte."""
        mask = ((1 << self.bit_length) - 1) << self.bit_offset
        raw_value = (byte_value & mask) >> self.bit_offset

        if self.field_type == 'bool':
            return bool(raw_value)
        elif self.enum_values and raw_value in self.enum_values:
            return self.enum_values[raw_value]
        else:
            return raw_value


class FieldType(str, Enum):
    """Supported field types."""
    UINT8 = "uint8"
    UINT16 = "uint16"
    UINT32 = "uint32"
    UINT64 = "uint64"
    INT8 = "int8"
    INT16 = "int16"
    INT32 = "int32"
    INT64 = "int64"
    FLOAT32 = "float32"
    FLOAT64 = "float64"
    SELECT = "select"
    STRING = "string"
    ARRAY = "array"


# Struct format mapping
STRUCT_FORMAT = {
    FieldType.UINT8: 'B',
    FieldType.UINT16: 'H',
    FieldType.UINT32: 'I',
    FieldType.UINT64: 'Q',
    FieldType.INT8: 'b',
    FieldType.INT16: 'h',
    FieldType.INT32: 'i',
    FieldType.INT64: 'q',
    FieldType.FLOAT32: 'f',
    FieldType.FLOAT64: 'd',
}


class Field:
    """
    Base field definition.
    
    Represents a single field in a TM/TC message payload.
    """
    
    def __init__(
        self,
        name: str,
        field_type: Union[str, FieldType],
        pos: int,
        length: int,
        calibration: Optional[Calibration] = None,
        endianness: str = 'little'
    ):
        """
        Initialize field.
        
        Args:
            name: Field name
            field_type: Field type (uint8, int16, float32, etc.)
            pos: Position in payload (bytes)
            length: Length in bytes
            calibration: Optional calibration
            endianness: Byte order ('little' or 'big')
        """
        self.name = name
        self.field_type = FieldType(field_type) if isinstance(field_type, str) else field_type
        self.pos = pos
        self.length = length
        self.calibration = calibration or NoCalibration()
        self.endianness = endianness
    
    def decode(self, data: bytes, apply_calibration: bool = True) -> Any:
        """
        Decode field from bytes.
        
        Args:
            data: Raw bytes
            apply_calibration: Apply calibration if available
            
        Returns:
            Decoded value (calibrated if apply_calibration=True)
        """
        raise NotImplementedError("Subclasses must implement decode()")
    
    def encode(self, value: Any, is_calibrated: bool = True) -> bytes:
        """
        Encode field to bytes.
        
        Args:
            value: Value to encode
            is_calibrated: Whether value is in engineering units (needs inverse calibration)
            
        Returns:
            Encoded bytes
        """
        raise NotImplementedError("Subclasses must implement encode()")
    
    @classmethod
    def from_dict(cls, field_dict: Dict[str, Any], default_endianness: str = 'little') -> 'Field':
        """
        Create field from dictionary (JSON).

        Args:
            field_dict: Field definition dictionary
            default_endianness: Default byte order

        Returns:
            Field instance
        """
        # Check for bitfield first (takes precedence)
        if field_dict.get('bitfield') and field_dict.get('bitfields'):
            return BitFieldByte.from_dict(field_dict, default_endianness)

        # Variable-length field whose byte count comes from another field's value
        if 'length_from' in field_dict:
            return LengthReferencedField.from_dict(field_dict, default_endianness)

        field_type = FieldType(field_dict['type'])
        calibration_dict = field_dict.get('calibration')
        calibration = Calibration.from_dict(calibration_dict) if calibration_dict else None
        endianness = field_dict.get('endianness', default_endianness)

        # enum shorthand on any primitive field → promote to SelectField
        # Accepts: enum: {0: IDLE, 1: RUNNING, 2: BRAKING}
        if 'enum' in field_dict:
            values = [{'name': name, 'value': int(k)}
                      for k, name in field_dict['enum'].items()]
            promoted = {**field_dict, 'type': 'select', 'values': values}
            return SelectField.from_dict(promoted, default_endianness)

        # Select appropriate field class based on type
        if field_type == FieldType.SELECT:
            return SelectField.from_dict(field_dict, default_endianness)
        elif field_type == FieldType.STRING:
            return StringField.from_dict(field_dict, default_endianness)
        elif field_type == FieldType.ARRAY:
            return ArrayField.from_dict(field_dict, default_endianness)
        else:
            return PrimitiveField(
                name=field_dict['name'],
                field_type=field_type,
                pos=field_dict['pos'],
                length=field_dict['length'],
                calibration=calibration,
                endianness=endianness
            )
    
    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(name='{self.name}', type={self.field_type}, "
            f"pos={self.pos}, length={self.length})"
        )


class PrimitiveField(Field):
    """Field for primitive numeric types (uint, int, float)."""
    
    def decode(self, data: bytes, apply_calibration: bool = True) -> Union[int, float]:
        """Decode primitive numeric field."""
        if len(data) < self.length:
            raise ValueError(
                f"Insufficient data for field '{self.name}': "
                f"expected {self.length} bytes, got {len(data)}"
            )
        
        field_data = data[:self.length]
        
        # Get struct format
        fmt = STRUCT_FORMAT.get(self.field_type)
        if not fmt:
            raise ValueError(f"Unsupported field type: {self.field_type}")
        
        # Add endianness prefix
        endian_prefix = '<' if self.endianness == 'little' else '>'
        format_str = endian_prefix + fmt
        
        try:
            raw_value = struct.unpack(format_str, field_data)[0]
        except struct.error as e:
            raise ValueError(f"Failed to unpack field '{self.name}': {e}")
        
        # Apply calibration if requested and available
        if apply_calibration and not isinstance(self.calibration, NoCalibration):
            return self.calibration.raw_to_eng(int(raw_value))
        
        return raw_value
    
    def encode(self, value: Any, is_calibrated: bool = True) -> bytes:
        """Encode primitive numeric field."""
        # Apply inverse calibration if needed
        if is_calibrated and not isinstance(self.calibration, NoCalibration):
            raw_value = self.calibration.eng_to_raw(float(value))
        else:
            raw_value = value
        
        # Get struct format
        fmt = STRUCT_FORMAT.get(self.field_type)
        if not fmt:
            raise ValueError(f"Unsupported field type: {self.field_type}")
        
        # Add endianness prefix
        endian_prefix = '<' if self.endianness == 'little' else '>'
        format_str = endian_prefix + fmt
        
        try:
            return struct.pack(format_str, raw_value)
        except struct.error as e:
            raise ValueError(f"Failed to pack field '{self.name}': {e}")


class SelectField(Field):
    """Field for enum/select types with text mapping."""
    
    def __init__(
        self,
        name: str,
        pos: int,
        length: int,
        values: List[Dict[str, Any]],
        endianness: str = 'little'
    ):
        """
        Initialize select field.
        
        Args:
            name: Field name
            pos: Position in payload
            length: Length in bytes
            values: List of {name, value} mappings
            endianness: Byte order
        """
        super().__init__(name, FieldType.SELECT, pos, length, None, endianness)
        self.values = {v['value']: v['name'] for v in values}
        self.reverse_values = {v['name']: v['value'] for v in values}
    
    def decode(self, data: bytes, apply_calibration: bool = True) -> str:
        """Decode select field to text."""
        if len(data) < self.length:
            raise ValueError(
                f"Insufficient data for field '{self.name}': "
                f"expected {self.length} bytes, got {len(data)}"
            )
        
        # Decode as unsigned integer
        field_data = data[:self.length]
        endian_prefix = '<' if self.endianness == 'little' else '>'
        
        # Use appropriate unsigned format based on length
        if self.length == 1:
            fmt = 'B'
        elif self.length == 2:
            fmt = 'H'
        elif self.length == 4:
            fmt = 'I'
        elif self.length == 8:
            fmt = 'Q'
        else:
            raise ValueError(f"Unsupported select field length: {self.length}")
        
        raw_value = struct.unpack(endian_prefix + fmt, field_data)[0]
        
        # Map to text
        text_value = self.values.get(raw_value)
        if text_value is None:
            logger.warning(
                f"Unknown value {raw_value} for select field '{self.name}', "
                f"returning raw value"
            )
            return str(raw_value)
        
        return text_value
    
    def encode(self, value: Union[str, int], is_calibrated: bool = True) -> bytes:
        """Encode select field from text or integer."""
        # Convert text to value if needed
        if isinstance(value, str):
            raw_value = self.reverse_values.get(value)
            if raw_value is None:
                raise ValueError(
                    f"Unknown text value '{value}' for select field '{self.name}'"
                )
        else:
            raw_value = value
        
        # Encode as unsigned integer
        endian_prefix = '<' if self.endianness == 'little' else '>'
        
        if self.length == 1:
            fmt = 'B'
        elif self.length == 2:
            fmt = 'H'
        elif self.length == 4:
            fmt = 'I'
        elif self.length == 8:
            fmt = 'Q'
        else:
            raise ValueError(f"Unsupported select field length: {self.length}")
        
        return struct.pack(endian_prefix + fmt, raw_value)
    
    @classmethod
    def from_dict(cls, field_dict: Dict[str, Any], default_endianness: str = 'little') -> 'SelectField':
        """Create select field from dictionary."""
        return cls(
            name=field_dict['name'],
            pos=field_dict['pos'],
            length=field_dict['length'],
            values=field_dict['values'],
            endianness=field_dict.get('endianness', default_endianness)
        )


class StringField(Field):
    """Field for string types."""
    
    def __init__(
        self,
        name: str,
        pos: int,
        length: int,
        encoding: str = 'utf-8',
        null_terminated: bool = False,
        endianness: str = 'little'
    ):
        """
        Initialize string field.
        
        Args:
            name: Field name
            pos: Position in payload
            length: Max length in bytes
            encoding: String encoding (default: utf-8)
            null_terminated: Whether string is null-terminated
            endianness: Byte order (for length prefix if used)
        """
        super().__init__(name, FieldType.STRING, pos, length, None, endianness)
        self.encoding = encoding
        self.null_terminated = null_terminated
    
    def decode(self, data: bytes, apply_calibration: bool = True) -> str:
        """Decode string field."""
        if len(data) < self.length:
            raise ValueError(
                f"Insufficient data for field '{self.name}': "
                f"expected {self.length} bytes, got {len(data)}"
            )
        
        field_data = data[:self.length]
        
        # Handle null-terminated strings
        if self.null_terminated:
            null_pos = field_data.find(b'\x00')
            if null_pos != -1:
                field_data = field_data[:null_pos]
        
        try:
            return field_data.decode(self.encoding).rstrip('\x00')
        except UnicodeDecodeError as e:
            logger.warning(f"Failed to decode string field '{self.name}': {e}")
            return field_data.hex()
    
    def encode(self, value: str, is_calibrated: bool = True) -> bytes:
        """Encode string field."""
        encoded = value.encode(self.encoding)
        
        # Truncate or pad to fixed length
        if len(encoded) > self.length:
            logger.warning(
                f"String '{value}' too long for field '{self.name}', truncating"
            )
            encoded = encoded[:self.length]
        elif len(encoded) < self.length:
            # Pad with null bytes
            encoded += b'\x00' * (self.length - len(encoded))
        
        return encoded
    
    @classmethod
    def from_dict(cls, field_dict: Dict[str, Any], default_endianness: str = 'little') -> 'StringField':
        """Create string field from dictionary."""
        return cls(
            name=field_dict['name'],
            pos=field_dict['pos'],
            length=field_dict['length'],
            encoding=field_dict.get('encoding', 'utf-8'),
            null_terminated=field_dict.get('null_terminated', False),
            endianness=field_dict.get('endianness', default_endianness)
        )


class ArrayField(Field):
    """Field for array types."""
    
    def __init__(
        self,
        name: str,
        pos: int,
        length: int,
        element_type: Union[str, FieldType],
        element_length: int,
        count: Optional[int] = None,
        calibration: Optional[Calibration] = None,
        endianness: str = 'little'
    ):
        """
        Initialize array field.
        
        Args:
            name: Field name
            pos: Position in payload
            length: Total length in bytes
            element_type: Type of array elements
            element_length: Length of each element in bytes
            count: Number of elements (if None, calculated from length)
            calibration: Optional calibration for elements
            endianness: Byte order
        """
        super().__init__(name, FieldType.ARRAY, pos, length, calibration, endianness)
        self.element_type = FieldType(element_type) if isinstance(element_type, str) else element_type
        self.element_length = element_length
        self.count = count or (length // element_length)
    
    def decode(self, data: bytes, apply_calibration: bool = True) -> List[Any]:
        """Decode array field."""
        if len(data) < self.length:
            raise ValueError(
                f"Insufficient data for field '{self.name}': "
                f"expected {self.length} bytes, got {len(data)}"
            )
        
        result = []
        for i in range(self.count):
            offset = i * self.element_length
            element_data = data[offset:offset + self.element_length]
            
            # Create temporary field for element
            element_field = PrimitiveField(
                name=f"{self.name}[{i}]",
                field_type=self.element_type,
                pos=0,
                length=self.element_length,
                calibration=self.calibration,
                endianness=self.endianness
            )
            
            element_value = element_field.decode(element_data, apply_calibration)
            result.append(element_value)
        
        return result
    
    def encode(self, values: List[Any], is_calibrated: bool = True) -> bytes:
        """Encode array field."""
        if len(values) != self.count:
            raise ValueError(
                f"Array length mismatch for field '{self.name}': "
                f"expected {self.count}, got {len(values)}"
            )
        
        result = b''
        for i, value in enumerate(values):
            element_field = PrimitiveField(
                name=f"{self.name}[{i}]",
                field_type=self.element_type,
                pos=0,
                length=self.element_length,
                calibration=self.calibration,
                endianness=self.endianness
            )
            result += element_field.encode(value, is_calibrated)
        
        return result
    
    @classmethod
    def from_dict(cls, field_dict: Dict[str, Any], default_endianness: str = 'little') -> 'ArrayField':
        """Create array field from dictionary."""
        calibration_dict = field_dict.get('calibration')
        calibration = Calibration.from_dict(calibration_dict) if calibration_dict else None

        return cls(
            name=field_dict['name'],
            pos=field_dict['pos'],
            length=field_dict['length'],
            element_type=field_dict['element_type'],
            element_length=field_dict['element_length'],
            count=field_dict.get('count'),
            calibration=calibration,
            endianness=field_dict.get('endianness', default_endianness)
        )


class BitFieldByte(Field):
    """Field for bytes containing packed bitfields."""

    def __init__(
        self,
        name: str,
        pos: int,
        bitfields: List[BitFieldDefinition],
        endianness: str = 'little'
    ):
        """
        Initialize bitfield byte.

        Args:
            name: Field name
            pos: Position in payload
            bitfields: List of bitfield definitions
            endianness: Byte order (typically not relevant for single byte)
        """
        super().__init__(name, FieldType.UINT8, pos, 1, None, endianness)
        self.bitfields = bitfields

    def decode(self, data: bytes, apply_calibration: bool = True) -> int:
        """Decode the raw byte value."""
        if len(data) < 1:
            raise ValueError(f"Insufficient data for bitfield '{self.name}'")
        return data[0]

    def decode_bitfields(self, data: bytes) -> Dict[str, Any]:
        """Decode all bitfields from the byte."""
        if len(data) < 1:
            raise ValueError(f"Insufficient data for bitfield '{self.name}'")

        byte_value = data[0]
        result = {}

        for bf in self.bitfields:
            result[bf.name] = bf.extract(byte_value)

        return result

    def encode(self, value: Any, is_calibrated: bool = True) -> bytes:
        """Encode bitfield byte."""
        if isinstance(value, dict):
            # Encode from dict of bitfield values
            byte_value = 0
            for bf in self.bitfields:
                if bf.name in value:
                    bf_value = value[bf.name]
                    if isinstance(bf_value, bool):
                        bf_value = 1 if bf_value else 0
                    elif isinstance(bf_value, str) and bf.enum_values:
                        # Reverse lookup enum
                        for k, v in bf.enum_values.items():
                            if v == bf_value:
                                bf_value = k
                                break
                    byte_value |= (bf_value & ((1 << bf.bit_length) - 1)) << bf.bit_offset
            return bytes([byte_value])
        else:
            # Encode raw byte value
            return bytes([int(value) & 0xFF])

    @classmethod
    def from_dict(cls, field_dict: Dict[str, Any], default_endianness: str = 'little') -> 'BitFieldByte':
        """Create bitfield byte from dictionary."""
        bitfields = []
        for bf_data in field_dict.get('bitfields', []):
            bitfields.append(BitFieldDefinition.from_dict(bf_data))

        return cls(
            name=field_dict['name'],
            pos=field_dict['pos'],
            bitfields=bitfields,
            endianness=field_dict.get('endianness', default_endianness)
        )


class LengthReferencedField(Field):
    """A byte-array field whose actual length is given by another field's decoded value.

    YAML example::

        - name: data
          pos: 9
          type: uint8_array
          length_from: dlc   # name of the already-decoded field that holds the count
          max_length: 8      # upper bound; also used as the declared length in MessageDefinition
    """

    def __init__(
        self,
        name: str,
        pos: int,
        max_length: int,
        length_from: str,
        endianness: str = 'little',
    ):
        super().__init__(name, FieldType.ARRAY, pos, max_length, None, endianness)
        self.max_length = max_length
        self.length_from = length_from  # name of the peer field providing actual length

    # ------------------------------------------------------------------
    # decode / encode
    # ------------------------------------------------------------------

    def decode(self, data: bytes, apply_calibration: bool = True) -> bytes:
        """Decode up to *max_length* bytes (fallback when actual length is unknown)."""
        return bytes(data[:min(self.max_length, len(data))])

    def decode_with_length(self, data: bytes, actual_length: int) -> bytes:
        """Decode exactly *actual_length* bytes (clamped to max_length and available data)."""
        n = min(actual_length, self.max_length, len(data))
        return bytes(data[:n])

    def encode(self, value: Any, is_calibrated: bool = True) -> bytes:
        """Encode a bytes / list-of-ints value; length is taken from the value itself."""
        if isinstance(value, (bytes, bytearray)):
            return bytes(value[:self.max_length])
        if isinstance(value, (list, tuple)):
            return bytes(value[:self.max_length])
        raise TypeError(f"LengthReferencedField '{self.name}': expected bytes or list, got {type(value)}")

    # ------------------------------------------------------------------
    # construction
    # ------------------------------------------------------------------

    @classmethod
    def from_dict(cls, field_dict: Dict[str, Any], default_endianness: str = 'little') -> 'LengthReferencedField':
        return cls(
            name=field_dict['name'],
            pos=field_dict['pos'],
            max_length=field_dict.get('max_length', field_dict.get('length', 8)),
            length_from=field_dict['length_from'],
            endianness=field_dict.get('endianness', default_endianness),
        )
