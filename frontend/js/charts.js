/**
 * JalDrishti — Chart.js Configurations & Helpers
 */

const CHART_COLORS = {
    ph: { border: '#00d4ff', bg: 'rgba(0,212,255,0.1)' },
    dissolved_oxygen: { border: '#00e676', bg: 'rgba(0,230,118,0.1)' },
    bod: { border: '#ffb300', bg: 'rgba(255,179,0,0.1)' },
    temperature: { border: '#ff5252', bg: 'rgba(255,82,82,0.1)' },
    turbidity: { border: '#a78bfa', bg: 'rgba(167,139,250,0.1)' },
    tds: { border: '#06b6d4', bg: 'rgba(6,182,212,0.1)' },
    conductivity: { border: '#f59e0b', bg: 'rgba(245,158,11,0.1)' }
};

const CHART_DEFAULTS = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
        legend: {
            labels: { color: '#94a3b8', font: { family: "'Inter', sans-serif", size: 11 }, boxWidth: 12, padding: 16 }
        },
        tooltip: {
            backgroundColor: 'rgba(17,24,39,0.95)', titleColor: '#f0f4ff',
            bodyColor: '#94a3b8', borderColor: 'rgba(255,255,255,0.1)',
            borderWidth: 1, cornerRadius: 8, padding: 12,
            titleFont: { family: "'Inter', sans-serif", weight: '600' },
            bodyFont: { family: "'Inter', sans-serif" }
        }
    },
    scales: {
        x: {
            ticks: { color: '#64748b', font: { size: 10 }, maxTicksLimit: 12, maxRotation: 0 },
            grid: { color: 'rgba(255,255,255,0.04)', drawBorder: false }
        },
        y: {
            ticks: { color: '#64748b', font: { size: 10 } },
            grid: { color: 'rgba(255,255,255,0.04)', drawBorder: false }
        }
    }
};

function makeDataset(label, data, colorKey, fill = true) {
    const c = CHART_COLORS[colorKey] || CHART_COLORS.ph;
    return {
        label, data,
        borderColor: c.border,
        backgroundColor: fill ? c.bg : 'transparent',
        tension: 0.35, pointRadius: 0, borderWidth: 2, fill
    };
}

function createLineChart(canvasId, labels, datasets) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    return new Chart(ctx, {
        type: 'line',
        data: { labels, datasets },
        options: JSON.parse(JSON.stringify(CHART_DEFAULTS))
    });
}

function updateChartData(chart, labels, datasets) {
    if (!chart) return;
    chart.data.labels = labels;
    datasets.forEach((ds, i) => {
        if (chart.data.datasets[i]) {
            chart.data.datasets[i].data = ds.data;
        }
    });
    chart.update('none');
}
