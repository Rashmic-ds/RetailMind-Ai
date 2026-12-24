/* RetailMind AI — Conversational Natural-Language to SQL Assistant */
window.RMPages = window.RMPages || {};

window.RMPages.assistant = {
  chartCounter: 0,

  async render(container) {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title"><i data-lucide="sparkles" style="color:var(--purple)"></i> RetailMind AI Assistant</h1>
          <p class="page-subtitle">Ask retail questions in plain English — converts to validated, read-only SQL against live data.</p>
        </div>
        <button class="btn btn-ghost btn-sm" id="ai-clear-btn"><i data-lucide="trash-2"></i> Clear History</button>
      </div>
      <div id="ai-status-slot" class="mb-16"></div>
      <div class="ai-shell">
        <div class="card ai-chat-card">
          <div class="ai-messages" id="ai-messages"></div>
          <form class="ai-input-bar" id="ai-form">
            <input class="input" id="ai-input" style="flex:1;height:44px;border-radius:12px" placeholder="Ask e.g. 'Which store performed best this month?' or 'Show products likely to stock out'..." autocomplete="off" />
            <button type="submit" class="btn btn-primary" style="height:44px;padding:0 20px" id="ai-send-btn"><i data-lucide="send"></i> Ask AI</button>
          </form>
        </div>
        <div class="card" style="height:fit-content">
          <div class="card-title mb-12"><i data-lucide="lightbulb" style="color:var(--amber)"></i> Suggested Questions</div>
          <div id="ai-suggestions"></div>
          <div class="mt-16 pt-12" style="border-top:1px solid var(--border);padding-top:12px">
            <div class="text-xs fw-700 text-muted mb-12" style="text-transform:uppercase">Security Guardrails</div>
            <div class="text-xs text-muted" style="line-height:1.6">
              ✓ Read-only SELECT/WITH allowlist<br/>
              ✓ Blocks DDL/DML & comments<br/>
              ✓ Query timeout & 200-row cap<br/>
              ✓ Restricts auth & audit tables
            </div>
          </div>
        </div>
      </div>`;
    RMUI.icons();

    const meta = await RMApi.get('/api/assistant/meta');
    const slot = document.getElementById('ai-status-slot');
    if (meta.gemini_configured) {
      slot.innerHTML = `<div class="notice-banner success"><i data-lucide="check-circle-2"></i><span><strong>Google Gemini Active (${RMUI.esc(meta.gemini_model)})</strong> — Natural-language questions are translated live into read-only SQL.</span></div>`;
    } else {
      slot.innerHTML = `<div class="notice-banner"><i data-lucide="info"></i><span><strong>Local Semantic NL-to-SQL Fallback Active:</strong> <code>GEMINI_API_KEY</code> is not set in <code>.env</code>. Queries still run against the <strong>real live database</strong> with validated SQL — add your Gemini key anytime to enable live LLM SQL generation.</span></div>`;
    }
    RMUI.icons();

    document.getElementById('ai-suggestions').innerHTML = meta.suggested_questions.map(q =>
      `<button class="prompt-chip" data-q="${RMUI.esc(q)}">${RMUI.esc(q)}</button>`
    ).join('');
    document.querySelectorAll('.prompt-chip').forEach(btn => {
      btn.onclick = () => this.askQuestion(btn.dataset.q);
    });

    const msgs = document.getElementById('ai-messages');
    this.appendWelcome(msgs);
    if (meta.history && meta.history.length) {
      const recent = meta.history.slice(0, 3).reverse();
      recent.forEach(h => {
        this.appendUser(msgs, h.question);
        this.appendBotMetaOnly(msgs, h);
      });
    }

    document.getElementById('ai-form').onsubmit = (e) => {
      e.preventDefault();
      const inp = document.getElementById('ai-input');
      const q = inp.value.trim();
      if (!q) return;
      inp.value = '';
      this.askQuestion(q);
    };

    document.getElementById('ai-clear-btn').onclick = async () => {
      await RMApi.del('/api/assistant/history');
      msgs.innerHTML = '';
      this.appendWelcome(msgs);
      RMUI.toast('Conversation history cleared.', 'info');
    };
  },

  appendWelcome(msgs) {
    msgs.innerHTML += `
      <div class="ai-msg bot">
        ${RMLogo.aiAvatar(38)}
        <div class="ai-bubble">
          <div class="fw-700" style="margin-bottom:4px">Hello! I am RetailMind AI.</div>
          <div class="text-sm text-muted">Ask me anything about revenue, products, inventory stockouts, customer churn, stores, returns, or bundles. I will generate validated SQL, execute it read-only on your database, and visualize the results automatically.</div>
        </div>
      </div>`;
  },

  appendUser(msgs, text) {
    msgs.innerHTML += `<div class="ai-msg user"><div class="ai-bubble">${RMUI.esc(text)}</div></div>`;
    msgs.scrollTop = msgs.scrollHeight;
  },

  appendBotMetaOnly(msgs, h) {
    msgs.innerHTML += `
      <div class="ai-msg bot">
        ${RMLogo.aiAvatar(34)}
        <div class="ai-bubble">
          <div class="flex-between mb-12" style="margin-bottom:6px">
            ${RMUI.badge(h.engine_mode, h.engine_mode.startsWith('gemini:') ? 'emerald' : 'purple')}
            <span class="text-xs text-muted">${h.row_count} rows • ${h.execution_ms}ms</span>
          </div>
          <div class="text-sm">${RMUI.esc(h.explanation || '')}</div>
          ${h.generated_sql ? `<div class="ai-sql-box">${RMUI.esc(h.generated_sql)}</div>` : ''}
        </div>
      </div>`;
  },

  async askQuestion(question) {
    const msgs = document.getElementById('ai-messages');
    const sendBtn = document.getElementById('ai-send-btn');
    this.appendUser(msgs, question);
    const thinkId = `think-${Date.now()}`;
    msgs.innerHTML += `
      <div class="ai-msg bot" id="${thinkId}">
        ${RMLogo.aiAvatar(34)}
        <div class="ai-bubble"><div class="ai-thinking"><span></span><span></span><span></span></div><span class="text-xs text-muted" style="margin-left:8px">Generating validated SQL & querying database...</span></div>
      </div>`;
    msgs.scrollTop = msgs.scrollHeight;
    sendBtn.disabled = true;

    try {
      const res = await RMApi.post('/api/assistant/ask', { question });
      document.getElementById(thinkId)?.remove();

      const chartId = `ai-chart-${++this.chartCounter}`;
      const showChart = res.rows.length > 1 && res.columns.length >= 2 && res.chart_type !== 'table';
      const formattedExpl = RMUI.esc(res.explanation).replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/`(.*?)`/g, '<code>$1</code>');

      const tableHtml = res.rows.length ? `
        <div class="table-wrap mt-12" style="max-height:240px;overflow:auto">
          <table class="data-table" style="min-width:420px">
            <thead><tr>${res.columns.map(c => `<th>${RMUI.esc(c)}</th>`).join('')}</tr></thead>
            <tbody>
              ${res.rows.slice(0, 20).map(r => `<tr>${res.columns.map(c => `<td>${typeof r[c] === 'number' ? r[c].toLocaleString('en-IN', { maximumFractionDigits: 2 }) : RMUI.esc(r[c])}</td>`).join('')}</tr>`).join('')}
            </tbody>
          </table>
        </div>` : '';

      const wrap = document.createElement('div');
      wrap.className = 'ai-msg bot';
      wrap.innerHTML = `
        ${RMLogo.aiAvatar(34)}
        <div class="ai-bubble">
          <div class="flex-between mb-12" style="margin-bottom:6px">
            ${RMUI.badge(res.gemini_active ? `Gemini Live` : `Local Semantic Fallback`, res.gemini_active ? 'emerald' : 'purple')}
            <span class="text-xs text-muted">${res.row_count} rows • ${res.execution_ms}ms</span>
          </div>
          <div class="text-sm">${formattedExpl}</div>
          <div class="ai-sql-box">${RMUI.esc(res.sql)}</div>
          ${showChart ? `<div class="chart-box short mt-12"><canvas id="${chartId}"></canvas></div>` : ''}
          ${tableHtml}
        </div>`;
      msgs.appendChild(wrap);
      msgs.scrollTop = msgs.scrollHeight;

      if (showChart) {
        const labelCol = res.columns[0];
        const numCol = res.columns.slice(1).find(c => typeof res.rows[0][c] === 'number');
        if (numCol) {
          RMCharts.mount(chartId, {
            type: res.chart_type === 'doughnut' ? 'doughnut' : res.chart_type === 'line' ? 'line' : 'bar',
            data: {
              labels: res.rows.slice(0, 14).map(r => String(r[labelCol]).slice(0, 18)),
              datasets: [{
                label: numCol,
                data: res.rows.slice(0, 14).map(r => r[numCol]),
                backgroundColor: res.chart_type === 'line' ? 'rgba(99,102,241,0.18)' : RMCharts.palette,
                borderColor: '#6366F1',
                borderWidth: 2,
                fill: res.chart_type === 'line',
                borderRadius: 6,
                tension: 0.35,
              }],
            },
          });
        }
      }
    } catch (ex) {
      document.getElementById(thinkId)?.remove();
      msgs.innerHTML += `<div class="ai-msg bot">${RMLogo.aiAvatar(34)}<div class="ai-bubble" style="border-color:var(--rose);color:var(--coral)">${RMUI.esc(ex.message)}</div></div>`;
    } finally {
      sendBtn.disabled = false;
    }
  },
};
