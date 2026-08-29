import math
import random
from typing import List, Tuple

class TrafficProfileGenerator:
    """Generates synthetic RPS load based on active scenario profile."""

    @staticmethod
    def calculate_rps(time_step: int, scenario: str, manual_target_rps: float) -> float:
        """
        Calculates incoming RPS at a specific time step (seconds).
        Scenarios:
        - 'manual': Follows manual slider RPS strictly with slight organic variance.
        - 'ramp': Linear increase from 10 RPS up to 300 RPS over 60 steps.
        - 'flash_sale': Sudden exponential surge from 20 RPS to 350 RPS at step 20.
        - 'cyclic': Sine wave oscillating between 30 RPS and 250 RPS.
        """
        noise = random.uniform(-0.05, 0.05) * manual_target_rps

        if scenario == "manual":
            base_rps = manual_target_rps
        elif scenario == "ramp":
            cycle_pos = time_step % 120
            if cycle_pos < 60:
                base_rps = 10 + (290.0 * (cycle_pos / 60.0))
            else:
                base_rps = 300.0 - (290.0 * ((cycle_pos - 60) / 60.0))
        elif scenario == "flash_sale":
            cycle_pos = time_step % 90
            if cycle_pos < 20:
                base_rps = 25.0
            elif cycle_pos < 25:
                # Sudden spike in 5 seconds
                progress = (cycle_pos - 20) / 5.0
                base_rps = 25.0 + (325.0 * progress)
            elif cycle_pos < 60:
                base_rps = 350.0
            else:
                # Gradual decrease
                progress = (cycle_pos - 60) / 30.0
                base_rps = 350.0 - (325.0 * progress)
        elif scenario == "cyclic":
            # Sine wave simulation
            radians = (time_step % 100) / 100.0 * 2 * math.pi
            base_rps = 140.0 + (110.0 * math.sin(radians))
        else:
            base_rps = manual_target_rps

        final_rps = max(5.0, base_rps + noise)
        return final_rps

class ForecastingEngine:
    """Holt-Winters / Time-Series forecasting model for proactive pod autoscaling."""

    @staticmethod
    def forecast_traffic(rps_history: List[float], horizon_steps: int = 3) -> float:
        """
        Forecasts future RPS using Double Exponential Smoothing (Holt's Linear Method).
        Returns predicted RPS at horizon_steps (1-3 minutes ahead).
        """
        if len(rps_history) < 3:
            return rps_history[-1] if rps_history else 20.0

        alpha = 0.5  # Level smoothing constant
        beta = 0.3   # Trend smoothing constant

        # Initialize
        level = rps_history[0]
        trend = rps_history[1] - rps_history[0]

        for i in range(1, len(rps_history)):
            val = rps_history[i]
            last_level = level
            level = alpha * val + (1 - alpha) * (level + trend)
            trend = beta * (level - last_level) + (1 - beta) * trend

        # Project horizon steps ahead
        forecasted_rps = level + (horizon_steps * trend)
        return max(5.0, forecasted_rps)
