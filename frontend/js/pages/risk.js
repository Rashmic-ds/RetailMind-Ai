/* RetailMind AI — Retail Risk Radar (Isolation Forest + Business Rules) */
window.RMPages = window.RMPages || {};

window.RMPages.risk = {
  async render(container, filters = {}) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="shield-alert" style="color:var(--coral)"></i> Retail Risk Radar</h1>
          <p class="page-subtitle">ML-driven detection of sales drops, return spikes, stock shortages & abnormal inventory patterns.</p>
        </div>
        <div class="filter-bar">
          <select class="select" id="rk-sev">
            <option value="">All Severities</option>
            ${['Critical', 'High', 'Medium', 'Low'].map(s => `<option value="${s}" ${filters.severity === s ? 'selected' : ''}>${s}</option>`).join('')}
          </select>
          <select class="select" id="rk-type">
            <option value="">All Risk Types</option>
            ${['Stock Shortage', 'Return Spike', 'Sales Drop', 'Unusual Transaction', 'Inventory Anomaly', 'Churn Surge'].map(t => `<option value="${t}" ${filters.risk_type === t ? 'selected' : ''}>${t}</option>`).join('')}
          </select>
        </div>
      </div>
      <div id="rk-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const apply = () => this.render(container, {
      severity: document.getElementById('rk-sev').value,
      risk_type: document.getElementById('rk-type').value,
    });
    document.getElementById('rk-sev').onchange = apply;
    document.getElementById('rk-type').onchange = apply;

    const qs = new URLSearchParams();
    if (filters.severity) qs.set('severity', filters.severity);
    if (filters.risk_type) qs.set('risk_type', filters.risk_type);
    const data = await RMApi.get(`/api/risk/overview?${qs.toString()}`);

    const s = data.summary;
    const body = document.getElementById('rk-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Active Risk Alerts', value: s.open, fmt: 'num', icon: 'bell-ring', grad: 'grad-coral', foot: `${s.total} total detected` })}
        ${RMUI.kpiCard({ label: 'Critical Alerts', value: s.critical, fmt: 'num', icon: 'flame', grad: 'grad-amber', foot: 'Immediate intervention' })}
        ${RMUI.kpiCard({ label: 'Average Risk Score', value: s.avg_risk_score, fmt: 'num', icon: 'gauge', grad: 'grad-purple', foot: 'Scale 0–100 severity' })}
        ${RMUI.kpiCard({ label: 'IF Anomalies Found', value: s.isolation_forest_anomalies, fmt: 'num', icon: 'radar', grad: 'grad-navy', foot: 'Isolation Forest model' })}
      </div>

      <div class="grid-2 mb-20">
        <div class="card"><div class="card-header"><div class="card-title">Alerts by Risk Category</div></div><div class="chart-box short"><canvas id="ch-rk-type"></canvas></div></div>
        <div class="card"><div class="card-header"><div class="card-title">Severity Breakdown</div></div><div class="chart-box short"><canvas id="ch-rk-sev"></canvas></div></div>
      </div>

      <div class="card">
        <div class="card-header"><div class="card-title">Risk Alert Intelligence Log</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Alert</th><th>Type</th><th>Severity</th><th>Score</th><th>Explanation & Action</th><th>Status</th><th>Manage</th></tr></thead>
            <tbody>
              ${data.alerts.map(a => {
                const barC = a.risk_score >= 80 ? '#E11D48' : a.risk_score >= 65 ? '#F97316' : '#0EA5E9';
                return `<tr>
                  <td><div class="mono text-xs text-muted">${RMUI.esc(a.alert_code)}</div><div class="fw-600">${RMUI.esc(a.title)}</div><div class="text-xs text-muted">${RMUI.esc(a.detection_method)}</div></td>
                  <td>${RMUI.badge(a.risk_type, 'purple')}</td>
                  <td>${RMUI.badge(a.severity, RMUI.statusTone(a.severity))}</td>
                  <td><div class="fw-700 tabular">${a.risk_score}</div><div class="risk-meter"><div class="risk-meter-fill" style="width:${a.risk_score}%;background:${barC}"></div></div></td>
                  <td style="max-width:300px"><div class="text-xs">${RMUI.esc(a.explanation)}</div><div class="text-xs text-indigo fw-600" style="margin-top:4px">→ ${RMUI.esc(a.suggested_action)}</div></td>
                  <td>${RMUI.badge(a.status, RMUI.statusTone(a.status))}</td>
                  <td>
                    ${a.status !== 'Resolved' ? `<button class="btn btn-emerald btn-sm" data-rk-res="${a.alert_id}">Resolve</button>` : '✓'}
                  </td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>`;

    RMUI.animateCounters(body);
    body.querySelectorAll('[data-rk-res]').forEach(btn => {
      btn.onclick = async () => {
        try {
          const res = await RMApi.post(`/api/risk/alerts/${btn.dataset.rkRes}/status`, { status: 'Resolved' });
          RMUI.toast(res.message, 'success');
          this.render(container, filters);
        } catch (ex) { RMUI.toast(ex.message, 'error'); }
      };
    });

    RMCharts.mount('ch-rk-type', {
      type: 'bar',
      data: { labels: data.by_type.map(t => t.risk_type), datasets: [{ label: 'Alerts', data: data.by_type.map(t => t.cnt), backgroundColor: RMCharts.palette, borderRadius: 6 }] },
      options: { plugins: { legend: { display: false } } },
    });
    const sc = { Critical: '#E11D48', High: '#F97316', Medium: '#F59E0B', Low: '#10B981' };
    RMCharts.mount('ch-rk-sev', {
      type: 'doughnut',
      data: { labels: data.by_severity.map(x => x.severity), datasets: [{ data: data.by_severity.map(x => x.cnt), backgroundColor: data.by_severity.map(x => sc[x.severity] || '#6366F1'), borderWidth: 0 }] },
      options: { cutout: '58%' },
    });
  },
};
