/* RetailMind AI — Executive Overview Dashboard */
window.RMPages = window.RMPages || {};

window.RMPages.overview = {
  lastData: null,

  async render(container, storeId = '') {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="layout-dashboard" style="color:var(--indigo)"></i> Executive Intelligence Overview</h1>
          <p class="page-subtitle">Real-time retail KPIs, ML demand predictions, and closed-loop AI decision intelligence.</p>
        </div>
        <div class="filter-bar">
          <select class="select" id="ov-store-filter"><option value="">All 12 Stores</option></select>
          <button class="btn btn-primary" id="ov-ask-ai-btn"><i data-lucide="sparkles"></i> Ask RetailMind AI</button>
        </div>
      </div>
      <div id="ov-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    document.getElementById('ov-ask-ai-btn').onclick = () => RMApp.navigate('assistant');

    const url = storeId ? `/api/dashboard/overview?store_id=${storeId}` : '/api/dashboard/overview';
    const data = await RMApi.get(url);
    this.lastData = data;

    const sel = document.getElementById('ov-store-filter');
    sel.innerHTML = `<option value="">All ${data.stores_filter.length} Stores</option>` +
      data.stores_filter.map(s => `<option value="${s.store_id}" ${String(storeId) === String(s.store_id) ? 'selected' : ''}>${RMUI.esc(s.store_name)}</option>`).join('');
    sel.onchange = (e) => this.render(container, e.target.value);

    const k = data.kpis;
    const body = document.getElementById('ov-body');
    body.innerHTML = `
      <!-- 8 Colorful Gradient KPI Cards -->
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Total Revenue', value: k.total_revenue, fmt: 'inr', icon: 'indian-rupee', grad: 'grad-indigo', foot: `AOV ${RMUI.inr(k.avg_order_value)}` })}
        ${RMUI.kpiCard({ label: 'Total Units Sold', value: k.total_sales, fmt: 'num', icon: 'shopping-bag', grad: 'grad-blue', foot: 'Completed transactions' })}
        ${RMUI.kpiCard({ label: 'Total Customers', value: k.total_customers, fmt: 'num', icon: 'users', grad: 'grad-purple', foot: 'Segmented with K-Means' })}
        ${RMUI.kpiCard({ label: 'Total Orders', value: k.total_orders, fmt: 'num', icon: 'receipt', grad: 'grad-cyan', foot: 'Across 4 sales channels' })}
        ${RMUI.kpiCard({ label: 'Catalog Products', value: k.total_products, fmt: 'num', icon: 'package', grad: 'grad-navy', foot: '10 categories, 45 suppliers' })}
        ${RMUI.kpiCard({ label: 'Estimated Gross Profit', value: k.gross_profit, fmt: 'inr', icon: 'trending-up', grad: 'grad-emerald', foot: `${k.margin_pct}% blended margin` })}
        ${RMUI.kpiCard({ label: 'Low Stock Products', value: k.low_stock_products, fmt: 'num', icon: 'alert-triangle', grad: 'grad-amber', foot: 'Critical + Low SKU alerts' })}
        ${RMUI.kpiCard({ label: 'AI Risk Alerts', value: k.ai_risk_alerts, fmt: 'num', icon: 'shield-alert', grad: 'grad-coral', foot: 'Isolation Forest + Rules' })}
      </div>

      <!-- Signature Retail Decision Intelligence Loop -->
      <div class="card mb-20" style="background:linear-gradient(135deg,rgba(99,102,241,0.07),rgba(6,182,212,0.05))">
        <div class="card-header">
          <div>
            <div class="card-title"><i data-lucide="workflow" style="color:var(--purple)"></i> Signature Innovation — Retail Decision Intelligence Loop</div>
            <div class="card-subtitle">Live closed-loop trace connecting anomaly detection, ML forecasting, explainability, action & evaluation</div>
          </div>
          <button class="btn btn-ghost btn-sm" onclick="RMApp.navigate('recommendations')">View All Loops →</button>
        </div>
        <div class="loop-pipeline">
          ${['DETECT', 'PREDICT', 'EXPLAIN', 'RECOMMEND', 'EVALUATE'].map((st) => {
            const ev = (data.decision_loop || []).find(x => x.stage === st);
            return `
            <div class="loop-stage s-${st.toLowerCase()}">
              <span class="loop-stage-pill">${st}</span>
              <p>${ev ? RMUI.esc(ev.summary) : 'Awaiting next scheduled cycle.'}</p>
            </div>`;
          }).join('')}
        </div>
      </div>

      <!-- Charts Row 1 -->
      <div class="grid-asymmetric mb-20">
        <div class="card">
          <div class="card-header">
            <div><div class="card-title">Monthly Revenue & Gross Profit Trend</div><div class="card-subtitle">SQL CTE + LAG() window analytics</div></div>
          </div>
          <div class="chart-box tall"><canvas id="ch-ov-monthly"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header">
            <div><div class="card-title">Sales by Category</div><div class="card-subtitle">Net revenue share across 10 categories</div></div>
          </div>
          <div class="chart-box tall"><canvas id="ch-ov-category"></canvas></div>
        </div>
      </div>

      <!-- Charts Row 2 -->
      <div class="grid-2 mb-20">
        <div class="card">
          <div class="card-header">
            <div><div class="card-title">Actual vs Predicted Demand</div><div class="card-subtitle">XGBoost chronological holdout validation</div></div>
          </div>
          <div class="chart-box"><canvas id="ch-ov-avp"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header">
            <div><div class="card-title">Store Performance Leaderboard</div><div class="card-subtitle">Revenue & gross profit across stores</div></div>
          </div>
          <div class="chart-box"><canvas id="ch-ov-stores"></canvas></div>
        </div>
      </div>

      <!-- Charts Row 3 -->
      <div class="grid-3">
        <div class="card">
          <div class="card-header"><div class="card-title">Top-Performing Products</div></div>
          <div class="chart-box short"><canvas id="ch-ov-top-prods"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Inventory Distribution</div></div>
          <div class="chart-box short"><canvas id="ch-ov-inv"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Customer Segmentation</div></div>
          <div class="chart-box short"><canvas id="ch-ov-seg"></canvas></div>
        </div>
      </div>
    `;

    RMUI.icons();
    RMUI.animateCounters(body);
    this.drawCharts(data.charts);
  },

  drawCharts(ch) {
    // 1. Monthly Revenue + Gross Profit
    const mLabels = ch.monthly_revenue.map(r => r.month_key);
    RMCharts.mount('ch-ov-monthly', {
      type: 'line',
      data: {
        labels: mLabels,
        datasets: [
          {
            label: 'Revenue (₹L)',
            data: ch.monthly_revenue.map(r => (r.revenue / 1e5).toFixed(2)),
            borderColor: '#6366F1', backgroundColor: 'rgba(99,102,241,0.16)',
            fill: true, tension: 0.38, borderWidth: 3, pointRadius: 3,
          },
          {
            label: 'Gross Profit (₹L)',
            data: ch.monthly_revenue.map(r => (r.gross_profit / 1e5).toFixed(2)),
            borderColor: '#10B981', backgroundColor: 'rgba(16,185,129,0.12)',
            fill: true, tension: 0.38, borderWidth: 2.5, pointRadius: 2.5,
          },
        ],
      },
    });

    // 2. Sales by Category
    RMCharts.mount('ch-ov-category', {
      type: 'doughnut',
      data: {
        labels: ch.sales_by_category.map(r => r.category_name),
        datasets: [{
          data: ch.sales_by_category.map(r => (r.revenue / 1e5).toFixed(2)),
          backgroundColor: RMCharts.palette,
          borderWidth: 2, borderColor: 'transparent', hoverOffset: 8,
        }],
      },
      options: { cutout: '62%', plugins: { legend: { position: 'right' } } },
    });

    // 3. Actual vs Predicted Demand
    RMCharts.mount('ch-ov-avp', {
      type: 'line',
      data: {
        labels: ch.actual_vs_predicted.map(r => r.forecast_date.slice(5)),
        datasets: [
          { label: 'Actual Units', data: ch.actual_vs_predicted.map(r => r.actual_qty), borderColor: '#0EA5E9', borderWidth: 2.5, tension: 0.32, pointRadius: 2 },
          { label: 'XGBoost Predicted', data: ch.actual_vs_predicted.map(r => r.predicted_qty), borderColor: '#8B5CF6', borderDash: [6, 4], borderWidth: 2.5, tension: 0.32, pointRadius: 2 },
        ],
      },
    });

    // 4. Store Performance
    RMCharts.mount('ch-ov-stores', {
      type: 'bar',
      data: {
        labels: ch.store_performance.map(s => s.city),
        datasets: [
          { label: 'Revenue (₹L)', data: ch.store_performance.map(s => (s.revenue / 1e5).toFixed(2)), backgroundColor: '#6366F1', borderRadius: 6 },
          { label: 'Profit (₹L)', data: ch.store_performance.map(s => (s.gross_profit / 1e5).toFixed(2)), backgroundColor: '#06B6D4', borderRadius: 6 },
        ],
      },
    });

    // 5. Top Products
    RMCharts.mount('ch-ov-top-prods', {
      type: 'bar',
      data: {
        labels: ch.top_products.slice(0, 6).map(p => p.product_name.slice(0, 16)),
        datasets: [{ label: 'Revenue (₹K)', data: ch.top_products.slice(0, 6).map(p => (p.revenue / 1e3).toFixed(1)), backgroundColor: RMCharts.palette, borderRadius: 6 }],
      },
      options: { indexAxis: 'y', plugins: { legend: { display: false } } },
    });

    // 6. Inventory Distribution
    const invColorMap = { Healthy: '#10B981', Low: '#F59E0B', Critical: '#E11D48', Overstock: '#3B82F6' };
    RMCharts.mount('ch-ov-inv', {
      type: 'doughnut',
      data: {
        labels: ch.inventory_distribution.map(i => i.stock_status),
        datasets: [{ data: ch.inventory_distribution.map(i => i.cnt), backgroundColor: ch.inventory_distribution.map(i => invColorMap[i.stock_status] || '#6366F1'), borderWidth: 0 }],
      },
      options: { cutout: '58%' },
    });

    // 7. Customer Segmentation
    RMCharts.mount('ch-ov-seg', {
      type: 'bar',
      data: {
        labels: ch.customer_segmentation.map(s => s.cluster_label.split(' ')[0]),
        datasets: [{ label: 'Customers', data: ch.customer_segmentation.map(s => s.cnt), backgroundColor: ['#7C3AED', '#6366F1', '#06B6D4', '#F97316', '#94A3B8'], borderRadius: 6 }],
      },
      options: { plugins: { legend: { display: false } } },
    });
  },
};
