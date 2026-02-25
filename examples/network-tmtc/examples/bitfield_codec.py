#!/usr/bin/env python3
"""
Bit-field codec for encoding and decoding sub-byte fields.

Supports:
- 1-bit bool fields
- N-bit uint fields (with or without enum)
- Multiple bit-fields packed in a single byte
"""

import json
from typing import Any, Dict, List, Optional, Union


class BitField:
    """Represents a single bit-field within a byte."""

    def __init__(
        self,
        name: str,
        bit_offset: int,
        bit_length: int,
        field_type: str,
        description: str = "",
        enum: Optional[Dict[str, str]] = None
    ):
        """
        Initialize bit-field.

        Args:
            name: Field name
            bit_offset: Bit position (0 = LSB, 7 = MSB)
            bit_length: Number of bits
            field_type: "bool" or "uint"
            description: Field description
            enum: Optional enum mapping for display
        """
        self.name = name
        self.bit_offset = bit_offset
        self.bit_length = bit_length
        self.field_type = field_type
        self.description = description
        self.enum = enum or {}

        # Calculate bit mask
        self.mask = ((1 << bit_length) - 1) << bit_offset

    def decode(self, byte_value: int) -> Union[int, bool]:
        """
        Extract field value from byte.

        Args:
            byte_value: Byte value to decode

        Returns:
            Field value (int or bool)
        """
        # Extract bits
        value = (byte_value & self.mask) >> self.bit_offset

        # Convert to bool if needed
        if self.field_type == "bool":
            return bool(value)

        return value

    def encode(self, field_value: Union[int, bool]) -> int:
        """
        Encode field value to byte bits.

        Args:
            field_value: Value to encode

        Returns:
            Byte value with field bits set
        """
        if self.field_type == "bool":
            field_value = 1 if field_value else 0

        # Validate range
        max_value = (1 << self.bit_length) - 1
        if field_value < 0 or field_value > max_value:
            raise ValueError(
                f"Field '{self.name}' value {field_value} out of range "
                f"(0-{max_value} for {self.bit_length} bits)"
            )

        # Shift to position and mask
        return (field_value << self.bit_offset) & self.mask

    def get_display_value(self, raw_value: Union[int, bool]) -> str:
        """
        Get display string for value.

        Args:
            raw_value: Raw field value

        Returns:
            Display string (enum name or raw value)
        """
        if self.field_type == "bool":
            return str(raw_value)

        # Check enum mapping
        str_value = str(int(raw_value))
        if str_value in self.enum:
            return f"{raw_value} ({self.enum[str_value]})"

        return str(raw_value)


class BitFieldByte:
    """Represents a byte with multiple bit-fields."""

    def __init__(self, name: str, pos: int, description: str = ""):
        """
        Initialize bit-field byte.

        Args:
            name: Byte field name
            pos: Position in payload
            description: Byte description
        """
        self.name = name
        self.pos = pos
        self.description = description
        self.bitfields: List[BitField] = []

    def add_bitfield(self, bitfield: BitField):
        """Add a bit-field to this byte."""
        self.bitfields.append(bitfield)

    def decode(self, byte_value: int) -> Dict[str, Any]:
        """
        Decode all bit-fields from byte.

        Args:
            byte_value: Byte value to decode

        Returns:
            Dictionary of field_name -> value
        """
        result = {}
        for bitfield in self.bitfields:
            result[bitfield.name] = bitfield.decode(byte_value)
        return result

    def encode(self, field_values: Dict[str, Union[int, bool]]) -> int:
        """
        Encode bit-fields to byte.

        Args:
            field_values: Dictionary of field_name -> value

        Returns:
            Encoded byte value
        """
        byte_value = 0
        for bitfield in self.bitfields:
            if bitfield.name in field_values:
                byte_value |= bitfield.encode(field_values[bitfield.name])
        return byte_value

    def get_display_info(self, byte_value: int) -> Dict[str, Any]:
        """
        Get display information for all fields.

        Args:
            byte_value: Byte value

        Returns:
            Dictionary with field info
        """
        decoded = self.decode(byte_value)
        display = {}

        for bitfield in self.bitfields:
            raw_value = decoded[bitfield.name]
            display[bitfield.name] = {
                'raw': raw_value,
                'display': bitfield.get_display_value(raw_value),
                'bits': f"{bitfield.bit_offset}:{bitfield.bit_offset + bitfield.bit_length - 1}",
                'bit_length': bitfield.bit_length,
                'type': bitfield.field_type
            }

        return display


class BitFieldCodec:
    """Codec for protocol with bit-field support."""

    def __init__(self, protocol_def: Dict[str, Any]):
        """
        Initialize codec from protocol definition.

        Args:
            protocol_def: Protocol JSON definition
        """
        self.protocol_def = protocol_def
        self.bitfield_bytes: Dict[str, BitFieldByte] = {}
        self._parse_protocol()

    def _parse_protocol(self):
        """Parse protocol definition and extract bit-field definitions."""
        messages = self.protocol_def.get('messages', {})
        tm_messages = messages.get('tm', {})

        for msg_id, msg_def in tm_messages.items():
            payload = msg_def.get('payload', [])

            for field in payload:
                if field.get('bitfield') == True or field.get('type') == 'bitfield':
                    # Create BitFieldByte
                    bf_byte = BitFieldByte(
                        name=field['name'],
                        pos=field['pos'],
                        description=field.get('description', '')
                    )

                    # Add bit-fields
                    for bf_def in field.get('bitfields', []):
                        bitfield = BitField(
                            name=bf_def['name'],
                            bit_offset=bf_def['bit_offset'],
                            bit_length=bf_def['bit_length'],
                            field_type=bf_def['type'],
                            description=bf_def.get('description', ''),
                            enum=bf_def.get('enum')
                        )
                        bf_byte.add_bitfield(bitfield)

                    self.bitfield_bytes[field['name']] = bf_byte

    @classmethod
    def from_file(cls, filepath: str) -> 'BitFieldCodec':
        """
        Create codec from JSON file.

        Args:
            filepath: Path to protocol JSON file

        Returns:
            BitFieldCodec instance
        """
        with open(filepath, 'r') as f:
            protocol_def = json.load(f)
        return cls(protocol_def)

    def decode_bitfield_byte(self, field_name: str, byte_value: int) -> Dict[str, Any]:
        """
        Decode a bit-field byte.

        Args:
            field_name: Name of the bit-field byte
            byte_value: Byte value to decode

        Returns:
            Dictionary of decoded bit-fields
        """
        if field_name not in self.bitfield_bytes:
            raise ValueError(f"Unknown bit-field byte: {field_name}")

        return self.bitfield_bytes[field_name].decode(byte_value)

    def encode_bitfield_byte(
        self,
        field_name: str,
        field_values: Dict[str, Union[int, bool]]
    ) -> int:
        """
        Encode bit-fields to byte.

        Args:
            field_name: Name of the bit-field byte
            field_values: Dictionary of field_name -> value

        Returns:
            Encoded byte value
        """
        if field_name not in self.bitfield_bytes:
            raise ValueError(f"Unknown bit-field byte: {field_name}")

        return self.bitfield_bytes[field_name].encode(field_values)

    def get_bitfield_display_info(
        self,
        field_name: str,
        byte_value: int
    ) -> Dict[str, Any]:
        """
        Get display info for bit-field byte.

        Args:
            field_name: Name of the bit-field byte
            byte_value: Byte value

        Returns:
            Display information dictionary
        """
        if field_name not in self.bitfield_bytes:
            raise ValueError(f"Unknown bit-field byte: {field_name}")

        return self.bitfield_bytes[field_name].get_display_info(byte_value)

    def has_bitfield(self, field_name: str) -> bool:
        """Check if field is a bit-field byte."""
        return field_name in self.bitfield_bytes


# Example usage
if __name__ == "__main__":
    # Example: Decode a byte with bit-fields
    codec = BitFieldCodec.from_file('network_protocol_bitpacked.json')

    # Test status byte: mode=2 (ACTIVE), level=1, error=0, ready=1
    # Binary: 0010 01 0 1 = 0x25 = 37
    status_byte = 0x25

    print("Status Byte Decoding:")
    print(f"Raw value: 0x{status_byte:02X} (binary: {status_byte:08b})")
    print()

    decoded = codec.decode_bitfield_byte('status_byte', status_byte)
    print("Decoded values:")
    for field, value in decoded.items():
        print(f"  {field}: {value}")
    print()

    display_info = codec.get_bitfield_display_info('status_byte', status_byte)
    print("Display info:")
    for field, info in display_info.items():
        print(f"  {field}:")
        print(f"    bits: {info['bits']}")
        print(f"    type: {info['type']}")
        print(f"    value: {info['display']}")
    print()

    # Test counters byte: counter_a=15, counter_b=3
    # Binary: 1111 0011 = 0xF3 = 243
    counters_byte = 0xF3

    print("Counters Byte Decoding:")
    print(f"Raw value: 0x{counters_byte:02X} (binary: {counters_byte:08b})")
    print()

    decoded = codec.decode_bitfield_byte('counters_byte', counters_byte)
    print("Decoded values:")
    for field, value in decoded.items():
        print(f"  {field}: {value}")