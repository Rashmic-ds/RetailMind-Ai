/* RetailMind AI — Downloadable PDF Report Centre */
window.RMPages = window.RMPages || {};

window.RMPages.reports = {
  async render(container) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="file-text" style="color:var(--indigo)"></i> Executive PDF Reports</h1>
          <p class="page-subtitle">Generate and download publication-ready PDF reports compiled directly from live database tables.</p>
        </div>
      </div>
      <div id="rep-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const data = await RMApi.get('/api/reports/catalog');
    const grads = { indigo: 'grad-indigo', emerald: 'grad-emerald', purple: 'grad-purple', cyan: 'grad-cyan', coral: 'grad-coral' };
    document.getElementById('rep-body').innerHTML = `
      <div class="grid-3">
        ${data.reports.map(r => `
          <div class="card" style="display:flex;flex-direction:column;gap:14px">
            <div class="kpi-card ${grads[r.color] || 'grad-indigo'}" style="padding:16px">
              <div class="kpi-top"><span class="badge" style="background:rgba(255,255,255,0.22);color:#fff">PDF EXPORT</span><div class="kpi-icon-wrap"><i data-lucide="${r.icon}"></i></div></div>
              <div class="fw-700" style="font-size:17px">${RMUI.esc(r.title)}</div>
            </div>
            <p class="text-sm text-muted" style="flex:1">${RMUI.esc(r.description)}</p>
            <button class="btn btn-primary" data-dl-report="${r.id}"><i data-lucide="download"></i> Download PDF Report</button>
          </div>`).join('')}
      </div>`;
    RMUI.icons();

    container.querySelectorAll('[data-dl-report]').forEach(btn => {
      btn.onclick = async () => {
        const type = btn.dataset.dlReport;
        btn.disabled = true;
        btn.innerHTML = `<span class="spinner"></span> Generating PDF...`;
        try {
          const token = RMApi.getToken();
          const resp = await fetch(`/api/reports/download/${type}`, { headers: { Authorization: `Bearer ${token}` } });
          if (!resp.ok) throw new Error('Failed to generate PDF report');
          const blob = await resp.blob();
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `RetailMind_${type}_Report.pdf`;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(url);
          RMUI.toast(`Downloaded RetailMind_${type}_Report.pdf`, 'success');
        } catch (ex) {
          RMUI.toast(ex.message, 'error');
        } finally {
          btn.disabled = false;
          btn.innerHTML = `<i data-lucide="download"></i> Download PDF Report`;
          RMUI.icons();
        }
      };
    });
  },
};
