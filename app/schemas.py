from pydantic import BaseModel
from typing import List, Optional

class KeystrokeEvent(BaseModel):
    key: str
    press_timestamp: float
    release_timestamp: float

class MouseEvent(BaseModel):
    x: float
    y: float
    timestamp: float
    button: Optional[str] = 'NoButton'
    state: Optional[str] = 'Move'

class BehaviorData(BaseModel):
    user_id: str
    keystrokes: List[KeystrokeEvent]
    mouse_events: List[MouseEvent]
