from app.schemas import BehaviorData
from feature_extraction.key_features import extract_key_features
from feature_extraction.mouse_features import extract_mouse_features

def build_feature_vector(data: BehaviorData, use_reduced_set: bool = False) -> list[float]:
    key_features = extract_key_features(data.keystrokes)
    mouse_features = extract_mouse_features(data.mouse_events)
    
    if use_reduced_set:
        reduced_keys = [
            key_features[1],  # avg hold
            key_features[4],  # sd hold
            key_features[13], # avg press
            key_features[16], # sd press
            key_features[9],  # avg release
            key_features[12], # sd release
            key_features[5],  # avg cpr
            key_features[8],  # sd cpr
        ]
        
        # Mouse feature indices from mouse_sessions.py
        reduced_mouse = [
            mouse_features[2],   # mm_avg_v
            mouse_features[3],   # mm_sd_v
            mouse_features[6],   # mm_avg_a
            mouse_features[10],  # mm_avg_j
            mouse_features[18],  # mm_avg_straightness
            mouse_features[74] if len(mouse_features) > 74 else 0.0 # pc_avg_click_time
        ]
        
        return reduced_keys + reduced_mouse
        
    return key_features + mouse_features
