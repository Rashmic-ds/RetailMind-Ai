/* RetailMind AI — Theme-Aware Chart.js Registry & Factories */
window.RMCharts = {
  instances: {},
  palette: ['#6366F1', '#06B6D4', '#10B981', '#8B5CF6', '#F97316', '#EC4899', '#0EA5E9', '#F59E0B', '#14B8A6', '#FB7185'],

  destroyAll() {
    Object.values(this.instances).forEach((ch) => { try { ch.destroy(); } catch {} });
    this.instances = {};
  },

  colors() {
    const dark = document.documentElement.getAttribute('data-theme') === 'dark';
    return {
      grid: dark ? 'rgba(148,163,184,0.12)' : 'rgba(148,163,184,0.20)',
      tick: dark ? '#94A3B8' : '#64748B',
      tooltipBg: dark ? '#0F172A' : '#1E1B4B',
      text: dark ? '#F1F5F9' : '#0F172A',
    };
  },

  mount(canvasId, config) {
    if (!window.Chart) return null;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    if (this.instances[canvasId]) {
      try { this.instances[canvasId].destroy(); } catch {}
    }
    const c = this.colors();
    const baseOpts = {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 680, easing: 'easeOutQuart' },
      plugins: {
        legend: { labels: { color: c.tick, boxWidth: 11, boxHeight: 11, usePointStyle: true, font: { family: 'Inter', size: 11.5 } } },
        tooltip: {
          backgroundColor: c.tooltipBg,
          titleColor: '#fff',
          bodyColor: '#E2E8F0',
          padding: 11,
          cornerRadius: 10,
          borderColor: 'rgba(129,140,248,0.4)',
          borderWidth: 1,
        },
      },
    };

    const merged = Object.assign({}, config, {
      options: Object.assign({}, baseOpts, config.options || {}),
    });
    if (config.type !== 'doughnut' && config.type !== 'pie' && config.type !== 'polarArea') {
      merged.options.scales = Object.assign({
        x: { grid: { color: 'transparent' }, ticks: { color: c.tick, font: { size: 11 } } },
        y: { grid: { color: c.grid }, ticks: { color: c.tick, font: { size: 11 } } },
      }, (config.options && config.options.scales) || {});
    }
    const inst = new Chart(canvas, merged);
    this.instances[canvasId] = inst;
    return inst;
  },

  gradient(ctx, top, bottom) {
    const g = ctx.createLinearGradient(0, 0, 0, 260);
    g.addColorStop(0, top);
    g.addColorStop(1, bottom);
    return g;
  },
};
