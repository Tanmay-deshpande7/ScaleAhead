import math

class ScaleAheadRuleBasedScaler:
    """
    ScaleAhead Rule-Based Scaler.
    - Metrics monitored: Request Queue Depth & Queue Growth Delta (dQ/dt)
    - Direct signal: Reacts to queue depth buildup BEFORE CPU metrics lag.
    - Fast response: Scales immediately when dQ/dt accelerates.
    """
    def __init__(self, queue_threshold: float = 30.0, min_pods: int = 2, max_pods: int = 20):
        self.queue_threshold = queue_threshold
        self.min_pods = min_pods
        self.max_pods = max_pods
        self.prev_queue_depth = 0.0

    def evaluate(self, current_pods: int, current_queue_depth: float, current_rps: float) -> int:
        dq_dt = current_queue_depth - self.prev_queue_depth
        self.prev_queue_depth = current_queue_depth

        # Direct queue depth requirement
        capacity_per_pod = 20.0 # 20 RPS per pod baseline
        needed_for_rps = math.ceil(current_rps / capacity_per_pod)

        # Extra pods for dQ/dt surge
        extra_trend_pods = 0
        if dq_dt > 15.0:
            extra_trend_pods = math.ceil(dq_dt / 20.0)

        desired = max(needed_for_rps + extra_trend_pods, current_pods)

        if current_queue_depth > self.queue_threshold:
            desired = max(desired, math.ceil(current_pods * 1.5))

        if current_queue_depth == 0 and current_rps < (current_pods - 1) * capacity_per_pod * 0.5:
            # Scale down gently
            desired = max(self.min_pods, current_pods - 1)

        return max(self.min_pods, min(self.max_pods, desired))
