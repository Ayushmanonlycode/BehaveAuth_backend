import statistics
from app.schemas import KeystrokeEvent
from typing import List

def extract_key_features(events: List[KeystrokeEvent]) -> List[float]:
    if not events:
        return [0.0] * 17

    hold_times = []
    cpr_times = []
    pressed_times = []
    released_times = []
    
    events = sorted(events, key=lambda e: e.press_timestamp)
    
    for i, event in enumerate(events):
        hold_times.append(max(0.0, event.release_timestamp - event.press_timestamp))
        pressed_times.append(event.press_timestamp)
        released_times.append(event.release_timestamp)
        
        if i > 0:
            cpr_times.append(max(0.0, event.release_timestamp - events[i-1].press_timestamp))
            
    total_time_taken = events[-1].release_timestamp - events[0].press_timestamp if events else 0.0
    
    release_latency = [max(0.0, released_times[i + 1] - released_times[i]) for i in range(len(released_times) - 1)]
    press_latency = [max(0.0, pressed_times[i + 1] - pressed_times[i]) for i in range(len(pressed_times) - 1)]

    def safe_stats(arr):
        if not arr: return 0.0, 0.0, 0.0, 0.0
        if len(arr) == 1: return float(arr[0]), float(arr[0]), float(arr[0]), 0.0
        return float(statistics.mean(arr)), float(max(arr)), float(min(arr)), float(statistics.stdev(arr))

    avg_hold, max_hold, min_hold, sd_hold = safe_stats(hold_times)
    avg_cpr, max_cpr, min_cpr, sd_cpr = safe_stats(cpr_times)
    avg_rel, max_rel, min_rel, sd_rel = safe_stats(release_latency)
    avg_press, max_press, min_press, sd_press = safe_stats(press_latency)

    return [
        float(total_time_taken), avg_hold, max_hold, min_hold, sd_hold,
        avg_cpr, max_cpr, min_cpr, sd_cpr,
        avg_rel, max_rel, min_rel, sd_rel,
        avg_press, max_press, min_press, sd_press
    ]
