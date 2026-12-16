/**
 * wrapped.js — Interactive 11-Slide Story Deck, Audio Engine & Full Archive Explorer
 * Pure offline vanilla JS — zero external dependencies.
 */

(function () {
    const SLIDE_DURATION_MS = 11000;
    const SLIDE_THEMES = [
        { name: "INTRO",        a: "#ec4899", b: "#6366f1", c: "#38bdf8" },
        { name: "TIME",         a: "#6366f1", b: "#06b6d4", c: "#a855f7" },
        { name: "#1 SONG",      a: "#f43f5e", b: "#f59e0b", c: "#ec4899" },
        { name: "TOP 5 SONGS",  a: "#ec4899", b: "#a855f7", c: "#38bdf8" },
        { name: "TOP ARTISTS",  a: "#f59e0b", b: "#ec4899", c: "#fbbf24" },
        { name: "SOUND DNA",    a: "#10b981", b: "#6366f1", c: "#34d399" },
        { name: "RHYTHM",       a: "#38bdf8", b: "#6366f1", c: "#fbbf24" },
        { name: "4 SURFACES",   a: "#a855f7", b: "#38bdf8", c: "#ec4899" },
        { name: "AI HUNTED",    a: "#06b6d4", b: "#6366f1", c: "#34d399" },
        { name: "DEEP CUTS",    a: "#f97316", b: "#ec4899", c: "#fbbf24" },
        { name: "YOUR POSTER",  a: "#ec4899", b: "#6366f1", c: "#38bdf8" },
    ];

    let DATA = null;
    let mode = "story"; // 'story' | 'explore'
    let slideIdx = 0;
    let paused = true; // Start paused on Slide 1 until user launches or advances
    let progressMs = 0;
    let tickTimer = null;
    let lastTickTs = 0;
    let posterTheme = "neon";
    let soundEnabled = false;
    let currentTrack = null;

    // DOM refs
    const loadingScreen = document.getElementById("loadingScreen");
    const storyShell = document.getElementById("storyShell");
    const exploreShell = document.getElementById("exploreShell");
    const slideStage = document.getElementById("slideStage");
    const storyProgressBar = document.getElementById("storyProgressBar");
    const slideChapter = document.getElementById("slideChapter");
    const btnPrevSlide = document.getElementById("btnPrevSlide");
    const btnNextSlide = document.getElementById("btnNextSlide");
    const btnPauseStory = document.getElementById("btnPauseStory");
    const pauseIcon = document.getElementById("pauseIcon");
    const btnModeStory = document.getElementById("btnModeStory");
    const btnModeExplore = document.getElementById("btnModeExplore");
    const btnAudioToggle = document.getElementById("btnAudioToggle");
    const audioLabel = document.getElementById("audioLabel");
    const btnRefresh = document.getElementById("btnRefresh");
    const nowPlayingMini = document.getElementById("nowPlayingMini");
    const exploreContainer = document.getElementById("exploreContainer");

    // Audio dock refs
    const audioEl = document.getElementById("wrappedAudio");
    const audioDock = document.getElementById("audioDock");
    const dockArt = document.getElementById("dockArt");
    const dockTitle = document.getElementById("dockTitle");
    const dockArtist = document.getElementById("dockArtist");
    const dockProgressFill = document.getElementById("dockProgressFill");
    const dockPlayPause = document.getElementById("dockPlayPause");
    const dockClose = document.getElementById("dockClose");

    // ── Utilities ──────────────────────────────────────────────────────────
    function esc(s) {
        return String(s ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function fmtDur(sec) {
        const s = Math.max(0, Math.round(Number(sec) || 0));
        const m = Math.floor(s / 60);
        const r = s % 60;
        return `${m}:${String(r).padStart(2, "0")}`;
    }

    function fmtNum(n) {
        return Math.round(Number(n) || 0).toLocaleString();
    }

    function animateCounter(el, target, suffix = "", duration = 900) {
        if (!el) return;
        const start = performance.now();
        const isFloat = !Number.isInteger(target) && target < 1000;
        function step(now) {
            const t = Math.min(1, (now - start) / duration);
            const ease = 1 - Math.pow(1 - t, 3);
            const cur = target * ease;
            el.textContent = (isFloat ? cur.toFixed(1) : Math.round(cur).toLocaleString()) + suffix;
            if (t < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
    }

    // ── Audio Engine ───────────────────────────────────────────────────────
    function updateAudioUI() {
        const playing = !audioEl.paused && !audioEl.ended && !!currentTrack;
        btnAudioToggle.classList.toggle("playing", playing);
        if (playing) {
            audioLabel.textContent = currentTrack.title.slice(0, 18) + (currentTrack.title.length > 18 ? "…" : "");
            nowPlayingMini.textContent = `♫ ${currentTrack.artist} — ${currentTrack.title}`;
            dockPlayPause.innerHTML = `<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>`;
        } else {
            audioLabel.textContent = currentTrack ? "Paused" : "Sound Off";
            nowPlayingMini.textContent = currentTrack ? `❚❚ ${currentTrack.title}` : "";
            dockPlayPause.innerHTML = `<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>`;
        }
        if (currentTrack && mode === "explore") {
            audioDock.style.display = "flex";
        } else {
            audioDock.style.display = "none";
        }
        // Highlight active rows
        document.querySelectorAll("[data-stream-url]").forEach((node) => {
            node.classList.toggle("is-playing", playing && currentTrack && node.dataset.streamUrl === currentTrack.stream_url);
        });
    }

    function playTrack(trackObj) {
        if (!trackObj || !trackObj.stream_url) return;
        soundEnabled = true;
        if (currentTrack && currentTrack.stream_url === trackObj.stream_url) {
            if (audioEl.paused) {
                audioEl.play().catch(() => {});
            } else {
                audioEl.pause();
            }
            updateAudioUI();
            return;
        }
        currentTrack = trackObj;
        dockArt.src = trackObj.art_url || "";
        dockTitle.textContent = trackObj.title || "Track";
        dockArtist.textContent = trackObj.artist || "MSpot";
        dockProgressFill.style.width = "0%";
        audioEl.src = trackObj.stream_url;
        audioEl.volume = 0.85;
        audioEl.play().catch(() => {});
        updateAudioUI();
    }

    function stopAudio() {
        audioEl.pause();
        audioEl.removeAttribute("src");
        currentTrack = null;
        soundEnabled = false;
        updateAudioUI();
    }

    audioEl.addEventListener("play", updateAudioUI);
    audioEl.addEventListener("pause", updateAudioUI);
    audioEl.addEventListener("ended", updateAudioUI);
    audioEl.addEventListener("timeupdate", () => {
        if (audioEl.duration > 0) {
            dockProgressFill.style.width = `${Math.min(100, (audioEl.currentTime / audioEl.duration) * 100)}%`;
        }
    });

    btnAudioToggle.addEventListener("click", () => {
        if (currentTrack && !audioEl.paused) {
            audioEl.pause();
            soundEnabled = false;
        } else if (currentTrack && audioEl.paused) {
            soundEnabled = true;
            audioEl.play().catch(() => {});
        } else if (DATA && DATA.top_songs && DATA.top_songs[0]) {
            playTrack(DATA.top_songs[0]);
        }
        updateAudioUI();
    });

    dockPlayPause.addEventListener("click", () => {
        if (!currentTrack) return;
        if (audioEl.paused) audioEl.play().catch(() => {});
        else audioEl.pause();
    });
    dockClose.addEventListener("click", stopAudio);

    // ── Progress Bars & Auto-Advance ───────────────────────────────────────
    function buildProgressBars() {
        storyProgressBar.innerHTML = SLIDE_THEMES.map(
            (_, idx) => `<div class="prog-seg" data-idx="${idx}"><div class="prog-seg-fill" id="progFill${idx}"></div></div>`
        ).join("");
        storyProgressBar.querySelectorAll(".prog-seg").forEach((seg) => {
            seg.addEventListener("click", () => goToSlide(Number(seg.dataset.idx)));
        });
    }

    function updateProgressBars() {
        SLIDE_THEMES.forEach((_, idx) => {
            const seg = storyProgressBar.children[idx];
            const fill = document.getElementById(`progFill${idx}`);
            if (!seg || !fill) return;
            seg.classList.toggle("done", idx < slideIdx);
            if (idx < slideIdx) fill.style.width = "100%";
            else if (idx > slideIdx) fill.style.width = "0%";
            else fill.style.width = `${Math.min(100, (progressMs / SLIDE_DURATION_MS) * 100)}%`;
        });
    }

    function updatePauseIcon() {
        if (paused) {
            pauseIcon.innerHTML = `<polygon points="6 4 20 12 6 20 6 4"/>`;
        } else {
            pauseIcon.innerHTML = `<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>`;
        }
    }

    function startTicker() {
        if (tickTimer) clearInterval(tickTimer);
        lastTickTs = performance.now();
        tickTimer = setInterval(() => {
            const now = performance.now();
            const dt = now - lastTickTs;
            lastTickTs = now;
            if (mode !== "story" || paused || slideIdx === 0 || slideIdx === SLIDE_THEMES.length - 1) {
                return;
            }
            progressMs += dt;
            if (progressMs >= SLIDE_DURATION_MS) {
                if (slideIdx < SLIDE_THEMES.length - 1) {
                    goToSlide(slideIdx + 1);
                } else {
                    paused = true;
                    updatePauseIcon();
                }
            } else {
                updateProgressBars();
            }
        }, 80);
    }

    function applyTheme(idx) {
        const th = SLIDE_THEMES[idx] || SLIDE_THEMES[0];
        const root = document.documentElement;
        root.style.setProperty("--theme-a", th.a);
        root.style.setProperty("--theme-b", th.b);
        root.style.setProperty("--theme-c", th.c);
        slideChapter.textContent = `${String(idx + 1).padStart(2, "0")} / ${SLIDE_THEMES.length} • ${th.name}`;
    }

    // ── Track Row Helper ───────────────────────────────────────────────────
    function renderTrackRow(s, rankNum, maxPlays, extraRight = "") {
        const pct = Math.max(8, Math.round(((s.plays || s.streams || 1) / Math.max(1, maxPlays)) * 100));
        const playsVal = s.plays ?? s.streams ?? 0;
        const minsTxt = s.minutes ? `${Math.round(s.minutes)}m` : (s.acquired_at ? s.acquired_at : "");
        return `
            <div class="rank-row" data-stream-url="${esc(s.stream_url || "")}" data-title="${esc(s.title)}" data-artist="${esc(s.artist)}" data-art="${esc(s.art_url || "")}">
                <div class="rank-num">${rankNum}</div>
                <img class="rank-thumb" src="${esc(s.art_url || "")}" alt="" loading="lazy" />
                <div class="rank-info">
                    <div class="rank-title">${esc(s.title)}</div>
                    <div class="rank-sub">${esc(s.artist)}${s.copy_count > 1 ? ` • merged ${s.copy_count} files` : ""}</div>
                    <div class="rank-bar-mini"><span style="width:${pct}%"></span></div>
                </div>
                <div class="rank-right">
                    <span class="rank-count">${playsVal}×</span>
                    <span class="rank-mins">${esc(extraRight || minsTxt)}</span>
                </div>
            </div>
        `;
    }

    function bindPlayableClicks(rootEl) {
        rootEl.querySelectorAll("[data-stream-url]").forEach((el) => {
            const url = el.dataset.streamUrl;
            if (!url) return;
            el.addEventListener("click", () => {
                playTrack({
                    stream_url: url,
                    title: el.dataset.title || "Track",
                    artist: el.dataset.artist || "MSpot",
                    art_url: el.dataset.art || "",
                });
            });
        });
    }

    // ── Slide Renderers (11 Pure-Music Slides) ─────────────────────────────
    function renderSlide(idx) {
        const hl = DATA.headline;
        const meta = DATA.meta;
        const topSongs = DATA.top_songs || [];
        const topArtists = DATA.top_artists || [];
        const dna = DATA.sound_dna || [];
        const rhythm = DATA.rhythm || {};
        const eco = DATA.ecosystem || {};
        const ai = DATA.ai_hunted || {};
        const deep = DATA.vault_deep_cuts || {};

        let html = "";

        if (idx === 0) {
            // Slide 1: Cold Open
            html = `
                <div class="intro-slide slide-anim">
                    <div class="intro-emblem stagger-1">
                        <svg viewBox="0 0 24 24" width="52" height="52" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
                            <path d="M9 18V5l12-2v13"/>
                            <circle cx="6" cy="18" r="3"/>
                            <circle cx="18" cy="16" r="3"/>
                        </svg>
                    </div>
                    <div class="eyebrow stagger-1">YOUR PERSONAL LOCAL STREAMING RECAP</div>
                    <h1 class="slide-h1 stagger-2"><span class="grad-text">MSpot × Okum</span><br/>Wrapped 2026</h1>
                    <p class="slide-lead stagger-3">
                        Every beat across <b>${meta.days_spanned} days</b> (${meta.span_start} → ${meta.span_end}) — unified from
                        MSpot Vault, Okum Desktop, Galaxy A17, and Master Pi 4.
                    </p>
                    <div class="chip-row stagger-4">
                        <span class="meta-chip">${fmtNum(hl.total_plays)} Plays</span>
                        <span class="meta-chip">${hl.total_hours} Hours</span>
                        <span class="meta-chip">${fmtNum(hl.unique_tracks_played)} Songs</span>
                        <span class="meta-chip">4 Live Surfaces</span>
                    </div>
                    <button class="cta-btn stagger-5" id="btnLaunchStory" type="button">
                        <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>
                        <span>Unwrap 2026 With Sound</span>
                    </button>
                </div>
            `;
        } else if (idx === 1) {
            // Slide 2: Time in Sound
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">2026 IN PURE SOUND</div>
                    <h2 class="slide-h2 stagger-1">You lived inside your music for</h2>
                    <div class="big-number-hero grad-text stagger-2" id="cntMinutes">0</div>
                    <p class="slide-lead stagger-2">
                        minutes — that's <b>${hl.total_hours} hours</b> or <b>${hl.total_days} full days</b> of non-stop music across your local vault.
                    </p>
                    <div class="stat-grid-4 stagger-3">
                        <div class="stat-tile"><div class="st-val" id="cntPlays">0</div><div class="st-lbl">Merged Plays</div></div>
                        <div class="stat-tile"><div class="st-val" id="cntSongs">0</div><div class="st-lbl">Songs Played</div></div>
                        <div class="stat-tile"><div class="st-val" id="cntArtists">0</div><div class="st-lbl">Artists</div></div>
                        <div class="stat-tile"><div class="st-val">${hl.repeat_factor}×</div><div class="st-lbl">Avg Repeats</div></div>
                    </div>
                    <div class="vault-bar-card stagger-4">
                        <div class="vault-bar-head">
                            <span>Local Vault Explored (${fmtNum(hl.unique_tracks_played)} of ${fmtNum(hl.total_library_tracks)} tracks)</span>
                            <span style="color:var(--theme-c)">${hl.vault_explored_pct}%</span>
                        </div>
                        <div class="vault-bar-track">
                            <div class="vault-bar-fill" style="width:${Math.min(100, hl.vault_explored_pct)}%"></div>
                        </div>
                    </div>
                </div>
            `;
        } else if (idx === 2) {
            // Slide 3: #1 Song Spotlight
            const s1 = topSongs[0] || {};
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">YOUR #1 SONG OF 2026</div>
                    <div class="spotlight-grid stagger-2">
                        <div class="spotlight-art-wrap">
                            <div class="spotlight-art-glow"></div>
                            <img class="spotlight-art" src="${esc(s1.art_url || "")}" alt="" />
                            <div class="rank-crown-badge">#1 ANTHEM</div>
                        </div>
                        <div>
                            <h2 class="slide-h1" style="font-size:clamp(1.55rem,3.3vw,2.4rem)">${esc(s1.title || "—")}</h2>
                            <p class="slide-lead" style="font-size:1.15rem;font-weight:700;color:#fff;margin-bottom:4px;">${esc(s1.artist || "—")}</p>
                            <p style="font-size:0.84rem;color:var(--muted)">${esc(s1.vibe || "")} • ${fmtDur(s1.duration_sec)}</p>
                            <div class="spotlight-stats">
                                <div class="pill-metric"><b>${s1.plays || 0}</b> plays</div>
                                <div class="pill-metric"><b>${Math.round(s1.minutes || 0)}</b> mins (${((s1.minutes || 0) / 60).toFixed(1)} hrs)</div>
                                <div class="pill-metric">Source: <b>${esc((s1.source || "vault").toUpperCase())}</b></div>
                            </div>
                            <button class="cta-btn" type="button" data-stream-url="${esc(s1.stream_url || "")}" data-title="${esc(s1.title)}" data-artist="${esc(s1.artist)}" data-art="${esc(s1.art_url || "")}">
                                <svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>
                                <span>Play Your #1 Song</span>
                            </button>
                        </div>
                    </div>
                </div>
            `;
        } else if (idx === 3) {
            // Slide 4: Top 5 Songs
            const top5 = topSongs.slice(0, 5);
            const maxP = top5[0]?.plays || 1;
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">ON HEAVY ROTATION</div>
                    <h2 class="slide-h2 stagger-1">Your Top 5 Songs of 2026</h2>
                    <p class="slide-lead stagger-2">Tap any track to hear it straight from your local vault.</p>
                    <div class="rank-list stagger-3">
                        ${top5.map((s, i) => renderTrackRow(s, i + 1, maxP)).join("")}
                    </div>
                </div>
            `;
        } else if (idx === 4) {
            // Slide 5: Top 5 Artists
            const top5A = topArtists.slice(0, 5);
            const maxP = top5A[0]?.plays || 1;
            const a1 = top5A[0] || {};
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">YOUR #1 ARTIST: ${esc((a1.artist || "—").toUpperCase())}</div>
                    <h2 class="slide-h2 stagger-1">Your Top 5 Artists of 2026</h2>
                    <p class="slide-lead stagger-2"><b>${esc(a1.artist)}</b> led your year with <b>${a1.plays || 0} plays</b> across <b>${a1.track_count || 0} tracks</b> (${a1.hours || 0} hrs).</p>
                    <div class="rank-list stagger-3">
                        ${top5A.map((a, i) => renderTrackRow({
                            title: a.artist,
                            artist: `Top track: ${a.top_track_title} • ${a.track_count} track${a.track_count === 1 ? "" : "s"}`,
                            plays: a.plays,
                            minutes: a.minutes,
                            art_url: a.art_url,
                            stream_url: a.stream_url,
                        }, i + 1, maxP, `${a.hours}h`)).join("")}
                    </div>
                </div>
            `;
        } else if (idx === 5) {
            // Slide 6: Sound DNA & Listener Persona
            const p = DATA.persona || {};
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">YOUR 2026 SOUND DNA</div>
                    <h2 class="slide-h2 stagger-1">Five Worlds, One Vault</h2>
                    <div class="dna-spectrum stagger-2">
                        ${dna.map((v) => `<div class="dna-seg" style="width:${Math.max(4, v.pct)}%;background:${v.color}" title="${esc(v.vibe)}: ${v.pct}%"></div>`).join("")}
                    </div>
                    <div class="dna-grid stagger-3">
                        ${dna.map((v) => `
                            <div class="dna-card">
                                <div class="dna-card-top">
                                    <span><span class="dna-dot" style="background:${v.color}"></span><span class="dna-pct">${v.pct}%</span></span>
                                    <span style="font-size:0.72rem;color:var(--muted);font-weight:700">${v.plays} plays</span>
                                </div>
                                <div class="dna-name">${esc(v.vibe)}</div>
                                <div class="dna-artists">${esc((v.top_artists || []).join(", ") || "Vault mix")}</div>
                            </div>
                        `).join("")}
                    </div>
                    <div class="persona-banner stagger-4">
                        <div class="pb-kicker">2026 LISTENING PERSONA</div>
                        <div class="pb-title">${esc(p.title || "Sound Architect")}</div>
                        <div class="pb-sub">${esc(p.subtitle || "")}</div>
                    </div>
                </div>
            `;
        } else if (idx === 6) {
            // Slide 7: Listening Clock & Monthly Pulse
            const hrs = rhythm.hourly || [];
            const maxH = Math.max(1, ...hrs.map((x) => x.count));
            const b = rhythm.buckets || {};
            const months = rhythm.monthly || [];
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">WHEN THE MUSIC HIT</div>
                    <h2 class="slide-h2 stagger-1">${esc(rhythm.peak_window || "Your Daily Rhythm")}</h2>
                    <p class="slide-lead stagger-2">Peak listening hour: <b>${rhythm.peak_hour || "06"}:00</b> across recorded timestamps &amp; live sessions.</p>
                    <div class="clock-chart stagger-3">
                        ${hrs.map((h) => {
                            const pct = Math.max(5, Math.round((h.count / maxH) * 100));
                            const isPeak = h.hour === rhythm.peak_hour;
                            const showLbl = Number(h.hour) % 3 === 0 || isPeak;
                            return `
                                <div class="clock-col" title="${h.hour}:00 — ${h.count} activity hits">
                                    <div class="clock-bar ${isPeak ? "peak" : ""}" style="height:${pct}%"></div>
                                    <div class="clock-lbl">${showLbl ? h.hour : ""}</div>
                                </div>
                            `;
                        }).join("")}
                    </div>
                    <div class="daypart-row stagger-3">
                        <div class="daypart-pill"><b>${b.dawn || 0}%</b><span>Dawn (04–08)</span></div>
                        <div class="daypart-pill"><b>${b.day || 0}%</b><span>Day (09–16)</span></div>
                        <div class="daypart-pill"><b>${b.evening || 0}%</b><span>Evening (17–21)</span></div>
                        <div class="daypart-pill"><b>${b.night || 0}%</b><span>Night (22–03)</span></div>
                    </div>
                    <div class="month-strip stagger-4">
                        ${months.map((m) => `
                            <div class="month-chip">
                                <div class="mc-head"><span>${esc(m.label)} 2026</span><span>${m.active_tracks} tracks</span></div>
                                <div class="mc-song" title="${esc(m.top_artist)} — ${esc(m.top_track)}">${esc(m.top_track)}</div>
                            </div>
                        `).join("")}
                    </div>
                </div>
            `;
        } else if (idx === 7) {
            // Slide 8: 4-Surface Multi-Device Ecosystem
            const surfs = eco.surfaces || [];
            const win = eco.apache_window || {};
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">EXCLUSIVE TO YOUR ECOSYSTEM</div>
                    <h2 class="slide-h2 stagger-1">4 Surfaces, 1 Synchronized Vault</h2>
                    <p class="slide-lead stagger-2">
                        Okum all-time DB + sessionized LAN playback across Galaxy A17, Master Pi 4 (BT3401), and Web
                        ${win.start ? `(${win.start} → ${win.end})` : ""}.
                    </p>
                    <div class="eco-grid stagger-3">
                        ${surfs.map((sf) => {
                            const top1 = (sf.top_tracks || [])[0];
                            return `
                                <div class="eco-card" style="border-color:${sf.color}55">
                                    <div class="eco-top">
                                        <div>
                                            <div class="eco-name" style="color:${sf.color}">${esc(sf.name)}</div>
                                            <div class="eco-sub">${esc(sf.subtitle)}</div>
                                        </div>
                                        <span class="eco-badge" style="color:${sf.color};border:1px solid ${sf.color}44">${esc(sf.badge)}</span>
                                    </div>
                                    <div class="eco-metric">
                                        <b>${fmtNum(sf.metric_value)}</b>
                                        <span>${esc(sf.metric_label)} • ${fmtNum(sf.unique_tracks)} tracks${sf.active_days ? ` • ${sf.active_days}d` : ""}</span>
                                    </div>
                                    ${top1 ? `
                                        <div class="eco-anthem" data-stream-url="${esc(top1.stream_url || "")}" data-title="${esc(top1.title)}" data-artist="${esc(top1.artist)}" data-art="${esc(top1.art_url || "")}">
                                            <img src="${esc(top1.art_url || "")}" alt="" />
                                            <div class="eco-anthem-txt">
                                                <div class="eco-anthem-lbl">Device #1 Anthem (${top1.streams}×)</div>
                                                <div class="eco-anthem-title">${esc(top1.artist)} — ${esc(top1.title)}</div>
                                            </div>
                                        </div>
                                    ` : ""}
                                </div>
                            `;
                        }).join("")}
                    </div>
                </div>
            `;
        } else if (idx === 8) {
            // Slide 9: Mphathisi AI Agent — Hunted & Acquired
            const highs = (ai.highlights || []).filter((h) => h.plays_since > 0).slice(0, 5);
            const maxP = highs[0]?.plays_since || 1;
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">MPHATHISI AI MUSIC AGENT</div>
                    <h2 class="slide-h2 stagger-1">Hunted, Acquired &amp; Put on Repeat</h2>
                    <p class="slide-lead stagger-2">
                        You ran <b>${ai.total_runs || 0} AI music hunts</b> (<b>${ai.completed || 0} acquired</b>) — and immediately turned your finds into 2026 anthems.
                    </p>
                    <div class="rank-list stagger-3">
                        ${highs.map((h, i) => renderTrackRow({
                            title: h.track_title,
                            artist: `${h.artist_name} • Acquired ${h.acquired_at}`,
                            plays: h.plays_since,
                            art_url: h.art_url,
                            stream_url: h.stream_url,
                        }, i + 1, maxP, h.audio_source.split(" ")[0])).join("")}
                    </div>
                </div>
            `;
        } else if (idx === 9) {
            // Slide 10: Pure-Music Vault Deep Cuts
            const lp = deep.longest_played;
            const sr = deep.shortest_repeated;
            const fmts = (deep.format_split || []).map((f) => `${f.ext}: ${f.plays}`).join(" • ");
            const folders = (deep.top_folders || []).slice(0, 5);
            const favs = deep.favorites || [];
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">PURE MUSIC VAULT TRIVIA</div>
                    <h2 class="slide-h2 stagger-1">Deep Cuts &amp; Collector Stats</h2>
                    <div class="deep-grid stagger-2">
                        ${lp ? `
                            <div class="deep-card">
                                <div class="deep-kicker">Longest Jam Played</div>
                                <div class="deep-track" data-stream-url="${esc(lp.stream_url)}" data-title="${esc(lp.title)}" data-artist="${esc(lp.artist)}" data-art="${esc(lp.art_url)}">
                                    <img src="${esc(lp.art_url)}" alt="" />
                                    <div class="rank-info">
                                        <div class="rank-title">${esc(lp.title)}</div>
                                        <div class="rank-sub">${esc(lp.artist)} • <b>${fmtDur(lp.duration_sec)}</b> (${lp.plays}×)</div>
                                    </div>
                                </div>
                            </div>
                        ` : ""}
                        ${sr ? `
                            <div class="deep-card">
                                <div class="deep-kicker">Shortest Track on Heavy Repeat</div>
                                <div class="deep-track" data-stream-url="${esc(sr.stream_url)}" data-title="${esc(sr.title)}" data-artist="${esc(sr.artist)}" data-art="${esc(sr.art_url)}">
                                    <img src="${esc(sr.art_url)}" alt="" />
                                    <div class="rank-info">
                                        <div class="rank-title">${esc(sr.title)}</div>
                                        <div class="rank-sub">${esc(sr.artist)} • <b>${fmtDur(sr.duration_sec)}</b> (${sr.plays}×)</div>
                                    </div>
                                </div>
                            </div>
                        ` : ""}
                        <div class="deep-card">
                            <div class="deep-kicker">Rotation Profile</div>
                            <div class="deep-big">${deep.heavy_rotation_count || 0} <span style="font-size:0.85rem;color:var(--muted);font-weight:700">Heavy Rotation (10+ plays)</span></div>
                            <div style="font-size:0.8rem;color:var(--text-soft);margin-top:6px">
                                ${fmtNum(deep.one_play_discoveries || 0)} one-play discoveries • ${favs.length} pinned favorites
                            </div>
                            <div style="font-size:0.74rem;color:var(--muted);margin-top:6px">Formats: ${esc(fmts)}</div>
                        </div>
                        <div class="deep-card">
                            <div class="deep-kicker">Most-Played Vault Folders</div>
                            <div class="tag-cloud">
                                ${folders.map((f) => `<span class="mini-tag">${esc(f.name)} <b>${f.plays}×</b></span>`).join("")}
                            </div>
                        </div>
                    </div>
                </div>
            `;
        } else {
            // Slide 11: Shareable 2026 Poster Card
            html = `
                <div class="slide-anim">
                    <div class="eyebrow stagger-1">THAT'S A WRAP ON 2026</div>
                    <div class="poster-layout stagger-2">
                        <div class="poster-canvas-wrap">
                            <canvas id="posterCanvas" width="1080" height="1920"></canvas>
                        </div>
                        <div>
                            <h2 class="slide-h2">Your 2026 Collector Card</h2>
                            <p class="slide-lead">Pick a palette and save your 1080×1920 PNG poster offline — or dive into the full Top 50 archive.</p>
                            <div class="theme-swatches" id="posterSwatches">
                                ${Object.entries(window.WrappedPoster.THEMES).map(([k, t]) => `
                                    <button type="button" class="swatch-btn ${k === posterTheme ? "active" : ""}" data-theme="${k}">${esc(t.label)}</button>
                                `).join("")}
                            </div>
                            <div class="poster-actions">
                                <button class="cta-btn" id="btnDownloadPoster" type="button">
                                    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>
                                    </svg>
                                    <span>Save PNG Poster</span>
                                </button>
                                <button class="cta-btn secondary" id="btnGoArchive" type="button">Explore Top 50</button>
                                <button class="cta-btn secondary" id="btnReplayStory" type="button">Replay</button>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }

        slideStage.innerHTML = html;
        slideStage.scrollTop = 0;
        bindPlayableClicks(slideStage);

        // Post-render bindings & animations
        if (idx === 0) {
            const btn = document.getElementById("btnLaunchStory");
            if (btn) {
                btn.addEventListener("click", () => {
                    if (topSongs[0]) playTrack(topSongs[0]);
                    paused = false;
                    updatePauseIcon();
                    goToSlide(1);
                });
            }
        } else if (idx === 1) {
            animateCounter(document.getElementById("cntMinutes"), Math.round(hl.total_minutes || 0));
            animateCounter(document.getElementById("cntPlays"), hl.total_plays || 0);
            animateCounter(document.getElementById("cntSongs"), hl.unique_tracks_played || 0);
            animateCounter(document.getElementById("cntArtists"), hl.unique_artists_played || 0);
        } else if (idx === 2 && soundEnabled && topSongs[0] && (!currentTrack || currentTrack.stream_url !== topSongs[0].stream_url)) {
            playTrack(topSongs[0]);
        } else if (idx === 10) {
            const canvas = document.getElementById("posterCanvas");
            window.WrappedPoster.render(canvas, DATA, posterTheme);
            document.querySelectorAll("#posterSwatches .swatch-btn").forEach((b) => {
                b.addEventListener("click", () => {
                    posterTheme = b.dataset.theme;
                    document.querySelectorAll("#posterSwatches .swatch-btn").forEach((x) => x.classList.toggle("active", x === b));
                    window.WrappedPoster.render(canvas, DATA, posterTheme);
                });
            });
            document.getElementById("btnDownloadPoster")?.addEventListener("click", () => {
                window.WrappedPoster.download(canvas, posterTheme);
            });
            document.getElementById("btnGoArchive")?.addEventListener("click", () => setMode("explore"));
            document.getElementById("btnReplayStory")?.addEventListener("click", () => {
                paused = false;
                updatePauseIcon();
                goToSlide(1);
            });
        }

        btnPrevSlide.disabled = idx === 0;
        btnNextSlide.disabled = idx === SLIDE_THEMES.length - 1;
        updateAudioUI();
    }

    function goToSlide(nextIdx) {
        slideIdx = Math.max(0, Math.min(SLIDE_THEMES.length - 1, nextIdx));
        progressMs = 0;
        applyTheme(slideIdx);
        updateProgressBars();
        renderSlide(slideIdx);
    }

    // ── Full Archive / Explorer Renderer ───────────────────────────────────
    function renderExplorer() {
        const hl = DATA.headline;
        const topSongs = DATA.top_songs || [];
        const topArtists = DATA.top_artists || [];
        const eco = DATA.ecosystem || {};
        const ai = DATA.ai_hunted || {};

        exploreContainer.innerHTML = `
            <div class="exp-hero">
                <div class="eyebrow">COMPLETE 2026 PURE-MUSIC ARCHIVE</div>
                <h1 class="slide-h1" style="margin-bottom:6px"><span class="grad-text">MSpot × Okum Wrapped 2026</span></h1>
                <p class="slide-lead">
                    ${fmtNum(hl.total_minutes)} minutes (${hl.total_hours} hrs) • ${fmtNum(hl.total_plays)} merged plays •
                    ${fmtNum(hl.unique_tracks_played)} songs across ${fmtNum(hl.unique_artists_played)} artists •
                    Live event log rows: <b>${DATA.meta?.live_play_events || 0}</b>
                </p>
                <div class="stat-grid-4">
                    <div class="stat-tile"><div class="st-val">${fmtNum(hl.total_minutes)}</div><div class="st-lbl">Minutes</div></div>
                    <div class="stat-tile"><div class="st-val">${hl.total_hours}h</div><div class="st-lbl">Hours</div></div>
                    <div class="stat-tile"><div class="st-val">${hl.vault_explored_pct}%</div><div class="st-lbl">Vault Explored</div></div>
                    <div class="stat-tile"><div class="st-val">${esc(DATA.persona?.peak_hour || "06")}:00</div><div class="st-lbl">Peak Hour</div></div>
                </div>
            </div>

            <section class="exp-section">
                <div class="exp-sec-head">
                    <h3>Top 50 Songs of 2026</h3>
                    <input type="search" class="exp-search" id="expSongSearch" placeholder="Filter songs, artists, or vibe..." />
                </div>
                <div class="rank-list" id="expSongsList"></div>
            </section>

            <section class="exp-section">
                <div class="exp-sec-head">
                    <h3>Top 24 Artists of 2026</h3>
                    <span style="font-size:0.8rem;color:var(--muted)">Tap any artist to play their #1 track</span>
                </div>
                <div class="exp-artist-grid">
                    ${topArtists.slice(0, 24).map((a) => `
                        <div class="exp-artist-card" data-stream-url="${esc(a.stream_url || "")}" data-title="${esc(a.top_track_title)}" data-artist="${esc(a.artist)}" data-art="${esc(a.art_url || "")}">
                            <img src="${esc(a.art_url || "")}" alt="" loading="lazy" />
                            <div class="exp-artist-name">#${a.rank} ${esc(a.artist)}</div>
                            <div class="exp-artist-meta">${a.plays} plays • ${a.track_count} tracks • ${a.hours}h</div>
                        </div>
                    `).join("")}
                </div>
            </section>

            <section class="exp-section">
                <div class="exp-sec-head">
                    <h3>4-Surface Multi-Device Breakdown</h3>
                    <span style="font-size:0.8rem;color:var(--muted)">Okum Desktop • Galaxy A17 • Master Pi 4 • MSpot Web</span>
                </div>
                <div class="eco-grid">
                    ${(eco.surfaces || []).map((sf) => `
                        <div class="eco-card" style="border-color:${sf.color}55">
                            <div class="eco-top">
                                <div>
                                    <div class="eco-name" style="color:${sf.color}">${esc(sf.name)}</div>
                                    <div class="eco-sub">${esc(sf.subtitle)}</div>
                                </div>
                                <span class="eco-badge" style="color:${sf.color}">${esc(sf.badge)}</span>
                            </div>
                            <div class="eco-metric">
                                <b>${fmtNum(sf.metric_value)}</b>
                                <span>${esc(sf.metric_label)} • ${fmtNum(sf.unique_tracks)} tracks</span>
                            </div>
                            <div style="display:flex;flex-direction:column;gap:6px;margin-top:4px">
                                ${(sf.top_tracks || []).map((t, ti) => `
                                    <div class="eco-anthem" data-stream-url="${esc(t.stream_url || "")}" data-title="${esc(t.title)}" data-artist="${esc(t.artist)}" data-art="${esc(t.art_url || "")}">
                                        <img src="${esc(t.art_url || "")}" alt="" loading="lazy" />
                                        <div class="eco-anthem-txt">
                                            <div class="eco-anthem-lbl">#${ti + 1} • ${t.streams}×</div>
                                            <div class="eco-anthem-title">${esc(t.artist)} — ${esc(t.title)}</div>
                                        </div>
                                    </div>
                                `).join("")}
                            </div>
                        </div>
                    `).join("")}
                </div>
            </section>

            <section class="exp-section">
                <div class="exp-sec-head">
                    <h3>Mphathisi AI Agent — Hunted &amp; Acquired (${ai.completed || 0} Tracks)</h3>
                    <a href="/mspot/" class="chrome-btn">Open MSpot Player →</a>
                </div>
                <div class="rank-list">
                    ${(ai.highlights || []).map((h, i) => renderTrackRow({
                        title: h.track_title,
                        artist: `${h.artist_name} • Acquired ${h.acquired_at} via ${h.audio_source}`,
                        plays: h.plays_since,
                        art_url: h.art_url,
                        stream_url: h.stream_url,
                    }, i + 1, Math.max(1, (ai.highlights[0]?.plays_since || 1)), h.plays_since ? `${h.plays_since} plays` : "Acquired")).join("")}
                </div>
            </section>
        `;

        const songsList = document.getElementById("expSongsList");
        const searchInput = document.getElementById("expSongSearch");
        const maxP = topSongs[0]?.plays || 1;

        function paintSongs(q = "") {
            const term = q.trim().toLowerCase();
            const filtered = term
                ? topSongs.filter((s) => `${s.title} ${s.artist} ${s.vibe}`.toLowerCase().includes(term))
                : topSongs;
            songsList.innerHTML = filtered.length
                ? filtered.map((s) => renderTrackRow(s, s.rank, maxP, `${Math.round(s.minutes)}m • ${s.vibe.split(" ")[0]}`)).join("")
                : `<p style="color:var(--muted);padding:12px">No matching tracks in your Top 50.</p>`;
            bindPlayableClicks(songsList);
            updateAudioUI();
        }

        paintSongs("");
        searchInput.addEventListener("input", () => paintSongs(searchInput.value));
        bindPlayableClicks(exploreContainer);
        updateAudioUI();
    }

    function setMode(nextMode) {
        mode = nextMode;
        btnModeStory.classList.toggle("active", mode === "story");
        btnModeExplore.classList.toggle("active", mode === "explore");
        storyShell.style.display = mode === "story" ? "flex" : "none";
        exploreShell.style.display = mode === "explore" ? "block" : "none";
        if (mode === "explore") {
            paused = true;
            updatePauseIcon();
            renderExplorer();
        } else {
            applyTheme(slideIdx);
            updateProgressBars();
        }
        updateAudioUI();
    }

    // ── Navigation, Keyboard & Swipe ───────────────────────────────────────
    btnPrevSlide.addEventListener("click", () => goToSlide(slideIdx - 1));
    btnNextSlide.addEventListener("click", () => {
        if (slideIdx === 0) {
            paused = false;
            updatePauseIcon();
        }
        goToSlide(slideIdx + 1);
    });
    btnPauseStory.addEventListener("click", () => {
        paused = !paused;
        updatePauseIcon();
    });
    btnModeStory.addEventListener("click", () => setMode("story"));
    btnModeExplore.addEventListener("click", () => setMode("explore"));

    document.addEventListener("keydown", (e) => {
        if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
        if (e.key === "ArrowRight" && mode === "story") {
            if (slideIdx === 0) { paused = false; updatePauseIcon(); }
            goToSlide(slideIdx + 1);
        } else if (e.key === "ArrowLeft" && mode === "story") {
            goToSlide(slideIdx - 1);
        } else if (e.key === " " && mode === "story") {
            e.preventDefault();
            if (slideIdx === 0) {
                paused = false;
                updatePauseIcon();
                goToSlide(1);
            } else {
                paused = !paused;
                updatePauseIcon();
            }
        } else if (e.key.toLowerCase() === "m") {
            btnAudioToggle.click();
        }
    });

    // Touch swipe for mobile story navigation
    let touchStartX = 0, touchStartY = 0;
    const viewport = document.getElementById("storyViewport");
    viewport.addEventListener("touchstart", (e) => {
        touchStartX = e.changedTouches[0].clientX;
        touchStartY = e.changedTouches[0].clientY;
    }, { passive: true });
    viewport.addEventListener("touchend", (e) => {
        const dx = e.changedTouches[0].clientX - touchStartX;
        const dy = e.changedTouches[0].clientY - touchStartY;
        if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) {
            if (dx < 0) goToSlide(slideIdx + 1);
            else goToSlide(slideIdx - 1);
        }
    }, { passive: true });

    // ── Data Loader & Live Refresh ─────────────────────────────────────────
    async function loadData(refresh = false) {
        if (refresh) btnRefresh.classList.add("spinning");
        try {
            const res = await fetch(`api.php?action=${refresh ? "refresh" : "data"}&_t=${Date.now()}`, {
                cache: "no-store",
            });
            const json = await res.json();
            if (!res.ok || !json || !json.headline) {
                throw new Error(json?.error || "Invalid Wrapped JSON response");
            }
            DATA = json;
            loadingScreen.style.display = "none";
            if (mode === "story") {
                storyShell.style.display = "flex";
                exploreShell.style.display = "none";
                buildProgressBars();
                goToSlide(refresh ? slideIdx : 0);
            } else {
                renderExplorer();
            }
            updatePauseIcon();
            startTicker();
        } catch (err) {
            loadingScreen.innerHTML = `
                <h2>Could not unwrap 2026 data</h2>
                <p>${esc(err.message || err)}</p>
                <button class="cta-btn" onclick="location.reload()">Retry</button>
            `;
        } finally {
            btnRefresh.classList.remove("spinning");
        }
    }

    btnRefresh.addEventListener("click", () => loadData(true));
    loadData(false);
})();

