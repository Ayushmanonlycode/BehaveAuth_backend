class DecisionEngine:
    def __init__(self, high_threshold: float = 0.7, low_threshold: float = 0.4):
        self.high_threshold = high_threshold
        self.low_threshold = low_threshold

    def evaluate(self, trust_score: float) -> dict:
        if trust_score > self.high_threshold:
            decision = "ALLOW"
        elif trust_score > self.low_threshold:
            decision = "REAUTHENTICATE"
        else:
            decision = "TERMINATE"
            
        return {
            "trust_score": trust_score,
            "decision": decision
        }
