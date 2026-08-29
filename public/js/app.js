// ScaleAhead Frontend Application Logic

let cart = [];
let charts = {};
let maxHistoryLen = 30;

// Initialize Chart.js graphs (for traffic_studio.html)
function initCharts() {
  const podCanvas = document.getElementById('chart-pods');
  if (!podCanvas) return; // Not on traffic studio page

  const chartConfigs = [
    { id: 'chart-pods', label: 'Pods', unit: ' replicas' },
    { id: 'chart-latency', label: 'Latency', unit: ' ms' },
    { id: 'chart-queue', label: 'Queue', unit: ' jobs' },
    { id: 'chart-cost', label: 'Cost', unit: ' $/hr' }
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
    const el = document.getElementById(cfg.id);
    if (!el) return;
    const ctx = el.getContext('2d');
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

// Storefront Product Catalog Loader
async function loadProducts() {
  const container = document.getElementById('products-container');
  if (!container) return; // Not on shop page

  try {
    const res = await fetch('/api/products');
    const data = await res.json();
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
            <button class="btn-add-cart" onclick="addToCart(${prod.id}, '${prod.name.replace(/'/g, "\\'")}', ${prod.price})">
              🛒 Add to Cart
            </button>
          </div>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (err) {
    console.error("Failed to load products:", err);
  }
}

// Shopping Cart Management
function addToCart(id, name, price) {
  const existing = cart.find(item => item.id === id);
  if (existing) {
    existing.qty += 1;
  } else {
    cart.push({ id, name, price, qty: 1 });
  }
  updateCartUI();
  showToast(`Added '${name}' to cart!`);
}

function updateCartUI() {
  const badge = document.getElementById('cart-badge');
  const itemsContainer = document.getElementById('cart-items-list');
  const totalDisplay = document.getElementById('cart-total-price');

  if (!badge) return;

  const totalQty = cart.reduce((sum, item) => sum + item.qty, 0);
  const totalPrice = cart.reduce((sum, item) => sum + (item.price * item.qty), 0);

  badge.innerText = totalQty;
  if (totalDisplay) totalDisplay.innerText = `$${totalPrice.toFixed(2)}`;

  if (itemsContainer) {
    if (cart.length === 0) {
      itemsContainer.innerHTML = `<p style="color: var(--text-muted); text-align: center; margin-top: 2rem;">Your cart is empty.</p>`;
    } else {
      itemsContainer.innerHTML = cart.map(item => `
        <div class="cart-item">
          <div>
            <div class="cart-item-name">${item.name}</div>
            <div style="font-size: 0.8rem; color: var(--text-muted);">Qty: ${item.qty}</div>
          </div>
          <div class="cart-item-price">$${(item.price * item.qty).toFixed(2)}</div>
        </div>
      `).join('');
    }
  }
}

function toggleCartDrawer() {
  const drawer = document.getElementById('cart-drawer');
  if (drawer) {
    drawer.classList.toggle('open');
  }
}

async function checkoutCart() {
  if (cart.length === 0) {
    showToast("⚠️ Your cart is empty!");
    return;
  }

  const totalQuantity = cart.reduce((sum, item) => sum + item.qty, 0);

  try {
    const res = await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: cart[0].id, quantity: totalQuantity })
    });
    const data = await res.json();
    
    cart = [];
    updateCartUI();
    toggleCartDrawer();
    showToast(`⚡ Order placed! Injected ${totalQuantity * 5} backlog jobs into ScaleAhead queue.`);
  } catch (err) {
    console.error("Checkout failed:", err);
  }
}

// Toast Notification Helper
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

// WebSocket Telemetry Client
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

function updateDashboardUI(data) {
  const liveRps = document.getElementById('live-rps-display');
  if (liveRps) liveRps.innerText = data.incoming_rps;

  const scalers = data.scalers;
  if (!scalers) return;

  const hpa = scalers.default_hpa;
  const rule = scalers.rule_based;
  const ml = scalers.ml_predictive;

  // Update numbers on traffic_studio page if present
  if (document.getElementById('hpa-pods')) {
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
  }

  // Update Chart.js datasets
  const stepLabel = `${data.time_step}s`;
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

// Traffic Control Studio Event Handlers
function onSliderChange(val) {
  const display = document.getElementById('slider-rps-val');
  if (display) display.innerText = val;
  sendTrafficControl('manual', parseFloat(val));
}

function selectScenario(scenarioName) {
  document.querySelectorAll('.btn-scenario').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById(`btn-scen-${scenarioName === 'flash_sale' ? 'flash' : scenarioName}`);
  if (btn) btn.classList.add('active');

  const currentSliderVal = parseFloat(document.getElementById('rps-slider') ? document.getElementById('rps-slider').value : 35);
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
    showToast("⚡ Instant Flash Sale Burst (+100 Jobs) Injected!");
  } catch (err) {
    console.error("Burst trigger failed:", err);
  }
}

// DOM Ready Initialization
window.addEventListener('DOMContentLoaded', () => {
  initCharts();
  loadProducts();
  connectWebSocket();
});
