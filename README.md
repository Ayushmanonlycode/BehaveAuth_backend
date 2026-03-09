# BehaveAuth – Continuous Authentication Using Behavioral Biometrics

## 1. Project Title and Overview

**BehaveAuth** is a real-time continuous authentication backend designed to verify user identity using behavioral biometrics.

Traditional authentication mechanisms, such as passwords or one-time login verification, are vulnerable to session hijacking, credential theft, and terminal takeover. Once an attacker bypasses the initial login, the system implicitly trusts the active session indefinitely.

Continuous authentication solves this by constantly evaluating _how_ a user interacts with the system. This project transforms the former IMAPBotLyzer behavioral feature extraction system—initially built for bot vs. human classification—into a robust anomaly-based continuous authentication backend.

BehaveAuth computes a dynamic **trust score** for each behavioral window during an active session by evaluating:

- **Keystroke dynamics**
- **Mouse dynamics**
- **Machine learning anomaly detection**

If the ongoing behavior significantly deviates from the user's historic profile, the system can prompt for re-authentication or immediately terminate the session.

---

## 2. System Architecture

The continuous authentication pipeline operates in real-time on streaming biometric data.

1. **User Interaction**: The user interacts with the client application (web or desktop).
2. **Behavioral Event Capture**: Raw keystrokes and mouse movements are captured.
3. **Event Window Buffer**: Events are aggregated into contiguous 5–10 second temporal windows.
4. **Feature Extraction**: Raw events are processed into a unified statistical feature vector.
5. **Feature Normalization**: The vector is scaled using the user's baseline standard distribution.
6. **Isolation Forest Model**: An anomaly detection inference evaluates the vector against the user's trained profile.
7. **Trust Score Calculation**: The raw anomaly score is mapped against learned behavioral percentiles to yield a probability.
8. **Decision Engine**: The trust score is evaluated against configured security policies.
9. **Security Action**: The backend responds with `ALLOW`, `REAUTHENTICATE`, or `TERMINATE`.

---

## 3. Behavioral Biometrics Used

The system extracts distinct dynamic capabilities from standard input devices over temporal windows.

### Keystroke Dynamics

Keystroke events measure the rhythm and latency of user typing patterns. Extracted metrics include:

- **Hold Time**: The duration a key is physically depressed (key press → key release).
- **Press Latency**: The time between consecutive key press events (flight time).
- **Release Latency**: The time between consecutive key release events.
- **CPR Time**: The time between releasing one key and pressing the next.
- **Typing Duration**: The total elapsed time for the sequence.

For each sequence metric, the system computes the statistical aggregates: `mean`, `standard deviation`, `minimum`, and `maximum`.

### Mouse Dynamics

Mouse actions evaluate the physical kinematics and spatial control of the user's cursor.
Extracted features include:

- **Velocity**
- **Acceleration**
- **Jerk** (Derivative of acceleration)
- **Curvature**
- **Straightness**
- **Maximum Deviation**
- **Click Duration**

Mouse segments are categorized by the logical intention of the behavior:

- **Mouse Move (MM)**: Standard cursor navigation.
- **Point and Click (PC)**: Cursor targeting leading to a button press.
- **Drag and Drop (DD)**: Movement while a button state is actively held.

Statistical aggregates are computed for each unique action type to capture unique spatial identifiers.

---

## 4. Feature Vector

The extracted behavioral signals are consolidated into a numerical feature vector suitable for machine learning inference.

Mathematical anomalies and temporal variances are represented as floating-point metrics. The system produces approximately **131 behavioral features**.

_Example Feature Vector (partial):_

```json
[
  3.88,
  0.099,
  0.109,
  0.091,
  0.005,
  0.298,
  0.332,
  0.262,
  ...
]
```

---

## 5. Machine Learning Model

BehaveAuth utilizes **Anomaly Detection** rather than binary classification.

In a continuous authentication context, we only have access to legitimate user data during enrollment. Impostor behavior is practically infinite and unknown. Therefore, the system defines what is _normal_ for the user, and flags everything else as an anomaly.

**Model:** `sklearn.ensemble.IsolationForest`

**Configuration:**

```python
IsolationForest(
    n_estimators=100,
    contamination=0.05,
    random_state=42
)
```

A **separate model and standard scaler instance is exclusively trained and persisted per user** to maintain individualized behavioral boundaries.

---

## 6. Trust Score System

The Isolation Forest outputs raw anomaly decision functions across an arbitrary negative-to-positive scale. BehaveAuth converts these raw scores into actionable percentile-based **Trust Scores**, normalized between **0.0 and 1.0**.

- **Positive anomaly score**: Maps tightly to the user's baseline → **Normal behavior** (Trust approaching 1.0)
- **Negative anomaly score**: Falls outside standard distribution → **Suspicious behavior** (Trust approaching 0.0)

During training, the system records the 10th and 25th percentiles of the baseline distribution to act as absolute thresholds.

**Decision Engine Interpretation:**

- **Trust Score > 0.70** → `ALLOW` session
- **Trust Score 0.40 – 0.70** → Require `REAUTHENTICATE`
- **Trust Score < 0.40** → `TERMINATE` session

---

## 7. Project Structure

```text
behaveauth/
├── app/
│   ├── main.py                 # FastAPI application and endpoint routing
│   ├── feature_extraction.py   # Vector construction from behavioral schemas
│   ├── ml_engine.py            # IsolationForest & percentile scaling logic
│   ├── decision_engine.py      # Trust score thresholds policy definition
│   ├── window_processor.py     # Stream buffer for temporal event aggregation
│   └── schemas.py              # Pydantic data validation models
├── feature_extraction/         # Keystroke/Mouse low-level feature parsers
├── models/                     # Serialized joblib User profile artifacts
├── data/                       # Local dataset storage
├── logs/                       # Rotating application logs
├── requirements.txt            # Project dependencies
```

---

## 8. API Endpoints

The system exposes a FastAPI backend for integration into broader authentication flows.

### Health Check

**`GET /health`**

_Example response:_

```json
{
  "status": "ok"
}
```

---

### Train Behavioral Profile

**`POST /train`**

Submits an array of `BehaviorData` windows to train a new Isolation Forest profile for a specific user ID. Requires a minimum of 5 historical windows (ideally 50+) to build a stable scaler distribution.

_Example request:_

```json
{
  "user_id": "user_test_123",
  "training_data": [ ... ],
  "use_reduced_features": false
}
```

_Example response:_

```json
{
  "status": "success",
  "message": "Profile trained for user user_test_123"
}
```

---

### Analyze Behavior

**`POST /analyze`**

Evaluates a single window of keystroke and mouse data against the user's previously trained biometric profile.

_Example request:_

```json
{
  "user_id": "user_test_123",
  "keystrokes": [
    {
      "key": "a",
      "press_timestamp": 1710000001.21,
      "release_timestamp": 1710000001.36
    }
  ],
  "mouse_events": [
    {
      "x": 450,
      "y": 310,
      "timestamp": 1710000001.8,
      "button": "NoButton",
      "state": "Move"
    }
  ]
}
```

_Example response (normal user):_

```json
{
  "trust_score": 0.91,
  "decision": "ALLOW"
}
```

_Example response (anomalous behavior):_

```json
{
  "trust_score": 0.06,
  "decision": "TERMINATE"
}
```

---

## 9. How to Run the System

To deploy the BehaveAuth backend locally, utilize a Python virtual environment.

**1. Install Dependencies**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**2. Start the FastAPI Server**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 10. Manual Testing Guide

A simulation script `example_requests.py` is provided to demonstrate the continuous authentication workflow.

### Step 1 – Train a User Profile

Generate an array of mock data windows and send them to the `/train` endpoint.

Run the script locally:

```bash
python3 example_requests.py
```

_Expected output segment:_

```text
Training Response:
{
  "status": "success",
  "message": "Profile trained for user user_test_123"
}
```

### Step 2 – Test Normal Behavior

The script subsequently fires a normal behavior data payload carrying slight jitter variations, similar to the training baseline.

_Expected output segment:_

```json
{
  "trust_score": 0.9,
  "decision": "ALLOW"
}
```

### Step 3 – Test Anomalous Behavior

Finally, the script injects an `outlier` payload modifying flight times, hold durations, and spatial distances to simulate a hijacked session or distinct user.

_Expected anomalous output segment:_

```json
{
  "trust_score": 0.05,
  "decision": "TERMINATE"
}
```

### Postman Collection

For easier GUI-based manual testing, a Postman collection has been provided.

**1. Import Collection**
Import the `behaveauth_postman_collection.json` file located in the root directory directly into Postman.

**2. Included Endpoints**
The collection comes pre-configured with 4 requests containing raw JSON payloads:

- `1. Health Check`
- `2. Train User Profile (50 Windows)`: Generates the necessary historical variance data.
- `3. Analyze Behavior (Normal)`: Tests the model with an `ALLOW` bounded behavioral window.
- `4. Analyze Behavior (Anomaly)`: Tests an extreme outlier resulting in `TERMINATE`.

This avoids the need to manually construct the dense 131-dimension capable JSON event vectors during API debugging.

---

## 11. Example Logs

The backend outputs structured `logging` traces to monitor feature extraction and anomaly scaling in real-time.

_Example Output:_

```text
2026-03-09 16:17:21,952 [INFO] Received analysis request for user_id=user_test_123 (20 keystrokes, 10 mouse events)
2026-03-09 16:17:21,953 [INFO] Feature vector preview: [3.88, 0.099, 0.109, 0.091, 0.005, 0.298, 0.332, 0.262, ...]
2026-03-09 16:17:21,998 [INFO] Analysis complete for user_id=user_test_123 | Raw Score: 0.107 | Trust: 0.908 | Decision: ALLOW
```

---

## 12. Limitations

While effective, continuous behavioral authentication features inherent complexities:

- **Baseline Requirements**: The anomaly models require sufficient high-quality historical training data to accurately identify standard deviations.
- **Behavioral Drift**: User biometrics subtly shift over months/years depending on fatigue, emotional states, or physical hardware changes.
- **False Positives**: Abnormal physiological states (e.g., injuries, extreme stress) may flag legitimate users as impostors.
- **Hardware Variance**: Differences in peripheral hardware (e.g., swapping a mechanical keyboard for a flat laptop keyboard, changing mouse DPI) will severely alter temporal metrics and trigger false re-authentications.

---

## 13. Future Improvements

To scale this prototype into a production-ready security framework, the following enhancements are recommended:

- **Adaptive Retraining**: Implement automated profile drift capturing, sequentially adding verified `ALLOW` windows to a moving baseline.
- **Feature Reduction**: Integrate PCA/Shapley Value analysis to run continuous selection on the 131-dimension vector to boost low-end system inference bounds.
- **Device Fingerprinting**: Correlate behavioral anomaly scores with browser fingerprints and device IDs.
- **Contextual Signals**: Incorporate secondary features like IP tracking, network locations, and time-of-day behavioral patterns.
- **Multi-Modal Ensembles**: Decouple keystroke and mouse anomaly forests to allow independent voting rather than unified scalar failure.
- **Federated Learning**: Aggregate generalized impostor behaviors across tenant organizations while maintaining localized user baselines.
