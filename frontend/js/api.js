/* RetailMind AI — API Client, Auth Token Store & Theme Persistence */
window.RMApi = {
  getToken() { return localStorage.getItem('rm_token') || sessionStorage.getItem('rm_token'); },
  setToken(token, remember = true) {
    localStorage.removeItem('rm_token');
    sessionStorage.removeItem('rm_token');
    if (remember) localStorage.setItem('rm_token', token);
    else sessionStorage.setItem('rm_token', token);
  },
  clearToken() {
    localStorage.removeItem('rm_token');
    sessionStorage.removeItem('rm_token');
    localStorage.removeItem('rm_user');
  },
  getUser() {
    try { return JSON.parse(localStorage.getItem('rm_user') || 'null'); }
    catch { return null; }
  },
  setUser(u) { localStorage.setItem('rm_user', JSON.stringify(u)); },

  async request(path, opts = {}) {
    const token = this.getToken();
    const headers = Object.assign({ 'Content-Type': 'application/json' }, opts.headers || {});
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const res = await fetch(path, Object.assign({}, opts, { headers }));
    let data = null;
    const ct = res.headers.get('content-type') || '';
    if (ct.includes('application/json')) {
      data = await res.json();
    } else if (res.ok) {
      return res;
    } else {
      data = { error: `HTTP ${res.status}` };
    }
    if (!res.ok) {
      if (res.status === 401 && !path.includes('/api/auth/login')) {
        this.clearToken();
        if (window.RMApp?.showLogin) window.RMApp.showLogin();
      }
      throw new Error((data && data.error) || `Request failed (${res.status})`);
    }
    return data;
  },

  get(path) { return this.request(path, { method: 'GET' }); },
  post(path, body) { return this.request(path, { method: 'POST', body: JSON.stringify(body || {}) }); },
  del(path) { return this.request(path, { method: 'DELETE' }); },
};
