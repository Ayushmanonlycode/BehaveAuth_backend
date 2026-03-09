import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

from app.schemas import BehaviorData
from app.feature_extraction import build_feature_vector
from app.ml_engine import MLEngine
from app.decision_engine import DecisionEngine
from app.window_processor import WindowProcessor

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("behaveauth")

app = FastAPI(title="BehaveAuth API")

ml_engine = MLEngine(models_dir="models")
decision_engine = DecisionEngine(high_threshold=0.7, low_threshold=0.4)
window_processor = WindowProcessor(window_size_seconds=5.0)

class TrainRequest(BaseModel):
    user_id: str
    training_data: List[BehaviorData]
    use_reduced_features: bool = False

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/train")
def train_profile(request: TrainRequest):
    """Train or retrain a user's behavioral baseline."""
    logger.info(f"Received training request for user_id={request.user_id} with {len(request.training_data)} windows of data")
    
    if len(request.training_data) < 5:
        logger.warning(f"Training data size is very small ({len(request.training_data)}) for user_id={request.user_id}")
    
    all_features = []
    for data_window in request.training_data:
        try:
            vec = build_feature_vector(data_window, use_reduced_set=request.use_reduced_features)
            all_features.append(vec)
        except Exception as e:
            logger.error(f"Error extracting features during training: {e}")
            
    if not all_features:
        raise HTTPException(status_code=400, detail="Could not extract any valid feature vectors from training data")
        
    try:
        ml_engine.train_user_profile(request.user_id, all_features)
        logger.info(f"Successfully trained profile for user_id={request.user_id}")
        return {"status": "success", "message": f"Profile trained for user {request.user_id}"}
    except Exception as e:
        logger.error(f"Failed to train profile: {e}")
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")

@app.post("/analyze")
def analyze_session(data: BehaviorData, use_reduced_features: bool = False):
    """Analyze real-time behavior window for continuous authentication."""
    logger.info(f"Received analysis request for user_id={data.user_id} ({len(data.keystrokes)} keystrokes, {len(data.mouse_events)} mouse events)")
    
    try:
        feature_vector = build_feature_vector(data, use_reduced_set=use_reduced_features)
    except Exception as e:
        logger.error(f"Feature extraction failed: {e}")
        raise HTTPException(status_code=400, detail="Feature extraction failed")
        
    try:
        # Anomaly Detection & Trust Score
        logger.info(f"Feature vector preview: {feature_vector[:10]}")
        result = ml_engine.analyze_behavior(data.user_id, feature_vector)
        trust_score = result["trust_score"]
        anomaly_score = result["anomaly_score"]
        
        # Decision Engine
        decision_result = decision_engine.evaluate(trust_score)
        
        logger.info(f"Analysis complete for user_id={data.user_id} | Raw Score: {anomaly_score:.3f} | Trust: {trust_score:.3f} | Decision: {decision_result['decision']}")
        
        return {
            "trust_score": float(trust_score),
            "decision": decision_result['decision']
        }
    except ValueError as ve:
        logger.warning(f"Analysis requested for unknown user_id={data.user_id}")
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error during analysis")
