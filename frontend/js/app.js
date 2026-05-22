/**
 * JalDrishti — Main Dashboard Application Logic
 * Handles auth, SSE streaming, map, cards, charts, alerts, and toasts.
 */

// ===== STATE =====
let currentUser = null;
let map = null;
let markers = {};
let waterBodies = [];
let chartPhDo = null, chartBodTurb = null, chartTemp = null, chartTdsCond = null;
let chartHistory = { labels: [], ph: [], do_val: [], bod: [], turb: [], temp: [], tds: [], cond: [] };
let eventSource = null;

// ===== THRESHOLDS =====
const THRESHOLDS = {
    ph: { min: 6.5, max: 8.5, cLow: 5.0, cHigh: 9.5 },
    dissolved_oxygen: { min: 5.0, max: 14.0, cLow: 3.0 },
    bod: { min: 0, max: 3.0, cHigh: 6.0 },
    temperature: { min: 10.0, max: 35.0, cLow: 5.0, cHigh: 40.0 },
    turbidity: { min: 0, max: 5.0, cHigh: 10.0 },
    tds: { min: 0, max: 500, cHigh: 1000 },
    conductivity: { min: 0, max: 800, cHigh: 1500 }
};

function getParamStatus(param, value) {
    if (value == null) return 'safe';
    const t = THRESHOLDS[param];
    if (!t) return 'safe';
    if ((t.cLow != null && value < t.cLow) || (t.cHigh != null && value > t.cHigh)) return 'critical';
    if ((t.min != null && value < t.min) || (t.max != null && value > t.max)) return 'warning';
    return 'safe';
}

// ===== INIT =====
document.addEventListener('DOMContentLoaded', async () => {
    // Auth check
    try {
        const res = await fetch('/api/auth/check', { credentials: 'include' });
        const data = await res.json();
        if (!data.authenticated) { window.location.href = '/'; return; }
        currentUser = data.user;
        document.getElementById('user-name').textContent = currentUser.full_name || currentUser.username;
        document.getElementById('user-avatar').textContent = (currentUser.full_name || currentUser.username)[0].toUpperCase();
        document.getElementById('user-role').textContent = currentUser.role === 'admin' ? 'Administrator' : 'User';
    } catch (e) { window.location.href = '/'; return; }

    initMap();
    await loadWaterBodies();
    await loadAlerts();
    initCharts();
    await loadChartData();
    startSSE();
});

// ===== MAP =====
function initMap() {
    map = L.map('map-container', { zoomControl: true }).setView([28.6139, 77.1500], 11);
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; CartoDB', maxZoom: 18
    }).addTo(map);
}

function updateMapMarkers(waterBodiesData) {
    waterBodiesData.forEach(wb => {
        const r = wb.latest_reading;
        const health = wb.health || 'good';
        const color = health === 'critical' ? '#ff5252' : health === 'warning' ? '#ffb300' : '#00e676';

        const icon = L.divIcon({
            className: 'custom-marker',
            html: `<div style="width:16px;height:16px;border-radius:50%;background:${color};border:3px solid rgba(255,255,255,0.3);box-shadow:0 0 12px ${color}80;"></div>`,
            iconSize: [16, 16], iconAnchor: [8, 8]
        });

        const popup = `
            <div style="min-width:200px;">
                <strong style="font-size:14px;">${wb.name}</strong>
                <div style="color:#94a3b8;font-size:11px;margin:4px 0 8px;">${wb.body_type}</div>
                ${r ? `
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:12px;">
                    <div>pH: <strong>${r.ph}</strong></div>
                    <div>DO: <strong>${r.dissolved_oxygen} mg/L</strong></div>
                    <div>BOD: <strong>${r.bod} mg/L</strong></div>
                    <div>Temp: <strong>${r.temperature}°C</strong></div>
                    <div>Turbidity: <strong>${r.turbidity} NTU</strong></div>
                    <div>TDS: <strong>${r.tds} mg/L</strong></div>
                </div>` : '<div style="color:#64748b;">No data yet</div>'}
                <div style="margin-top:8px;padding-top:8px;border-top:1px solid rgba(255,255,255,0.1);">
                    <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${color};margin-right:6px;"></span>
                    <span style="font-size:11px;text-transform:uppercase;font-weight:600;color:${color};">${health}</span>
                </div>
            </div>`;

        if (markers[wb.id]) {
            markers[wb.id].setIcon(icon).setPopupContent(popup);
        } else {
            markers[wb.id] = L.marker([wb.latitude, wb.longitude], { icon }).addTo(map).bindPopup(popup);
        }
    });
}

// ===== WATER BODIES =====
async function loadWaterBodies() {
    try {
        const res = await fetch('/api/reports/water-bodies', { credentials: 'include' });
        const data = await res.json();
        waterBodies = data.water_bodies || [];
        renderWaterBodyCards(waterBodies);
        updateMapMarkers(waterBodies);
        updateStats(waterBodies);
        populateChartSelect(waterBodies);
    } catch (e) { console.error('Failed to load water bodies:', e); }
}

function updateStats(wbs) {
    let healthy = 0, warnings = 0, critical = 0;
    wbs.forEach(wb => {
        if (wb.health === 'critical') critical++;
        else if (wb.health === 'warning') warnings++;
        else healthy++;
    });
    document.getElementById('stat-water-bodies').textContent = wbs.length;
    document.getElementById('stat-healthy').textContent = healthy;
    document.getElementById('stat-warnings').textContent = warnings;
    document.getElementById('stat-critical').textContent = critical;
}

function renderWaterBodyCards(wbs) {
    const container = document.getElementById('water-body-cards');
    container.innerHTML = wbs.map(wb => {
        const r = wb.latest_reading;
        const health = wb.health || 'good';
        const params = [
            { key: 'ph', label: 'pH', unit: '', val: r?.ph },
            { key: 'dissolved_oxygen', label: 'DO', unit: 'mg/L', val: r?.dissolved_oxygen },
            { key: 'bod', label: 'BOD', unit: 'mg/L', val: r?.bod },
            { key: 'temperature', label: 'Temp', unit: '°C', val: r?.temperature },
            { key: 'turbidity', label: 'Turbidity', unit: 'NTU', val: r?.turbidity },
            { key: 'tds', label: 'TDS', unit: 'mg/L', val: r?.tds }
        ];
        return `
        <div class="data-card glass" id="card-${wb.id}">
            <div class="data-card-header">
                <h3>${wb.name}</h3>
                <span class="health-badge ${health}">${health}</span>
            </div>
            <div class="param-grid">
                ${params.map(p => `
                <div class="param-item">
                    <div class="param-label">${p.label}</div>
                    <div class="param-value ${getParamStatus(p.key, p.val)}">${p.val != null ? p.val : '—'}<span class="param-unit"> ${p.unit}</span></div>
                </div>`).join('')}
            </div>
        </div>`;
    }).join('');
}

function populateChartSelect(wbs) {
    const sel = document.getElementById('chart-wb-select');
    if (!sel) return;
    sel.innerHTML = wbs.map(wb => `<option value="${wb.id}">${wb.name}</option>`).join('');
}

// ===== CHARTS =====
function initCharts() {
    chartPhDo = createLineChart('chart-ph-do', [], [
        makeDataset('pH', [], 'ph'), makeDataset('DO (mg/L)', [], 'dissolved_oxygen')
    ]);
    chartBodTurb = createLineChart('chart-bod-turb', [], [
        makeDataset('BOD', [], 'bod'), makeDataset('Turbidity', [], 'turbidity')
    ]);
    chartTemp = createLineChart('chart-temp', [], [
        makeDataset('Temperature (°C)', [], 'temperature')
    ]);
    chartTdsCond = createLineChart('chart-tds-cond', [], [
        makeDataset('TDS', [], 'tds'), makeDataset('Conductivity', [], 'conductivity')
    ]);
}

async function loadChartData() {
    const sel = document.getElementById('chart-wb-select');
    if (!sel || !sel.value) return;
    try {
        const res = await fetch(`/api/sensors/${sel.value}/history?hours=6&limit=100`, { credentials: 'include' });
        const data = await res.json();
        const readings = data.readings || [];
        const labels = readings.map(r => new Date(r.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }));

        if (chartPhDo) { chartPhDo.data.labels = labels; chartPhDo.data.datasets[0].data = readings.map(r => r.ph); chartPhDo.data.datasets[1].data = readings.map(r => r.dissolved_oxygen); chartPhDo.update('none'); }
        if (chartBodTurb) { chartBodTurb.data.labels = labels; chartBodTurb.data.datasets[0].data = readings.map(r => r.bod); chartBodTurb.data.datasets[1].data = readings.map(r => r.turbidity); chartBodTurb.update('none'); }
        if (chartTemp) { chartTemp.data.labels = labels; chartTemp.data.datasets[0].data = readings.map(r => r.temperature); chartTemp.update('none'); }
        if (chartTdsCond) { chartTdsCond.data.labels = labels; chartTdsCond.data.datasets[0].data = readings.map(r => r.tds); chartTdsCond.data.datasets[1].data = readings.map(r => r.conductivity); chartTdsCond.update('none'); }
    } catch (e) { console.error('Chart load error:', e); }
}

// ===== ALERTS =====
async function loadAlerts() {
    try {
        const res = await fetch('/api/alerts/recent', { credentials: 'include' });
        const data = await res.json();
        renderAlerts(data.alerts || []);

        const unreadRes = await fetch('/api/alerts/unread', { credentials: 'include' });
        const unreadData = await unreadRes.json();
        updateAlertBadge(unreadData.total_unread || 0);
    } catch (e) { console.error('Alerts load error:', e); }
}

function renderAlerts(alerts) {
    const list = document.getElementById('alert-list');
    if (alerts.length === 0) {
        list.innerHTML = '<p style="padding:24px;color:var(--text-muted);text-align:center;">No recent alerts 🎉</p>';
        return;
    }
    list.innerHTML = alerts.map(a => {
        const time = new Date(a.created_at);
        const ago = getTimeAgo(time);
        return `
        <div class="alert-item ${a.is_read ? '' : 'unread'}" onclick="markAlertRead(${a.id}, this)">
            <div class="alert-severity ${a.severity}"></div>
            <div class="alert-message">${a.message}</div>
            <div class="alert-time">${ago}</div>
        </div>`;
    }).join('');
}

function updateAlertBadge(count) {
    const badge = document.getElementById('alert-badge');
    const sidebarBadge = document.getElementById('sidebar-alert-count');
    if (count > 0) {
        badge.textContent = count > 99 ? '99+' : count;
        badge.style.display = 'flex';
        if (sidebarBadge) { sidebarBadge.textContent = count; sidebarBadge.style.display = 'inline-flex'; }
    } else {
        badge.style.display = 'none';
        if (sidebarBadge) sidebarBadge.style.display = 'none';
    }
}

async function markAlertRead(id, el) {
    try {
        await fetch(`/api/alerts/${id}/read`, { method: 'PUT', credentials: 'include' });
        el.classList.remove('unread');
        loadAlerts();
    } catch (e) { console.error(e); }
}

async function markAllRead() {
    try {
        await fetch('/api/alerts/read-all', { method: 'PUT', credentials: 'include' });
        loadAlerts();
        showToast('All alerts marked as read', 'success');
    } catch (e) { console.error(e); }
}

// ===== SSE STREAMING =====
function startSSE() {
    if (eventSource) eventSource.close();
    eventSource = new EventSource('/api/sensors/stream');

    eventSource.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            handleSSEUpdate(data);
        } catch (e) { console.error('SSE parse error:', e); }
    };

    eventSource.onerror = () => {
        console.warn('SSE connection lost, reconnecting in 5s...');
        eventSource.close();
        setTimeout(startSSE, 5000);
    };
}

function handleSSEUpdate(data) {
    const readings = data.readings || [];

    // Update water body cards with new data
    readings.forEach(r => {
        const card = document.getElementById(`card-${r.water_body_id}`);
        if (!card) return;
        const params = [
            { key: 'ph', val: r.ph }, { key: 'dissolved_oxygen', val: r.dissolved_oxygen },
            { key: 'bod', val: r.bod }, { key: 'temperature', val: r.temperature },
            { key: 'turbidity', val: r.turbidity }, { key: 'tds', val: r.tds }
        ];
        const paramEls = card.querySelectorAll('.param-item');
        params.forEach((p, i) => {
            if (paramEls[i]) {
                const valEl = paramEls[i].querySelector('.param-value');
                const status = getParamStatus(p.key, p.val);
                valEl.className = `param-value ${status}`;
                const unitEl = valEl.querySelector('.param-unit');
                const unitText = unitEl ? unitEl.textContent : '';
                valEl.innerHTML = `${p.val != null ? p.val : '—'}<span class="param-unit">${unitText}</span>`;
            }
        });
    });

    // Show toast for new critical alerts
    const alerts = data.alerts || [];
    alerts.filter(a => a.severity === 'critical').slice(0, 2).forEach(a => {
        showToast(a.message, 'critical');
    });

    // Refresh alert count periodically
    if (Math.random() < 0.3) loadAlerts();
}

// ===== TOASTS =====
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<div class="toast-message">${message}</div><button class="toast-close" onclick="this.parentElement.remove()">✕</button>`;
    container.appendChild(toast);
    setTimeout(() => { if (toast.parentElement) toast.remove(); }, 6000);
}

// ===== HELPERS =====
function getTimeAgo(date) {
    const diff = (Date.now() - date.getTime()) / 1000;
    if (diff < 60) return 'just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
}

function handleLogout() {
    fetch('/api/auth/logout', { method: 'POST', credentials: 'include' })
        .then(() => { if (eventSource) eventSource.close(); window.location.href = '/'; });
}

function scrollToSection(id) { document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' }); }

function toggleSidebar() { document.getElementById('sidebar').classList.toggle('open'); }
