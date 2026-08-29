// ScaleAhead Frontend Dashboard Application Logic

let activeTab = 'dashboard';
let charts = {};
let maxHistoryLen = 30;

// Initialize Chart.js instances
function initCharts() {
  const chartConfigs = [
    { id: 'chart-pods', label: 'Pods', unit: ' replicas', max: 22 },
    { id: 'chart-latency', label: 'Latency', unit: ' ms', max: null },
    { id: 'chart-queue', label: 'Queue', unit: ' jobs', max: null },
    { id: 'chart-cost', label: 'Cost', unit: ' $/hr', max: null }
  ];

  const commonOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    scales: {
      x: {
        grid: { color: 'rgba(255, 255, 255, 0.05)' },
        ticks: { color: '#9ca3af', font: { family: 'Outfit', size: 11 } }
      },
      y: {
        grid: { color: 'rgba(255, 255, 255, 0.05)' },
        ticks: { color: '#9ca3af', font: { family: 'Outfit', size: 11 } },
        beginAtZero: true
      }
    },
    plugins: {
      legend: {
        labels: { color: '#f9fafb', font: { family: 'Outfit', size: 12 }, usePointStyle: true }
      }
    }
  };

  chartConfigs.forEach(cfg => {
    const ctx = document.getElementById(cfg.id).getContext('2d');
    charts[cfg.id] = new Chart(ctx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'Default K8s HPA',
            borderColor: '#ef4444',
            backgroundColor: 'rgba(239, 68, 68, 0.1)',
            data: [],
            borderWidth: 2,
            tension: 0.3,
            pointRadius: 2
          },
          {
            label: 'ScaleAhead Rule-Based',
            borderColor: '#f59e0b',
            backgroundColor: 'rgba(245, 158, 11, 0.1)',
            data: [],
            borderWidth: 2,
            tension: 0.3,
            pointRadius: 2
          },
          {
            label: 'ScaleAhead ML Predictive',
            borderColor: '#10b981',
            backgroundColor: 'rgba(16, 185, 129, 0.15)',
            data: [],
            borderWidth: 3,
            tension: 0.3,
            pointRadius: 3
          }
        ]
      },
      options: JSON.parse(JSON.stringify(commonOptions))
    });
  });
}

// Switch navigation tabs
function switchTab(tabId) {
  activeTab = tabId;
  document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
  document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));

  document.getElementById(`view-${tabId}`).classList.add('active');
  const activeBtn = Array.from(document.querySelectorAll('.tab-btn')).find(b => b.getAttribute('onclick').includes(tabId));
  if (activeBtn) activeBtn.classList.add('active');
}

// Fetch & render shop catalog products
async function loadProducts() {
  try {
    const res = await fetch('/api/products');
    const data = await res.json();
    const container = document.getElementById('products-container');
    container.innerHTML = '';

    data.products.forEach(prod => {
      const card = document.createElement('div');
      card.className = 'product-card';
      card.innerHTML = `
        <img src="${prod.image}" alt="${prod.name}" class="product-img">
        <div class="product-info">
          <div class="product-name">${prod.name}</div>
          <div class="product-desc">${prod.desc}</div>
          <div class="product-bottom">
            <div class="product-price">$${prod.price}</div>
            <button class="btn-buy" onclick="buyProduct(${prod.id})">🛒 Order Now</button>
          </div>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (err) {
    console.error("Failed to load products:", err);
  }
}

// Trigger buy order API call
async function buyProduct(prodId) {
  try {
    const res = await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: prodId, quantity: 1 })
    });
    const data = await res.json();
    showToast(`🛒 ${data.message}`);
  } catch (err) {
    console.error("Failed to place order:", err);
  }
}

// Simple floating toast notification
function showToast(msg) {
  const toast = document.createElement('div');
  toast.style.position = 'fixed';
  toast.style.bottom = '24px';
  toast.style.right = '24px';
  toast.style.background = '#10b981';
  toast.style.color = '#fff';
  toast.style.padding = '12px 20px';
  toast.style.borderRadius = '10px';
  toast.style.fontWeight = '600';
  toast.style.boxShadow = '0 0 20px rgba(16, 185, 129, 0.4)';
  toast.style.zIndex = '1000';
  toast.style.transition = 'all 0.3s ease';
  toast.innerText = msg;

  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 300);
  }, 2500);
}

// Connect WebSocket live telemetry stream
function connectWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws/telemetry`;
  const ws = new WebSocket(wsUrl);

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    updateDashboardUI(data);
  };

  ws.onclose = () => {
    setTimeout(connectWebSocket, 2000);
  };
}

// Update UI & Chart datasets on each telemetry step
function updateDashboardUI(data) {
  const stepLabel = `${data.time_step}s`;
  document.getElementById('live-rps-display').innerText = data.incoming_rps;

  const scalers = data.scalers;
  const hpa = scalers.default_hpa;
  const rule = scalers.rule_based;
  const ml = scalers.ml_predictive;

  // Update summary numbers
  document.getElementById('hpa-pods').innerText = hpa.pods;
  document.getElementById('hpa-latency').innerText = `${hpa.latency_ms.toFixed(1)} ms`;
  document.getElementById('hpa-queue').innerText = hpa.queue_depth.toFixed(0);
  document.getElementById('hpa-cost').innerText = `$${(hpa.pods * 0.08).toFixed(2)}`;

  document.getElementById('rule-pods').innerText = rule.pods;
  document.getElementById('rule-latency').innerText = `${rule.latency_ms.toFixed(1)} ms`;
  document.getElementById('rule-queue').innerText = rule.queue_depth.toFixed(0);
  document.getElementById('rule-cost').innerText = `$${(rule.pods * 0.08).toFixed(2)}`;

  document.getElementById('ml-pods').innerText = ml.pods;
  document.getElementById('ml-latency').innerText = `${ml.latency_ms.toFixed(1)} ms`;
  document.getElementById('ml-queue').innerText = ml.queue_depth.toFixed(0);
  document.getElementById('ml-cost').innerText = `$${(ml.pods * 0.08).toFixed(2)}`;

  // Push dataset values to Chart.js
  updateChartData(charts['chart-pods'], stepLabel, [hpa.pods, rule.pods, ml.pods]);
  updateChartData(charts['chart-latency'], stepLabel, [hpa.latency_ms, rule.latency_ms, ml.latency_ms]);
  updateChartData(charts['chart-queue'], stepLabel, [hpa.queue_depth, rule.queue_depth, ml.queue_depth]);
  updateChartData(charts['chart-cost'], stepLabel, [hpa.pods * 0.08, rule.pods * 0.08, ml.pods * 0.08]);
}

function updateChartData(chart, label, values) {
  if (!chart) return;
  
  chart.data.labels.push(label);
  if (chart.data.labels.length > maxHistoryLen) {
    chart.data.labels.shift();
  }

  values.forEach((val, idx) => {
    chart.data.datasets[idx].data.push(val);
    if (chart.data.datasets[idx].data.length > maxHistoryLen) {
      chart.data.datasets[idx].data.shift();
    }
  });

  chart.update('none');
}

// Traffic Control Handlers
function onSliderChange(val) {
  document.getElementById('slider-rps-val').innerText = val;
  sendTrafficControl('manual', parseFloat(val));
}

function selectScenario(scenarioName) {
  document.querySelectorAll('.btn-scenario').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById(`btn-scen-${scenarioName === 'flash_sale' ? 'flash' : scenarioName}`);
  if (btn) btn.classList.add('active');

  const currentSliderVal = parseFloat(document.getElementById('rps-slider').value);
  sendTrafficControl(scenarioName, currentSliderVal);
}

async function sendTrafficControl(scenario, targetRps) {
  try {
    await fetch('/api/traffic/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario: scenario, target_rps: targetRps })
    });
  } catch (err) {
    console.error("Traffic control update failed:", err);
  }
}

async function triggerInstantBurst() {
  try {
    await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: 1, quantity: 20 })
    });
    showToast("⚡ Flash Sale Load Burst (+100 Jobs) Injected!");
  } catch (err) {
    console.error("Burst trigger failed:", err);
  }
}

// On Page Load Initialization
window.addEventListener('DOMContentLoaded', () => {
  initCharts();
  loadProducts();
  connectWebSocket();
});
