/* RetailMind AI — What-If Retail Simulator (Isolated from Live DB) */
window.RMPages = window.RMPages || {};

window.RMPages.simulator = {
  timer: null,

  async render(container) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="sliders-horizontal" style="color:var(--cyan)"></i> What-If Retail Simulator</h1>
          <p class="page-subtitle">Model revenue, profit, inventory & stockout risk under hypothetical scenarios — strictly isolated from live records.</p>
        </div>
        <button class="btn btn-ghost btn-sm" id="sim-reset-btn"><i data-lucide="rotate-ccw"></i> Reset Baseline</button>
      </div>
      <div class="notice-banner info mb-16"><i data-lucide="shield-check"></i><span><strong>Sandbox Isolation Active:</strong> Simulations compute projections over real live baseline metrics without modifying PostgreSQL / SQLite business records.</span></div>
      <div class="grid-asymmetric-rev">
        <div class="card">
          <div class="card-title mb-16"><i data-lucide="gauge" style="color:var(--purple)"></i> Scenario Controls</div>
          ${this.slider('sim-demand', 'Product Demand Change (%)', -40, 60, 0, '%')}
          ${this.slider('sim-discount', 'Promotional Discount (%)', 0, 40, 0, '%')}
          ${this.slider('sim-price', 'Base Price Adjustment (%)', -20, 30, 0, '%')}
          ${this.slider('sim-inv', 'Inventory Quantity Buffer (%)', -40, 60, 0, '%')}
          ${this.slider('sim-delay', 'Supplier Delivery Delay (days)', 0, 21, 0, 'd')}
          <div class="mt-16" style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn btn-ghost btn-sm" data-preset="festive">Festive Surge</button>
            <button class="btn btn-ghost btn-sm" data-preset="clearance">Flash Discount</button>
            <button class="btn btn-ghost btn-sm" data-preset="supply">Supply Crunch</button>
          </div>
        </div>
        <div>
          <div class="grid-2 mb-16" id="sim-kpis"></div>
          <div class="card">
            <div class="card-header"><div class="card-title">Baseline vs Simulated Comparison</div></div>
            <div class="chart-box"><canvas id="ch-sim-cmp"></canvas></div>
          </div>
        </div>
      </div>`;
    RMUI.icons();

    const ids = ['sim-demand', 'sim-discount', 'sim-price', 'sim-inv', 'sim-delay'];
    const schedule = () => {
      ids.forEach(id => {
        const el = document.getElementById(id);
        const unit = el.dataset.unit;
        const v = Number(el.value);
        document.getElementById(`${id}-val`).textContent = `${v > 0 && unit !== 'd' ? '+' : ''}${v}${unit}`;
      });
      clearTimeout(this.timer);
      this.timer = setTimeout(() => this.run(), 90);
    };
    ids.forEach(id => { document.getElementById(id).oninput = schedule; });

    document.getElementById('sim-reset-btn').onclick = () => {
      ids.forEach(id => { document.getElementById(id).value = 0; });
      schedule();
    };
    container.querySelectorAll('[data-preset]').forEach(btn => {
      btn.onclick = () => {
        const p = btn.dataset.preset;
        const vals = p === 'festive' ? [35, 10, 0, 25, 2] : p === 'clearance' ? [15, 25, 0, 0, 0] : [20, 0, 5, -25, 12];
        ids.forEach((id, i) => { document.getElementById(id).value = vals[i]; });
        schedule();
      };
    });

    this.run();
  },

  slider(id, label, min, max, val, unit) {
    return `
    <div class="slider-group">
      <div class="slider-head"><span>${label}</span><strong id="${id}-val" class="mono text-indigo">${val}${unit}</strong></div>
      <input type="range" class="range-slider" id="${id}" min="${min}" max="${max}" value="${val}" data-unit="${unit}" />
      <div class="flex-between text-xs text-muted" style="margin-top:3px"><span>${min}${unit}</span><span>${max}${unit}</span></div>
    </div>`;
  },

  async run() {
    const res = await RMApi.post('/api/simulator/run', {
      demand_change_pct: Number(document.getElementById('sim-demand').value),
      discount_pct: Number(document.getElementById('sim-discount').value),
      price_change_pct: Number(document.getElementById('sim-price').value),
      inventory_change_pct: Number(document.getElementById('sim-inv').value),
      supplier_delay_days: Number(document.getElementById('sim-delay').value),
    });

    const d = res.deltas, s = res.simulated, b = res.baseline;
    document.getElementById('sim-kpis').innerHTML = `
      <div class="kpi-card grad-indigo">
        <div class="kpi-top"><span class="kpi-label">Projected Monthly Revenue</span></div>
        <div class="kpi-value">${RMUI.inr(s.monthly_revenue, true)}</div>
        <div class="kpi-foot">${d.revenue_pct >= 0 ? '▲' : '▼'} ${d.revenue_pct}% (${RMUI.inr(d.revenue_delta, true)})</div>
      </div>
      <div class="kpi-card grad-emerald">
        <div class="kpi-top"><span class="kpi-label">Projected Monthly Profit</span></div>
        <div class="kpi-value">${RMUI.inr(s.monthly_profit, true)}</div>
        <div class="kpi-foot">${d.profit_pct >= 0 ? '▲' : '▼'} ${d.profit_pct}% • Margin ${s.margin_pct}%</div>
      </div>
      <div class="kpi-card grad-cyan">
        <div class="kpi-top"><span class="kpi-label">Inventory Required</span></div>
        <div class="kpi-value">${RMUI.num(s.inventory_required)}</div>
        <div class="kpi-foot">${d.inventory_delta >= 0 ? '+' : ''}${RMUI.num(d.inventory_delta)} units vs baseline</div>
      </div>
      <div class="kpi-card ${s.stockout_risk_pct > 25 ? 'grad-coral' : 'grad-purple'}">
        <div class="kpi-top"><span class="kpi-label">Stockout Risk</span></div>
        <div class="kpi-value">${s.stockout_risk_pct}%</div>
        <div class="kpi-foot">${d.stockout_risk_delta >= 0 ? '+' : ''}${d.stockout_risk_delta} pts vs baseline (${b.stockout_risk_pct}%)</div>
      </div>`;

    RMCharts.mount('ch-sim-cmp', {
      type: 'bar',
      data: {
        labels: ['Monthly Revenue (₹L)', 'Monthly Profit (₹L)', 'Demand Index', 'Stockout Risk (%)'],
        datasets: [
          { label: 'Live Baseline', data: [(b.monthly_revenue / 1e5).toFixed(2), (b.monthly_profit / 1e5).toFixed(2), b.demand_index, b.stockout_risk_pct], backgroundColor: 'rgba(148,163,184,0.65)', borderRadius: 6 },
          { label: 'Simulated Scenario', data: [(s.monthly_revenue / 1e5).toFixed(2), (s.monthly_profit / 1e5).toFixed(2), s.demand_index, s.stockout_risk_pct], backgroundColor: '#6366F1', borderRadius: 6 },
        ],
      },
    });
  },
};
