import os
import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

class MLEngine:
    def __init__(self, models_dir: str = "models"):
        self.models_dir = models_dir
        os.makedirs(self.models_dir, exist_ok=True)
        
    def _model_path(self, user_id: str) -> str:
        return os.path.join(self.models_dir, f"{user_id}_model.pkl")
        
    def _scaler_path(self, user_id: str) -> str:
        return os.path.join(self.models_dir, f"{user_id}_scaler.pkl")
        
    def _meta_path(self, user_id: str) -> str:
        return os.path.join(self.models_dir, f"{user_id}_meta.pkl")

    def train_user_profile(self, user_id: str, training_data: list[list[float]]):
        X = np.array(training_data)
        
        # Scale features
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Train Isolation Forest
        model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
        model.fit(X_scaled)
        
        # Determine score normalization bounds
        scores = model.decision_function(X_scaled)
        meta = {
            'min_score': float(np.min(scores)),
            'max_score': float(np.max(scores)),
            'p10': float(np.percentile(scores, 10)),
            'p25': float(np.percentile(scores, 25))
        }
        
        # Save artifacts
        joblib.dump(model, self._model_path(user_id))
        joblib.dump(scaler, self._scaler_path(user_id))
        joblib.dump(meta, self._meta_path(user_id))

    def analyze_behavior(self, user_id: str, feature_vector: list[float]) -> dict:
        m_path = self._model_path(user_id)
        s_path = self._scaler_path(user_id)
        meta_path = self._meta_path(user_id)
        
        if not os.path.exists(m_path) or not os.path.exists(s_path):
            raise ValueError(f"No profile found for user {user_id}")
            
        model = joblib.load(m_path)
        scaler = joblib.load(s_path)
        meta = joblib.load(meta_path)
        
        X = np.array([feature_vector])
        X_scaled = scaler.transform(X)
        
        score = model.decision_function(X_scaled)[0]
        
        # Normalize to [0, 1] trust score using percentiles
        p10 = meta.get('p10', meta['min_score'])
        p25 = meta.get('p25', meta['max_score'])
        
        if score >= p25:
            if meta['max_score'] > p25:
                trust_score = 0.7 + 0.3 * (score - p25) / (meta['max_score'] - p25)
            else:
                trust_score = 1.0
        elif score >= p10:
            if p25 > p10:
                trust_score = 0.4 + 0.3 * (score - p10) / (p25 - p10)
            else:
                trust_score = 0.7
        else:
            if p10 > meta['min_score']:
                trust_score = 0.4 * max(0.0, (score - meta['min_score'])) / (p10 - meta['min_score'])
            else:
                trust_score = 0.0
                
        trust_score = float(np.clip(trust_score, 0.0, 1.0))
            
        return {
            "trust_score": trust_score,
            "anomaly_score": float(score)
        }
