/* RetailMind AI — Smart Inventory Guardian */
window.RMPages = window.RMPages || {};

window.RMPages.inventory = {
  async render(container, filters = {}) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="package-check" style="color:var(--emerald)"></i> Smart Inventory Guardian</h1>
          <p class="page-subtitle">Real-time stock health scoring, stockout risk predictions & manager-approved PO replenishment.</p>
        </div>
        <div class="filter-bar">
          <input class="input" id="inv-search" placeholder="Search SKU or product..." value="${RMUI.esc(filters.q || '')}" />
          <select class="select" id="inv-status">
            <option value="">All Statuses</option>
            ${['Critical', 'Low', 'Healthy', 'Overstock'].map(s => `<option value="${s}" ${filters.status === s ? 'selected' : ''}>${s}</option>`).join('')}
          </select>
          <select class="select" id="inv-store"><option value="">All Stores</option></select>
        </div>
      </div>
      <div id="inv-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const qs = new URLSearchParams();
    if (filters.status) qs.set('status', filters.status);
    if (filters.store_id) qs.set('store_id', filters.store_id);
    if (filters.q) qs.set('q', filters.q);
    const data = await RMApi.get(`/api/inventory/overview?${qs.toString()}`);

    const stSel = document.getElementById('inv-store');
    stSel.innerHTML = `<option value="">All Stores</option>` + data.stores.map(s => `<option value="${s.store_id}" ${String(filters.store_id) === String(s.store_id) ? 'selected' : ''}>${RMUI.esc(s.store_name)}</option>`).join('');

    const apply = () => this.render(container, {
      status: document.getElementById('inv-status').value,
      store_id: stSel.value,
      q: document.getElementById('inv-search').value.trim(),
    });
    document.getElementById('inv-status').onchange = apply;
    stSel.onchange = apply;
    document.getElementById('inv-search').onkeydown = (e) => { if (e.key === 'Enter') apply(); };

    const s = data.summary;
    const body = document.getElementById('inv-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Inventory Health Score', value: data.health_score, fmt: 'pct', icon: 'heart-pulse', grad: 'grad-emerald', foot: `${RMUI.num(s.healthy)} healthy SKUs` })}
        ${RMUI.kpiCard({ label: 'Critical Stockout Risk', value: s.critical, fmt: 'num', icon: 'octagon-alert', grad: 'grad-coral', foot: 'Immediate PO recommended' })}
        ${RMUI.kpiCard({ label: 'Low Stock Warnings', value: s.low, fmt: 'num', icon: 'alert-triangle', grad: 'grad-amber', foot: 'Below reorder point' })}
        ${RMUI.kpiCard({ label: 'Overstock SKUs', value: s.overstock, fmt: 'num', icon: 'boxes', grad: 'grad-blue', foot: `Total value ${RMUI.inr(s.total_value, true)}` })}
      </div>

      <div class="card mb-20">
        <div class="card-header">
          <div><div class="card-title">Priority Stock Monitoring Cards</div><div class="card-subtitle">Color-coded by remaining days of supply & supplier lead time</div></div>
        </div>
        <div class="stock-grid">
          ${data.items.slice(0, 12).map(it => {
            const pct = Math.min(100, Math.round((it.stock_qty / Math.max(1, it.max_capacity)) * 100));
            const color = it.stock_status === 'Critical' ? '#E11D48' : it.stock_status === 'Low' ? '#F59E0B' : it.stock_status === 'Overstock' ? '#2563EB' : '#10B981';
            const tone = it.stock_status === 'Critical' ? 'red' : it.stock_status === 'Low' ? 'orange' : it.stock_status === 'Overstock' ? 'blue' : 'emerald';
            return `
            <div class="stock-card">
              <div class="flex-between mb-12" style="margin-bottom:6px">
                <span class="mono text-xs text-muted">${RMUI.esc(it.sku)}</span>
                ${RMUI.badge(it.stock_status, tone)}
              </div>
              <div class="fw-700" style="font-size:13.5px">${RMUI.esc(it.product_name)}</div>
              <div class="text-xs text-muted">${RMUI.esc(it.store_name.replace('RetailMind ', ''))} • Lead: ${it.lead_time_days}d</div>
              <div class="flex-between mt-12 text-xs">
                <span>Stock: <strong>${it.stock_qty}</strong> / ${it.max_capacity}</span>
                <span style="color:${color};font-weight:700">${it.days_of_supply}d supply</span>
              </div>
              <div class="progress-track"><div class="progress-fill" style="width:${pct}%;background:${color}"></div></div>
              ${['Critical', 'Low'].includes(it.stock_status) ? `
                <button class="btn btn-emerald btn-sm mt-12" style="width:100%" data-replenish="${it.inventory_id}" data-qty="${it.recommended_reorder_qty}" data-name="${RMUI.esc(it.product_name)}">
                  <i data-lucide="plus-circle"></i> Approve PO (+${it.recommended_reorder_qty} units)
                </button>` : ''}
            </div>`;
          }).join('')}
        </div>
      </div>

      <div class="card">
        <div class="card-header"><div class="card-title">Recent Purchase Orders</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>PO Number</th><th>Store</th><th>Supplier</th><th>Order Date</th><th>Expected</th><th class="text-right">Amount</th><th>Status</th></tr></thead>
            <tbody>
              ${data.purchase_orders.map(po => `<tr>
                <td class="mono fw-600">${RMUI.esc(po.po_number)}</td>
                <td>${RMUI.esc(po.store_name.replace('RetailMind ', ''))}</td>
                <td>${RMUI.esc(po.supplier_name)}</td>
                <td>${RMUI.esc(po.order_date)}</td>
                <td>${RMUI.esc(po.expected_date)}</td>
                <td class="text-right tabular fw-600">${RMUI.inr(po.total_amount)}</td>
                <td>${RMUI.badge(po.status, RMUI.statusTone(po.status))}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;

    RMUI.icons();
    RMUI.animateCounters(body);

    body.querySelectorAll('[data-replenish]').forEach(btn => {
      btn.onclick = async () => {
        btn.disabled = true;
        try {
          const res = await RMApi.post('/api/inventory/replenish', {
            inventory_id: Number(btn.dataset.replenish),
            quantity: Number(btn.dataset.qty),
          });
          RMUI.toast(res.message, 'success');
          this.render(container, filters);
        } catch (ex) {
          RMUI.toast(ex.message, 'error');
          btn.disabled = false;
        }
      };
    });
  },
};
