import time
import math
import asyncio
import random
from typing import Dict, List, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, Response, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter, Gauge, Histogram

app = FastAPI(title="ScaleAhead Engine", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------------------------
# Prometheus Metrics Declarations
# --------------------------------------------------------------------
PROMETHEUS_REQUESTS = Counter("scaleahead_http_requests_total", "Total HTTP requests processed", ["scaler", "status"])
PROMETHEUS_QUEUE_DEPTH = Gauge("scaleahead_http_queue_depth", "Current request queue depth", ["scaler"])
PROMETHEUS_LATENCY = Gauge("scaleahead_http_latency_seconds", "Current P95 latency in seconds", ["scaler"])
PROMETHEUS_ACTIVE_PODS = Gauge("scaleahead_active_pods", "Number of active pod replicas", ["scaler"])
PROMETHEUS_CPU_UTIL = Gauge("scaleahead_cpu_utilization_percent", "CPU utilization percentage", ["scaler"])

# --------------------------------------------------------------------
# E-Commerce Catalog Data
# --------------------------------------------------------------------
PRODUCTS = [
    {
        "id": 1,
        "name": "Cloud-Native Mechanical Keyboard",
        "price": 149.99,
        "rating": 4.9,
        "category": "Peripherals",
        "image": "https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=600&q=80",
        "desc": "Ultra-responsive switches with custom RGB illumination for high-throughput coding."
    },
    {
        "id": 2,
        "name": "Proactive Scaling Noise-Canceling Headphones",
        "price": 299.00,
        "rating": 4.8,
        "category": "Audio",
        "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=600&q=80",
        "desc": "Active noise cancellation engineered to keep you focused during traffic spikes."
    },
    {
        "id": 3,
        "name": "Kubernetes Cluster Monitor 4K Display",
        "price": 499.50,
        "rating": 4.95,
        "category": "Monitors",
        "image": "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?auto=format&fit=crop&w=600&q=80",
        "desc": "High-color accuracy IPS panel dedicated to real-time Grafana telemetry dashboards."
    },
    {
        "id": 4,
        "name": "Predictive ML Smart Watch",
        "price": 220.00,
        "rating": 4.7,
        "category": "Wearables",
        "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=600&q=80",
        "desc": "Forecasting biometric stress levels with Holt-Winters time-series algorithms."
    },
    {
        "id": 5,
        "name": "ScaleAhead Developer Backpack",
        "price": 89.99,
        "rating": 4.85,
        "category": "Gear",
        "image": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=600&q=80",
        "desc": "Waterproof modular backpack designed for multi-service hardware on the go."
    },
    {
        "id": 6,
        "name": "High-Availability Wireless Mouse",
        "price": 79.95,
        "rating": 4.75,
        "category": "Peripherals",
        "image": "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=600&q=80",
        "desc": "Sub-millisecond latency optical sensor with dual-battery failover system."
    }
]

# --------------------------------------------------------------------
# Global Simulation State
# --------------------------------------------------------------------
class SimulationState:
    def __init__(self):
        self.time_step = 0
        self.traffic_scenario = "manual"  # manual, ramp, flash_sale, cyclic
        self.target_rps = 35.0             # User manual slider RPS
        self.current_incoming_rps = 35.0

        # State for 3 independent scaler benchmarks
        # Scaler 1: Default HPA (Reactive CPU)
        # Scaler 2: ScaleAhead Rule-Based (Queue Depth + Trend)
        # Scaler 3: ScaleAhead ML Predictive (Time-series Forecast)
        self.scalers = {
            "default_hpa": {
                "name": "Default K8s HPA",
                "pods": 2,
                "min_pods": 2,
                "max_pods": 20,
                "target_cpu": 70.0,
                "cpu_util": 35.0,
                "queue_depth": 0.0,
                "latency_ms": 25.0,
                "error_rate": 0.0,
                "total_processed": 0,
                "total_errors": 0,
                "history_pods": [],
                "history_latency": [],
                "history_queue": [],
                "history_cost": [],
                "last_scale_time": 0
            },
            "rule_based": {
                "name": "ScaleAhead Rule-Based",
                "pods": 2,
                "min_pods": 2,
                "max_pods": 20,
                "queue_threshold": 40.0,
                "cpu_util": 35.0,
                "queue_depth": 0.0,
                "latency_ms": 25.0,
                "error_rate": 0.0,
                "total_processed": 0,
                "total_errors": 0,
                "history_pods": [],
                "history_latency": [],
                "history_queue": [],
                "history_cost": [],
                "last_scale_time": 0
            },
            "ml_predictive": {
                "name": "ScaleAhead ML Predictive",
                "pods": 2,
                "min_pods": 2,
                "max_pods": 20,
                "forecast_window": 3,
                "cpu_util": 35.0,
                "queue_depth": 0.0,
                "latency_ms": 25.0,
                "error_rate": 0.0,
                "total_processed": 0,
                "total_errors": 0,
                "history_pods": [],
                "history_latency": [],
                "history_queue": [],
                "history_cost": [],
                "last_scale_time": 0
            }
        }
        self.rps_history = []

    def simulated_order_burst(self, amount: float):
        from scaler.simulator import physics_engine
        physics_engine.inject_burst(amount)

sim_state = SimulationState()

# WebSocket connections tracker
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

ws_manager = ConnectionManager()

# Background Simulation Loop
async def run_simulation_loop():
    from scaler.simulator import physics_engine
    while True:
        try:
            telemetry_data = physics_engine.tick(sim_state)
            await ws_manager.broadcast(telemetry_data)
        except Exception as e:
            print(f"Simulation tick error: {e}")
        await asyncio.sleep(1.0)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(run_simulation_loop())


# --------------------------------------------------------------------
# Pydantic Schemas
# --------------------------------------------------------------------
class TrafficControlRequest(BaseModel):
    scenario: str
    target_rps: float

class OrderRequest(BaseModel):
    product_id: int
    quantity: int = 1

# --------------------------------------------------------------------
# API Routes
# --------------------------------------------------------------------
@app.get("/api/products")
def get_products():
    return {"products": PRODUCTS}

@app.post("/api/orders")
def place_order(order: OrderRequest):
    # Dynamic request injection into simulation
    sim_state.simulated_order_burst(order.quantity * 5)
    return {
        "status": "success",
        "message": f"Order received for product #{order.product_id}! Workload injected into queue.",
        "simulated_queue_impact": "+5 queued jobs"
    }

@app.get("/api/traffic/state")
def get_traffic_state():
    return {
        "scenario": sim_state.traffic_scenario,
        "target_rps": sim_state.target_rps,
        "current_rps": round(sim_state.current_incoming_rps, 1),
        "time_step": sim_state.time_step
    }

@app.post("/api/traffic/control")
def set_traffic_control(req: TrafficControlRequest):
    sim_state.traffic_scenario = req.scenario
    sim_state.target_rps = max(1.0, min(500.0, req.target_rps))
    return {
        "status": "updated",
        "scenario": sim_state.traffic_scenario,
        "target_rps": sim_state.target_rps
    }

@app.get("/api/metrics/simulation")
def get_simulation_metrics():
    return {
        "time_step": sim_state.time_step,
        "current_rps": round(sim_state.current_incoming_rps, 1),
        "scalers": {
            k: {
                "name": v["name"],
                "pods": v["pods"],
                "cpu_util": round(v["cpu_util"], 1),
                "queue_depth": round(v["queue_depth"], 1),
                "latency_ms": round(v["latency_ms"], 1),
                "error_rate": round(v["error_rate"], 2),
                "cost_per_hr": round(v["pods"] * 0.08, 3), # $0.08 per pod/hr baseline
                "total_processed": v["total_processed"],
                "total_errors": v["total_errors"]
            }
            for k, v in sim_state.scalers.items()
        }
    }

@app.get("/metrics")
def prometheus_metrics():
    # Update gauges from simulation state
    for k, v in sim_state.scalers.items():
        PROMETHEUS_QUEUE_DEPTH.labels(scaler=k).set(v["queue_depth"])
        PROMETHEUS_LATENCY.labels(scaler=k).set(v["latency_ms"] / 1000.0)
        PROMETHEUS_ACTIVE_PODS.labels(scaler=k).set(v["pods"])
        PROMETHEUS_CPU_UTIL.labels(scaler=k).set(v["cpu_util"])
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.websocket("/ws/telemetry")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep-alive receive loop
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

# Mount Public Static Directory (E-Commerce Storefront & Traffic Studio)
app.mount("/", StaticFiles(directory="public", html=True), name="public")


