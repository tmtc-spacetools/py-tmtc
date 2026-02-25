"""
CAN handler for working with CAN frames via tmtc-core protocol.

Since CAN frames come via serial in tmtc-core frames, this handler
provides a high-level interface for sending/receiving CAN messages.
"""

from typing import Callable, Optional, List, Dict, Any
import logging
from collections import defaultdict

from .frame import CANFrame, CANFilter, CANFilterList, CANIDType

logger = logging.getLogger(__name__)


class CANHandler:
    """
    CAN message handler.
    
    This handler works with tmtc-core and serial-interface to:
    1. Decode CAN frames from TM messages
    2. Encode CAN frames into TC messages
    3. Filter CAN frames by ID
    4. Route CAN frames to callbacks
    
    The actual CAN frame format is defined by the user in the JSON protocol.
    """
    
    def __init__(self, can_message_names: Optional[Dict[str, str]] = None):
        """
        Initialize CAN handler.
        
        Args:
            can_message_names: Mapping of direction to message name
                               e.g., {'rx': 'can_rx', 'tx': 'can_tx'}
        """
        self.can_message_names = can_message_names or {
            'rx': 'can_rx',  # Default RX message name
            'tx': 'can_tx'   # Default TX message name
        }
        
        # Filters
        self.rx_filter = CANFilterList(mode='accept')
        
        # Callbacks
        self._frame_callbacks: List[Callable[[CANFrame], None]] = []
        self._id_callbacks: Dict[int, List[Callable[[CANFrame], None]]] = defaultdict(list)
        
        # Statistics
        self._frames_received = 0
        self._frames_sent = 0
        self._frames_filtered = 0
        self._errors = 0
    
    def extract_can_frame_from_tm(self, tm_message, field_mapping: Optional[Dict[str, str]] = None) -> Optional[CANFrame]:
        """
        Extract CAN frame from TM message.
        
        Args:
            tm_message: Decoded TM message from tmtc-core
            field_mapping: Optional mapping of field names
                          e.g., {'can_id': 'id', 'data': 'payload', 'dlc': 'length'}
        
        Returns:
            CANFrame or None if extraction fails
        """
        if field_mapping is None:
            # Default field mapping
            field_mapping = {
                'can_id': 'can_id',
                'data': 'data',
                'dlc': 'dlc',
                'id_type': 'id_type'
            }
        
        try:
            # Extract fields using mapping
            can_data = {}
            
            for can_field, tm_field in field_mapping.items():
                if tm_field in tm_message.calibrated_values:
                    can_data[can_field] = tm_message[tm_field]
                elif hasattr(tm_message, tm_field):
                    can_data[can_field] = getattr(tm_message, tm_field)
            
            # Create CAN frame
            frame = CANFrame.from_dict(can_data)
            
            return frame
        
        except Exception as e:
            logger.error(f"Failed to extract CAN frame from TM: {e}")
            self._errors += 1
            return None
    
    def create_can_tc_message(
        self,
        frame: CANFrame,
        tmtc_encoder,
        field_mapping: Optional[Dict[str, str]] = None
    ) -> bytes:
        """
        Create TC message for sending CAN frame.
        
        Args:
            frame: CAN frame to send
            tmtc_encoder: TCEncoder instance from tmtc-core
            field_mapping: Optional field mapping
        
        Returns:
            Encoded TC message bytes
        """
        if field_mapping is None:
            # Default field mapping
            field_mapping = {
                'can_id': 'can_id',
                'data': 'data',
                'dlc': 'dlc',
                'id_type': 'id_type'
            }
        
        # Create TC field values
        tc_fields = {}
        frame_dict = frame.to_dict()
        
        for can_field, tc_field in field_mapping.items():
            if can_field in frame_dict:
                value = frame_dict[can_field]
                
                # Special handling for data array - pad to 8 bytes if needed
                if can_field == 'data' and isinstance(value, list):
                    # Pad to 8 bytes (standard CAN length)
                    while len(value) < 8:
                        value.append(0)
                    # Truncate if longer (shouldn't happen for standard CAN)
                    value = value[:8]
                
                tc_fields[tc_field] = value
        
        # Encode TC message
        message_name = self.can_message_names['tx']
        tc_bytes = tmtc_encoder.encode_message(message_name, tc_fields)
        
        self._frames_sent += 1
        
        return tc_bytes
    
    def process_tm_message(
        self,
        tm_message,
        field_mapping: Optional[Dict[str, str]] = None
    ) -> Optional[CANFrame]:
        """
        Process TM message that contains CAN frame.
        
        This method:
        1. Extracts CAN frame from TM
        2. Applies filters
        3. Calls callbacks if frame passes filters
        
        Args:
            tm_message: TM message from tmtc-core
            field_mapping: Optional field mapping
        
        Returns:
            Extracted CAN frame or None
        """
        # Extract CAN frame
        frame = self.extract_can_frame_from_tm(tm_message, field_mapping)
        
        if frame is None:
            return None
        
        self._frames_received += 1
        
        # Apply filters
        if not self.rx_filter.should_accept(frame):
            self._frames_filtered += 1
            logger.debug(f"Frame filtered: {frame}")
            return None
        
        # Notify callbacks
        self._notify_frame_callbacks(frame)
        self._notify_id_callbacks(frame)
        
        return frame
    
    def add_frame_callback(self, callback: Callable[[CANFrame], None]):
        """
        Add callback for all CAN frames.
        
        Args:
            callback: Function that takes CANFrame as argument
        """
        if callback not in self._frame_callbacks:
            self._frame_callbacks.append(callback)
    
    def remove_frame_callback(self, callback: Callable[[CANFrame], None]):
        """Remove frame callback."""
        if callback in self._frame_callbacks:
            self._frame_callbacks.remove(callback)
    
    def add_id_callback(self, can_id: int, callback: Callable[[CANFrame], None]):
        """
        Add callback for specific CAN ID.
        
        Args:
            can_id: CAN identifier
            callback: Function that takes CANFrame as argument
        """
        if callback not in self._id_callbacks[can_id]:
            self._id_callbacks[can_id].append(callback)
    
    def remove_id_callback(self, can_id: int, callback: Callable[[CANFrame], None]):
        """Remove ID-specific callback."""
        if can_id in self._id_callbacks and callback in self._id_callbacks[can_id]:
            self._id_callbacks[can_id].remove(callback)
    
    def _notify_frame_callbacks(self, frame: CANFrame):
        """Notify all frame callbacks."""
        for callback in self._frame_callbacks:
            try:
                callback(frame)
            except Exception as e:
                logger.error(f"Error in frame callback: {e}")
                self._errors += 1
    
    def _notify_id_callbacks(self, frame: CANFrame):
        """Notify ID-specific callbacks."""
        if frame.can_id in self._id_callbacks:
            for callback in self._id_callbacks[frame.can_id]:
                try:
                    callback(frame)
                except Exception as e:
                    logger.error(f"Error in ID callback: {e}")
                    self._errors += 1
    
    def set_filter(
        self,
        can_ids: Optional[List[int]] = None,
        filters: Optional[List[CANFilter]] = None,
        mode: str = 'accept'
    ):
        """
        Set CAN ID filters.
        
        Args:
            can_ids: List of CAN IDs to filter (simple)
            filters: List of CANFilter objects (advanced)
            mode: 'accept' (whitelist) or 'reject' (blacklist)
        """
        self.rx_filter = CANFilterList(mode=mode)
        
        if can_ids:
            for can_id in can_ids:
                self.rx_filter.add_id(can_id)
        
        if filters:
            for can_filter in filters:
                self.rx_filter.add_filter(can_filter)
    
    def clear_filters(self):
        """Clear all filters (accept all frames)."""
        self.rx_filter.clear()
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get handler statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            'frames_received': self._frames_received,
            'frames_sent': self._frames_sent,
            'frames_filtered': self._frames_filtered,
            'errors': self._errors,
            'active_filters': len(self.rx_filter),
            'frame_callbacks': len(self._frame_callbacks),
            'id_callbacks': len(self._id_callbacks)
        }
    
    def reset_stats(self):
        """Reset statistics counters."""
        self._frames_received = 0
        self._frames_sent = 0
        self._frames_filtered = 0
        self._errors = 0
    
    def __repr__(self) -> str:
        return (
            f"CANHandler(rx_filters={len(self.rx_filter)}, "
            f"callbacks={len(self._frame_callbacks)})"
        )


class CANBus:
    """
    Complete CAN bus interface.
    
    Integrates CANHandler with tmtc-core and serial-interface for
    complete CAN communication over serial.
    """
    
    def __init__(
        self,
        tmtc_handler,
        serial_handler,
        can_rx_message_name: str = 'can_rx',
        can_tx_message_name: str = 'can_tx',
        field_mapping: Optional[Dict[str, str]] = None
    ):
        """
        Initialize CAN bus interface.
        
        Args:
            tmtc_handler: TMTCHandler from tmtc-core
            serial_handler: SerialHandler from serial-interface
            can_rx_message_name: Name of CAN RX message in protocol
            can_tx_message_name: Name of CAN TX message in protocol
            field_mapping: Optional field name mapping
        """
        self.tmtc_handler = tmtc_handler
        self.serial_handler = serial_handler
        self.field_mapping = field_mapping
        
        # CAN handler
        self.can_handler = CANHandler({
            'rx': can_rx_message_name,
            'tx': can_tx_message_name
        })
        
        # Register callbacks
        self._setup_callbacks()
    
    def _setup_callbacks(self):
        """Setup integration callbacks."""
        # Serial data callback -> TM decode -> CAN frame extraction
        def on_serial_data(data: bytes):
            # Decode TM messages
            tm_messages = self.tmtc_handler.decode_tm(data)
            
            # Process each message
            for tm_message in tm_messages:
                # Check if this is a CAN message
                if tm_message.name == self.can_handler.can_message_names['rx']:
                    # Extract and process CAN frame
                    self.can_handler.process_tm_message(tm_message, self.field_mapping)
        
        self.serial_handler.add_data_callback(on_serial_data)
    
    def send(self, frame: CANFrame):
        """
        Send CAN frame.
        
        Args:
            frame: CAN frame to send
        """
        # Encode to TC message
        tc_bytes = self.can_handler.create_can_tc_message(
            frame,
            self.tmtc_handler.tc_encoder,
            self.field_mapping
        )
        
        # Send via serial
        self.serial_handler.write(tc_bytes)
    
    def add_frame_callback(self, callback: Callable[[CANFrame], None]):
        """Add callback for all received CAN frames."""
        self.can_handler.add_frame_callback(callback)
    
    def add_id_callback(self, can_id: int, callback: Callable[[CANFrame], None]):
        """Add callback for specific CAN ID."""
        self.can_handler.add_id_callback(can_id, callback)
    
    def set_filter(self, can_ids: List[int], mode: str = 'accept'):
        """Set CAN ID filters."""
        self.can_handler.set_filter(can_ids=can_ids, mode=mode)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get combined statistics."""
        return {
            'can': self.can_handler.get_stats(),
            'serial': self.serial_handler.get_stats(),
            'tmtc_errors': self.tmtc_handler.tm_decoder.get_errors()
        }
    
    def __repr__(self) -> str:
        return f"CANBus(port={self.serial_handler.config.port}, filters={len(self.can_handler.rx_filter)})"
