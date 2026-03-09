import json
import time
import random
from app.schemas import BehaviorData, KeystrokeEvent, MouseEvent

def generate_mock_window(user_id: str, offset: float = 0.0) -> BehaviorData:
    base_time = 1710000000.0 + offset  # Use fixed base time for cleaner JSON instead of time.time()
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

def create_postman_collection():
    user_id = "postman_user_123"
    
    # Generate 50 windows for training
    train_windows = [generate_mock_window(user_id, offset=i*5.0).model_dump() for i in range(50)]
    train_payload = {
        "user_id": user_id,
        "training_data": train_windows,
        "use_reduced_features": False
    }

    # Generate normal analyze
    normal_analyze_payload = generate_mock_window(user_id, offset=300.0).model_dump()

    # Generate anomaly analyze
    outlier = generate_mock_window(user_id, offset=400.0)
    outlier.keystrokes[0].release_timestamp += 5.0
    outlier.keystrokes[1].press_timestamp += 2.0
    outlier.keystrokes[1].release_timestamp += 2.0
    for m in outlier.mouse_events:
        m.x += 1000.0
        m.y -= 500.0
    outlier_analyze_payload = outlier.model_dump()

    collection = {
        "info": {
            "name": "BehaveAuth API",
            "description": "Continuous Behavioral Authentication API testing collection.",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "item": [
            {
                "name": "1. Health Check",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "http://localhost:8000/health",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "8000",
                        "path": ["health"]
                    }
                }
            },
            {
                "name": "2. Train User Profile (50 Windows)",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(train_payload, indent=2)
                    },
                    "url": {
                        "raw": "http://localhost:8000/train",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "8000",
                        "path": ["train"]
                    }
                }
            },
            {
                "name": "3. Analyze Behavior (Normal)",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(normal_analyze_payload, indent=2)
                    },
                    "url": {
                        "raw": "http://localhost:8000/analyze",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "8000",
                        "path": ["analyze"]
                    }
                }
            },
            {
                "name": "4. Analyze Behavior (Anomaly)",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(outlier_analyze_payload, indent=2)
                    },
                    "url": {
                        "raw": "http://localhost:8000/analyze",
                        "protocol": "http",
                        "host": ["localhost"],
                        "port": "8000",
                        "path": ["analyze"]
                    }
                }
            }
        ]
    }

    with open("behaveauth_postman_collection.json", "w") as f:
        json.dump(collection, f, indent=2)
    print("Postman collection created: behaveauth_postman_collection.json")

if __name__ == "__main__":
    create_postman_collection()
