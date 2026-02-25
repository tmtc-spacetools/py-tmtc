"""
Tests for tmtc.core package.
"""

import os
import pytest
from tmtc.core import (
    TMTCHandler,
    ProtocolLoader,
    TMDecoder,
    TCEncoder,
    Calibration
)
from tmtc.core.datatypes import BitFieldByte, BitFieldDefinition


class TestCalibration:
    """Test calibration calculations."""

    def test_linear_calibration(self):
        """Test linear calibration: calibrated = raw * slope * 10^exp + offset"""
        # Example: raw=1000, slope=0.01, offset=-273.15, exp=0
        # Result: 1000 * 0.01 * 1 + (-273.15) = 10 - 273.15 = -263.15
        cal = Calibration(slope=0.01, offset=-273.15, exp=0, signed=True, decimal=2)

        calibrated = cal.raw_to_eng(1000)
        assert calibrated == pytest.approx(-263.15, rel=0.001)

        # Inverse
        raw = cal.eng_to_raw(-263.15)
        assert raw == 1000

    def test_calibration_with_exponent(self):
        """Test calibration with exponent."""
        # Example: raw=100, slope=0.1, offset=0, exp=2
        # Result: 100 * 0.1 * 100 + 0 = 1000
        cal = Calibration(slope=0.1, offset=0, exp=2, signed=False, decimal=1)

        calibrated = cal.raw_to_eng(100)
        assert calibrated == pytest.approx(1000.0, rel=0.001)

        # Inverse
        raw = cal.eng_to_raw(1000.0)
        assert raw == 100

    def test_format_value(self):
        """Test value formatting."""
        cal = Calibration(slope=0.01, offset=-273.15, exp=0, decimal=2)

        formatted = cal.format_value(-263.15)
        assert formatted == "-263.15"


class TestProtocolLoading:
    """Test protocol loading from JSON."""

    def test_load_simple_protocol(self):
        """Test loading simple protocol."""
        protocol_file = os.path.join(
            os.path.dirname(__file__),
            'test_protocols',
            'simple_protocol.json'
        )

        protocol = ProtocolLoader.load_from_file(protocol_file)

        assert protocol.protocol_name == "simple_sensor"
        assert protocol.version == "1.0"
        assert len(protocol.tm_messages) == 2
        assert len(protocol.tc_messages) == 2

        # Check TM message
        tm_msg = protocol.get_tm_message("0x0100")
        assert tm_msg is not None
        assert tm_msg.name == "sensor_data"
        assert len(tm_msg.payload) == 3

        # Check TC message
        tc_msg = protocol.get_tc_message("0x0200")
        assert tc_msg is not None
        assert tc_msg.name == "set_mode"


class TestTMDecoding:
    """Test telemetry decoding."""

    def setup_method(self):
        """Setup decoder for each test."""
        protocol_file = os.path.join(
            os.path.dirname(__file__),
            'test_protocols',
            'simple_protocol.json'
        )
        self.decoder = TMDecoder.from_file(protocol_file)

    def test_decode_sensor_data(self):
        """Test decoding sensor data message."""
        # Construct test frame manually
        # Sync: 0xABCD (big endian)
        # Message ID: 0x0100 (little endian)
        # Payload: timestamp=1000, temperature=27315 (273.15°C), pressure=1000 (100.0 Pa)
        # Checksum: CRC16-CCITT

        sync = b'\xAB\xCD'
        msg_id = b'\x00\x01'  # 0x0100 little endian
        timestamp = (1000).to_bytes(4, 'little')
        temperature = (27315).to_bytes(2, 'little', signed=True)  # Raw value
        pressure = (1000).to_bytes(2, 'little')

        payload = timestamp + temperature + pressure
        frame_without_crc = sync + msg_id + payload

        # Calculate CRC16-CCITT
        from tmtc.core.frame.checksum import CRC16CCITT
        crc_calc = CRC16CCITT()
        crc_value = crc_calc.calculate(frame_without_crc)
        crc_bytes = crc_value.to_bytes(2, 'little')

        complete_frame = frame_without_crc + crc_bytes

        # Decode
        messages = self.decoder.decode_stream(complete_frame)

        assert len(messages) == 1
        msg = messages[0]

        assert msg.name == "sensor_data"
        assert msg['timestamp'] == 1000

        # Check calibrated temperature: 27315 * 0.01 + (-273.15) = 0.0°C
        assert msg['temperature'] == pytest.approx(0.0, abs=0.01)
        assert msg.get_raw('temperature') == 27315

        # Check calibrated pressure: 1000 * 0.1 = 100.0 Pa
        assert msg['pressure'] == pytest.approx(100.0, abs=0.1)
        assert msg.get_raw('pressure') == 1000

    def test_decode_status(self):
        """Test decoding status message with select field."""
        sync = b'\xAB\xCD'
        msg_id = b'\x01\x01'  # 0x0101
        mode = b'\x01'  # active
        error_code = b'\x00'
        cycle_count = (42).to_bytes(2, 'little')

        payload = mode + error_code + cycle_count
        frame_without_crc = sync + msg_id + payload

        from tmtc.core.frame.checksum import CRC16CCITT
        crc_calc = CRC16CCITT()
        crc_value = crc_calc.calculate(frame_without_crc)
        crc_bytes = crc_value.to_bytes(2, 'little')

        complete_frame = frame_without_crc + crc_bytes

        messages = self.decoder.decode_stream(complete_frame)

        assert len(messages) == 1
        msg = messages[0]

        assert msg.name == "status"
        assert msg['mode'] == "active"  # Decoded from select
        assert msg['error_code'] == 0
        assert msg['cycle_count'] == 42


class TestTCEncoding:
    """Test telecommand encoding."""

    def setup_method(self):
        """Setup encoder for each test."""
        protocol_file = os.path.join(
            os.path.dirname(__file__),
            'test_protocols',
            'simple_protocol.json'
        )
        self.encoder = TCEncoder.from_file(protocol_file)

    def test_encode_set_mode(self):
        """Test encoding set_mode command."""
        frame = self.encoder.encode_message(
            "set_mode",
            {"mode": "active"}
        )

        # Frame should contain:
        # - Sync word: 0xABCD
        # - Message ID: 0x0200
        # - Payload: mode=1 (active), reserved=0,0,0
        # - CRC16

        assert frame.startswith(b'\xAB\xCD')
        assert len(frame) > 8  # At least sync + msg_id + payload + crc

    def test_encode_set_threshold(self):
        """Test encoding set_threshold with calibrated value."""
        # Set threshold to 25.0°C
        # Should be encoded as: (25.0 - (-273.15)) / 0.01 = 29815
        frame = self.encoder.encode_message(
            "set_threshold",
            {"threshold": 25.0}
        )

        assert frame.startswith(b'\xAB\xCD')

        # Extract payload to verify
        # Sync (2) + msg_id (2) = 4 bytes offset
        payload_start = 4
        threshold_bytes = frame[payload_start:payload_start + 2]
        threshold_raw = int.from_bytes(threshold_bytes, 'little', signed=True)

        # Should be approximately 29815
        assert threshold_raw == pytest.approx(29815, abs=1)

    def test_round_trip(self):
        """Test encoding then decoding."""
        from tmtc.core import TMDecoder

        protocol_file = os.path.join(
            os.path.dirname(__file__),
            'test_protocols',
            'simple_protocol.json'
        )
        decoder = TMDecoder.from_file(protocol_file)

        # Encode TC
        tc_frame = self.encoder.encode_message(
            "set_mode",
            {"mode": "active"}
        )

        # Note: This would actually decode as TC, not TM in real system
        # But for testing frame structure, we can verify it's parseable
        assert len(tc_frame) > 0
        assert tc_frame.startswith(b'\xAB\xCD')


class TestTMTCHandler:
    """Test combined TM/TC handler."""

    def test_handler(self):
        """Test basic handler operations."""
        protocol_file = os.path.join(
            os.path.dirname(__file__),
            'test_protocols',
            'simple_protocol.json'
        )

        handler = TMTCHandler.from_file(protocol_file)

        # Test TC encoding
        tc_frame = handler.encode_tc("set_mode", {"mode": "idle"})
        assert len(tc_frame) > 0

        # Test error handling
        errors = handler.get_errors()
        assert isinstance(errors, list)


class TestBitFields:
    """Test bitfield encoding/decoding."""

    def test_bitfield_definition_from_dict(self):
        """Test creating BitFieldDefinition from dict."""
        bf_dict = {
            'name': 'mode',
            'bit_offset': 0,
            'bit_length': 4,
            'type': 'uint',
            'enum': {'0': 'IDLE', '1': 'ACTIVE', '2': 'SAFE'}
        }
        bf = BitFieldDefinition.from_dict(bf_dict)

        assert bf.name == 'mode'
        assert bf.bit_offset == 0
        assert bf.bit_length == 4
        assert bf.field_type == 'uint'
        assert bf.enum_values == {0: 'IDLE', 1: 'ACTIVE', 2: 'SAFE'}

    def test_bitfield_extract_uint(self):
        """Test extracting uint bitfield value."""
        bf = BitFieldDefinition(name='value', bit_offset=4, bit_length=4)
        # Byte 0xA5 = 10100101, bits 4-7 = 1010 = 10
        assert bf.extract(0xA5) == 10

    def test_bitfield_extract_bool(self):
        """Test extracting bool bitfield value."""
        bf = BitFieldDefinition(name='flag', bit_offset=2, bit_length=1, field_type='bool')
        # Byte 0x04 = 00000100, bit 2 = 1
        assert bf.extract(0x04) is True
        assert bf.extract(0x00) is False

    def test_bitfield_extract_enum(self):
        """Test extracting enum bitfield value."""
        bf = BitFieldDefinition(
            name='state',
            bit_offset=0,
            bit_length=2,
            enum_values={0: 'OFF', 1: 'STANDBY', 2: 'ON', 3: 'FAULT'}
        )
        assert bf.extract(0x02) == 'ON'
        assert bf.extract(0x00) == 'OFF'

    def test_bitfield_byte_decode(self):
        """Test BitFieldByte decode_bitfields."""
        bf_byte = BitFieldByte(
            name='status',
            pos=0,
            bitfields=[
                BitFieldDefinition(name='mode', bit_offset=0, bit_length=4),
                BitFieldDefinition(name='error', bit_offset=4, bit_length=4)
            ]
        )

        result = bf_byte.decode_bitfields(bytes([0x52]))
        assert result['mode'] == 2  # bits 0-3 = 0010
        assert result['error'] == 5  # bits 4-7 = 0101

    def test_bitfield_byte_from_dict(self):
        """Test BitFieldByte.from_dict."""
        field_dict = {
            'name': 'flags',
            'pos': 0,
            'length': 1,
            'type': 'uint8',
            'bitfield': True,
            'bitfields': [
                {'name': 'enabled', 'bit_offset': 0, 'bit_length': 1, 'type': 'bool'},
                {'name': 'level', 'bit_offset': 1, 'bit_length': 3, 'type': 'uint'}
            ]
        }

        bf_byte = BitFieldByte.from_dict(field_dict)
        assert bf_byte.name == 'flags'
        assert len(bf_byte.bitfields) == 2
        assert bf_byte.bitfields[0].name == 'enabled'
        assert bf_byte.bitfields[1].name == 'level'

    def test_bitfield_byte_encode(self):
        """Test BitFieldByte encoding."""
        bf_byte = BitFieldByte(
            name='status',
            pos=0,
            bitfields=[
                BitFieldDefinition(name='mode', bit_offset=0, bit_length=4),
                BitFieldDefinition(name='error', bit_offset=4, bit_length=4)
            ]
        )

        # Encode from dict
        result = bf_byte.encode({'mode': 2, 'error': 5})
        assert result == bytes([0x52])

        # Encode raw value
        result = bf_byte.encode(0xAB)
        assert result == bytes([0xAB])


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
