import math
import random
import asyncio
from typing import Dict, Any
from traffic.generator import TrafficProfileGenerator
from scaler.default_hpa import DefaultHPAScaler
from scaler.rule_based import ScaleAheadRuleBasedScaler
from scaler.ml_predictive import ScaleAheadMLPredictiveScaler

class SimulationPhysicsEngine:
    """
    Simulates real-world application request processing physics:
    - Pod capacity: 20 RPS per pod at optimal 60% CPU load
    - Queue backlog buildup when incoming RPS > total pod capacity
    - CPU utilization calculation
    - P95 Latency escalation (exponential increase as queue depth grows)
    - Error rate % (requests dropped or timed out when queue overflows > 200 items)
    """

    POD_CAPACITY_RPS = 22.0  # RPS capacity per pod

    def __init__(self):
        self.hpa_scaler = DefaultHPAScaler()
        self.rule_scaler = ScaleAheadRuleBasedScaler()
        self.ml_scaler = ScaleAheadMLPredictiveScaler()
        self.order_burst_queue = 0.0

    def inject_burst(self, extra_queue: float):
        self.order_burst_queue += extra_queue

    def tick(self, sim_state) -> Dict[str, Any]:
        sim_state.time_step += 1
        step = sim_state.time_step

        # 1. Calculate incoming RPS for this tick
        incoming_rps = TrafficProfileGenerator.calculate_rps(
            step, sim_state.traffic_scenario, sim_state.target_rps
        )
        sim_state.current_incoming_rps = incoming_rps
        sim_state.rps_history.append(incoming_rps)
        if len(sim_state.rps_history) > 60:
            sim_state.rps_history.pop(0)

        # 2. Update each of the 3 scalers
        for scaler_key, scaler_data in sim_state.scalers.items():
            pods = scaler_data["pods"]

            # Compute processing physics for current pod count
            processing_capacity = pods * self.POD_CAPACITY_RPS
            
            # Incoming requests + injected manual order burst
            current_incoming = incoming_rps
            if self.order_burst_queue > 0:
                current_incoming += self.order_burst_queue

            # Queue depth dynamics
            delta = current_incoming - processing_capacity
            new_queue = max(0.0, scaler_data["queue_depth"] + delta)
            scaler_data["queue_depth"] = new_queue

            # CPU Utilization % calculation
            # Base load + load ratio
            load_ratio = current_incoming / max(1.0, processing_capacity)
            cpu = min(100.0, max(15.0, load_ratio * 65.0 + random.uniform(-2, 2)))
            scaler_data["cpu_util"] = cpu

            # P95 Latency calculation (ms)
            # Base latency 20ms + queue backlog delay (each queued item adds 8ms delay)
            queue_delay = (new_queue / max(1.0, pods)) * 12.0
            cpu_overload_delay = max(0.0, (cpu - 80.0) ** 1.8)
            latency = 18.0 + queue_delay + cpu_overload_delay + random.uniform(-1, 3)
            scaler_data["latency_ms"] = max(15.0, latency)

            # Error rate calculation (%)
            # If queue overflows > 150 items or CPU == 100%, requests drop/timeout
            if new_queue > 150:
                overflow = new_queue - 150
                error_pct = min(45.0, (overflow / 150.0) * 35.0)
            elif cpu > 95.0:
                error_pct = random.uniform(1.0, 5.0)
            else:
                error_pct = 0.0
            scaler_data["error_rate"] = round(error_pct, 2)

            # Increment totals
            processed_this_step = min(current_incoming, processing_capacity)
            scaler_data["total_processed"] += int(processed_this_step)
            scaler_data["total_errors"] += int(processed_this_step * (error_pct / 100.0))

            # Store metric histories for sparklines
            scaler_data["history_pods"].append(pods)
            scaler_data["history_latency"].append(round(scaler_data["latency_ms"], 1))
            scaler_data["history_queue"].append(round(new_queue, 1))
            scaler_data["history_cost"].append(round(pods * 0.08, 3))

            if len(scaler_data["history_pods"]) > 40:
                scaler_data["history_pods"].pop(0)
                scaler_data["history_latency"].pop(0)
                scaler_data["history_queue"].pop(0)
                scaler_data["history_cost"].pop(0)

            # 3. Evaluate next replica target based on scaler strategy
            if scaler_key == "default_hpa":
                new_pods = self.hpa_scaler.evaluate(pods, cpu, new_queue)
            elif scaler_key == "rule_based":
                new_pods = self.rule_scaler.evaluate(pods, new_queue, incoming_rps)
            elif scaler_key == "ml_predictive":
                new_pods = self.ml_scaler.evaluate(pods, sim_state.rps_history, new_queue)
            else:
                new_pods = pods

            scaler_data["pods"] = new_pods

        # Reset burst queue after application across scalers
        if self.order_burst_queue > 0:
            self.order_burst_queue = 0.0

        return {
            "time_step": sim_state.time_step,
            "incoming_rps": round(incoming_rps, 1),
            "scalers": sim_state.scalers
        }

physics_engine = SimulationPhysicsEngine()
