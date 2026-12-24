/* RetailMind AI — AI Demand Forecasting Workspace */
window.RMPages = window.RMPages || {};

window.RMPages.forecasting = {
  async render(container, opts = {}) {
    const horizon = opts.horizon || 'daily';
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="brain-circuit" style="color:var(--purple)"></i> AI Demand Forecasting</h1>
          <p class="page-subtitle">XGBoost & Random Forest regression models evaluated on chronological holdout splits.</p>
        </div>
        <div class="filter-bar">
          <select class="select" id="fc-horizon">
            <option value="daily" ${horizon === 'daily' ? 'selected' : ''}>Daily (Holdout + 28d Forecast)</option>
            <option value="weekly" ${horizon === 'weekly' ? 'selected' : ''}>Weekly (Next 8 Weeks)</option>
          </select>
          <select class="select" id="fc-store"><option value="">All Stores</option></select>
          <select class="select" id="fc-cat"><option value="">All Categories</option></select>
          <button class="btn btn-primary btn-sm" id="fc-retrain-btn"><i data-lucide="refresh-cw"></i> Retrain Model</button>
        </div>
      </div>
      <div id="fc-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const qs = new URLSearchParams({ horizon });
    if (opts.store_id) qs.set('store_id', opts.store_id);
    if (opts.category_id) qs.set('category_id', opts.category_id);
    const data = await RMApi.get(`/api/forecasting/overview?${qs.toString()}`);

    const stSel = document.getElementById('fc-store');
    stSel.innerHTML = `<option value="">All Stores</option>` + data.stores.map(s => `<option value="${s.store_id}" ${String(opts.store_id) === String(s.store_id) ? 'selected' : ''}>${RMUI.esc(s.store_name)}</option>`).join('');
    const catSel = document.getElementById('fc-cat');
    catSel.innerHTML = `<option value="">All Categories</option>` + data.categories.map(c => `<option value="${c.category_id}" ${String(opts.category_id) === String(c.category_id) ? 'selected' : ''}>${RMUI.esc(c.category_name)}</option>`).join('');

    const reload = () => this.render(container, {
      horizon: document.getElementById('fc-horizon').value,
      store_id: document.getElementById('fc-store').value,
      category_id: document.getElementById('fc-cat').value,
    });
    document.getElementById('fc-horizon').onchange = reload;
    stSel.onchange = reload;
    catSel.onchange = reload;

    document.getElementById('fc-retrain-btn').onclick = async (e) => {
      const btn = e.currentTarget;
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner"></span> Training...`;
      try {
        const r = await RMApi.post('/api/forecasting/retrain', {});
        RMUI.toast(`Retrained! Winner: ${r.metrics.winner} (RMSE ${r.metrics.rmse})`, 'success');
        this.render(container, opts);
      } catch (ex) {
        RMUI.toast(ex.message, 'error');
        btn.disabled = false;
        btn.innerHTML = `<i data-lucide="refresh-cw"></i> Retrain Model`;
        RMUI.icons();
      }
    };

    const m = data.model?.metrics || {};
    const comp = m.comparison || {};
    const body = document.getElementById('fc-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'MAE (Holdout)', value: m.mae || 0, fmt: 'num', icon: 'target', grad: 'grad-purple', foot: `Active: ${data.model?.algorithm || 'XGBoost'}` })}
        ${RMUI.kpiCard({ label: 'RMSE (Holdout)', value: m.rmse || 0, fmt: 'num', icon: 'activity', grad: 'grad-indigo', foot: `${RMUI.num(m.test_rows || 0)} test samples` })}
        ${RMUI.kpiCard({ label: 'R² Score (%)', value: (m.r2 || 0) * 100, fmt: 'pct', icon: 'gauge', grad: 'grad-cyan', foot: `Trained on ${RMUI.num(m.train_rows || 0)} rows` })}
        ${RMUI.kpiCard({ label: 'Forecast Rows Stored', value: m.forecast_rows_saved || data.series.length, fmt: 'num', icon: 'database', grad: 'grad-emerald', foot: 'Persisted in DB table' })}
      </div>

      <div class="card mb-20">
        <div class="card-header">
          <div>
            <div class="card-title">Actual vs Predicted Demand & Confidence Band</div>
            <div class="card-subtitle">${horizon === 'daily' ? 'Historical holdout accuracy seamlessly transitioning into 28-day ML forecast' : '8-week aggregated product demand projection'}</div>
          </div>
          <div class="flex-center">
            ${comp.XGBoost ? RMUI.badge(`XGBoost RMSE: ${comp.XGBoost.rmse}`, 'purple') : ''}
            ${comp.RandomForest ? RMUI.badge(`RF RMSE: ${comp.RandomForest.rmse}`, 'cyan') : ''}
          </div>
        </div>
        <div class="chart-box tall"><canvas id="ch-fc-main"></canvas></div>
      </div>

      <div class="grid-asymmetric mb-20">
        <div class="card">
          <div class="card-header"><div class="card-title">Top Predicted Products (8-Week Revenue Outlook)</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Product</th><th>Category</th><th class="text-right">Pred. Units</th><th class="text-right">Pred. Revenue</th></tr></thead>
              <tbody>
                ${data.product_forecasts.map(p => `<tr>
                  <td><div class="fw-600">${RMUI.esc(p.product_name)}</div><div class="text-xs text-muted">${RMUI.esc(p.explanation || '')}</div></td>
                  <td>${RMUI.badge(p.category_name, 'blue')}</td>
                  <td class="text-right tabular">${RMUI.num(Math.round(p.total_pred_qty))}</td>
                  <td class="text-right tabular fw-700 text-emerald">${RMUI.inr(p.total_pred_rev, true)}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><div class="card-title">Feature Importance (Model Explainability)</div></div>
          <div class="chart-box"><canvas id="ch-fc-imp"></canvas></div>
          <div class="mt-16">
            <div class="text-xs fw-700 text-muted mb-12" style="text-transform:uppercase;letter-spacing:0.06em">Latest AI Forecast Explanations</div>
            ${data.explanations.slice(0, 4).map(ex => `
              <div style="padding:9px 11px;border-radius:10px;background:var(--bg-subtle);border:1px solid var(--border);margin-bottom:8px;font-size:12px">
                <div class="flex-between"><strong>${ex.forecast_date}</strong>${RMUI.badge(`${ex.predicted_qty} units`, 'purple')}</div>
                <div class="text-muted mt-12" style="margin-top:4px">${RMUI.esc(ex.explanation)}</div>
              </div>`).join('')}
          </div>
        </div>
      </div>`;

    // Fix MAE/RMSE exact decimal display (animateCounters rounds ints)
    const kpiVals = body.querySelectorAll('.kpi-value');
    if (kpiVals[0]) kpiVals[0].textContent = Number(m.mae || 0).toFixed(2);
    if (kpiVals[1]) kpiVals[1].textContent = Number(m.rmse || 0).toFixed(2);
    if (kpiVals[2]) kpiVals[2].textContent = Number(m.r2 || 0).toFixed(3);
    if (kpiVals[3]) kpiVals[3].textContent = RMUI.num(m.forecast_rows_saved || 0);

    RMCharts.mount('ch-fc-main', {
      type: 'line',
      data: {
        labels: data.series.map(r => r.forecast_date),
        datasets: [
          { label: 'Actual Demand', data: data.series.map(r => r.actual_qty), borderColor: '#0EA5E9', backgroundColor: 'rgba(14,165,233,0.1)', borderWidth: 2.5, spanGaps: false, tension: 0.3 },
          { label: 'Predicted Demand', data: data.series.map(r => r.predicted_qty), borderColor: '#8B5CF6', backgroundColor: 'rgba(139,92,246,0.15)', borderDash: [5, 3], borderWidth: 2.6, fill: false, tension: 0.3 },
          { label: 'Upper Bound', data: data.series.map(r => r.upper_bound), borderColor: 'rgba(16,185,129,0.35)', borderWidth: 1, pointRadius: 0, fill: '+1', backgroundColor: 'rgba(139,92,246,0.08)', tension: 0.3 },
          { label: 'Lower Bound', data: data.series.map(r => r.lower_bound), borderColor: 'rgba(16,185,129,0.35)', borderWidth: 1, pointRadius: 0, fill: false, tension: 0.3 },
        ],
      },
    });

    const fi = data.model?.feature_importance || {};
    const fiEntries = Object.entries(fi).slice(0, 8);
    RMCharts.mount('ch-fc-imp', {
      type: 'bar',
      data: {
        labels: fiEntries.map(([k]) => k),
        datasets: [{ label: 'Importance', data: fiEntries.map(([, v]) => (v * 100).toFixed(1)), backgroundColor: RMCharts.palette, borderRadius: 6 }],
      },
      options: { indexAxis: 'y', plugins: { legend: { display: false } } },
    });
  },
};
