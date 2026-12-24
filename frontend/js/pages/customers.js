/* RetailMind AI — Customer Intelligence (RFM, K-Means, Churn, CLV) */
window.RMPages = window.RMPages || {};

window.RMPages.customers = {
  async render(container, filters = {}) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="users" style="color:var(--purple)"></i> Customer Intelligence</h1>
          <p class="page-subtitle">RFM scoring, K-Means clustering, Random Forest churn prediction & 12-month CLV analytics.</p>
        </div>
        <div class="filter-bar">
          <input class="input" id="cust-search" placeholder="Search customer or city..." value="${RMUI.esc(filters.q || '')}" />
          <select class="select" id="cust-risk">
            <option value="">All Churn Risks</option>
            ${['Critical', 'High', 'Medium', 'Low'].map(r => `<option value="${r}" ${filters.churn_risk === r ? 'selected' : ''}>${r} Risk</option>`).join('')}
          </select>
        </div>
      </div>
      <div id="cust-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const qs = new URLSearchParams();
    if (filters.segment) qs.set('segment', filters.segment);
    if (filters.churn_risk) qs.set('churn_risk', filters.churn_risk);
    if (filters.q) qs.set('q', filters.q);
    const data = await RMApi.get(`/api/customers/overview?${qs.toString()}`);

    const apply = () => this.render(container, {
      churn_risk: document.getElementById('cust-risk').value,
      q: document.getElementById('cust-search').value.trim(),
    });
    document.getElementById('cust-risk').onchange = apply;
    document.getElementById('cust-search').onkeydown = (e) => { if (e.key === 'Enter') apply(); };

    const k = data.kpis;
    const km = data.models?.customer_kmeans?.metrics || {};
    const ch = data.models?.churn_classifier?.metrics || {};
    const segColors = ['grad-purple', 'grad-indigo', 'grad-cyan', 'grad-amber', 'grad-navy'];

    const body = document.getElementById('cust-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Segmented Customers', value: k.total, fmt: 'num', icon: 'users', grad: 'grad-purple', foot: `Silhouette ${km.silhouette_score || 0}` })}
        ${RMUI.kpiCard({ label: 'Total Projected CLV', value: k.total_clv, fmt: 'inr', icon: 'gem', grad: 'grad-emerald', foot: `Avg spend ${RMUI.inr(k.avg_spend)}` })}
        ${RMUI.kpiCard({ label: 'High/Critical Churn', value: k.high_risk_count, fmt: 'num', icon: 'user-minus', grad: 'grad-coral', foot: `RF ROC-AUC ${ch.roc_auc || 0}` })}
        ${RMUI.kpiCard({ label: 'Inactive (90d+)', value: k.inactive_count, fmt: 'num', icon: 'clock', grad: 'grad-amber', foot: `${RMUI.num(k.vip_count)} VIP Power Buyers` })}
      </div>

      <!-- K-Means Cluster Cards -->
      <div class="grid-3 mb-20" style="grid-template-columns:repeat(auto-fit,minmax(220px,1fr))">
        ${data.clusters.map((cl, i) => `
          <div class="kpi-card ${segColors[i % segColors.length]}" style="cursor:pointer" data-seg="${RMUI.esc(cl.cluster_label)}">
            <div class="kpi-top"><span class="kpi-label">${RMUI.esc(cl.cluster_label)}</span><span class="badge" style="background:rgba(255,255,255,0.22);color:#fff">${RMUI.num(cl.count)}</span></div>
            <div class="kpi-value" style="font-size:21px">${RMUI.inr(cl.avg_clv)} <span style="font-size:11px;font-weight:500">CLV</span></div>
            <div class="kpi-foot">Spend ${RMUI.inr(cl.avg_spend)} • Churn ${cl.avg_churn_pct}%</div>
          </div>`).join('')}
      </div>

      <div class="grid-2 mb-20">
        <div class="card">
          <div class="card-header"><div class="card-title">RFM Behavioral Distribution</div></div>
          <div class="chart-box short"><canvas id="ch-cust-rfm"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Churn Risk & CLV Exposure</div></div>
          <div class="chart-box short"><canvas id="ch-cust-churn"></canvas></div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div><div class="card-title">Customer Intelligence Directory</div><div class="card-subtitle">Click any customer row to inspect purchase history & AI retention explanation</div></div>
          ${filters.segment ? `<button class="btn btn-ghost btn-sm" id="clear-seg-btn">Clear Cluster Filter (${RMUI.esc(filters.segment)})</button>` : ''}
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Customer</th><th>City / Tier</th><th>Cluster</th><th>RFM</th><th class="text-right">Spend</th><th class="text-right">Churn %</th><th class="text-right">CLV</th><th>AI Insight</th></tr></thead>
            <tbody>
              ${data.customers.map(c => `<tr style="cursor:pointer" data-cust-id="${c.customer_id}">
                <td><div class="fw-600">${RMUI.esc(c.full_name)}</div><div class="mono text-xs text-muted">${RMUI.esc(c.customer_code)}</div></td>
                <td>${RMUI.esc(c.city)} • ${RMUI.badge(c.loyalty_tier, 'purple')}</td>
                <td>${RMUI.esc(c.cluster_label)}</td>
                <td class="mono text-xs">${c.r_score}${c.f_score}${c.m_score}</td>
                <td class="text-right tabular fw-600">${RMUI.inr(c.monetary_value)}</td>
                <td class="text-right">${RMUI.badge(`${c.churn_pct}% ${c.churn_risk}`, RMUI.statusTone(c.churn_risk))}</td>
                <td class="text-right tabular text-emerald fw-600">${RMUI.inr(c.clv_estimate)}</td>
                <td class="text-xs text-muted" style="max-width:240px">${RMUI.esc(c.ai_explanation)}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;

    RMUI.animateCounters(body);
    if (filters.segment) {
      document.getElementById('clear-seg-btn').onclick = () => this.render(container, { churn_risk: filters.churn_risk, q: filters.q });
    }
    body.querySelectorAll('[data-seg]').forEach(el => {
      el.onclick = () => this.render(container, Object.assign({}, filters, { segment: el.dataset.seg }));
    });
    body.querySelectorAll('[data-cust-id]').forEach(tr => {
      tr.onclick = () => this.showHistory(tr.dataset.custId);
    });

    RMCharts.mount('ch-cust-rfm', {
      type: 'bar',
      data: {
        labels: data.rfm_distribution.map(r => r.rfm_segment),
        datasets: [{ label: 'Customers', data: data.rfm_distribution.map(r => r.count), backgroundColor: RMCharts.palette, borderRadius: 6 }],
      },
      options: { plugins: { legend: { display: false } } },
    });
    const rColors = { Low: '#10B981', Medium: '#F59E0B', High: '#F97316', Critical: '#E11D48' };
    RMCharts.mount('ch-cust-churn', {
      type: 'doughnut',
      data: {
        labels: data.churn_distribution.map(r => r.churn_risk),
        datasets: [{ data: data.churn_distribution.map(r => r.count), backgroundColor: data.churn_distribution.map(r => rColors[r.churn_risk] || '#6366F1'), borderWidth: 0 }],
      },
      options: { cutout: '58%' },
    });
  },

  async showHistory(customerId) {
    const data = await RMApi.get(`/api/customers/${customerId}/history`);
    const p = data.profile;
    RMUI.modal(`Customer 360° — ${RMUI.esc(p.full_name)}`, `
      <div class="grid-3 mb-16">
        <div style="padding:12px;border-radius:12px;background:var(--bg-subtle)"><div class="text-xs text-muted">Total Spend</div><div class="fw-700" style="font-size:18px">${RMUI.inr(p.monetary_value)}</div></div>
        <div style="padding:12px;border-radius:12px;background:var(--bg-subtle)"><div class="text-xs text-muted">Projected CLV</div><div class="fw-700 text-emerald" style="font-size:18px">${RMUI.inr(p.clv_estimate)}</div></div>
        <div style="padding:12px;border-radius:12px;background:var(--bg-subtle)"><div class="text-xs text-muted">Churn Probability</div><div class="fw-700 text-coral" style="font-size:18px">${p.churn_pct}% (${p.churn_risk})</div></div>
      </div>
      <div class="notice-banner info mb-16"><i data-lucide="sparkles"></i><span>${RMUI.esc(p.ai_explanation)}</span></div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Invoice</th><th>Date</th><th>Store</th><th>Channel</th><th class="text-right">Total</th></tr></thead>
          <tbody>
            ${data.orders.length ? data.orders.map(o => `<tr>
              <td class="mono text-xs">${RMUI.esc(o.invoice_number)}</td>
              <td>${RMUI.esc(o.sale_date)}</td>
              <td>${RMUI.esc(o.store_name.replace('RetailMind ', ''))}</td>
              <td>${RMUI.badge(o.channel, 'cyan')}</td>
              <td class="text-right tabular fw-600">${RMUI.inr(o.total_amount)}</td>
            </tr>`).join('') : '<tr><td colspan="5" style="text-align:center">No recent orders.</td></tr>'}
          </tbody>
        </table>
      </div>`);
  },
};
