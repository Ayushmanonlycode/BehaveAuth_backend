import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.decomposition import PCA
import time
import random
import os
import sys
import joblib

# Add parent directory to path to import app module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.schemas import BehaviorData, KeystrokeEvent, MouseEvent
from app.feature_extraction import build_feature_vector
from app.ml_engine import MLEngine

# Ensure matplotlib doesn't try to open an X11 window display during background execution
import matplotlib
matplotlib.use('Agg')

def generate_mock_window(user_id: str, offset: float = 0.0, outlier: bool = False) -> BehaviorData:
    base_time = time.time() + offset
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
        
    if outlier:
        keystrokes[0].release_timestamp += 5.0 
        keystrokes[1].press_timestamp += 2.0
        keystrokes[1].release_timestamp += 2.0
        for m in mouse_events:
            m.x += 1000.0
            m.y -= 500.0
            
    return BehaviorData(user_id=user_id, keystrokes=keystrokes, mouse_events=mouse_events)

def main():
    user_id = "vis_user"
    print("Generating mock data...")
    train_windows = [generate_mock_window(user_id, offset=i*5.0) for i in range(100)]
    X_train = [build_feature_vector(w) for w in train_windows]

    normal_test_windows = [generate_mock_window(user_id, offset=i*5.0) for i in range(25)]
    X_normal = [build_feature_vector(w) for w in normal_test_windows]

    anomaly_windows = [generate_mock_window(user_id, offset=i*5.0, outlier=True) for i in range(25)]
    X_anomaly = [build_feature_vector(w) for w in anomaly_windows]

    print("Training models...")
    ml_engine = MLEngine(models_dir="models")
    ml_engine.train_user_profile(user_id, X_train)

    print("Extracting scores...")
    normal_results = [ml_engine.analyze_behavior(user_id, x) for x in X_normal]
    anomaly_results = [ml_engine.analyze_behavior(user_id, x) for x in X_anomaly]

    normal_scores = [res['anomaly_score'] for res in normal_results]
    anomaly_scores = [res['anomaly_score'] for res in anomaly_results]

    normal_trust = [res['trust_score'] for res in normal_results]
    anomaly_trust = [res['trust_score'] for res in anomaly_results]

    sns.set_theme(style="whitegrid")
    artifact_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(artifact_dir, exist_ok=True)

    print("Plotting PCA...")
    X_all = np.array(X_train + X_normal + X_anomaly)
    labels = ['Train (Normal)'] * len(X_train) + ['Test (Normal)'] * len(X_normal) + ['Test (Anomaly)'] * len(X_anomaly)

    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_all)

    plt.figure(figsize=(10, 6))
    sns.scatterplot(x=X_pca[:, 0], y=X_pca[:, 1], hue=labels, palette=['#3498db', '#2ecc71', '#e74c3c'], alpha=0.8, s=60)
    plt.title("PCA of Behavioral Feature Vectors (2D Projection)")
    plt.xlabel("Principal Component 1")
    plt.ylabel("Principal Component 2")
    plt.tight_layout()
    plt.savefig(f"{artifact_dir}/pca_clusters.png", dpi=150)
    plt.close()

    print("Plotting distributions...")
    meta = joblib.load(ml_engine._meta_path(user_id))
    p10 = meta['p10']
    p25 = meta['p25']

    plt.figure(figsize=(10, 6))
    # Add smoothing to kdeplot
    sns.kdeplot(normal_scores, fill=True, label="Normal Test Behavior", color="#2ecc71", bw_adjust=1.5)
    sns.kdeplot(anomaly_scores, fill=True, label="Anomalous Test Behavior", color="#e74c3c", bw_adjust=1.5)
    plt.axvline(p25, color='#f39c12', linestyle='--', label=f'p25 Threshold ({p25:.3f} - ALLOW/REAUTH)')
    plt.axvline(p10, color='#c0392b', linestyle='--', label=f'p10 Threshold ({p10:.3f} - REAUTH/TERMINATE)')
    plt.title("Isolation Forest Decision Function Scores")
    plt.xlabel("Raw Anomaly Score (Higher is more normal)")
    plt.ylabel("Density")
    plt.legend(loc='upper left')
    plt.tight_layout()
    plt.savefig(f"{artifact_dir}/score_distribution.png", dpi=150)
    plt.close()

    plt.figure(figsize=(10, 6))
    sns.histplot(normal_trust, bins=np.linspace(0, 1, 20), color="#2ecc71", label="Normal", alpha=0.7, stat="density")
    sns.histplot(anomaly_trust, bins=np.linspace(0, 1, 20), color="#e74c3c", label="Anomaly", alpha=0.7, stat="density")
    plt.title("Mapped Trust Scores Distribution")
    plt.xlabel("Trust Score [0.0 - 1.0]")
    plt.ylabel("Density")
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{artifact_dir}/trust_scores.png", dpi=150)
    plt.close()

    print("Visualizations successfully generated.")

if __name__ == "__main__":
    main()
