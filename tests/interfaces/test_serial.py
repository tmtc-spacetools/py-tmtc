"""
Tests for tmtc.interfaces.serial package.
"""

import pytest
import time
from tmtc.interfaces.serial import (
    SerialConfig,
    SerialHandler,
    RingBuffer,
    BufferOverflowStrategy,
    ReconnectStrategy,
    BaudRate,
    Parity,
    list_ports
)


class TestSerialConfig:
    """Test serial configuration."""

    def test_default_config(self):
        """Test default configuration."""
        config = SerialConfig(port="COM1")

        assert config.port == "COM1"
        assert config.baudrate == 115200
        assert config.buffer_size == 1024 * 1024
        assert config.auto_reconnect == False

    def test_custom_config(self):
        """Test custom configuration."""
        config = SerialConfig(
            port="/dev/ttyUSB0",
            baudrate=921600,
            buffer_size=2 * 1024 * 1024,
            auto_reconnect=True
        )

        assert config.port == "/dev/ttyUSB0"
        assert config.baudrate == 921600
        assert config.buffer_size == 2 * 1024 * 1024
        assert config.auto_reconnect == True

    def test_buffer_validation(self):
        """Test buffer size validation."""
        with pytest.raises(ValueError):
            SerialConfig(port="COM1", buffer_size=0)

        with pytest.raises(ValueError):
            SerialConfig(
                port="COM1",
                buffer_size=20 * 1024 * 1024,
                max_buffer_size=10 * 1024 * 1024
            )

    def test_from_dict(self):
        """Test creating config from dictionary."""
        config_dict = {
            'port': 'COM3',
            'baudrate': 115200,
            'parity': 'N',
            'stopbits': 1.0,
            'bytesize': 8
        }

        config = SerialConfig.from_dict(config_dict)

        assert config.port == 'COM3'
        assert config.baudrate == 115200

    def test_to_dict(self):
        """Test converting config to dictionary."""
        config = SerialConfig(port="COM1", baudrate=115200)
        config_dict = config.to_dict()

        assert config_dict['port'] == 'COM1'
        assert config_dict['baudrate'] == 115200
        assert 'buffer_size' in config_dict


class TestRingBuffer:
    """Test ring buffer."""

    def test_create_buffer(self):
        """Test buffer creation."""
        buffer = RingBuffer(1024)

        assert buffer.size == 1024
        assert buffer.available() == 0
        assert buffer.is_empty()

    def test_write_read(self):
        """Test basic write and read."""
        buffer = RingBuffer(1024)

        data = b"Hello World"
        written = buffer.write(data)

        assert written == len(data)
        assert buffer.available() == len(data)

        read_data = buffer.read()
        assert read_data == data
        assert buffer.is_empty()

    def test_partial_read(self):
        """Test partial read."""
        buffer = RingBuffer(1024)

        buffer.write(b"1234567890")

        data1 = buffer.read(5)
        assert data1 == b"12345"
        assert buffer.available() == 5

        data2 = buffer.read()
        assert data2 == b"67890"
        assert buffer.is_empty()

    def test_wraparound(self):
        """Test buffer wraparound."""
        buffer = RingBuffer(10)

        # Fill buffer
        buffer.write(b"1234567890")

        # Read some data
        buffer.read(5)

        # Write more (will wrap around)
        buffer.write(b"ABCDE")

        # Should have: 67890ABCDE
        assert buffer.available() == 10

        data = buffer.read()
        assert data == b"67890ABCDE"

    def test_overflow_drop_oldest(self):
        """Test overflow with DROP_OLDEST strategy."""
        buffer = RingBuffer(10, BufferOverflowStrategy.DROP_OLDEST)

        # Fill buffer
        buffer.write(b"1234567890")

        # Overflow - should drop oldest
        buffer.write(b"ABC")

        # Should have: 4567890ABC
        data = buffer.read()
        assert data == b"4567890ABC"

        stats = buffer.get_stats()
        assert stats['overflow_count'] == 1
        assert stats['bytes_dropped'] == 3

    def test_overflow_drop_newest(self):
        """Test overflow with DROP_NEWEST strategy."""
        buffer = RingBuffer(10, BufferOverflowStrategy.DROP_NEWEST)

        # Fill buffer
        buffer.write(b"1234567890")

        # Try to overflow - should reject
        written = buffer.write(b"ABC")
        assert written == 0

        # Original data unchanged
        data = buffer.read()
        assert data == b"1234567890"

    def test_peek(self):
        """Test peek (read without removing)."""
        buffer = RingBuffer(1024)

        buffer.write(b"Hello")

        # Peek at data
        peeked = buffer.peek(3)
        assert peeked == b"Hel"

        # Data still in buffer
        assert buffer.available() == 5

        # Read normally
        data = buffer.read()
        assert data == b"Hello"

    def test_clear(self):
        """Test buffer clear."""
        buffer = RingBuffer(1024)

        buffer.write(b"Test data")
        assert buffer.available() == 9

        buffer.clear()
        assert buffer.is_empty()
        assert buffer.available() == 0

    def test_stats(self):
        """Test buffer statistics."""
        buffer = RingBuffer(100)

        buffer.write(b"Hello")
        buffer.read(2)

        stats = buffer.get_stats()

        assert stats['size'] == 100
        assert stats['available'] == 3
        assert stats['bytes_written'] == 5
        assert stats['bytes_read'] == 2
        assert 0 < stats['utilization'] < 100


class TestPortDiscovery:
    """Test port discovery functions."""

    def test_list_ports(self):
        """Test listing ports."""
        ports = list_ports()

        assert isinstance(ports, list)
        # May be empty if no ports available

        if ports:
            port = ports[0]
            assert 'port' in port
            assert 'description' in port


class TestSerialHandler:
    """Test serial handler (mock tests - no real hardware)."""

    def test_create_handler(self):
        """Test handler creation."""
        config = SerialConfig(port="COM1")
        handler = SerialHandler(config)

        assert handler.config.port == "COM1"
        assert not handler.is_connected()

    def test_buffer_operations(self):
        """Test buffer operations without connection."""
        config = SerialConfig(port="COM1")
        handler = SerialHandler(config)

        # Write to internal buffer directly
        handler._buffer.write(b"Test data")

        # Read from buffer
        data = handler.read_from_buffer()
        assert data == b"Test data"

        # Check available
        assert handler.buffer_available() == 0

    def test_callbacks(self):
        """Test callback management."""
        config = SerialConfig(port="COM1")
        handler = SerialHandler(config)

        callback_called = []

        def data_callback(data: bytes):
            callback_called.append(data)

        handler.add_data_callback(data_callback)

        # Simulate data notification
        handler._notify_data(b"test")

        assert len(callback_called) == 1
        assert callback_called[0] == b"test"

    def test_stats(self):
        """Test statistics."""
        config = SerialConfig(port="COM1")
        handler = SerialHandler(config)

        stats = handler.get_stats()

        assert 'state' in stats
        assert 'bytes_sent' in stats
        assert 'bytes_received' in stats
        assert 'buffer_stats' in stats

    def test_context_manager_creation(self):
        """Test context manager (no connection)."""
        config = SerialConfig(port="COM99999")  # Non-existent port
        handler = SerialHandler(config)

        # Should not raise on creation
        assert not handler.is_connected()


# Note: Real hardware tests would require actual serial devices
# These tests focus on internal logic and API correctness


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
