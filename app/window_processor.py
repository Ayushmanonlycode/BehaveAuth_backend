import time
from typing import Dict, List
from app.schemas import BehaviorData, KeystrokeEvent, MouseEvent

class WindowProcessor:
    def __init__(self, window_size_seconds: float = 5.0):
        self.window_size_seconds = window_size_seconds
        
        # In-memory buffer grouped by user IDs
        self.buffers: Dict[str, dict] = {}
        
    def add_events(self, user_id: str, keystrokes: List[KeystrokeEvent], mouse_events: List[MouseEvent]):
        if user_id not in self.buffers:
            self.buffers[user_id] = {
                'keystrokes': [],
                'mouse_events': [],
                'window_start': time.time()
            }
            
        self.buffers[user_id]['keystrokes'].extend(keystrokes)
        self.buffers[user_id]['mouse_events'].extend(mouse_events)
        
    def check_window(self, user_id: str) -> bool:
        """Returns True if the user's buffer has reached the window size."""
        if user_id not in self.buffers:
            return False
            
        elapsed = time.time() - self.buffers[user_id]['window_start']
        return elapsed >= self.window_size_seconds
        
    def extract_window(self, user_id: str) -> BehaviorData:
        """Returns the buffered events as a BehaviorData object and resets the buffer."""
        if user_id not in self.buffers:
            return BehaviorData(user_id=user_id, keystrokes=[], mouse_events=[])
            
        data = self.buffers[user_id]
        
        behavior_data = BehaviorData(
            user_id=user_id,
            keystrokes=data['keystrokes'],
            mouse_events=data['mouse_events']
        )
        
        # Reset buffer for next collection phase
        self.buffers[user_id] = {
            'keystrokes': [],
            'mouse_events': [],
            'window_start': time.time()
        }
        
        return behavior_data
