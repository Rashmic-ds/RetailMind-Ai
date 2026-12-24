/* RetailMind AI — Shared UI Helpers: Counters, Formatting, Toasts, Modals, Badges */
window.RMUI = {
  esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  },

  inr(val, compact = false) {
    const n = Number(val || 0);
    if (compact) {
      const abs = Math.abs(n);
      if (abs >= 1e7) return `${n < 0 ? '-' : ''}₹${(abs / 1e7).toFixed(2)} Cr`;
      if (abs >= 1e5) return `${n < 0 ? '-' : ''}₹${(abs / 1e5).toFixed(2)} L`;
      if (abs >= 1e3) return `${n < 0 ? '-' : ''}₹${(abs / 1e3).toFixed(1)}K`;
    }
    return `₹${n.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
  },

  num(val, compact = false) {
    const n = Number(val || 0);
    if (compact && Math.abs(n) >= 1e5) return `${(n / 1e5).toFixed(2)}L`;
    if (compact && Math.abs(n) >= 1e3) return `${(n / 1e3).toFixed(1)}K`;
    return n.toLocaleString('en-IN');
  },

  toast(msg, type = 'info') {
    const wrap = document.getElementById('toast-container');
    if (!wrap) return;
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transform = 'translateY(8px)'; setTimeout(() => el.remove(), 260); }, 3600);
  },

  icons() {
    if (window.lucide && typeof window.lucide.createIcons === 'function') {
      window.lucide.createIcons();
    }
  },

  animateCounters(root = document) {
    root.querySelectorAll('[data-count]').forEach((el) => {
      const target = parseFloat(el.dataset.count || '0');
      const fmt = el.dataset.fmt || 'num';
      const dur = 700;
      const start = performance.now();
      const step = (now) => {
        const p = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        const cur = target * eased;
        if (fmt === 'inr') el.textContent = this.inr(cur, true);
        else if (fmt === 'inr_full') el.textContent = this.inr(cur, false);
        else if (fmt === 'pct') el.textContent = `${cur.toFixed(1)}%`;
        else el.textContent = Math.round(cur).toLocaleString('en-IN');
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  },

  badge(label, tone = 'slate') {
    return `<span class="badge badge-${tone}">${this.esc(label)}</span>`;
  },

  statusTone(status) {
    const s = String(status || '').toLowerCase();
    if (['healthy', 'completed', 'resolved', 'approved', 'applied', 'low', 'active', 'received'].includes(s)) return 'emerald';
    if (['critical', 'rejected', 'cancelled', 'refunded'].includes(s)) return 'red';
    if (['warning', 'high', 'pending', 'pending approval', 'in progress', 'ordered'].includes(s)) return 'orange';
    if (['overstock', 'acknowledged', 'medium'].includes(s)) return 'blue';
    return 'purple';
  },

  kpiCard({ label, value, fmt = 'num', foot = '', icon = 'activity', grad = 'grad-indigo' }) {
    return `
    <div class="kpi-card ${grad}">
      <div class="kpi-top">
        <span class="kpi-label">${this.esc(label)}</span>
        <div class="kpi-icon-wrap"><i data-lucide="${icon}"></i></div>
      </div>
      <div class="kpi-value" data-count="${Number(value || 0)}" data-fmt="${fmt}">0</div>
      <div class="kpi-foot">${foot}</div>
    </div>`;
  },

  skeletonPage() {
    return `
    <div class="grid-4 mb-20">
      <div class="skeleton" style="height:118px"></div>
      <div class="skeleton" style="height:118px"></div>
      <div class="skeleton" style="height:118px"></div>
      <div class="skeleton" style="height:118px"></div>
    </div>
    <div class="grid-2">
      <div class="skeleton" style="height:290px"></div>
      <div class="skeleton" style="height:290px"></div>
    </div>`;
  },

  modal(title, bodyHtml, width = 680) {
    const root = document.getElementById('modal-root');
    root.innerHTML = `
    <div class="modal-overlay" id="active-modal-overlay">
      <div class="modal-card" style="max-width:${width}px">
        <div class="card-header mb-16">
          <div class="card-title" style="font-size:17px">${title}</div>
          <button class="icon-btn" id="close-modal-btn" style="width:34px;height:34px"><i data-lucide="x"></i></button>
        </div>
        ${bodyHtml}
      </div>
    </div>`;
    this.icons();
    document.getElementById('close-modal-btn').onclick = () => this.closeModal();
    document.getElementById('active-modal-overlay').onclick = (e) => {
      if (e.target.id === 'active-modal-overlay') this.closeModal();
    };
  },

  closeModal() {
    const root = document.getElementById('modal-root');
    if (root) root.innerHTML = '';
  },

  empty(msg = 'No matching records found.') {
    return `<div class="empty-state"><i data-lucide="inbox"></i><p>${this.esc(msg)}</p></div>`;
  },
};
