"""
CAN ID filtering.

Allows selective reception of CAN messages based on ID.
"""

from typing import List, Set, Optional, Callable
from dataclasses import dataclass
import logging

from .frame import CANFrame

logger = logging.getLogger(__name__)


@dataclass
class CANFilter:
    """
    CAN ID filter definition.
    
    Supports exact match or mask-based filtering.
    """
    
    can_id: int
    mask: Optional[int] = None  # None = exact match
    extended: bool = False
    
    def matches(self, frame: CANFrame) -> bool:
        """
        Check if frame matches this filter.
        
        Args:
            frame: CAN frame to check
            
        Returns:
            True if frame matches filter
        """
        # Check extended flag
        if frame.extended != self.extended:
            return False
        
        # Exact match if no mask
        if self.mask is None:
            return frame.can_id == self.can_id
        
        # Mask-based match
        return (frame.can_id & self.mask) == (self.can_id & self.mask)
    
    def __repr__(self) -> str:
        id_str = f"0x{self.can_id:08X}" if self.extended else f"0x{self.can_id:03X}"
        if self.mask is not None:
            mask_str = f", mask=0x{self.mask:08X}" if self.extended else f", mask=0x{self.mask:03X}"
        else:
            mask_str = ""
        return f"CANFilter(id={id_str}, extended={self.extended}{mask_str})"


class CANIDFilter:
    """
    CAN ID filter manager.
    
    Supports multiple filtering strategies:
    - Accept all (no filtering)
    - Whitelist (accept only specified IDs)
    - Blacklist (reject specified IDs)
    - Custom filters with masks
    """
    
    def __init__(self):
        """Initialize filter."""
        self._mode = 'accept_all'
        self._whitelist: Set[int] = set()
        self._blacklist: Set[int] = set()
        self._custom_filters: List[CANFilter] = []
        self._statistics = {
            'total_frames': 0,
            'accepted_frames': 0,
            'rejected_frames': 0
        }
    
    def set_accept_all(self):
        """Accept all CAN messages (no filtering)."""
        self._mode = 'accept_all'
        logger.info("CAN filter: accept all")
    
    def set_whitelist(self, can_ids: List[int]):
        """
        Set whitelist mode (accept only specified IDs).
        
        Args:
            can_ids: List of CAN IDs to accept
        """
        self._mode = 'whitelist'
        self._whitelist = set(can_ids)
        logger.info(f"CAN filter: whitelist with {len(can_ids)} IDs")
    
    def add_to_whitelist(self, can_id: int):
        """Add CAN ID to whitelist."""
        if self._mode != 'whitelist':
            self.set_whitelist([])
        self._whitelist.add(can_id)
    
    def remove_from_whitelist(self, can_id: int):
        """Remove CAN ID from whitelist."""
        self._whitelist.discard(can_id)
    
    def set_blacklist(self, can_ids: List[int]):
        """
        Set blacklist mode (reject specified IDs).
        
        Args:
            can_ids: List of CAN IDs to reject
        """
        self._mode = 'blacklist'
        self._blacklist = set(can_ids)
        logger.info(f"CAN filter: blacklist with {len(can_ids)} IDs")
    
    def add_to_blacklist(self, can_id: int):
        """Add CAN ID to blacklist."""
        if self._mode != 'blacklist':
            self.set_blacklist([])
        self._blacklist.add(can_id)
    
    def remove_from_blacklist(self, can_id: int):
        """Remove CAN ID from blacklist."""
        self._blacklist.discard(can_id)
    
    def set_custom_filters(self, filters: List[CANFilter]):
        """
        Set custom filters (mask-based matching).
        
        Args:
            filters: List of CAN filters
        """
        self._mode = 'custom'
        self._custom_filters = filters.copy()
        logger.info(f"CAN filter: custom with {len(filters)} filters")
    
    def add_custom_filter(self, filter: CANFilter):
        """Add custom filter."""
        if self._mode != 'custom':
            self.set_custom_filters([])
        self._custom_filters.append(filter)
    
    def should_accept(self, frame: CANFrame) -> bool:
        """
        Check if frame should be accepted.
        
        Args:
            frame: CAN frame to check
            
        Returns:
            True if frame should be accepted
        """
        self._statistics['total_frames'] += 1
        
        accept = False
        
        if self._mode == 'accept_all':
            accept = True
        
        elif self._mode == 'whitelist':
            accept = frame.can_id in self._whitelist
        
        elif self._mode == 'blacklist':
            accept = frame.can_id not in self._blacklist
        
        elif self._mode == 'custom':
            accept = any(f.matches(frame) for f in self._custom_filters)
        
        if accept:
            self._statistics['accepted_frames'] += 1
        else:
            self._statistics['rejected_frames'] += 1
        
        return accept
    
    def filter_frames(self, frames: List[CANFrame]) -> List[CANFrame]:
        """
        Filter list of frames.
        
        Args:
            frames: List of CAN frames
            
        Returns:
            Filtered list of frames
        """
        return [f for f in frames if self.should_accept(f)]
    
    def get_statistics(self) -> dict:
        """
        Get filter statistics.
        
        Returns:
            Statistics dictionary
        """
        stats = self._statistics.copy()
        if stats['total_frames'] > 0:
            stats['acceptance_rate'] = (
                stats['accepted_frames'] / stats['total_frames'] * 100
            )
        else:
            stats['acceptance_rate'] = 0.0
        
        return stats
    
    def reset_statistics(self):
        """Reset statistics."""
        self._statistics = {
            'total_frames': 0,
            'accepted_frames': 0,
            'rejected_frames': 0
        }
    
    def get_mode(self) -> str:
        """Get current filter mode."""
        return self._mode
    
    def get_filter_config(self) -> dict:
        """
        Get filter configuration.
        
        Returns:
            Configuration dictionary
        """
        config = {
            'mode': self._mode
        }
        
        if self._mode == 'whitelist':
            config['whitelist'] = sorted(list(self._whitelist))
        elif self._mode == 'blacklist':
            config['blacklist'] = sorted(list(self._blacklist))
        elif self._mode == 'custom':
            config['filters'] = [
                {
                    'can_id': f.can_id,
                    'mask': f.mask,
                    'extended': f.extended
                }
                for f in self._custom_filters
            ]
        
        return config
    
    def __repr__(self) -> str:
        return f"CANIDFilter(mode='{self._mode}')"


class CANFrameRouter:
    """
    Routes CAN frames to callbacks based on CAN ID.
    
    Allows registering multiple callbacks for different CAN IDs.
    """
    
    def __init__(self):
        """Initialize router."""
        self._routes: dict[int, List[Callable[[CANFrame], None]]] = {}
        self._default_callback: Optional[Callable[[CANFrame], None]] = None
    
    def add_route(self, can_id: int, callback: Callable[[CANFrame], None]):
        """
        Add route for specific CAN ID.
        
        Args:
            can_id: CAN ID to route
            callback: Callback function
        """
        if can_id not in self._routes:
            self._routes[can_id] = []
        self._routes[can_id].append(callback)
    
    def remove_route(self, can_id: int, callback: Callable[[CANFrame], None]):
        """
        Remove route for specific CAN ID.
        
        Args:
            can_id: CAN ID
            callback: Callback to remove
        """
        if can_id in self._routes:
            try:
                self._routes[can_id].remove(callback)
            except ValueError:
                pass
    
    def set_default_callback(self, callback: Optional[Callable[[CANFrame], None]]):
        """
        Set default callback for unrouted frames.
        
        Args:
            callback: Default callback function
        """
        self._default_callback = callback
    
    def route_frame(self, frame: CANFrame):
        """
        Route frame to appropriate callbacks.
        
        Args:
            frame: CAN frame to route
        """
        # Call specific routes
        if frame.can_id in self._routes:
            for callback in self._routes[frame.can_id]:
                try:
                    callback(frame)
                except Exception as e:
                    logger.error(f"Error in CAN route callback: {e}")
        
        # Call default callback if set
        elif self._default_callback:
            try:
                self._default_callback(frame)
            except Exception as e:
                logger.error(f"Error in CAN default callback: {e}")
    
    def route_frames(self, frames: List[CANFrame]):
        """
        Route multiple frames.
        
        Args:
            frames: List of CAN frames
        """
        for frame in frames:
            self.route_frame(frame)
    
    def get_routes(self) -> dict:
        """
        Get all routes.
        
        Returns:
            Dictionary of CAN ID to callback count
        """
        return {
            can_id: len(callbacks)
            for can_id, callbacks in self._routes.items()
        }
    
    def clear_routes(self):
        """Clear all routes."""
        self._routes.clear()
        self._default_callback = None
