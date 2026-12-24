/* RetailMind AI — Product Relationship Discovery (Market Basket & SVG Network) */
window.RMPages = window.RMPages || {};

window.RMPages.discovery = {
  async render(container, minLift = 1.4) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="network" style="color:var(--indigo)"></i> Product Relationship Discovery</h1>
          <p class="page-subtitle">Apriori co-occurrence mining uncovering Support, Confidence, Lift & high-converting bundles.</p>
        </div>
        <div class="filter-bar">
          <select class="select" id="disc-lift">
            <option value="1.4" ${minLift == 1.4 ? 'selected' : ''}>Lift ≥ 1.4x</option>
            <option value="2.5" ${minLift == 2.5 ? 'selected' : ''}>Lift ≥ 2.5x</option>
            <option value="5.0" ${minLift == 5.0 ? 'selected' : ''}>Lift ≥ 5.0x (Strongest)</option>
          </select>
        </div>
      </div>
      <div id="disc-body">${RMUI.skeletonPage()}</div>`;
    RMUI.icons();
    document.getElementById('disc-lift').onchange = (e) => this.render(container, Number(e.target.value));

    const data = await RMApi.get(`/api/discovery/overview?min_lift=${minLift}`);
    const s = data.summary;
    const body = document.getElementById('disc-body');
    body.innerHTML = `
      <div class="grid-4 mb-20">
        ${RMUI.kpiCard({ label: 'Rules Discovered', value: s.total_rules, fmt: 'num', icon: 'git-branch', grad: 'grad-indigo', foot: `${RMUI.num(s.baskets_analyzed)} baskets mined` })}
        ${RMUI.kpiCard({ label: 'Maximum Lift', value: s.max_lift, fmt: 'num', icon: 'zap', grad: 'grad-purple', foot: 'Strongest affinity pair' })}
        ${RMUI.kpiCard({ label: 'Avg Confidence', value: s.avg_confidence_pct, fmt: 'pct', icon: 'check-circle', grad: 'grad-cyan', foot: 'Co-purchase likelihood' })}
        ${RMUI.kpiCard({ label: 'Bundle Lift Potential', value: s.total_bundle_opportunity, fmt: 'inr', icon: 'sparkles', grad: 'grad-emerald', foot: 'Est. incremental revenue' })}
      </div>

      <div class="card mb-20">
        <div class="card-header">
          <div><div class="card-title">Interactive Product Relationship Network</div><div class="card-subtitle">Line thickness reflects Lift strength — hover nodes to inspect SKU details</div></div>
        </div>
        <div class="network-svg-wrap" id="disc-net-wrap">${this.buildNetworkSVG(data.graph)}</div>
      </div>

      <div class="card mb-20">
        <div class="card-header"><div class="card-title">Recommended Cross-Sell Bundles</div></div>
        <div class="stock-grid">
          ${data.rules.slice(0, 6).map(r => `
            <div class="stock-card" style="border-top:3px solid ${r.color_a || '#6366F1'}">
              <div class="flex-between mb-12" style="margin-bottom:8px">
                ${RMUI.badge(`${Number(r.lift).toFixed(1)}x Lift`, 'purple')}
                ${RMUI.badge(`${r.bundle_discount}% Bundle Off`, 'emerald')}
              </div>
              <div class="fw-700 text-sm">${RMUI.esc(r.item_a)}</div>
              <div class="text-xs text-indigo fw-700" style="margin:4px 0">+ Frequently bought with</div>
              <div class="fw-700 text-sm">${RMUI.esc(r.item_b)}</div>
              <div class="flex-between mt-12 text-xs text-muted">
                <span>Conf: ${(r.confidence * 100).toFixed(1)}%</span>
                <span class="text-emerald fw-700">+${RMUI.inr(r.est_bundle_lift_rev, true)}</span>
              </div>
            </div>`).join('')}
        </div>
      </div>

      <div class="card">
        <div class="card-header"><div class="card-title">Association Rules Matrix</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Antecedent (If Bought)</th><th>Consequent (Also Buys)</th><th class="text-right">Support</th><th class="text-right">Confidence</th><th class="text-right">Lift</th><th class="text-right">Co-Occur</th><th class="text-right">Est. Lift Rev</th></tr></thead>
            <tbody>
              ${data.rules.map(r => `<tr>
                <td class="fw-600">${RMUI.esc(r.item_a)}</td>
                <td class="fw-600 text-indigo">${RMUI.esc(r.item_b)}</td>
                <td class="text-right tabular">${(r.support * 100).toFixed(3)}%</td>
                <td class="text-right tabular">${(r.confidence * 100).toFixed(1)}%</td>
                <td class="text-right">${RMUI.badge(`${Number(r.lift).toFixed(2)}x`, 'purple')}</td>
                <td class="text-right tabular">${RMUI.num(r.co_occurrence)}</td>
                <td class="text-right tabular text-emerald fw-600">${RMUI.inr(r.est_bundle_lift_rev)}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;

    const kVals = body.querySelectorAll('.kpi-value');
    if (kVals[1]) kVals[1].textContent = `${Number(s.max_lift || 0).toFixed(1)}x`;
    RMUI.animateCounters(body);
  },

  buildNetworkSVG(graph) {
    const nodes = graph.nodes || [];
    const edges = graph.edges || [];
    if (!nodes.length) return RMUI.empty('No network pairs match this Lift threshold.');
    const W = 960, H = 360, cx = W / 2, cy = H / 2;
    const pos = {};
    nodes.forEach((n, i) => {
      const ang = (2 * Math.PI * i) / nodes.length;
      const rx = 340 * (0.78 + (i % 2) * 0.22);
      const ry = 132 * (0.78 + (i % 2) * 0.22);
      pos[n.id] = { x: cx + Math.cos(ang) * rx, y: cy + Math.sin(ang) * ry };
    });

    const edgeSvg = edges.map(e => {
      const a = pos[e.source], b = pos[e.target];
      if (!a || !b) return '';
      const sw = Math.min(5, Math.max(1.2, e.lift / 6));
      return `<line x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}" stroke="url(#netEdge)" stroke-width="${sw}" stroke-opacity="0.68"/>`;
    }).join('');

    const nodeSvg = nodes.map(n => {
      const p = pos[n.id];
      const r = 13 + Math.min(10, n.degree * 3);
      return `<g class="network-node">
        <title>${RMUI.esc(n.full_name)} (${RMUI.esc(n.category)})</title>
        <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${r}" fill="${n.color}" fill-opacity="0.92" stroke="#ffffff" stroke-width="2"/>
        <text x="${p.x.toFixed(1)}" y="${(p.y + r + 13).toFixed(1)}" text-anchor="middle" fill="var(--text-primary)" font-size="10.5" font-weight="600">${RMUI.esc(n.label.slice(0, 16))}</text>
      </g>`;
    }).join('');

    return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:100%">
      <defs><linearGradient id="netEdge" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#6366F1"/><stop offset="100%" stop-color="#06B6D4"/></linearGradient></defs>
      ${edgeSvg}${nodeSvg}
    </svg>`;
  },
};
