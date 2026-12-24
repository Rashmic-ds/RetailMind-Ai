/* RetailMind AI — System Settings, Diagnostics, ML Model Registry & Profile */
window.RMPages = window.RMPages || {};

window.RMPages.settings = {
  async render(container) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="settings" style="color:var(--indigo)"></i> Settings & System Diagnostics</h1>
          <p class="page-subtitle">Transparent database status, Gemini API configuration, ML model registry & RBAC user accounts.</p>
        </div>
      </div>
      <div id="set-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const data = await RMApi.get('/api/settings/status');
    const db = data.database;
    const gm = data.gemini;
    const body = document.getElementById('set-body');

    body.innerHTML = `
      <div class="grid-2 mb-20">
        <div class="card">
          <div class="card-header"><div class="card-title"><i data-lucide="database" style="color:var(--emerald)"></i> Database Engine Status</div>${RMUI.badge(db.engine_label, db.is_postgresql ? 'emerald' : 'orange')}</div>
          <p class="text-sm text-muted mb-12">${db.is_postgresql ? 'Connected to primary PostgreSQL database with views, PL/pgSQL triggers & indexes.' : RMUI.esc(db.fallback_reason || 'Running SQLite Local Mirror.')}</p>
          <div class="text-xs text-muted">PostgreSQL scripts ready in repo:</div>
          <div class="mono text-xs mt-12" style="background:var(--bg-subtle);padding:10px;border-radius:10px;line-height:1.8">${db.schema_scripts.join('<br/>')}</div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title"><i data-lucide="sparkles" style="color:var(--purple)"></i> Gemini AI SQL Engine</div>${RMUI.badge(gm.configured ? 'Live Gemini' : 'Fallback Active', gm.configured ? 'emerald' : 'orange')}</div>
          <p class="text-sm text-muted mb-12">${RMUI.esc(gm.mode)}</p>
          <div class="text-xs text-muted">To enable live Gemini API translation, set in <code>.env</code> and restart:</div>
          <div class="mono text-xs mt-12" style="background:#0B1020;color:#67E8F9;padding:10px;border-radius:10px">GEMINI_API_KEY=your-google-ai-studio-key<br/>GEMINI_MODEL=${RMUI.esc(gm.model)}</div>
        </div>
      </div>

      <div class="card mb-20">
        <div class="card-header"><div class="card-title">Database Table Row Counts (Live)</div></div>
        <div class="stock-grid" style="grid-template-columns:repeat(auto-fill,minmax(160px,1fr))">
          ${Object.entries(data.table_counts).map(([k, v]) => `
            <div class="stock-card" style="padding:12px">
              <div class="text-xs text-muted mono">${RMUI.esc(k)}</div>
              <div class="fw-700" style="font-size:19px">${RMUI.num(v)}</div>
            </div>`).join('')}
        </div>
      </div>

      <div class="card mb-20">
        <div class="card-header"><div class="card-title">Active ML Model Registry</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Model Name</th><th>Task</th><th>Algorithm</th><th>Training Rows</th><th>Key Metrics</th><th>Status</th></tr></thead>
            <tbody>
              ${data.models.map(m => `<tr>
                <td class="fw-600">${RMUI.esc(m.model_name)}</td>
                <td>${RMUI.badge(m.task_type, 'blue')}</td>
                <td>${RMUI.esc(m.algorithm)}</td>
                <td class="tabular">${RMUI.num(m.training_rows)}</td>
                <td class="mono text-xs">${RMUI.esc(JSON.stringify(m.metrics_json).slice(0, 90))}</td>
                <td>${RMUI.badge(m.status, 'emerald')}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header"><div class="card-title">RBAC Team Accounts</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead>
              <tbody>
                ${data.users.map(u => `<tr><td class="fw-600">${RMUI.esc(u.full_name)}</td><td class="mono text-xs">${RMUI.esc(u.email)}</td><td>${RMUI.badge(u.role, u.role === 'admin' ? 'purple' : 'cyan')}</td></tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Recent Audit Logs</div></div>
          ${data.audit_logs.length ? `
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Table</th><th>Action</th><th>Record</th><th>Details</th></tr></thead>
              <tbody>
                ${data.audit_logs.map(a => `<tr><td class="mono text-xs">${RMUI.esc(a.table_name)}</td><td>${RMUI.badge(a.action, 'indigo')}</td><td class="mono text-xs">${RMUI.esc(a.record_id)}</td><td class="text-xs">${RMUI.esc(a.details)}</td></tr>`).join('')}
              </tbody>
            </table>
          </div>` : RMUI.empty('Audit log entries appear here after approvals or stock changes.')}
        </div>
      </div>`;
    RMUI.icons();
  },
};
