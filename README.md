# ScaleAhead 🌊
> **Smart, Proactive Kubernetes Autoscaler & Benchmarking Suite**

ScaleAhead is a cloud-native proactive autoscaling platform for Kubernetes that addresses the lag and reactive limitations of the built-in Horizontal Pod Autoscaler (HPA). It observes rich metrics such as request queue depth and traffic growth trends ($\Delta Q / \Delta t$), and forecasts upcoming traffic surges using a time-series forecasting model to scale infrastructure **ahead of demand** rather than reacting after response times have degraded.

---

## 🌟 Key Features

1. **🛍️ Target E-Commerce Application**:
   - Authentic storefront with product catalog, shopping cart, and order processing simulation.
   - Built-in Prometheus metrics exporter at `/metrics`.

2. **🎛️ Interactive Traffic Studio**:
   - Live load control panel with manual RPS slider (1-500 RPS).
   - Instant Flash Sale burst load triggers (+100 order backlog injection).
   - Automated traffic profiles: Linear Ramp, Flash Sale Surge, and Daily Sine Wave.

3. **📊 Real-Time Comparative Benchmarking Dashboard**:
   - Side-by-side Chart.js visual analytics comparing:
     - **Default K8s HPA** (Reactive CPU > 70%)
     - **ScaleAhead Rule-Based** (Queue Depth + $\Delta Q / \Delta t$ Trend)
     - **ScaleAhead ML Predictive** (Proactive Time-Series Forecasting)
   - Benchmarks Active Pod Scaling, P95 Latency (ms), Queue Backlog Depth, Error Rate (%), and Estimated Infrastructure Cost ($/hr).

4. **☸️ Kubernetes Native Extension**:
   - Custom Resource Definition (`SmartScaler` CRD: `scaleahead.io/v1alpha1`).
   - Python-based K8s reconciliation controller loop using the `kubernetes` client SDK.

---

## 🚀 Quickstart - Running Locally

### 1. Start the ScaleAhead Server
Run the FastAPI application with Uvicorn:

```powershell
python -m uvicorn app.server:app --reload --port 8000
```

### 2. Open the Web Portal
Open your browser and navigate to:
👉 **`http://localhost:8000/`**

Explore the 3 integrated tabs:
- **📊 Benchmarks**: Observe real-time comparative scaling graphs.
- **🛍️ E-Commerce Shop**: Browse items and place orders to inject workload.
- **🎛️ Traffic Studio**: Move the load slider or click **"Trigger Instant +100 Order Burst"** to watch ML Predictive scale out ahead of demand!

---

## ☸️ Deploying to Kubernetes (`kind` / Docker Desktop)

### 1. Apply the Custom Resource Definition (CRD)
```powershell
kubectl apply -f k8s/crd-smartscaler.yaml
```

### 2. Verify CRD Registration
```powershell
kubectl get crd smartscalers.scaleahead.io
```

### 3. Deploy the Sample App & SmartScaler Instance
```powershell
kubectl apply -f k8s/app-deployment.yaml
kubectl apply -f k8s/smartscaler-sample.yaml
```

---

## 🏗️ Architecture

```
d:\ScaleAhead\
├── app/
│   ├── server.py              # FastAPI Web App, Prometheus metrics & WebSocket telemetry
├── traffic/
│   ├── generator.py           # Traffic profiles & Holt-Winters time-series forecasting engine
├── scaler/
│   ├── default_hpa.py         # Standard reactive HPA scaler
│   ├── rule_based.py          # ScaleAhead queue depth & growth trend scaler
│   ├── ml_predictive.py       # ScaleAhead proactive ML forecasting scaler
│   └── simulator.py           # Unified simulation physics engine
├── dashboard/
│   ├── index.html             # Multi-tab web interface (Storefront + Traffic + Benchmarks)
│   ├── css/style.css          # Dark glassmorphism design system
│   └── js/app.js              # Real-time WebSocket Chart.js visualization
├── controller/
│   └── smartscaler_controller.py  # K8s native CRD reconciliation controller
└── k8s/
    ├── crd-smartscaler.yaml   # SmartScaler CRD (scaleahead.io/v1alpha1)
    ├── smartscaler-sample.yaml # Sample CR instance
    └── app-deployment.yaml    # K8s Deployment & NodePort Service specs
```
