/**
 * ═══════════════════════════════════════════════════════════
 * WeatherSense IoT — Dashboard Application
 * Real-time sensor monitoring with Chart.js & Socket.IO
 * ═══════════════════════════════════════════════════════════
 */

// ── Global State ──────────────────────────────────────────
const state = {
    sensors: {},
    selectedChartSensor: 1,
    chartData: {},        // { sensorId: { metric: [values] } }
    chartLabels: {},      // { sensorId: [timestamps] }
    maxDataPoints: 60,
    isStreaming: true,
    charts: {},
    alertCount: 0,
};

// ── Socket.IO Connection ──────────────────────────────────
const socket = io();

socket.on('connect', () => {
    document.getElementById('statusDot').classList.remove('disconnected');
    document.getElementById('connectionLabel').textContent = 'Connected — Live';
    console.log('[WS] Connected to server');
});

socket.on('disconnect', () => {
    document.getElementById('statusDot').classList.add('disconnected');
    document.getElementById('connectionLabel').textContent = 'Disconnected';
    console.log('[WS] Disconnected');
});

// ── Real-time Sensor Updates ──────────────────────────────
socket.on('sensor_update', (data) => {
    const id = data.sensor_id;
    state.sensors[id] = data;

    // Store chart data
    if (!state.chartData[id]) {
        state.chartData[id] = {
            temperature: [], humidity: [], pressure: [],
            wind_speed: [], rainfall: [], uv_index: [], aqi: []
        };
        state.chartLabels[id] = [];
    }

    const time = new Date(data.timestamp).toLocaleTimeString();
    state.chartLabels[id].push(time);
    if (state.chartLabels[id].length > state.maxDataPoints) {
        state.chartLabels[id].shift();
    }

    for (const metric of Object.keys(state.chartData[id])) {
        state.chartData[id][metric].push(data[metric]);
        if (state.chartData[id][metric].length > state.maxDataPoints) {
            state.chartData[id][metric].shift();
        }
    }

    // Update visible section
    updateDashboardCard(data);
    updateDashboardCharts();

    const currentSection = document.querySelector('.section.active')?.id;
    if (currentSection === 'section-charts' && id === state.selectedChartSensor) {
        updateLiveCharts(id);
    }

    // Update reading count
    let total = 0;
    for (const sid in state.chartData) {
        total += state.chartData[sid].temperature.length;
    }
    document.getElementById('totalReadings').textContent = total;
});

// ── Alert Events ──────────────────────────────────────────
socket.on('alert_triggered', (alert) => {
    state.alertCount++;
    const badge = document.getElementById('alertBadge');
    badge.style.display = 'inline';
    badge.textContent = state.alertCount;

    showToast(
        alert.severity === 'critical' ? '🚨' : '⚠️',
        `${alert.severity.toUpperCase()} Alert`,
        alert.message,
        alert.severity
    );
});

socket.on('alert_cleared', () => {
    if (state.alertCount > 0) state.alertCount--;
    const badge = document.getElementById('alertBadge');
    badge.textContent = state.alertCount;
    if (state.alertCount === 0) badge.style.display = 'none';
});

// ═══════════════════════════════════════════════════════════
// Navigation
// ═══════════════════════════════════════════════════════════

function switchSection(sectionName) {
    // Update nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.section === sectionName);
    });

    // Show/hide sections
    document.querySelectorAll('.section').forEach(section => {
        section.classList.toggle('active', section.id === `section-${sectionName}`);
    });

    // Update header
    const titles = {
        dashboard: ['Dashboard', 'Real-time sensor overview'],
        charts: ['Live Charts', 'Interactive data visualizations'],
        aggregation: ['Data Aggregation', 'Algorithm comparison & analysis'],
        statistics: ['Statistics', 'Comprehensive data analysis'],
        alerts: ['Weather Alerts', 'Active alerts & notifications'],
        forecast: ['7-Day Forecast', 'Simulated weather predictions'],
        sensors: ['Sensor Management', 'Configure and monitor stations'],
        settings: ['Settings', 'System configuration & export'],
    };

    const [title, subtitle] = titles[sectionName] || ['Dashboard', ''];
    document.getElementById('pageTitle').textContent = title;
    document.getElementById('pageSubtitle').textContent = subtitle;

    // Load section-specific data
    if (sectionName === 'alerts') loadAlerts();
    if (sectionName === 'forecast') loadForecast();
    if (sectionName === 'sensors') loadSensorManagement();
    if (sectionName === 'statistics') loadStatistics();
    if (sectionName === 'charts') initLiveCharts();

    // Close mobile sidebar
    document.getElementById('sidebar').classList.remove('open');
}

function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
}

// ═══════════════════════════════════════════════════════════
// Dashboard
// ═══════════════════════════════════════════════════════════

function updateDashboardCard(data) {
    const id = data.sensor_id;
    let card = document.getElementById(`sensor-card-${id}`);

    if (!card) {
        card = document.createElement('div');
        card.className = 'glass-card sensor-card';
        card.id = `sensor-card-${id}`;
        document.getElementById('sensorGrid').appendChild(card);
    }

    const windDir = data.wind_direction || 'N';
    const isRain = data.is_rain_event;
    const isStorm = data.is_storm_event;
    let weatherIcon = '☀️';
    if (isStorm) weatherIcon = '⛈️';
    else if (isRain) weatherIcon = '🌧️';
    else if (data.humidity > 80) weatherIcon = '☁️';
    else if (data.humidity > 60) weatherIcon = '⛅';

    card.innerHTML = `
        <div class="sensor-card-header">
            <div>
                <div class="sensor-name">${weatherIcon} ${data.sensor_name}</div>
                <div class="sensor-status"><div class="dot"></div> Online</div>
            </div>
            <span class="sensor-id-badge">SEN-${String(id).padStart(3, '0')}</span>
        </div>
        <div class="sensor-metrics">
            <div class="metric-item">
                <div class="metric-label">🌡️ Temperature</div>
                <div class="metric-value temp">${data.temperature.toFixed(1)}<span class="unit">°C</span></div>
            </div>
            <div class="metric-item">
                <div class="metric-label">💧 Humidity</div>
                <div class="metric-value humidity">${data.humidity.toFixed(1)}<span class="unit">%</span></div>
            </div>
            <div class="metric-item">
                <div class="metric-label">🌬️ Wind</div>
                <div class="metric-value wind">${data.wind_speed.toFixed(1)}<span class="unit">km/h ${windDir}</span></div>
            </div>
            <div class="metric-item">
                <div class="metric-label">📊 Pressure</div>
                <div class="metric-value pressure">${data.pressure.toFixed(1)}<span class="unit">hPa</span></div>
            </div>
            <div class="metric-item">
                <div class="metric-label">🌧️ Rainfall</div>
                <div class="metric-value rain">${data.rainfall.toFixed(1)}<span class="unit">mm</span></div>
            </div>
            <div class="metric-item">
                <div class="metric-label">☀️ UV Index</div>
                <div class="metric-value uv">${data.uv_index.toFixed(1)}</div>
            </div>
            <div class="metric-item">
                <div class="metric-label">🌿 AQI</div>
                <div class="metric-value aqi">${data.aqi.toFixed(0)}</div>
            </div>
            <div class="metric-item">
                <div class="metric-label">🔋 Battery</div>
                <div class="metric-value" style="color:${data.battery > 50 ? 'var(--accent-green)' : 'var(--accent-yellow)'}">${data.battery.toFixed(0)}<span class="unit">%</span></div>
            </div>
        </div>
        <div class="sensor-card-footer">
            <div class="footer-item">📡 Signal: ${data.signal_strength.toFixed(0)} dBm</div>
            <div class="footer-item">🕐 ${new Date(data.timestamp).toLocaleTimeString()}</div>
        </div>
    `;

    // Update active sensor count
    document.getElementById('totalSensors').textContent = Object.keys(state.sensors).length;
}

// ═══════════════════════════════════════════════════════════
// Chart.js Configuration & Helpers
// ═══════════════════════════════════════════════════════════

const chartColors = {
    1: { bg: 'rgba(6, 182, 212, 0.15)', border: '#06b6d4' },
    2: { bg: 'rgba(139, 92, 246, 0.15)', border: '#8b5cf6' },
    3: { bg: 'rgba(16, 185, 129, 0.15)', border: '#10b981' },
    4: { bg: 'rgba(249, 115, 22, 0.15)', border: '#f97316' },
    5: { bg: 'rgba(236, 72, 153, 0.15)', border: '#ec4899' },
    6: { bg: 'rgba(245, 158, 11, 0.15)', border: '#f59e0b' },
};

const defaultChartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 400 },
    plugins: {
        legend: {
            labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
        }
    },
    scales: {
        x: {
            ticks: { color: '#64748b', font: { size: 10 }, maxTicksLimit: 10, maxRotation: 0 },
            grid: { color: 'rgba(148,163,184,0.06)' }
        },
        y: {
            ticks: { color: '#64748b', font: { size: 10 } },
            grid: { color: 'rgba(148,163,184,0.06)' }
        }
    },
    interaction: { intersect: false, mode: 'index' },
};

function createLineChart(canvasId, label, borderColor, bgColor) {
    const ctx = document.getElementById(canvasId)?.getContext('2d');
    if (!ctx) return null;

    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: label,
                data: [],
                borderColor: borderColor,
                backgroundColor: bgColor,
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHitRadius: 10,
            }]
        },
        options: { ...defaultChartOptions }
    });
}

// ── Dashboard Mini Charts ─────────────────────────────────
function initDashboardCharts() {
    const ctx1 = document.getElementById('dashTempChart')?.getContext('2d');
    const ctx2 = document.getElementById('dashHumChart')?.getContext('2d');
    if (!ctx1 || !ctx2) return;

    state.charts.dashTemp = new Chart(ctx1, {
        type: 'line',
        data: { labels: [], datasets: [] },
        options: {
            ...defaultChartOptions,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { family: 'Inter', size: 10 }, boxWidth: 10 }
                }
            }
        }
    });

    state.charts.dashHum = new Chart(ctx2, {
        type: 'line',
        data: { labels: [], datasets: [] },
        options: {
            ...defaultChartOptions,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { family: 'Inter', size: 10 }, boxWidth: 10 }
                }
            }
        }
    });
}

function updateDashboardCharts() {
    if (!state.charts.dashTemp || !state.charts.dashHum) return;

    // Find the sensor with the most data points for labels
    let maxLen = 0;
    let labelsSource = [];
    for (const sid in state.chartLabels) {
        if (state.chartLabels[sid].length > maxLen) {
            maxLen = state.chartLabels[sid].length;
            labelsSource = state.chartLabels[sid];
        }
    }

    const tempDatasets = [];
    const humDatasets = [];

    for (const sid in state.chartData) {
        const c = chartColors[sid] || chartColors[1];
        const sensorName = state.sensors[sid]?.sensor_name || `Sensor ${sid}`;

        tempDatasets.push({
            label: sensorName,
            data: state.chartData[sid].temperature,
            borderColor: c.border,
            backgroundColor: 'transparent',
            borderWidth: 1.5,
            tension: 0.4,
            pointRadius: 0,
        });

        humDatasets.push({
            label: sensorName,
            data: state.chartData[sid].humidity,
            borderColor: c.border,
            backgroundColor: 'transparent',
            borderWidth: 1.5,
            tension: 0.4,
            pointRadius: 0,
        });
    }

    state.charts.dashTemp.data.labels = labelsSource;
    state.charts.dashTemp.data.datasets = tempDatasets;
    state.charts.dashTemp.update('none');

    state.charts.dashHum.data.labels = labelsSource;
    state.charts.dashHum.data.datasets = humDatasets;
    state.charts.dashHum.update('none');
}

// ── Live Charts Section ───────────────────────────────────
function initLiveCharts() {
    const sid = state.selectedChartSensor;

    // Destroy existing charts
    ['tempLive', 'humLive', 'windLive', 'pressureLive', 'rainLive', 'uvAqiLive'].forEach(key => {
        if (state.charts[key]) {
            state.charts[key].destroy();
            state.charts[key] = null;
        }
    });

    state.charts.tempLive = createLineChart('tempChart', 'Temperature (°C)', '#f97316', 'rgba(249,115,22,0.1)');
    state.charts.humLive = createLineChart('humChart', 'Humidity (%)', '#3b82f6', 'rgba(59,130,246,0.1)');
    state.charts.windLive = createLineChart('windChart', 'Wind Speed (km/h)', '#06b6d4', 'rgba(6,182,212,0.1)');
    state.charts.pressureLive = createLineChart('pressureChart', 'Pressure (hPa)', '#8b5cf6', 'rgba(139,92,246,0.1)');
    state.charts.rainLive = createLineChart('rainChart', 'Rainfall (mm)', '#3b82f6', 'rgba(59,130,246,0.15)');

    // UV + AQI dual axis
    const ctx = document.getElementById('uvAqiChart')?.getContext('2d');
    if (ctx) {
        state.charts.uvAqiLive = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'UV Index',
                        data: [],
                        borderColor: '#f59e0b',
                        backgroundColor: 'rgba(245,158,11,0.1)',
                        borderWidth: 2, fill: true, tension: 0.4, pointRadius: 0,
                        yAxisID: 'y'
                    },
                    {
                        label: 'AQI',
                        data: [],
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16,185,129,0.1)',
                        borderWidth: 2, fill: true, tension: 0.4, pointRadius: 0,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                ...defaultChartOptions,
                scales: {
                    ...defaultChartOptions.scales,
                    y: {
                        ...defaultChartOptions.scales.y,
                        position: 'left',
                        title: { display: true, text: 'UV Index', color: '#f59e0b' }
                    },
                    y1: {
                        ticks: { color: '#64748b', font: { size: 10 } },
                        grid: { drawOnChartArea: false },
                        position: 'right',
                        title: { display: true, text: 'AQI', color: '#10b981' }
                    }
                }
            }
        });
    }

    updateLiveCharts(sid);
}

function updateLiveCharts(sid) {
    const data = state.chartData[sid];
    const labels = state.chartLabels[sid];
    if (!data || !labels) return;

    const chartMap = {
        tempLive: 'temperature',
        humLive: 'humidity',
        windLive: 'wind_speed',
        pressureLive: 'pressure',
        rainLive: 'rainfall',
    };

    for (const [chartKey, metric] of Object.entries(chartMap)) {
        const chart = state.charts[chartKey];
        if (chart) {
            chart.data.labels = labels;
            chart.data.datasets[0].data = data[metric];
            chart.update('none');
        }
    }

    // UV + AQI chart
    if (state.charts.uvAqiLive) {
        state.charts.uvAqiLive.data.labels = labels;
        state.charts.uvAqiLive.data.datasets[0].data = data.uv_index;
        state.charts.uvAqiLive.data.datasets[1].data = data.aqi;
        state.charts.uvAqiLive.update('none');
    }
}

function updateChartSensor() {
    state.selectedChartSensor = parseInt(document.getElementById('chartSensorSelect').value);
    initLiveCharts();
}

// ═══════════════════════════════════════════════════════════
// Data Aggregation
// ═══════════════════════════════════════════════════════════

async function runAggregation() {
    const sensorId = document.getElementById('aggSensorSelect').value;
    const metric = document.getElementById('aggMetricSelect').value;
    const window = document.getElementById('aggWindow').value;
    const alpha = document.getElementById('aggAlpha').value;

    try {
        const res = await fetch(`/api/compare?sensor_id=${sensorId}&metric=${metric}&window=${window}&alpha=${alpha}`);
        const data = await res.json();

        const grid = document.getElementById('aggResultsGrid');
        grid.innerHTML = '';

        const algoNames = { sma: 'Simple Moving Avg', ema: 'Exponential MA', wma: 'Weighted MA', median: 'Median Filter', minmax: 'Min/Max' };
        const algoColors = { sma: '#06b6d4', ema: '#8b5cf6', wma: '#10b981', median: '#f59e0b', minmax: '#ec4899' };

        const values = [];

        for (const [algo, result] of Object.entries(data.comparisons)) {
            if (!result) continue;

            const value = result.value ?? result.midpoint ?? 'N/A';
            const detail = algo === 'minmax'
                ? `Range: ${result.min_value?.toFixed(2)} – ${result.max_value?.toFixed(2)}`
                : `Data Points: ${result.data_points || 0}`;

            const card = document.createElement('div');
            card.className = 'glass-card agg-result-card';
            card.innerHTML = `
                <div class="algo-name" style="color:${algoColors[algo]}">${algoNames[algo] || algo}</div>
                <div class="algo-value">${typeof value === 'number' ? value.toFixed(2) : value}</div>
                <div class="algo-detail">${detail}</div>
            `;
            grid.appendChild(card);

            if (typeof value === 'number') {
                values.push({ algo: algoNames[algo], value, color: algoColors[algo] });
            }
        }

        // Update comparison chart
        updateAggChart(values, metric);

    } catch (err) {
        console.error('Aggregation error:', err);
        showToast('❌', 'Error', 'Failed to run aggregation', 'critical');
    }
}

function updateAggChart(values, metric) {
    if (state.charts.aggCompare) {
        state.charts.aggCompare.destroy();
    }

    const ctx = document.getElementById('aggCompareChart')?.getContext('2d');
    if (!ctx) return;

    state.charts.aggCompare = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: values.map(v => v.algo),
            datasets: [{
                label: `${metric.replace('_', ' ')} — Algorithm Results`,
                data: values.map(v => v.value),
                backgroundColor: values.map(v => v.color + '33'),
                borderColor: values.map(v => v.color),
                borderWidth: 2,
                borderRadius: 8,
            }]
        },
        options: {
            ...defaultChartOptions,
            plugins: {
                legend: { display: false },
            },
            scales: {
                ...defaultChartOptions.scales,
                y: {
                    ...defaultChartOptions.scales.y,
                    beginAtZero: false,
                }
            }
        }
    });
}

// ═══════════════════════════════════════════════════════════
// Statistics
// ═══════════════════════════════════════════════════════════

async function loadStatistics() {
    const sensorId = document.getElementById('statsSensorSelect').value;
    const grid = document.getElementById('statsGrid');
    grid.innerHTML = '<div class="spinner"></div>';

    const metrics = ['temperature', 'humidity', 'pressure', 'wind_speed', 'rainfall', 'uv_index', 'aqi'];
    const icons = { temperature: '🌡️', humidity: '💧', pressure: '📊', wind_speed: '🌬️', rainfall: '🌧️', uv_index: '☀️', aqi: '🌿' };
    const units = { temperature: '°C', humidity: '%', pressure: 'hPa', wind_speed: 'km/h', rainfall: 'mm', uv_index: '', aqi: '' };

    let html = '';
    const radarLabels = [];
    const radarData = [];

    for (const metric of metrics) {
        try {
            const res = await fetch(`/api/statistics?sensor_id=${sensorId}&metric=${metric}`);
            const data = await res.json();

            if (data.error) continue;

            radarLabels.push(metric.replace('_', ' '));
            radarData.push(data.mean);

            const trendRes = await fetch(`/api/trend?sensor_id=${sensorId}&metric=${metric}`);
            const trend = await trendRes.json();
            const trendIcon = trend.trend === 'rising' ? '↗️' : trend.trend === 'falling' ? '↘️' : '➡️';

            html += `
                <div class="glass-card stat-card">
                    <div class="stat-icon">${icons[metric]}</div>
                    <div class="stat-value">${data.mean.toFixed(1)}<span style="font-size:0.65rem;color:var(--text-muted);"> ${units[metric]}</span></div>
                    <div class="stat-name">${metric.replace('_', ' ')} (mean)</div>
                    <div style="margin-top:6px; font-size:0.72rem; color:var(--text-muted);">
                        Min: ${data.min.toFixed(1)} · Max: ${data.max.toFixed(1)} · σ: ${data.stdev.toFixed(2)} ${trendIcon}
                    </div>
                </div>
            `;
        } catch (e) {
            console.error(`Stats error for ${metric}:`, e);
        }
    }

    grid.innerHTML = html || '<div class="empty-state"><div class="empty-icon">📉</div><div class="empty-text">Not enough data yet — wait for sensor readings to accumulate</div></div>';

    // Update radar chart
    updateRadarChart(radarLabels, radarData);
}

function updateRadarChart(labels, data) {
    if (state.charts.radar) state.charts.radar.destroy();

    const ctx = document.getElementById('radarChart')?.getContext('2d');
    if (!ctx || labels.length === 0) return;

    // Normalize data to 0-100 scale for radar
    const maxVals = { temperature: 50, humidity: 100, pressure: 1050, 'wind speed': 80, rainfall: 50, 'uv index': 12, aqi: 200 };
    const normalized = labels.map((l, i) => {
        const max = maxVals[l] || 100;
        return Math.min(100, (data[i] / max) * 100);
    });

    state.charts.radar = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
            datasets: [{
                label: 'Normalized Values',
                data: normalized,
                backgroundColor: 'rgba(6, 182, 212, 0.15)',
                borderColor: '#06b6d4',
                borderWidth: 2,
                pointBackgroundColor: '#06b6d4',
                pointBorderColor: '#06b6d4',
                pointRadius: 4,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Inter' } } }
            },
            scales: {
                r: {
                    beginAtZero: true,
                    max: 100,
                    ticks: { color: '#64748b', backdropColor: 'transparent', stepSize: 20 },
                    grid: { color: 'rgba(148,163,184,0.1)' },
                    pointLabels: { color: '#94a3b8', font: { size: 12, family: 'Inter' } },
                    angleLines: { color: 'rgba(148,163,184,0.1)' },
                }
            }
        }
    });
}

// ═══════════════════════════════════════════════════════════
// Alerts
// ═══════════════════════════════════════════════════════════

async function loadAlerts() {
    try {
        const res = await fetch('/api/alerts');
        const data = await res.json();

        document.getElementById('alertTotalCount').textContent = data.summary.total_active;
        document.getElementById('alertCriticalCount').textContent = data.summary.critical;
        document.getElementById('alertWarningCount').textContent = data.summary.warning;
        document.getElementById('alertHistoryCount').textContent = data.summary.total_historical;

        const list = document.getElementById('alertList');
        if (data.active_alerts.length === 0) {
            list.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">✅</div>
                    <div class="empty-text">No active alerts — all stations operating normally</div>
                </div>`;
            return;
        }

        list.innerHTML = data.active_alerts.map(alert => `
            <div class="alert-item ${alert.severity}">
                <div class="alert-icon">${alert.severity === 'critical' ? '🚨' : '⚠️'}</div>
                <div class="alert-body">
                    <div class="alert-msg">${alert.message}</div>
                    <div class="alert-meta">Station: ${alert.sensor_name} · ${new Date(alert.timestamp).toLocaleTimeString()}</div>
                </div>
                <span class="alert-severity ${alert.severity}">${alert.severity}</span>
            </div>
        `).join('');

    } catch (err) {
        console.error('Alerts error:', err);
    }
}

// ═══════════════════════════════════════════════════════════
// Forecast
// ═══════════════════════════════════════════════════════════

async function loadForecast() {
    const sensorId = document.getElementById('forecastSensorSelect').value;

    try {
        const res = await fetch(`/api/forecast?sensor_id=${sensorId}`);
        const data = await res.json();

        const grid = document.getElementById('forecastGrid');
        grid.innerHTML = data.forecast.map(day => `
            <div class="glass-card forecast-card">
                <div class="day-name">${day.day_name.slice(0, 3)}</div>
                <div class="weather-icon">${day.icon}</div>
                <div class="temp-range">
                    <div class="temp-high">${day.high}°</div>
                    <div class="temp-low">${day.low}°</div>
                </div>
                <div class="condition-label">${day.condition}</div>
                <div class="forecast-detail">💧 ${day.rain_chance}% · 🌬️ ${day.wind_speed} km/h</div>
            </div>
        `).join('');

        // Update forecast chart
        updateForecastChart(data.forecast);

    } catch (err) {
        console.error('Forecast error:', err);
    }
}

function updateForecastChart(forecast) {
    if (state.charts.forecast) state.charts.forecast.destroy();

    const ctx = document.getElementById('forecastChart')?.getContext('2d');
    if (!ctx) return;

    state.charts.forecast = new Chart(ctx, {
        type: 'line',
        data: {
            labels: forecast.map(d => d.day_name.slice(0, 3)),
            datasets: [
                {
                    label: 'High',
                    data: forecast.map(d => d.high),
                    borderColor: '#f97316',
                    backgroundColor: 'rgba(249,115,22,0.1)',
                    borderWidth: 2.5,
                    fill: '+1',
                    tension: 0.4,
                    pointRadius: 5,
                    pointBackgroundColor: '#f97316',
                },
                {
                    label: 'Low',
                    data: forecast.map(d => d.low),
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59,130,246,0.1)',
                    borderWidth: 2.5,
                    fill: false,
                    tension: 0.4,
                    pointRadius: 5,
                    pointBackgroundColor: '#3b82f6',
                }
            ]
        },
        options: defaultChartOptions
    });
}

// ═══════════════════════════════════════════════════════════
// Sensor Management
// ═══════════════════════════════════════════════════════════

async function loadSensorManagement() {
    try {
        const res = await fetch('/api/sensors');
        const data = await res.json();

        const tbody = document.getElementById('sensorTableBody');
        tbody.innerHTML = data.sensors.map(s => {
            const latest = s.latest_reading;
            return `
                <tr>
                    <td><span class="sensor-id-badge">SEN-${String(s.sensor_id).padStart(3, '0')}</span></td>
                    <td style="font-weight:600;">${s.name}</td>
                    <td>${s.latitude.toFixed(4)}, ${s.longitude.toFixed(4)}</td>
                    <td>${s.elevation}m</td>
                    <td><span class="status-badge ${s.is_active ? 'online' : 'offline'}">
                        <span style="width:6px;height:6px;border-radius:50%;background:currentColor;"></span>
                        ${s.is_active ? 'Online' : 'Offline'}
                    </span></td>
                    <td>${s.total_readings}</td>
                    <td>${latest ? latest.battery.toFixed(0) + '%' : 'N/A'}</td>
                    <td>${latest ? latest.signal_strength.toFixed(0) + ' dBm' : 'N/A'}</td>
                    <td>
                        <button class="btn btn-secondary" style="padding:4px 10px; font-size:0.75rem;"
                            onclick="toggleSensor(${s.sensor_id}, ${!s.is_active})">
                            ${s.is_active ? '⏸ Pause' : '▶ Resume'}
                        </button>
                    </td>
                </tr>
            `;
        }).join('');

    } catch (err) {
        console.error('Sensor management error:', err);
    }
}

async function toggleSensor(sensorId, active) {
    try {
        await fetch(`/api/sensor/${sensorId}/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ is_active: active })
        });
        loadSensorManagement();
        showToast('📡', 'Sensor Updated', `Sensor ${sensorId} ${active ? 'resumed' : 'paused'}`, 'info');
    } catch (err) {
        console.error('Toggle sensor error:', err);
    }
}

// ═══════════════════════════════════════════════════════════
// Settings / Controls
// ═══════════════════════════════════════════════════════════

async function toggleStream() {
    try {
        const res = await fetch('/api/stream/toggle', { method: 'POST' });
        const data = await res.json();
        state.isStreaming = data.streaming;
        document.getElementById('streamLabel').textContent = data.streaming ? 'Streaming Active' : 'Streaming Paused';
    } catch (err) {
        console.error('Toggle stream error:', err);
    }
}

async function setInterval_() {
    const val = parseInt(document.getElementById('intervalInput').value);
    try {
        await fetch('/api/stream/interval', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ interval: val })
        });
        showToast('⚙️', 'Settings Saved', `Update interval set to ${val}s`, 'info');
    } catch (err) {
        console.error('Set interval error:', err);
    }
}

function exportCSV() {
    const sensorId = parseInt(document.getElementById('exportSensorSelect').value);
    const data = state.chartData[sensorId];
    const labels = state.chartLabels[sensorId];

    if (!data || !labels || labels.length === 0) {
        showToast('⚠️', 'No Data', 'No data available for export. Wait for sensor readings.', 'warning');
        return;
    }

    const metrics = ['temperature', 'humidity', 'pressure', 'wind_speed', 'rainfall', 'uv_index', 'aqi'];
    let csv = 'Timestamp,' + metrics.join(',') + '\n';

    for (let i = 0; i < labels.length; i++) {
        csv += labels[i] + ',' + metrics.map(m => data[m][i] ?? '').join(',') + '\n';
    }

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sensor_${sensorId}_data.csv`;
    a.click();
    URL.revokeObjectURL(url);

    showToast('📦', 'Exported', `Sensor ${sensorId} data exported as CSV`, 'info');
}

// ═══════════════════════════════════════════════════════════
// Toast Notifications
// ═══════════════════════════════════════════════════════════

function showToast(icon, title, message, severity = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${severity}`;
    toast.innerHTML = `
        <span class="toast-icon">${icon}</span>
        <div class="toast-body">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close" onclick="this.parentElement.remove()">✕</button>
    `;
    container.appendChild(toast);

    // Auto-remove after 5s
    setTimeout(() => {
        if (toast.parentElement) {
            toast.style.animation = 'slideOutRight 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }
    }, 5000);
}

// ═══════════════════════════════════════════════════════════
// Utility
// ═══════════════════════════════════════════════════════════

function updateClock() {
    const now = new Date();
    document.getElementById('currentTime').textContent = now.toLocaleTimeString();
}

async function refreshData() {
    showToast('🔄', 'Refreshing', 'Fetching latest data from all sensors...', 'info');
    try {
        const res = await fetch('/api/sensors');
        const data = await res.json();

        for (const s of data.sensors) {
            if (s.latest_reading) {
                updateDashboardCard(s.latest_reading);
            }
        }
    } catch (err) {
        console.error('Refresh error:', err);
    }
}

function populateSensorSelects() {
    fetch('/api/sensors').then(res => res.json()).then(data => {
        const selects = [
            'chartSensorSelect', 'aggSensorSelect',
            'statsSensorSelect', 'forecastSensorSelect', 'exportSensorSelect'
        ];

        selects.forEach(selectId => {
            const select = document.getElementById(selectId);
            if (!select) return;
            select.innerHTML = data.sensors.map(s =>
                `<option value="${s.sensor_id}">${s.name} (SEN-${String(s.sensor_id).padStart(3, '0')})</option>`
            ).join('');
        });

        document.getElementById('settingsSensorCount').textContent = `${data.sensors.length} Stations`;
    });
}

// ═══════════════════════════════════════════════════════════
// Initialization
// ═══════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    console.log('[WeatherSense] Initializing...');
    updateClock();
    setInterval(updateClock, 1000);
    populateSensorSelects();
    initDashboardCharts();
    console.log('[WeatherSense] Ready ✅');
});
