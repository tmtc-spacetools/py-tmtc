"""
Tests for tmtc.interfaces.can package.
"""

import pytest
from tmtc.interfaces.can import (
    CANFrame,
    CANFilter,
    CANFilterList,
    CANIDType,
    CANFrameType,
    CANHandler,
    dlc_to_length,
    length_to_dlc
)


class TestCANFrame:
    """Test CAN frame structure."""

    def test_create_standard_frame(self):
        """Test creating standard CAN frame."""
        frame = CANFrame(
            can_id=0x123,
            data=b'\x01\x02\x03\x04',
            dlc=4,
            id_type=CANIDType.STANDARD
        )

        assert frame.can_id == 0x123
        assert frame.data == b'\x01\x02\x03\x04'
        assert frame.dlc == 4
        assert frame.id_type == CANIDType.STANDARD

    def test_create_extended_frame(self):
        """Test creating extended CAN frame."""
        frame = CANFrame(
            can_id=0x12345678,
            data=b'\xAA\xBB',
            dlc=2,
            id_type=CANIDType.EXTENDED
        )

        assert frame.can_id == 0x12345678
        assert frame.id_type == CANIDType.EXTENDED

    def test_standard_id_validation(self):
        """Test standard CAN ID validation."""
        with pytest.raises(ValueError):
            CANFrame(
                can_id=0x800,  # Too large for standard
                data=b'',
                dlc=0,
                id_type=CANIDType.STANDARD
            )

    def test_extended_id_validation(self):
        """Test extended CAN ID validation."""
        with pytest.raises(ValueError):
            CANFrame(
                can_id=0x20000000,  # Too large for extended
                data=b'',
                dlc=0,
                id_type=CANIDType.EXTENDED
            )

    def test_from_dict(self):
        """Test creating frame from dictionary."""
        data_dict = {
            'can_id': 0x100,
            'data': [0x01, 0x02, 0x03],
            'dlc': 3,
            'id_type': 'standard'
        }

        frame = CANFrame.from_dict(data_dict)

        assert frame.can_id == 0x100
        assert frame.data == b'\x01\x02\x03'
        assert frame.dlc == 3

    def test_to_dict(self):
        """Test converting frame to dictionary."""
        frame = CANFrame(
            can_id=0x200,
            data=b'\xAA\xBB',
            dlc=2
        )

        frame_dict = frame.to_dict()

        assert frame_dict['can_id'] == 0x200
        assert frame_dict['data'] == [0xAA, 0xBB]
        assert frame_dict['dlc'] == 2

    def test_string_representation(self):
        """Test string representation."""
        frame = CANFrame(
            can_id=0x123,
            data=b'\x01\x02\x03',
            dlc=3
        )

        str_repr = str(frame)
        assert '0x123' in str_repr
        assert '[3]' in str_repr


class TestCANFilter:
    """Test CAN filtering."""

    def test_simple_filter(self):
        """Test simple ID filter."""
        can_filter = CANFilter(can_id=0x100)

        frame1 = CANFrame(can_id=0x100, data=b'', dlc=0)
        frame2 = CANFrame(can_id=0x101, data=b'', dlc=0)

        assert can_filter.matches(frame1)
        assert not can_filter.matches(frame2)

    def test_mask_filter(self):
        """Test filter with mask."""
        # Accept 0x100-0x10F
        can_filter = CANFilter(
            can_id=0x100,
            mask=0x7F0  # Mask lower 4 bits
        )

        frame1 = CANFrame(can_id=0x100, data=b'', dlc=0)
        frame2 = CANFrame(can_id=0x10F, data=b'', dlc=0)
        frame3 = CANFrame(can_id=0x110, data=b'', dlc=0)

        assert can_filter.matches(frame1)
        assert can_filter.matches(frame2)
        assert not can_filter.matches(frame3)

    def test_extended_filter(self):
        """Test extended ID filter."""
        can_filter = CANFilter(
            can_id=0x12345678,
            mask=0x1FFFFFF0,
            id_type=CANIDType.EXTENDED
        )

        frame1 = CANFrame(
            can_id=0x12345678,
            data=b'',
            dlc=0,
            id_type=CANIDType.EXTENDED
        )

        # Standard frame with different ID (won't match extended filter)
        frame2 = CANFrame(
            can_id=0x123,
            data=b'',
            dlc=0,
            id_type=CANIDType.STANDARD
        )

        assert can_filter.matches(frame1)
        assert not can_filter.matches(frame2)  # Different type, won't match


class TestCANFilterList:
    """Test filter list."""

    def test_accept_mode(self):
        """Test accept (whitelist) mode."""
        filter_list = CANFilterList(mode='accept')
        filter_list.add_id(0x100)
        filter_list.add_id(0x200)

        frame1 = CANFrame(can_id=0x100, data=b'', dlc=0)
        frame2 = CANFrame(can_id=0x150, data=b'', dlc=0)
        frame3 = CANFrame(can_id=0x200, data=b'', dlc=0)

        assert filter_list.should_accept(frame1)
        assert not filter_list.should_accept(frame2)
        assert filter_list.should_accept(frame3)

    def test_reject_mode(self):
        """Test reject (blacklist) mode."""
        filter_list = CANFilterList(mode='reject')
        filter_list.add_id(0x100)

        frame1 = CANFrame(can_id=0x100, data=b'', dlc=0)
        frame2 = CANFrame(can_id=0x200, data=b'', dlc=0)

        assert not filter_list.should_accept(frame1)
        assert filter_list.should_accept(frame2)

    def test_no_filters(self):
        """Test with no filters (accept all)."""
        filter_list = CANFilterList()

        frame = CANFrame(can_id=0x100, data=b'', dlc=0)

        assert filter_list.should_accept(frame)


class TestDLCConversion:
    """Test DLC conversion functions."""

    def test_classic_can_dlc_to_length(self):
        """Test classic CAN DLC to length."""
        assert dlc_to_length(0, is_can_fd=False) == 0
        assert dlc_to_length(4, is_can_fd=False) == 4
        assert dlc_to_length(8, is_can_fd=False) == 8
        assert dlc_to_length(15, is_can_fd=False) == 8  # Max 8

    def test_can_fd_dlc_to_length(self):
        """Test CAN-FD DLC to length."""
        assert dlc_to_length(8, is_can_fd=True) == 8
        assert dlc_to_length(9, is_can_fd=True) == 12
        assert dlc_to_length(10, is_can_fd=True) == 16
        assert dlc_to_length(12, is_can_fd=True) == 24
        assert dlc_to_length(15, is_can_fd=True) == 64

    def test_classic_can_length_to_dlc(self):
        """Test classic CAN length to DLC."""
        assert length_to_dlc(0, is_can_fd=False) == 0
        assert length_to_dlc(4, is_can_fd=False) == 4
        assert length_to_dlc(8, is_can_fd=False) == 8

    def test_can_fd_length_to_dlc(self):
        """Test CAN-FD length to DLC."""
        assert length_to_dlc(8, is_can_fd=True) == 8
        assert length_to_dlc(12, is_can_fd=True) == 9
        assert length_to_dlc(16, is_can_fd=True) == 10
        assert length_to_dlc(32, is_can_fd=True) == 13
        assert length_to_dlc(64, is_can_fd=True) == 15


class TestCANHandler:
    """Test CAN handler."""

    def test_create_handler(self):
        """Test handler creation."""
        handler = CANHandler()

        assert handler.can_message_names['rx'] == 'can_rx'
        assert handler.can_message_names['tx'] == 'can_tx'

    def test_callbacks(self):
        """Test callback management."""
        handler = CANHandler()

        frames_received = []

        def on_frame(frame: CANFrame):
            frames_received.append(frame)

        handler.add_frame_callback(on_frame)

        # Simulate frame notification
        test_frame = CANFrame(can_id=0x100, data=b'\x01', dlc=1)
        handler._notify_frame_callbacks(test_frame)

        assert len(frames_received) == 1
        assert frames_received[0].can_id == 0x100

    def test_id_specific_callback(self):
        """Test ID-specific callbacks."""
        handler = CANHandler()

        frames_100 = []
        frames_200 = []

        def on_100(frame: CANFrame):
            frames_100.append(frame)

        def on_200(frame: CANFrame):
            frames_200.append(frame)

        handler.add_id_callback(0x100, on_100)
        handler.add_id_callback(0x200, on_200)

        # Notify different IDs
        frame1 = CANFrame(can_id=0x100, data=b'\x01', dlc=1)
        frame2 = CANFrame(can_id=0x200, data=b'\x02', dlc=1)

        handler._notify_id_callbacks(frame1)
        handler._notify_id_callbacks(frame2)

        assert len(frames_100) == 1
        assert len(frames_200) == 1

    def test_filtering(self):
        """Test filter application."""
        handler = CANHandler()
        handler.set_filter(can_ids=[0x100, 0x200], mode='accept')

        frame1 = CANFrame(can_id=0x100, data=b'', dlc=0)
        frame2 = CANFrame(can_id=0x150, data=b'', dlc=0)

        assert handler.rx_filter.should_accept(frame1)
        assert not handler.rx_filter.should_accept(frame2)

    def test_stats(self):
        """Test statistics."""
        handler = CANHandler()

        stats = handler.get_stats()

        assert 'frames_received' in stats
        assert 'frames_sent' in stats
        assert 'frames_filtered' in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
