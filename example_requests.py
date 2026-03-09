import time
from fastapi.testclient import TestClient
from app.main import app
from app.schemas import BehaviorData, KeystrokeEvent, MouseEvent

client = TestClient(app)

import random

def generate_mock_window(user_id: str, offset: float = 0.0) -> BehaviorData:
    base_time = time.time() + offset
    # Mock some realistic-ish keystroke timing with random jitter
    keystrokes = []
    for i in range(20):
        jitter = random.uniform(-0.02, 0.02)
        press = base_time + (i * 0.2) + jitter
        release = press + 0.1 + random.uniform(-0.01, 0.01)
        keystrokes.append(KeystrokeEvent(key=str(i), press_timestamp=press, release_timestamp=release))
        
    mouse_events = []
    for i in range(10):
        jitter = random.uniform(-0.05, 0.05)
        t = base_time + (i * 0.4) + jitter
        mouse_events.append(MouseEvent(
            x=100.0 + i*10 + random.uniform(-5, 5), 
            y=200.0 + i*5 + random.uniform(-2, 2), 
            timestamp=t,
            button='NoButton',
            state='Move'
        ))
        
    return BehaviorData(user_id=user_id, keystrokes=keystrokes, mouse_events=mouse_events)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    print("Health Check: OK")

def test_train_and_analyze():
    user_id = "user_test_123"
    
    # Generate 50 windows of data for robust isolation forest training
    windows = [generate_mock_window(user_id, offset=i*5.0) for i in range(50)]
    
    train_payload = {
        "user_id": user_id,
        "training_data": [w.model_dump() for w in windows],
        "use_reduced_features": False
    }
    
    # 1. Train profile
    print("Sending train request...")
    res = client.post("/train", json=train_payload)
    if res.status_code != 200:
        print("Training Failed:")
        print(res.json())
        return
    print("Training Response:", res.json())
    
    # 2. Analyze normally (should be ALLOW)
    analyze_payload = windows[0].model_dump()
    print("Sending normal analyze request...")
    res = client.post("/analyze", json=analyze_payload)
    print("Normal Analyze Response:", res.json())
    
    # 3. Analyze outlier (should be TERMINATE or REAUTHENTICATE)
    outlier = windows[0]
    outlier.keystrokes[0].release_timestamp += 5.0 # extreme hold time outlier
    
    # flight time outlier without causing negative hold time:
    outlier.keystrokes[1].press_timestamp += 2.0
    outlier.keystrokes[1].release_timestamp += 2.0
    
    for m in outlier.mouse_events:
        m.x += 1000.0  # extreme mouse position deviation
        m.y -= 500.0
    print("Sending outlier analyze request...")
    res = client.post("/analyze", json=outlier.model_dump())
    print("Outlier Analyze Response:", res.json())
    
if __name__ == "__main__":
    test_health()
    test_train_and_analyze()
