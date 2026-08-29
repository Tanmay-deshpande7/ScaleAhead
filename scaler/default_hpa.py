class DefaultHPAScaler:
    """
    Standard Kubernetes HPA Implementation.
    - Metrics monitored: CPU Utilization (%)
    - Policy: Scale out when average CPU > target_cpu (e.g. 70%)
    - Cool-down period: Evaluates every 15 seconds / 5 steps to avoid oscillation
    - Reactive lag: Scales ONLY after CPU is already saturated.
    """
    def __init__(self, target_cpu: float = 70.0, min_pods: int = 2, max_pods: int = 20):
        self.target_cpu = target_cpu
        self.min_pods = min_pods
        self.max_pods = max_pods
        self.cooldown_counter = 0

    def evaluate(self, current_pods: int, cpu_util: float, queue_depth: float) -> int:
        self.cooldown_counter += 1
        if self.cooldown_counter < 3: # 3 step cooldown simulation delay
            return current_pods

        self.cooldown_counter = 0
        if cpu_util > self.target_cpu:
            # HPA standard formula: desiredReplicas = ceil(currentReplicas * (currentMetricValue / targetMetricValue))
            desired = math.ceil(current_pods * (cpu_util / self.target_cpu))
            return max(self.min_pods, min(self.max_pods, desired))
        elif cpu_util < 35.0 and current_pods > self.min_pods:
            # Scale in gradually
            desired = max(self.min_pods, current_pods - 1)
            return desired
        
        return current_pods
