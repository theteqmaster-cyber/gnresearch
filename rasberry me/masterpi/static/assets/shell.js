/* ============================================================================
   Master Pi v4 — Shared Navigation Shell (Collapsed by Default) & Heartbeat
   ============================================================================ */
window.MasterPi = (function () {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, m => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[m]));

  function fmtTime(sec) {
    sec = Math.max(0, Math.floor(Number(sec) || 0));
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${String(s).padStart(2, '0')}`;
  }

  function fmtSize(b) {
    if (!b) return '0 B';
    if (b >= 1048576) return (b / 1048576).toFixed(1) + ' MB';
    return Math.max(1, Math.round(b / 1024)) + ' KB';
  }

  let toastTimer = null;
  function toast(msg) {
    const el = document.getElementById('mpToast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
  }

  async function postJson(url, body = {}) {
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-MasterPi-Action': '1' },
      body: JSON.stringify(body),
    });
    return await r.json();
  }

  function renderMd(md) {
    if (!md) return '';
    // Protect fenced code blocks before inline formatting so *, `, and \n inside code are never mangled
    const codeBlocks = [];
    let h = esc(md).replace(/```([a-zA-Z0-9_-]*)\n?([\s\S]*?)```/g, (_, _lang, c) => {
      const idx = codeBlocks.length;
      codeBlocks.push(`<pre><code>${c.trim()}</code></pre>`);
      return `\u0000CODEBLOCK${idx}\u0000`;
    });
    const inlineCodes = [];
    h = h.replace(/`([^`\n]+)`/g, (_, c) => {
      const idx = inlineCodes.length;
      inlineCodes.push(`<code>${c}</code>`);
      return `\u0000INLINECODE${idx}\u0000`;
    });
    h = h.replace(/^### (.*)$/gm, '<h3>$1</h3>');
    h = h.replace(/^## (.*)$/gm, '<h2>$1</h2>');
    h = h.replace(/^# (.*)$/gm, '<h1>$1</h1>');
    h = h.replace(/^&gt; (.*)$/gm, '<blockquote>$1</blockquote>');
    h = h.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    h = h.replace(/\*([^*\n]+)\*/g, '<em>$1</em>');
    h = h.replace(/\[Source:\s*([^\]]+)\]/g, '<span class="cite-pill">📄 $1</span>');
    h = h.replace(/^\s*[-•*] (.*)$/gm, '<li>$1</li>');
    h = h.replace(/(<li>.*<\/li>\n?)+/g, m => `<ul>${m}</ul>`);
    h = h.replace(/\n{2,}/g, '</p><p>').replace(/\n/g, '<br/>');
    h = h.replace(/\u0000INLINECODE(\d+)\u0000/g, (_, i) => inlineCodes[Number(i)] || '');
    h = h.replace(/\u0000CODEBLOCK(\d+)\u0000/g, (_, i) => codeBlocks[Number(i)] || '');
    return `<p>${h}</p>`;
  }

  // Offline QR SVG Generator (Version 3-L, up to 53 bytes)
  function makeQrSvg(text, sizePx = 148) {
    const bytes = Array.from(new TextEncoder().encode(String(text || '')));
    if (!bytes.length || bytes.length > 53) {
      return `<div style="font-size:11px;color:#334155;text-align:center;padding:8px;line-height:1.35">URL exceeds v3 QR limit (${bytes.length}B). Tap Copy or Download.</div>`;
    }
    const size = 29, dataLen = 55, ecLen = 15, bits = [];
    const push = (v, n) => { for (let i = n - 1; i >= 0; i--) bits.push((v >> i) & 1); };
    push(4, 4); push(bytes.length, 8); bytes.forEach(b => push(b, 8));
    push(0, Math.min(4, dataLen * 8 - bits.length));
    while (bits.length % 8) bits.push(0);
    const cw = [];
    for (let i = 0; i < bits.length; i += 8) {
      let v = 0; for (let j = 0; j < 8; j++) v = (v << 1) | bits[i + j]; cw.push(v);
    }
    for (let p = 0; cw.length < dataLen; p++) cw.push((p & 1) ? 0x11 : 0xec);
    const exp = new Uint8Array(512), log = new Uint8Array(256);
    for (let i = 0, x = 1; i < 255; i++) { exp[i] = x; log[x] = i; x <<= 1; if (x & 0x100) x ^= 0x11d; }
    for (let i = 255; i < 512; i++) exp[i] = exp[i - 255];
    const mul = (a, b) => (a && b) ? exp[log[a] + log[b]] : 0;
    let gen = [1];
    for (let i = 0; i < ecLen; i++) {
      const nxt = new Array(gen.length + 1).fill(0);
      for (let j = 0; j < gen.length; j++) { nxt[j] ^= gen[j]; nxt[j + 1] ^= mul(gen[j], exp[i]); }
      gen = nxt;
    }
    const ec = new Array(ecLen).fill(0);
    for (const d of cw) { const f = d ^ ec.shift(); ec.push(0); for (let i = 0; i < ecLen; i++) ec[i] ^= mul(gen[i + 1], f); }
    const all = cw.concat(ec);
    const mod = Array.from({ length: size }, () => new Array(size).fill(-1));
    const fn = Array.from({ length: size }, () => new Array(size).fill(false));
    const setFn = (r, c, v) => { if (r >= 0 && r < size && c >= 0 && c < size) { mod[r][c] = v ? 1 : 0; fn[r][c] = true; } };
    const finder = (r0, c0) => {
      for (let r = -1; r <= 7; r++) for (let c = -1; c <= 7; c++)
        setFn(r0 + r, c0 + c, r >= 0 && r <= 6 && c >= 0 && c <= 6 && (r === 0 || r === 6 || c === 0 || c === 6 || (r >= 2 && r <= 4 && c >= 2 && c <= 4)));
    };
    finder(0, 0); finder(0, size - 7); finder(size - 7, 0);
    for (let r = -2; r <= 2; r++) for (let c = -2; c <= 2; c++) setFn(22 + r, 22 + c, Math.max(Math.abs(r), Math.abs(c)) !== 1);
    for (let i = 8; i < size - 8; i++) { setFn(6, i, i % 2 === 0); setFn(i, 6, i % 2 === 0); }
    setFn(size - 8, 8, true);
    const fmt = 0x77c4;
    for (let i = 0; i <= 5; i++) setFn(8, i, (fmt >> (14 - i)) & 1);
    setFn(8, 7, (fmt >> 8) & 1); setFn(8, 8, (fmt >> 7) & 1); setFn(7, 8, (fmt >> 6) & 1);
    for (let i = 0; i <= 5; i++) setFn(5 - i, 8, (fmt >> (5 - i)) & 1);
    for (let i = 0; i <= 7; i++) setFn(8, size - 1 - i, (fmt >> i) & 1);
    for (let i = 0; i <= 6; i++) setFn(size - 7 + i, 8, (fmt >> (14 - i)) & 1);
    let bi = 0, up = true;
    for (let col = size - 1; col > 0; col -= 2) {
      if (col === 6) col--;
      for (let step = 0; step < size; step++) {
        const r = up ? (size - 1 - step) : step;
        for (let dx = 0; dx < 2; dx++) {
          const c = col - dx;
          if (!fn[r][c]) {
            const bit = bi < all.length * 8 ? ((all[bi >> 3] >> (7 - (bi & 7))) & 1) : 0; bi++;
            mod[r][c] = ((r + c) % 2 === 0) ? (bit ^ 1) : bit;
          }
        }
      }
      up = !up;
    }
    let paths = '';
    for (let r = 0; r < size; r++) for (let c = 0; c < size; c++) if (mod[r][c] === 1) paths += `M${c+2},${r+2}h1v1h-1z`;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size+4} ${size+4}" width="${sizePx}" height="${sizePx}" shape-rendering="crispEdges"><rect width="${size+4}" height="${size+4}" fill="#fff" rx="2"/><path d="${paths}" fill="#090d16"/></svg>`;
  }

  const NAV_ITEMS = [
    { key: 'home', href: '/', label: 'Home', pillId: null, pillText: null, pillCls: '',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>' },
    { key: 'write', href: '/write', label: 'Wakina Write', pillId: 'sbPillWrite', pillText: '0', pillCls: 'cyan',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>' },
    { key: 'qlinker', href: '/qlinker', label: 'iLearn QLinker', pillId: 'sbPillQlinker', pillText: 'RO', pillCls: 'cyan',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>' },
    { key: 'mread', href: '/mread', label: "Cannai's mRead", pillId: 'sbPillMread', pillText: 'AI', pillCls: 'purple',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a7 7 0 0 0-7 7c0 2.5 1.3 4.7 3.3 6l.7 3h6l.7-3c2-1.3 3.3-3.5 3.3-6a7 7 0 0 0-7-7z"/><path d="M9 22h6"/></svg>' },
    { key: 'music', href: '/music', label: 'Music', pillId: 'sbPillMusic', pillText: 'BT', pillCls: 'indigo',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>' },
    { key: 'voice', href: '/voice', label: 'Wakina Voice', pillId: 'sbPillVoice', pillText: 'MIC', pillCls: 'rose',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>' },
    { key: 'pi-library', href: '/pi-library', label: 'Wakina Library', pillId: 'sbPillPiLib', pillText: '0', pillCls: 'emerald',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>' },
    { key: 'camera', href: '/camera', label: 'Camera', pillId: 'sbPillCam', pillText: 'IMX', pillCls: '',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>' },
    { key: 'system', href: '/system', label: 'Wakina & QR', pillId: 'sbPillTemp', pillText: '--°', pillCls: '',
      ico: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>' },
  ];

  let statusCallbacks = [];
  let lastStatus = null;
  let npAnchorPos = 0, npAnchorDur = 0, npAnchorWall = 0, npPlaying = false, npBuffering = false;
  let lastNpArtId = '';

  async function musicCmd(cmd) {
    await postJson('/api/music/control', { cmd });
    await pollStatus();
  }

  function renderShell(activeKey, pageTitle) {
    if (!document.querySelector('link[rel="icon"]')) {
      const fav = document.createElement('link');
      fav.rel = 'icon'; fav.type = 'image/svg+xml'; fav.href = '/assets/wakina-logo.svg';
      document.head.appendChild(fav);
    }
    const showSidebarNp = activeKey !== 'music';
    const sidebarHtml = `
      <aside id="mpSidebar" class="sidebar collapsed" aria-label="Wakina Navigation">
        <div class="sb-header">
          <a href="/" class="brand-link" title="Wakina Dashboard">
            <div class="brand-icon" style="background:rgba(15,23,42,0.92);border:1px solid rgba(56,189,248,0.35)">
              <svg viewBox="0 0 120 120" width="22" height="22" fill="none">
                <defs><linearGradient id="wkSbG" x1="16" y1="20" x2="104" y2="96" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#a855f7"/></linearGradient></defs>
                <path d="M 46 21 A 18 18 0 0 1 74 21" stroke="url(#wkSbG)" stroke-width="3.2" stroke-linecap="round" opacity="0.72"/>
                <circle cx="60" cy="29" r="3.8" stroke="url(#wkSbG)" stroke-width="3"/>
                <path d="M 30 34 L 38 61 M 90 34 L 82 61" stroke="url(#wkSbG)" stroke-width="2.8" stroke-linecap="round" opacity="0.5"/>
                <path d="M 18 34 L 36 88 L 60 46 L 84 88 L 102 34" stroke="url(#wkSbG)" stroke-width="7.2" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </div>
            <div class="brand-text">
              <span class="brand-name">Wakina</span>
              <span class="brand-tag" id="sbIpTag">Wakina OS</span>
            </div>
          </a>
          <button type="button" id="sbToggleBtn" class="icon-btn" title="Expand / Collapse Sidebar (Ctrl+B)">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="3" width="18" height="18" rx="3"/><line x1="9" y1="3" x2="9" y2="21"/>
            </svg>
          </button>
        </div>

        <div class="sb-gw-wrap">
          <a href="#" id="sbGwLink" target="_blank" rel="noopener noreferrer" class="gw-card" title="Open Gateway Laptop">
            <div class="gw-ico">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/>
                <line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/>
              </svg>
            </div>
            <div class="gw-meta">
              <div class="gw-row"><span>Gateway</span><span class="dot" id="sbGwDot"></span></div>
              <span class="gw-sub" id="sbGwSub">Connecting...</span>
            </div>
            <svg class="gw-ext" viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.2">
              <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
              <polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>
            </svg>
          </a>
        </div>

        <div class="sb-section-lbl">Spaces</div>
        <nav class="sb-nav">
          ${NAV_ITEMS.map(item => `
            <a href="${item.href}" class="nav-link ${item.key === activeKey ? 'active' : ''}" title="${esc(item.label)}">
              <span class="nav-ico">${item.ico}</span>
              <span class="nav-label">${esc(item.label)}</span>
              ${item.pillId ? `<span class="nav-pill ${item.pillCls}" id="${item.pillId}">${item.pillText}</span>` : ''}
            </a>
          `).join('')}
        </nav>

        ${showSidebarNp ? `
        <div class="sb-footer">
          <div class="np-box" id="sbNpBox">
            <a href="/music" class="np-top" title="Open Music Hub">
              <div class="np-disc" id="sbNpDisc">♫</div>
              <div class="np-text">
                <span class="np-title" id="sbNpTitle">Not Playing</span>
                <span class="np-sub" id="sbNpSub">BT3401 Ready</span>
              </div>
            </a>
            <div class="np-bar-track"><div class="np-bar-fill" id="sbNpFill"></div></div>
            <div class="np-controls">
              <div class="np-btns">
                <button class="np-btn" id="sbPrev" title="Previous">⏮</button>
                <button class="np-btn play" id="sbPlay" title="Play / Pause">▶</button>
                <button class="np-btn" id="sbNext" title="Next">⏭</button>
              </div>
              <div class="np-bt-pill" id="sbBtPill"><span class="dot" id="sbBtDot"></span><span id="sbBtTxt">BT3401</span></div>
            </div>
          </div>
        </div>` : ''}
      </aside>
    `;

    const topbarHtml = `
      <header class="top-bar">
        <div class="top-left">
          <button type="button" id="mobileMenuBtn" class="icon-btn mobile-menu-btn" aria-label="Menu">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
            </svg>
          </button>
          <a href="/" class="context-pill" title="Back to Wakina Home">
            <span>Wakina</span>
            <small>• ${esc(pageTitle)}</small>
          </a>
        </div>
        <div class="top-right">
          <a href="/write" class="status-chip" title="Open Wakina Write" style="border-color:rgba(56,189,248,0.35)">
            <span>✍</span>
            <b>Write</b>
          </a>
          <a href="/voice" class="status-chip" title="Talk to Wakina Voice Assistant" style="border-color:rgba(244,63,94,0.35)">
            <span>🎙</span>
            <b id="topVoiceLbl">Voice</b>
          </a>
          <a href="/system" class="status-chip" title="Wakina & BT3401 Status">
            <span class="dot" id="topOnlineDot"></span>
            <b id="topStatusText">Online</b>
            <span id="topMetaText" style="color:var(--text-muted)">• BT3401</span>
          </a>
        </div>
      </header>
      <div class="offline-banner" id="mpOfflineBanner">
        <span>⚠️ <b>Gateway PC offline</b> — Wakina Write, 500-song Offline Music Cache, Voice AI (online), Wakina Library &amp; Camera stay active.</span>
        <div style="display:flex;gap:8px">
          <a href="/write" class="btn sm cyan">✍ Wakina Write</a>
          <a href="/music" class="btn sm primary">🎵 Offline Music</a>
          <a href="/pi-library" class="btn sm emerald">📚 Library</a>
          <button type="button" class="btn sm" id="mpRetryGwBtn">↻ Retry</button>
        </div>
      </div>
    `;

    const root = document.getElementById('appRoot');
    const isFullBleed = root.dataset.bleed === '1';
    const existingNodes = document.createDocumentFragment();
    while (root.firstChild) existingNodes.appendChild(root.firstChild);

    root.innerHTML = `
      <div class="app-shell">
        ${sidebarHtml}
        <main class="app-main">
          ${topbarHtml}
          <div class="page-body ${isFullBleed ? 'full-bleed' : ''}" id="pageBody"></div>
        </main>
      </div>
      <div class="toast" id="mpToast"></div>
    `;
    document.getElementById('pageBody').appendChild(existingNodes);

    // Collapsed by DEFAULT on desktop; expands ONLY when user explicitly requested it
    const sb = document.getElementById('mpSidebar');
    if (window.innerWidth > 820) {
      if (localStorage.getItem('mp_sb_expanded') === '1') {
        sb.classList.remove('collapsed');
      } else {
        sb.classList.add('collapsed');
      }
    } else {
      sb.classList.remove('collapsed');
    }

    document.getElementById('sbToggleBtn').onclick = () => {
      if (window.innerWidth <= 820) {
        sb.classList.toggle('mobile-open');
      } else {
        const isNowCollapsed = sb.classList.toggle('collapsed');
        localStorage.setItem('mp_sb_expanded', isNowCollapsed ? '0' : '1');
      }
    };
    document.getElementById('mobileMenuBtn').onclick = () => sb.classList.toggle('mobile-open');
    document.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        document.getElementById('sbToggleBtn').click();
      }
    });

    const pPrev = document.getElementById('sbPrev');
    const pPlay = document.getElementById('sbPlay');
    const pNext = document.getElementById('sbNext');
    if (pPrev) pPrev.onclick = () => musicCmd('prev');
    if (pPlay) pPlay.onclick = () => musicCmd('toggle');
    if (pNext) pNext.onclick = () => musicCmd('next');

    document.getElementById('mpRetryGwBtn').onclick = async () => {
      toast('Pinging Gateway...');
      await postJson('/api/gateway/refresh');
      await pollStatus();
    };
  }

  function updateSidebar(d) {
    const sys = d.system, bt = d.bt, aud = d.audio, gw = d.gateway, mus = d.music, pil = d.pi_library;
    const ipTag = document.getElementById('sbIpTag');
    if (ipTag) ipTag.textContent = sys.lan_ip;

    const gwCard = document.getElementById('sbGwLink');
    if (gwCard) {
      gwCard.href = gw.gateway_url || `http://${gw.gateway_ip}`;
      gwCard.classList.toggle('offline', !gw.online);
    }
    const gwDot = document.getElementById('sbGwDot');
    if (gwDot) gwDot.className = 'dot' + (gw.online ? '' : ' off');
    const gwSub = document.getElementById('sbGwSub');
    if (gwSub) gwSub.textContent = gw.online ? `Online • ${gw.gateway_ip}` : `Offline • ${gw.gateway_ip}`;

    const pWr = document.getElementById('sbPillWrite');
    if (pWr && d.write) pWr.textContent = String(d.write.count || 0);
    const pQl = document.getElementById('sbPillQlinker');
    if (pQl) pQl.textContent = gw.counts.ilearn ? String(gw.counts.ilearn) : 'RO';
    const pMr = document.getElementById('sbPillMread');
    if (pMr) pMr.textContent = gw.counts.mread_docs ? String(gw.counts.mread_docs) : 'AI';
    const pMu = document.getElementById('sbPillMusic');
    if (pMu) pMu.textContent = mus.play_state === 'playing' ? '▶' : (gw.counts.mspot ? String(gw.counts.mspot) : 'BT');
    const pVo = document.getElementById('sbPillVoice');
    const topVo = document.getElementById('topVoiceLbl');
    if (d.voice) {
      if (pVo) pVo.textContent = d.voice.speaking ? '🔊' : (d.voice.configured ? 'LIVE' : 'KEY');
      if (topVo) topVo.textContent = d.voice.speaking ? 'Speaking...' : 'Voice';
    }
    const pPi = document.getElementById('sbPillPiLib');
    if (pPi) pPi.textContent = String(pil.count);
    const pTmp = document.getElementById('sbPillTemp');
    if (pTmp) pTmp.textContent = `${Math.round(sys.temp_c)}°`;

    const btDot = document.getElementById('sbBtDot');
    if (btDot) btDot.className = 'dot' + (bt.connected ? '' : ' off');
    const btTxt = document.getElementById('sbBtTxt');
    if (btTxt) btTxt.textContent = bt.connected ? `${aud.active_label === 'BT3401' ? 'BT' : 'AUX'} ${bt.battery != null ? bt.battery + '%' : 'ON'}` : aud.active_label;

    const topMeta = document.getElementById('topMetaText');
    if (topMeta) topMeta.textContent = `• ${aud.active_label}${bt.connected && bt.battery != null ? ' ' + bt.battery + '%' : ''} • ${Math.round(sys.temp_c)}°C`;

    const offBan = document.getElementById('mpOfflineBanner');
    if (offBan) offBan.style.display = gw.online ? 'none' : 'flex';

    // Sidebar Now Playing
    const npTitle = document.getElementById('sbNpTitle');
    const npSub = document.getElementById('sbNpSub');
    const sbPlay = document.getElementById('sbPlay');
    const sbDisc = document.getElementById('sbNpDisc');
    npAnchorPos = Number(mus.elapsed_sec || 0);
    npAnchorDur = Number(mus.duration_sec || 0);
    npAnchorWall = performance.now();
    npPlaying = mus.play_state === 'playing';
    npBuffering = !!mus.buffering;

    if (sbPlay) sbPlay.textContent = npPlaying ? '⏸' : '▶';
    if (mus.current_track && mus.play_state !== 'stopped') {
      if (npTitle) npTitle.textContent = mus.current_track.title || mus.current_track.filename;
      if (npSub) npSub.textContent = npBuffering ? `Buffering • ${aud.active_label}` : `${npPlaying ? 'Playing' : 'Paused'} via ${aud.active_label}`;
      if (sbDisc && String(mus.current_track.id) !== lastNpArtId) {
        lastNpArtId = String(mus.current_track.id);
        sbDisc.innerHTML = `<img src="/api/music/art?id=${encodeURIComponent(lastNpArtId)}" alt="" />`;
      }
    } else {
      if (npTitle) npTitle.textContent = 'Not Playing';
      if (npSub) npSub.textContent = `${aud.active_label} Ready`;
      if (sbDisc && lastNpArtId) { lastNpArtId = ''; sbDisc.textContent = '♫'; }
      const fill = document.getElementById('sbNpFill');
      if (fill) fill.style.width = '0%';
    }
  }

  setInterval(() => {
    const fill = document.getElementById('sbNpFill');
    if (!fill || npAnchorDur <= 0) return;
    let cur = npAnchorPos;
    if (npPlaying && !npBuffering) {
      cur = Math.min(npAnchorDur, npAnchorPos + (performance.now() - npAnchorWall) / 1000.0);
    }
    fill.style.width = Math.min(100, Math.max(0, (cur / npAnchorDur) * 100)).toFixed(2) + '%';
  }, 250);

  async function pollStatus() {
    try {
      const r = await fetch('/api/status', { cache: 'no-store' });
      const d = await r.json();
      if (!d.ok) return null;
      lastStatus = d;
      updateSidebar(d);
      statusCallbacks.forEach(fn => { try { fn(d); } catch {} });
      return d;
    } catch {
      return null;
    }
  }

  function init(activeKey, pageTitle, onStatus) {
    renderShell(activeKey, pageTitle);
    if (typeof onStatus === 'function') statusCallbacks.push(onStatus);
    pollStatus();
    setInterval(pollStatus, 1600);
  }

  return {
    init,
    pollStatus,
    getStatus: () => lastStatus,
    musicCmd,
    postJson,
    esc,
    fmtTime,
    fmtSize,
    toast,
    renderMd,
    makeQrSvg,
  };
})();
