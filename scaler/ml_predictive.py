import math
from typing import List
from traffic.generator import ForecastingEngine

class ScaleAheadMLPredictiveScaler:
    """
    ScaleAhead ML Predictive Scaler.
    - Proactive ahead-of-demand scaling model.
    - Analyzes early traffic growth velocity (dRPS/dt) and Holt-Winters time-series projection.
    - Pre-allocates pod capacity BEFORE the traffic surge arrives.
    """
    def __init__(self, min_pods: int = 2, max_pods: int = 20, pod_capacity: float = 22.0):
        self.min_pods = min_pods
        self.max_pods = max_pods
        self.pod_capacity = pod_capacity

    def evaluate(self, current_pods: int, rps_history: List[float], current_queue_depth: float) -> int:
        if len(rps_history) < 2:
            return self.min_pods

        recent_rps = rps_history[-1]
        prev_rps = rps_history[-2]
        velocity = recent_rps - prev_rps  # Rate of traffic growth (dRPS/dt)

        # 1. Time-series forecasting model (3-step horizon projection)
        forecasted_rps = ForecastingEngine.forecast_traffic(rps_history, horizon_steps=3)

        # 2. Proactive Surge Detection: If traffic velocity is accelerating upwards,
        # extrapolate the imminent peak BEFORE the spike arrives
        if velocity > 4.0:
            projected_peak_rps = recent_rps + (velocity * 4.0)
            forecasted_rps = max(forecasted_rps, projected_peak_rps)

        # 3. Compute required pod replicas ahead of demand
        desired_pods = math.ceil(forecasted_rps / self.pod_capacity)
        
        # Buffer for any existing queue backlog clearance
        queue_buffer = math.ceil(current_queue_depth / 35.0)

        total_desired = max(desired_pods + queue_buffer, self.min_pods)

        return max(self.min_pods, min(self.max_pods, total_desired))
