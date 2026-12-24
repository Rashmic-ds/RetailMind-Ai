/* RetailMind AI — Premium Dual-Column Login, Registration & Forgot Password Page */
window.RMPages = window.RMPages || {};

window.RMPages.login = {
  mode: 'login',

  render(container) {
    this.mode = 'login';
    container.innerHTML = `
    <div class="login-page">
      <section class="login-hero">
        <div class="login-hero-grid"></div>
        <div class="flex-center" style="position:relative;z-index:2;gap:12px">
          ${RMLogo.mark(46, 'lh')}
          <div>
            <div style="font-family:var(--font-display);font-size:21px;font-weight:800;color:#fff">RetailMind <span class="brand-ai-pill">AI</span></div>
            <div style="font-size:11px;color:#94A3B8;letter-spacing:0.12em;text-transform:uppercase;font-weight:600">Enterprise Retail Intelligence</div>
          </div>
        </div>

        <div class="login-hero-content">
          <div class="badge badge-cyan" style="background:rgba(6,182,212,0.18);color:#67E8F9;border:1px solid rgba(34,211,238,0.3)">
            <i data-lucide="sparkles" style="width:12px;height:12px"></i> Think Smarter. Predict Better. Retail Smarter.
          </div>
          <h1>Autonomous AI for <span class="grad-text">Next-Gen Retail</span> Decisions.</h1>
          <p style="color:#CBD5E1;margin-top:14px;font-size:14.5px;line-height:1.65">
            Unify PostgreSQL analytics, XGBoost demand forecasting, K-Means customer intelligence,
            Isolation Forest risk detection, and a Gemini-ready NL-to-SQL assistant in one platform.
          </p>
          ${RMLogo.heroIllustration()}
          <div class="login-stats">
            <div class="login-stat"><strong class="grad-text">100K+</strong><span>Transactions Analyzed</span></div>
            <div class="login-stat"><strong class="grad-text">20,000</strong><span>Segmented Customers</span></div>
            <div class="login-stat"><strong class="grad-text">5 ML</strong><span>Active AI Pipelines</span></div>
          </div>
        </div>

        <div style="position:relative;z-index:2;font-size:12px;color:#64748B">
          © 2026 RetailMind AI — Final-Year BTech CS Major Project
        </div>
      </section>

      <section class="login-panel">
        <div class="login-card" id="login-card-box"></div>
      </section>
    </div>`;
    this.renderForm();
    RMUI.icons();
  },

  renderForm() {
    const box = document.getElementById('login-card-box');
    if (!box) return;

    if (this.mode === 'login') {
      box.innerHTML = `
      <div class="flex-center mb-16" style="gap:10px">
        ${RMLogo.mark(38, 'lc')}
        <div>
          <h2 style="font-size:21px;font-weight:800;color:#fff">Welcome back</h2>
          <p style="font-size:12.5px;color:#94A3B8">Sign in to your RetailMind AI command center</p>
        </div>
      </div>
      <form id="rm-login-form">
        <div class="login-field">
          <label>Work Email</label>
          <input class="login-input" type="email" id="login-email" value="admin@retailmind.ai" placeholder="you@retailmind.ai" required style="padding-right:14px" />
        </div>
        <div class="login-field">
          <label>Password</label>
          <div class="login-input-wrap">
            <input class="login-input" type="password" id="login-password" value="Admin@123" placeholder="Enter password" required />
            <button type="button" class="pw-toggle" id="toggle-pw-btn" title="Show/hide password"><i data-lucide="eye"></i></button>
          </div>
        </div>
        <div class="flex-between mb-16" style="font-size:12.5px;color:#94A3B8">
          <label class="flex-center" style="cursor:pointer;gap:6px"><input type="checkbox" id="login-remember" checked /> Remember me</label>
          <button type="button" id="goto-forgot" style="background:none;border:none;color:#818CF8;font-weight:600">Forgot password?</button>
        </div>
        <div id="login-error" class="hidden" style="color:#FB7185;font-size:12.5px;margin-bottom:12px;background:rgba(225,29,72,0.12);padding:9px 12px;border-radius:9px;border:1px solid rgba(225,29,72,0.3)"></div>
        <button type="submit" class="btn btn-primary" style="width:100%;height:44px;font-size:14px" id="login-submit-btn">
          <i data-lucide="shield-check"></i> Sign In to Dashboard
        </button>
      </form>
      <div class="demo-creds">
        <strong style="color:#A5B4FC">Demo Accounts (bcrypt authenticated):</strong><br/>
        Admin: <code>admin@retailmind.ai</code> / <code>Admin@123</code><br/>
        Manager: <code>manager@retailmind.ai</code> / <code>Manager@123</code><br/>
        Analyst: <code>analyst@retailmind.ai</code> / <code>Analyst@123</code>
      </div>
      <div style="text-align:center;margin-top:16px;font-size:12.5px;color:#94A3B8">
        New team member? <button type="button" id="goto-register" style="background:none;border:none;color:#22D3EE;font-weight:700">Create account</button>
      </div>`;

      document.getElementById('toggle-pw-btn').onclick = () => {
        const inp = document.getElementById('login-password');
        inp.type = inp.type === 'password' ? 'text' : 'password';
      };
      document.getElementById('goto-register').onclick = () => { this.mode = 'register'; this.renderForm(); };
      document.getElementById('goto-forgot').onclick = () => { this.mode = 'forgot'; this.renderForm(); };
      document.getElementById('rm-login-form').onsubmit = async (e) => {
        e.preventDefault();
        const err = document.getElementById('login-error');
        const btn = document.getElementById('login-submit-btn');
        err.classList.add('hidden');
        btn.disabled = true;
        btn.innerHTML = `<span class="spinner"></span> Authenticating...`;
        try {
          const res = await RMApi.post('/api/auth/login', {
            email: document.getElementById('login-email').value,
            password: document.getElementById('login-password').value,
          });
          RMApi.setToken(res.token, document.getElementById('login-remember').checked);
          RMApi.setUser(res.user);
          RMUI.toast(`Welcome back, ${res.user.full_name}!`, 'success');
          RMApp.enterApp(res.user);
        } catch (ex) {
          err.textContent = ex.message;
          err.classList.remove('hidden');
          btn.disabled = false;
          btn.innerHTML = `<i data-lucide="shield-check"></i> Sign In to Dashboard`;
          RMUI.icons();
        }
      };
    } else if (this.mode === 'register') {
      box.innerHTML = `
      <h2 style="font-size:21px;font-weight:800;color:#fff;margin-bottom:4px">Create your account</h2>
      <p style="font-size:12.5px;color:#94A3B8;margin-bottom:18px">Join RetailMind AI as a Retail Intelligence Analyst</p>
      <form id="rm-reg-form">
        <div class="login-field"><label>Full Name</label><input class="login-input" id="reg-name" placeholder="Ananya Verma" required style="padding-right:14px" /></div>
        <div class="login-field"><label>Work Email</label><input class="login-input" type="email" id="reg-email" placeholder="ananya@company.com" required style="padding-right:14px" /></div>
        <div class="login-field"><label>Department</label><input class="login-input" id="reg-dept" value="Retail Analytics" style="padding-right:14px" /></div>
        <div class="login-field"><label>Password (min 6 chars)</label><input class="login-input" type="password" id="reg-pw" required style="padding-right:14px" /></div>
        <div id="reg-error" class="hidden" style="color:#FB7185;font-size:12.5px;margin-bottom:12px"></div>
        <button type="submit" class="btn btn-primary" style="width:100%;height:44px">Create Account</button>
      </form>
      <div style="text-align:center;margin-top:16px;font-size:12.5px;color:#94A3B8">
        Already registered? <button type="button" id="goto-login" style="background:none;border:none;color:#818CF8;font-weight:700">Back to Sign In</button>
      </div>`;
      document.getElementById('goto-login').onclick = () => { this.mode = 'login'; this.renderForm(); };
      document.getElementById('rm-reg-form').onsubmit = async (e) => {
        e.preventDefault();
        try {
          const res = await RMApi.post('/api/auth/register', {
            full_name: document.getElementById('reg-name').value,
            email: document.getElementById('reg-email').value,
            department: document.getElementById('reg-dept').value,
            password: document.getElementById('reg-pw').value,
          });
          RMApi.setToken(res.token, true);
          RMApi.setUser(res.user);
          RMUI.toast('Account created successfully!', 'success');
          RMApp.enterApp(res.user);
        } catch (ex) {
          const err = document.getElementById('reg-error');
          err.textContent = ex.message;
          err.classList.remove('hidden');
        }
      };
    } else {
      box.innerHTML = `
      <h2 style="font-size:21px;font-weight:800;color:#fff;margin-bottom:4px">Reset Password</h2>
      <p style="font-size:12.5px;color:#94A3B8;margin-bottom:18px">Enter your registered email to receive password reset instructions.</p>
      <form id="rm-forgot-form">
        <div class="login-field"><label>Email Address</label><input class="login-input" type="email" id="fg-email" required placeholder="admin@retailmind.ai" style="padding-right:14px" /></div>
        <div id="fg-msg" class="hidden" style="color:#34D399;font-size:12.5px;margin-bottom:12px;background:rgba(16,185,129,0.12);padding:10px;border-radius:10px"></div>
        <button type="submit" class="btn btn-primary" style="width:100%;height:44px">Send Reset Link</button>
      </form>
      <div style="text-align:center;margin-top:16px;font-size:12.5px;color:#94A3B8">
        <button type="button" id="goto-login" style="background:none;border:none;color:#818CF8;font-weight:700">← Back to Sign In</button>
      </div>`;
      document.getElementById('goto-login').onclick = () => { this.mode = 'login'; this.renderForm(); };
      document.getElementById('rm-forgot-form').onsubmit = async (e) => {
        e.preventDefault();
        const res = await RMApi.post('/api/auth/forgot-password', { email: document.getElementById('fg-email').value });
        const msg = document.getElementById('fg-msg');
        msg.textContent = res.message;
        msg.classList.remove('hidden');
      };
    }
    RMUI.icons();
  }
};
