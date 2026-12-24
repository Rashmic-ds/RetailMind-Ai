/* RetailMind AI — Sales Intelligence Page */
window.RMPages = window.RMPages || {};

window.RMPages.sales = {
  async render(container, filters = {}) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="trending-up" style="color:var(--blue)"></i> Sales Intelligence</h1>
          <p class="page-subtitle">Deep revenue analytics across regions, stores, payment methods, channels & promotions.</p>
        </div>
        <div class="filter-bar">
          <select class="select" id="sales-region">
            <option value="">All Regions</option>
            ${['North', 'South', 'East', 'West', 'Central'].map(r => `<option value="${r}" ${filters.region === r ? 'selected' : ''}>${r}</option>`).join('')}
          </select>
          <select class="select" id="sales-channel">
            <option value="">All Channels</option>
            ${['In-Store', 'Online', 'Mobile App', 'Click & Collect'].map(c => `<option value="${c}" ${filters.channel === c ? 'selected' : ''}>${c}</option>`).join('')}
          </select>
        </div>
      </div>
      <div id="sales-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const applyFilter = () => this.render(container, {
      region: document.getElementById('sales-region').value,
      channel: document.getElementById('sales-channel').value,
    });
    document.getElementById('sales-region').onchange = applyFilter;
    document.getElementById('sales-channel').onchange = applyFilter;

    const qs = new URLSearchParams();
    if (filters.region) qs.set('region', filters.region);
    if (filters.channel) qs.set('channel', filters.channel);
    const data = await RMApi.get(`/api/sales/summary?${qs.toString()}`);

    const k = data.kpis;
    const body = document.getElementById('sales-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Filtered Revenue', value: k.revenue, fmt: 'inr', icon: 'indian-rupee', grad: 'grad-blue', foot: 'Ex-cancelled orders' })}
        ${RMUI.kpiCard({ label: 'Gross Profit', value: k.profit, fmt: 'inr', icon: 'badge-dollar-sign', grad: 'grad-emerald', foot: `${((k.profit / Math.max(1, k.revenue)) * 100).toFixed(1)}% margin` })}
        ${RMUI.kpiCard({ label: 'Total Orders', value: k.orders, fmt: 'num', icon: 'shopping-cart', grad: 'grad-purple', foot: `AOV ${RMUI.inr(k.aov)}` })}
        ${RMUI.kpiCard({ label: 'Discounts Granted', value: k.discounts, fmt: 'inr', icon: 'percent', grad: 'grad-coral', foot: 'Promo + loyalty markdowns' })}
      </div>

      <div class="grid-asymmetric mb-20">
        <div class="card">
          <div class="card-header"><div class="card-title">Monthly Revenue vs Profit Trajectory</div></div>
          <div class="chart-box tall"><canvas id="ch-sales-monthly"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Payment Method Share</div></div>
          <div class="chart-box tall"><canvas id="ch-sales-pay"></canvas></div>
        </div>
      </div>

      <div class="grid-2 mb-20">
        <div class="card">
          <div class="card-header"><div class="card-title">Sales Channel Revenue</div></div>
          <div class="chart-box short"><canvas id="ch-sales-chan"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Promotional vs Regular Sales</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Segment</th><th>Orders</th><th>Revenue</th><th>AOV</th><th>Margin %</th></tr></thead>
              <tbody>
                ${data.promo_comparison.map(p => `<tr>
                  <td>${RMUI.badge(p.segment, p.segment === 'Promotional' ? 'purple' : 'cyan')}</td>
                  <td class="tabular">${RMUI.num(p.orders)}</td>
                  <td class="tabular fw-600">${RMUI.inr(p.revenue, true)}</td>
                  <td class="tabular">${RMUI.inr(p.aov)}</td>
                  <td class="tabular fw-600 text-emerald">${p.margin_pct}%</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><div class="card-title">Recent Transactions</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Invoice</th><th>Date</th><th>Store</th><th>Customer</th><th>Channel</th><th>Payment</th><th class="text-right">Amount</th><th class="text-right">Profit</th></tr></thead>
            <tbody>
              ${data.recent_orders.map(o => `<tr>
                <td class="mono text-xs">${RMUI.esc(o.invoice_number)}</td>
                <td>${RMUI.esc(o.sale_date)}</td>
                <td>${RMUI.esc(o.store_name.replace('RetailMind ', ''))}</td>
                <td>${RMUI.esc(o.customer_name)}</td>
                <td>${RMUI.badge(o.channel, 'blue')}</td>
                <td>${RMUI.esc(o.payment_method)}</td>
                <td class="text-right tabular fw-600">${RMUI.inr(o.total_amount)}</td>
                <td class="text-right tabular text-emerald">${RMUI.inr(o.gross_profit)}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;

    RMUI.animateCounters(body);
    RMCharts.mount('ch-sales-monthly', {
      type: 'bar',
      data: {
        labels: data.monthly.map(m => m.month_key),
        datasets: [
          { label: 'Revenue (₹L)', data: data.monthly.map(m => (m.revenue / 1e5).toFixed(2)), backgroundColor: '#2563EB', borderRadius: 5 },
          { label: 'Profit (₹L)', data: data.monthly.map(m => (m.profit / 1e5).toFixed(2)), backgroundColor: '#10B981', borderRadius: 5 },
        ],
      },
    });
    RMCharts.mount('ch-sales-pay', {
      type: 'doughnut',
      data: {
        labels: data.payments.map(p => p.payment_method),
        datasets: [{ data: data.payments.map(p => (p.revenue / 1e5).toFixed(2)), backgroundColor: RMCharts.palette, borderWidth: 0 }],
      },
      options: { cutout: '60%' },
    });
    RMCharts.mount('ch-sales-chan', {
      type: 'bar',
      data: {
        labels: data.channels.map(c => c.channel),
        datasets: [{ label: 'Revenue (₹L)', data: data.channels.map(c => (c.revenue / 1e5).toFixed(2)), backgroundColor: ['#6366F1', '#06B6D4', '#8B5CF6', '#14B8A6'], borderRadius: 8 }],
      },
      options: { plugins: { legend: { display: false } } },
    });
  },
};
