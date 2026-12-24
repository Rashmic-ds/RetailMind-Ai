/* RetailMind AI — AI Recommendation Centre & Decision Intelligence Loops */
window.RMPages = window.RMPages || {};

window.RMPages.recommendations = {
  async render(container, filters = {}) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="sparkles" style="color:var(--emerald)"></i> AI Recommendation Centre</h1>
          <p class="page-subtitle">Review, approve, reject or evaluate AI-generated replenishment, bundle, pricing & retention actions.</p>
        </div>
        <div class="filter-bar">
          <select class="select" id="rec-status">
            <option value="">All Statuses</option>
            ${['Pending', 'Approved', 'Completed', 'Rejected'].map(s => `<option value="${s}" ${filters.status === s ? 'selected' : ''}>${s}</option>`).join('')}
          </select>
          <select class="select" id="rec-type">
            <option value="">All Types</option>
            ${['Replenishment', 'Bundle', 'Markdown', 'Retention'].map(t => `<option value="${t}" ${filters.rec_type === t ? 'selected' : ''}>${t}</option>`).join('')}
          </select>
        </div>
      </div>
      <div id="rec-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();

    const apply = () => this.render(container, {
      status: document.getElementById('rec-status').value,
      rec_type: document.getElementById('rec-type').value,
    });
    document.getElementById('rec-status').onchange = apply;
    document.getElementById('rec-type').onchange = apply;

    const qs = new URLSearchParams();
    if (filters.status) qs.set('status', filters.status);
    if (filters.rec_type) qs.set('rec_type', filters.rec_type);
    const data = await RMApi.get(`/api/recommendations/overview?${qs.toString()}`);

    const s = data.summary;
    const body = document.getElementById('rec-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Pending Review', value: s.pending, fmt: 'num', icon: 'clock', grad: 'grad-amber', foot: 'Awaiting manager action' })}
        ${RMUI.kpiCard({ label: 'Approved / Active', value: s.approved, fmt: 'num', icon: 'check-circle-2', grad: 'grad-blue', foot: 'In execution pipeline' })}
        ${RMUI.kpiCard({ label: 'Completed & Evaluated', value: s.completed, fmt: 'num', icon: 'award', grad: 'grad-emerald', foot: 'Outcome verified vs forecast' })}
        ${RMUI.kpiCard({ label: 'Total Expected Impact', value: s.total_expected_impact, fmt: 'inr', icon: 'indian-rupee', grad: 'grad-purple', foot: 'Projected revenue/CLV value' })}
      </div>

      <div class="grid-2 mb-20" style="grid-template-columns:repeat(auto-fill,minmax(390px,1fr))">
        ${data.recommendations.map(r => `
          <div class="card" style="display:flex;flex-direction:column;gap:10px">
            <div class="flex-between">
              <div class="flex-center">${RMUI.badge(r.rec_type, 'purple')} ${RMUI.badge(r.priority, RMUI.statusTone(r.priority))}</div>
              ${RMUI.badge(r.status, RMUI.statusTone(r.status))}
            </div>
            <div>
              <div class="fw-700" style="font-size:15px">${RMUI.esc(r.title)}</div>
              <div class="text-xs text-muted mt-12" style="margin-top:4px">${RMUI.esc(r.action_text)}</div>
            </div>
            <div style="padding:10px 12px;border-radius:10px;background:var(--bg-subtle);font-size:12px">
              <strong>Why AI recommends this:</strong> ${RMUI.esc(r.reason)}
            </div>
            <div class="flex-between text-xs">
              <span class="fw-700 text-emerald">${RMUI.esc(r.impact_label)}</span>
              <span class="text-muted">Confidence: <strong>${r.confidence_score}%</strong></span>
            </div>
            ${r.actual_outcome_impact ? `<div class="notice-banner success" style="padding:8px 11px;font-size:11.8px"><i data-lucide="check-check"></i><span><strong>Evaluated Actual:</strong> ${RMUI.inr(r.actual_outcome_impact)} — ${RMUI.esc(r.evaluation_notes || '')}</span></div>` : ''}
            <div class="flex-center" style="margin-top:auto;padding-top:6px;flex-wrap:wrap">
              ${r.status === 'Pending' ? `
                <button class="btn btn-emerald btn-sm" data-rec-act="${r.rec_id}" data-st="Approved"><i data-lucide="check"></i> Approve</button>
                <button class="btn btn-coral btn-sm" data-rec-act="${r.rec_id}" data-st="Rejected"><i data-lucide="x"></i> Reject</button>` : ''}
              ${r.status === 'Approved' ? `
                <button class="btn btn-primary btn-sm" data-rec-act="${r.rec_id}" data-st="Completed"><i data-lucide="flag"></i> Mark Completed & Evaluate</button>` : ''}
            </div>
          </div>`).join('')}
      </div>

      ${data.decision_loops.length ? `
      <div class="card">
        <div class="card-header"><div class="card-title"><i data-lucide="workflow" style="color:var(--purple)"></i> Connected Decision Loop History (DETECT → PREDICT → EXPLAIN → RECOMMEND → EVALUATE)</div></div>
        ${data.decision_loops.slice(0, 3).map(loop => `
          <div style="margin-bottom:16px">
            <div class="mono text-xs fw-700 text-indigo mb-12" style="margin-bottom:8px">${RMUI.esc(loop.loop_key)}</div>
            <div class="loop-pipeline">
              ${['DETECT', 'PREDICT', 'EXPLAIN', 'RECOMMEND', 'EVALUATE'].map(st => {
                const ev = loop.stages.find(x => x.stage === st);
                return `<div class="loop-stage s-${st.toLowerCase()}"><span class="loop-stage-pill">${st}</span><p>${ev ? RMUI.esc(ev.summary) : 'Pending action evaluation'}</p></div>`;
              }).join('')}
            </div>
          </div>`).join('')}
      </div>` : ''}`;

    RMUI.icons();
    RMUI.animateCounters(body);

    body.querySelectorAll('[data-rec-act]').forEach(btn => {
      btn.onclick = async () => {
        try {
          const res = await RMApi.post(`/api/recommendations/${btn.dataset.recAct}/status`, { status: btn.dataset.st });
          RMUI.toast(res.message, 'success');
          this.render(container, filters);
        } catch (ex) { RMUI.toast(ex.message, 'error'); }
      };
    });
  },
};
