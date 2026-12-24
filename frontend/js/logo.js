/* RetailMind AI — Reusable Original SVG Logo & Neural Avatar Helpers */
window.RMLogo = {
  mark(size = 40, uid = 'lm') {
    return `
    <svg width="${size}" height="${size}" class="brand-logo-svg" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="${uid}G" x1="6" y1="54" x2="58" y2="10" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#6366F1"/>
          <stop offset="48%" stop-color="#8B5CF6"/>
          <stop offset="82%" stop-color="#06B6D4"/>
          <stop offset="100%" stop-color="#10B981"/>
        </linearGradient>
        <linearGradient id="${uid}S" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#0F172A"/>
          <stop offset="100%" stop-color="#1E1B4B"/>
        </linearGradient>
      </defs>
      <rect x="2" y="2" width="60" height="60" rx="16" fill="url(#${uid}S)" stroke="url(#${uid}G)" stroke-width="2.2"/>
      <path d="M13 27h38l-4.6 21.2a4.2 4.2 0 0 1-4.1 3.3H21.7a4.2 4.2 0 0 1-4.1-3.3L13 27Z" fill="url(#${uid}G)" fill-opacity="0.18" stroke="url(#${uid}G)" stroke-width="2.5" stroke-linejoin="round"/>
      <path d="M21 27l6-11M41 27l-3.6-6.8" stroke="url(#${uid}G)" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M22 39l8.5-7 7 5.5L49 18" stroke="#38BDF8" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M42.2 17.6H49.4V24.8" stroke="#34D399" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M22 39l4 6.5 11.5-8M30.5 32l-4.5 13.5" stroke="#A78BFA" stroke-width="1.3" stroke-opacity="0.8"/>
      <circle cx="22" cy="39" r="3" fill="#A78BFA" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="30.5" cy="32" r="3" fill="#38BDF8" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="37.5" cy="37.5" r="3" fill="#2DD4BF" stroke="#0F172A" stroke-width="1.2"/>
      <circle cx="26" cy="45.5" r="2.3" fill="#818CF8"/>
    </svg>`;
  },

  aiAvatar(size = 36) {
    return `
    <div style="width:${size}px;height:${size}px;border-radius:12px;background:linear-gradient(135deg,#6366F1,#8B5CF6,#06B6D4);display:flex;align-items:center;justify-content:center;flex-shrink:0;box-shadow:0 4px 14px rgba(99,102,241,0.35);">
      <svg width="${size * 0.62}" height="${size * 0.62}" viewBox="0 0 28 28" fill="none">
        <circle cx="14" cy="14" r="3.5" fill="#fff"/>
        <circle cx="5" cy="7" r="2.3" fill="#E0E7FF"/>
        <circle cx="23" cy="7" r="2.3" fill="#67E8F9"/>
        <circle cx="5" cy="21" r="2.3" fill="#67E8F9"/>
        <circle cx="23" cy="21" r="2.3" fill="#6EE7B7"/>
        <path d="M7 8.5L11.5 12M21 8.5L16.5 12M7 19.5L11.5 16M21 19.5L16.5 16" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/>
      </svg>
    </div>`;
  },

  heroIllustration() {
    return `
    <svg viewBox="0 0 520 260" fill="none" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:490px;margin-top:26px;filter:drop-shadow(0 18px 40px rgba(0,0,0,0.45));">
      <defs>
        <linearGradient id="hCard" x1="0" y1="0" x2="520" y2="260" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#1E1B4B" stop-opacity="0.88"/>
          <stop offset="100%" stop-color="#0F172A" stop-opacity="0.92"/>
        </linearGradient>
        <linearGradient id="hLine" x1="40" y1="180" x2="460" y2="60" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#818CF8"/>
          <stop offset="50%" stop-color="#22D3EE"/>
          <stop offset="100%" stop-color="#34D399"/>
        </linearGradient>
        <linearGradient id="hArea" x1="0" y1="70" x2="0" y2="215" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.35"/>
          <stop offset="100%" stop-color="#22D3EE" stop-opacity="0.0"/>
        </linearGradient>
      </defs>
      <rect x="8" y="8" width="504" height="244" rx="22" fill="url(#hCard)" stroke="rgba(129,140,248,0.35)" stroke-width="1.5"/>
      <circle cx="38" cy="34" r="5" fill="#FB7185"/>
      <circle cx="56" cy="34" r="5" fill="#FBBF24"/>
      <circle cx="74" cy="34" r="5" fill="#34D399"/>
      <rect x="98" y="27" width="160" height="14" rx="7" fill="rgba(255,255,255,0.09)"/>
      <rect x="34" y="66" width="120" height="58" rx="12" fill="rgba(99,102,241,0.22)" stroke="rgba(129,140,248,0.35)"/>
      <rect x="168" y="66" width="120" height="58" rx="12" fill="rgba(6,182,212,0.18)" stroke="rgba(34,211,238,0.35)"/>
      <rect x="302" y="66" width="184" height="58" rx="12" fill="rgba(16,185,129,0.16)" stroke="rgba(52,211,153,0.35)"/>
      <text x="48" y="87" fill="#A5B4FC" font-size="10" font-family="Inter,sans-serif" font-weight="600">DEMAND ACCURACY</text>
      <text x="48" y="111" fill="#FFFFFF" font-size="20" font-family="Plus Jakarta Sans,sans-serif" font-weight="800">XGBoost AI</text>
      <text x="182" y="87" fill="#67E8F9" font-size="10" font-family="Inter,sans-serif" font-weight="600">CHURN ROC-AUC</text>
      <text x="182" y="111" fill="#FFFFFF" font-size="20" font-family="Plus Jakarta Sans,sans-serif" font-weight="800">0.99 Live</text>
      <text x="316" y="87" fill="#6EE7B7" font-size="10" font-family="Inter,sans-serif" font-weight="600">DECISION LOOP</text>
      <text x="316" y="111" fill="#FFFFFF" font-size="16" font-family="Plus Jakarta Sans,sans-serif" font-weight="700">Detect → Evaluate</text>
      <path d="M40 212 L95 190 L150 198 L215 162 L275 174 L340 142 L405 152 L472 134 L472 222 L40 222 Z" fill="url(#hArea)"/>
      <path d="M40 212 L95 190 L150 198 L215 162 L275 174 L340 142 L405 152 L472 134" stroke="url(#hLine)" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="215" cy="162" r="5" fill="#22D3EE" stroke="#0F172A" stroke-width="2"/>
      <circle cx="340" cy="142" r="5" fill="#34D399" stroke="#0F172A" stroke-width="2"/>
      <circle cx="472" cy="134" r="6" fill="#34D399" stroke="#FFFFFF" stroke-width="2"/>
    </svg>`;
  }
};
