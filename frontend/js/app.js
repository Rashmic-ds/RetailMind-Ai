/* RetailMind AI — Application Router, Shell Controller, Search, Notifications & Theme */
window.RMApp = {
  currentRoute: 'overview',
  navItems: [
    { section: 'Intelligence' },
    { id: 'overview', label: 'Overview', icon: 'layout-dashboard' },
    { id: 'sales', label: 'Sales Intelligence', icon: 'trending-up' },
    { id: 'forecasting', label: 'Demand Forecasting', icon: 'brain-circuit', badge: 'ML', badgeClass: 'ai' },
    { id: 'inventory', label: 'Inventory Guardian', icon: 'package-check' },
    { section: 'AI Discovery' },
    { id: 'customers', label: 'Customer Intelligence', icon: 'users' },
    { id: 'pricing', label: 'Pricing Intelligence', icon: 'tags' },
    { id: 'discovery', label: 'Product Discovery', icon: 'network' },
    { id: 'risk', label: 'Retail Risk Radar', icon: 'shield-alert', badge: '!' },
    { section: 'Decision Studio' },
    { id: 'assistant', label: 'AI Assistant', icon: 'sparkles', badge: 'AI', badgeClass: 'ai' },
    { id: 'simulator', label: 'What-If Simulator', icon: 'sliders-horizontal' },
    { id: 'recommendations', label: 'Recommendations', icon: 'lightbulb' },
    { section: 'System' },
    { id: 'reports', label: 'Reports', icon: 'file-text' },
    { id: 'settings', label: 'Settings', icon: 'settings' },
  ],

  init() {
    this.applyTheme(localStorage.getItem('rm_theme') || 'light');
    this.bindGlobalEvents();
    this.renderSidebar();

    // Hide splash smoothly once ready
    setTimeout(async () => {
      const token = RMApi.getToken();
      if (token) {
        try {
          const res = await RMApi.get('/api/auth/me');
          RMApi.setUser(res.user);
          this.enterApp(res.user);
        } catch {
          this.showLogin();
        }
      } else {
        this.showLogin();
      }
      const splash = document.getElementById('splash-screen');
      if (splash) splash.classList.add('fade-out');
    }, 520);
  },

  applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('rm_theme', theme);
    const iconEl = document.getElementById('theme-icon');
    if (iconEl) iconEl.setAttribute('data-lucide', theme === 'dark' ? 'sun' : 'moon');
    RMUI.icons();
  },

  renderSidebar() {
    document.getElementById('sidebar-logo-slot').innerHTML = RMLogo.mark(40, 'sb');
    const nav = document.getElementById('sidebar-nav');
    nav.innerHTML = this.navItems.map(item => {
      if (item.section) return `<div class="nav-section-label">${item.section}</div>`;
      return `
      <button class="nav-item" data-route="${item.id}">
        <i data-lucide="${item.icon}"></i>
        <span>${item.label}</span>
        ${item.badge ? `<em class="nav-badge ${item.badgeClass || ''}">${item.badge}</em>` : ''}
      </button>`;
    }).join('');
    nav.querySelectorAll('.nav-item').forEach(btn => {
      btn.onclick = () => {
        this.navigate(btn.dataset.route);
        document.getElementById('sidebar').classList.remove('mobile-open');
        document.getElementById('sidebar-backdrop').classList.remove('open');
      };
    });
    RMUI.icons();
  },

  showLogin() {
    document.getElementById('app-root').classList.add('hidden');
    const loginRoot = document.getElementById('login-root');
    loginRoot.classList.remove('hidden');
    window.RMPages.login.render(loginRoot);
  },

  async enterApp(user) {
    document.getElementById('login-root').classList.add('hidden');
    document.getElementById('app-root').classList.remove('hidden');

    const initials = (user.full_name || 'RM').split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();
    document.getElementById('header-avatar').textContent = initials;
    document.getElementById('header-user-name').textContent = user.full_name;
    document.getElementById('header-user-role').textContent = user.role;
    document.getElementById('header-greeting').textContent = `Welcome back, ${user.full_name.split(' ')[0]}`;
    document.getElementById('header-date').textContent = new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });

    this.loadHealthPill();
    this.loadNotifications();

    const hashRoute = (window.location.hash || '#overview').replace('#', '');
    this.navigate(window.RMPages[hashRoute] ? hashRoute : 'overview');
  },

  async loadHealthPill() {
    try {
      const h = await RMApi.get('/api/health');
      const dot = document.getElementById('sidebar-db-dot');
      const lbl = document.getElementById('sidebar-db-label');
      lbl.textContent = h.database.engine_label;
      dot.classList.toggle('mirror', !h.database.is_postgresql);
    } catch {}
  },

  async loadNotifications() {
    try {
      const n = await RMApi.get('/api/dashboard/notifications');
      const badge = document.getElementById('notif-count');
      if (n.unread_count > 0) {
        badge.textContent = n.unread_count;
        badge.classList.remove('hidden');
      } else badge.classList.add('hidden');
      this._notifications = n.items;
    } catch {}
  },

  navigate(route) {
    if (!window.RMPages[route]) route = 'overview';
    this.currentRoute = route;
    window.location.hash = route;
    RMCharts.destroyAll();

    document.querySelectorAll('.nav-item').forEach(el => {
      el.classList.toggle('active', el.dataset.route === route);
    });

    const content = document.getElementById('page-content');
    content.classList.remove('page-enter');
    void content.offsetWidth;
    content.classList.add('page-enter');
    window.scrollTo({ top: 0, behavior: 'smooth' });

    Promise.resolve(window.RMPages[route].render(content)).catch(err => {
      content.innerHTML = `<div class="card"><div class="notice-banner" style="background:rgba(225,29,72,0.12);border-color:var(--rose)"><span>${RMUI.esc(err.message)}</span></div></div>`;
    });
  },

  bindGlobalEvents() {
    document.getElementById('theme-toggle-btn').onclick = () => {
      const cur = document.documentElement.getAttribute('data-theme');
      this.applyTheme(cur === 'dark' ? 'light' : 'dark');
      if (window.RMPages[this.currentRoute] && this.currentRoute !== 'assistant') {
        this.navigate(this.currentRoute);
      }
    };

    document.getElementById('sidebar-collapse-btn').onclick = () => {
      document.getElementById('sidebar').classList.toggle('collapsed');
    };

    document.getElementById('mobile-menu-btn').onclick = () => {
      document.getElementById('sidebar').classList.add('mobile-open');
      document.getElementById('sidebar-backdrop').classList.add('open');
    };
    document.getElementById('sidebar-backdrop').onclick = () => {
      document.getElementById('sidebar').classList.remove('mobile-open');
      document.getElementById('sidebar-backdrop').classList.remove('open');
    };

    document.getElementById('user-profile-pill').onclick = () => this.navigate('settings');
    document.getElementById('logout-btn').onclick = () => {
      RMApi.clearToken();
      RMUI.toast('Signed out securely.', 'info');
      this.showLogin();
    };

    // Notifications popover
    document.getElementById('notif-btn').onclick = async (e) => {
      e.stopPropagation();
      const pop = document.getElementById('notif-popover');
      if (!pop.classList.contains('hidden')) { pop.classList.add('hidden'); return; }
      const items = this._notifications || [];
      pop.innerHTML = `
        <div class="flex-between" style="padding:12px 14px;border-bottom:1px solid var(--border)">
          <strong style="font-size:13px">Notifications</strong>
          <button class="btn btn-ghost btn-sm" id="mark-read-btn" style="padding:3px 9px;font-size:11px">Mark all read</button>
        </div>
        ${items.length ? items.slice(0, 6).map(i => `
          <div class="notif-item ${i.is_read ? '' : 'unread'}" data-nroute="${RMUI.esc(i.link_route || 'overview')}">
            <div class="fw-600 text-sm">${RMUI.esc(i.title)}</div>
            <div class="text-xs text-muted">${RMUI.esc(i.message)}</div>
          </div>`).join('') : '<div style="padding:18px;text-align:center" class="text-muted text-sm">All caught up!</div>'}`;
      pop.classList.remove('hidden');
      pop.querySelectorAll('[data-nroute]').forEach(el => {
        el.onclick = () => { pop.classList.add('hidden'); this.navigate(el.dataset.nroute); };
      });
      const mrb = document.getElementById('mark-read-btn');
      if (mrb) mrb.onclick = async () => {
        await RMApi.post('/api/dashboard/notifications/read-all', {});
        this.loadNotifications();
        pop.classList.add('hidden');
      };
    };

    // Global Search
    let stimer = null;
    const sInput = document.getElementById('global-search-input');
    const sDrop = document.getElementById('global-search-dropdown');
    sInput.oninput = () => {
      clearTimeout(stimer);
      const q = sInput.value.trim();
      if (q.length < 2) { sDrop.classList.add('hidden'); return; }
      stimer = setTimeout(async () => {
        const res = await RMApi.get(`/api/dashboard/search?q=${encodeURIComponent(q)}`);
        const hasAny = res.products.length || res.customers.length || res.stores.length;
        if (!hasAny) {
          sDrop.innerHTML = `<div style="padding:14px;text-align:center" class="text-muted text-sm">No results for "${RMUI.esc(q)}"</div>`;
        } else {
          sDrop.innerHTML =
            (res.products.length ? `<div class="search-group-title">Products</div>` + res.products.map(p => `<div class="search-result-row" data-go="inventory"><span>${RMUI.esc(p.product_name)}</span><span class="mono text-xs text-muted">₹${p.unit_price}</span></div>`).join('') : '') +
            (res.customers.length ? `<div class="search-group-title">Customers</div>` + res.customers.map(c => `<div class="search-result-row" data-go="customers"><span>${RMUI.esc(c.full_name)}</span><span class="text-xs text-muted">${RMUI.esc(c.city)}</span></div>`).join('') : '') +
            (res.stores.length ? `<div class="search-group-title">Stores</div>` + res.stores.map(s => `<div class="search-result-row" data-go="sales"><span>${RMUI.esc(s.store_name)}</span><span class="text-xs text-muted">${RMUI.esc(s.region)}</span></div>`).join('') : '');
          sDrop.querySelectorAll('[data-go]').forEach(el => {
            el.onclick = () => { sDrop.classList.add('hidden'); sInput.value = ''; this.navigate(el.dataset.go); };
          });
        }
        sDrop.classList.remove('hidden');
      }, 220);
    };

    document.addEventListener('click', (e) => {
      if (!e.target.closest('#notif-popover') && !e.target.closest('#notif-btn')) {
        document.getElementById('notif-popover')?.classList.add('hidden');
      }
      if (!e.target.closest('.header-search-wrap')) {
        sDrop?.classList.add('hidden');
      }
    });
  },
};

document.addEventListener('DOMContentLoaded', () => window.RMApp.init());
