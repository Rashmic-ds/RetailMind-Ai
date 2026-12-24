/* RetailMind AI — Dynamic Pricing Intelligence & Approval Workbench */
window.RMPages = window.RMPages || {};

window.RMPages.pricing = {
  async render(container) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="tags" style="color:var(--cyan)"></i> Dynamic Pricing Intelligence</h1>
          <p class="page-subtitle">Margin optimization, discount elasticity simulation & manager-approved price experiments.</p>
        </div>
      </div>
      <div id="price-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const data = await RMApi.get('/api/pricing/overview');
    const body = document.getElementById('price-body');

    body.innerHTML = `
      <div class="grid-2 mb-20">
        <div class="card">
          <div class="card-header"><div class="card-title">Category Margin vs Target (%)</div></div>
          <div class="chart-box"><canvas id="ch-pr-margin"></canvas></div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Discount Band Impact on Profit Margin</div></div>
          <div class="chart-box"><canvas id="ch-pr-disc"></canvas></div>
        </div>
      </div>

      <!-- Interactive Elasticity Simulator -->
      <div class="card mb-20" style="background:linear-gradient(135deg,rgba(6,182,212,0.07),rgba(99,102,241,0.06))">
        <div class="card-header">
          <div><div class="card-title"><i data-lucide="sliders" style="color:var(--cyan)"></i> Interactive Discount & Price Elasticity Simulator</div>
          <div class="card-subtitle">Test pricing changes using product-level elasticity before submitting for manager approval</div></div>
        </div>
        <div class="grid-asymmetric">
          <div>
            <label class="text-xs fw-700 text-muted">Select Product</label>
            <select class="select mt-12 mb-16" style="width:100%;margin-top:6px" id="pr-prod-sel">
              ${data.products.map(p => `<option value="${p.product_id}">${RMUI.esc(p.product_name)} — ₹${p.unit_price} (Margin ${p.margin_pct}%, e=${p.elasticity})</option>`).join('')}
            </select>
            <div class="slider-group">
              <div class="slider-head"><span>Discount / Markdown (%)</span><strong id="pr-disc-val" class="text-indigo">10%</strong></div>
              <input type="range" class="range-slider" id="pr-disc-slider" min="-15" max="35" value="10" step="1" />
              <div class="flex-between text-xs text-muted" style="margin-top:4px"><span>-15% (Price Hike)</span><span>0%</span><span>35% Discount</span></div>
            </div>
            <div class="flex-center">
              <button class="btn btn-primary" id="pr-submit-exp-btn"><i data-lucide="send"></i> Submit for Manager Approval</button>
            </div>
          </div>
          <div id="pr-sim-output" style="display:grid;grid-template-columns:1fr 1fr;gap:12px"></div>
        </div>
      </div>

      <!-- Manager Approval Queue -->
      <div class="card">
        <div class="card-header"><div class="card-title">Pricing Experiment Approval Queue</div></div>
        <div id="pr-exp-wrap">
          ${data.experiments.length ? `
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Product</th><th>Current</th><th>Proposed</th><th>Est. Demand Δ</th><th>Est. Profit Δ</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${data.experiments.map(ex => `<tr>
                  <td class="fw-600">${RMUI.esc(ex.product_name)}</td>
                  <td class="tabular">₹${ex.current_price}</td>
                  <td class="tabular fw-700 text-indigo">₹${ex.proposed_price}</td>
                  <td class="tabular">${ex.est_demand_change_pct > 0 ? '+' : ''}${ex.est_demand_change_pct}%</td>
                  <td class="tabular fw-600 ${ex.est_profit_delta >= 0 ? 'text-emerald' : 'text-coral'}">${RMUI.inr(ex.est_profit_delta)}</td>
                  <td>${RMUI.badge(ex.status, RMUI.statusTone(ex.status))}</td>
                  <td>
                    ${ex.status === 'Pending Approval' ? `
                      <button class="btn btn-emerald btn-sm" data-exp-dec="${ex.experiment_id}" data-val="Approved">Approve</button>
                      <button class="btn btn-coral btn-sm" data-exp-dec="${ex.experiment_id}" data-val="Rejected">Reject</button>` : '—'}
                  </td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>` : RMUI.empty('No pricing experiments submitted yet. Use the simulator above to propose one!')}
        </div>
      </div>`;

    RMUI.icons();
    RMCharts.mount('ch-pr-margin', {
      type: 'bar',
      data: {
        labels: data.category_margins.map(c => c.category_name.split(' ')[0]),
        datasets: [
          { label: 'Actual Margin %', data: data.category_margins.map(c => c.avg_margin_pct), backgroundColor: '#6366F1', borderRadius: 6 },
          { label: 'Target Margin %', data: data.category_margins.map(c => c.target_margin), backgroundColor: '#10B981', borderRadius: 6 },
        ],
      },
    });
    RMCharts.mount('ch-pr-disc', {
      type: 'bar',
      data: {
        labels: data.discount_buckets.map(b => b.bucket),
        datasets: [
          { label: 'Margin %', data: data.discount_buckets.map(b => b.margin_pct), backgroundColor: ['#10B981', '#06B6D4', '#6366F1', '#F59E0B', '#FB7185'], borderRadius: 6 },
        ],
      },
      options: { plugins: { legend: { display: false } } },
    });

    let lastSim = null;
    const runSim = async () => {
      const pid = Number(document.getElementById('pr-prod-sel').value);
      const disc = Number(document.getElementById('pr-disc-slider').value);
      document.getElementById('pr-disc-val').textContent = disc < 0 ? `+${Math.abs(disc)}% Price` : `${disc}% Off`;
      const sim = await RMApi.post('/api/pricing/simulate', { product_id: pid, discount_pct: disc });
      lastSim = sim;
      document.getElementById('pr-sim-output').innerHTML = `
        <div class="stock-card"><div class="text-xs text-muted">Proposed Price</div><div class="fw-700" style="font-size:20px;color:var(--indigo)">₹${sim.proposed_price}</div><div class="text-xs text-muted">Current ₹${sim.current_price}</div></div>
        <div class="stock-card"><div class="text-xs text-muted">Demand Change</div><div class="fw-700 ${sim.demand_change_pct >= 0 ? 'text-emerald' : 'text-coral'}" style="font-size:20px">${sim.demand_change_pct >= 0 ? '+' : ''}${sim.demand_change_pct}%</div><div class="text-xs text-muted">${sim.projected_units_monthly} units/mo</div></div>
        <div class="stock-card"><div class="text-xs text-muted">Est. Revenue Δ</div><div class="fw-700 ${sim.revenue_delta >= 0 ? 'text-emerald' : 'text-coral'}" style="font-size:19px">${RMUI.inr(sim.revenue_delta)}</div><div class="text-xs text-muted">Monthly projection</div></div>
        <div class="stock-card"><div class="text-xs text-muted">Est. Profit Δ</div><div class="fw-700 ${sim.profit_delta >= 0 ? 'text-emerald' : 'text-coral'}" style="font-size:19px">${RMUI.inr(sim.profit_delta)}</div><div class="text-xs text-muted">Margin ${sim.projected_margin_pct}%</div></div>`;
    };
    document.getElementById('pr-prod-sel').onchange = runSim;
    document.getElementById('pr-disc-slider').oninput = runSim;
    runSim();

    document.getElementById('pr-submit-exp-btn').onclick = async () => {
      if (!lastSim) return;
      try {
        const res = await RMApi.post('/api/pricing/experiments', { product_id: lastSim.product_id, proposed_price: lastSim.proposed_price });
        RMUI.toast(res.message, 'success');
        this.render(container);
      } catch (ex) { RMUI.toast(ex.message, 'error'); }
    };

    body.querySelectorAll('[data-exp-dec]').forEach(btn => {
      btn.onclick = async () => {
        try {
          const res = await RMApi.post(`/api/pricing/experiments/${btn.dataset.expDec}/decision`, { decision: btn.dataset.val });
          RMUI.toast(res.message, 'success');
          this.render(container);
        } catch (ex) { RMUI.toast(ex.message, 'error'); }
      };
    });
  },
};
