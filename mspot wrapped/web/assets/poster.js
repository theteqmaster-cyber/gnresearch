/**
 * poster.js — 100% Offline High-Resolution 2026 Wrapped Poster Renderer (HTML5 Canvas)
 * Renders a crisp 1080x1920 shareable card with live album art & 4 selectable palettes.
 */

window.WrappedPoster = (function () {
    const THEMES = {
        neon: {
            label: "Neon Pulse",
            bg1: "#090b1a",
            bg2: "#1b1035",
            bg3: "#071a2d",
            orb1: "rgba(236, 72, 153, 0.55)",
            orb2: "rgba(99, 102, 241, 0.50)",
            orb3: "rgba(56, 189, 248, 0.35)",
            accent: "#f472b6",
            accent2: "#38bdf8",
            card: "rgba(255, 255, 255, 0.065)",
            border: "rgba(255, 255, 255, 0.14)",
            text: "#f8fafc",
            muted: "#94a3b8",
        },
        gold: {
            label: "Midnight Gold",
            bg1: "#0c0a08",
            bg2: "#21170c",
            bg3: "#0f0d0a",
            orb1: "rgba(245, 158, 11, 0.45)",
            orb2: "rgba(234, 88, 12, 0.32)",
            orb3: "rgba(253, 224, 71, 0.25)",
            accent: "#fbbf24",
            accent2: "#fb923c",
            card: "rgba(255, 247, 230, 0.06)",
            border: "rgba(251, 191, 36, 0.24)",
            text: "#fffbeb",
            muted: "#cbd5e1",
        },
        reggae: {
            label: "Roots Emerald",
            bg1: "#05140e",
            bg2: "#0a241a",
            bg3: "#141006",
            orb1: "rgba(16, 185, 129, 0.5)",
            orb2: "rgba(245, 158, 11, 0.38)",
            orb3: "rgba(239, 68, 68, 0.28)",
            accent: "#34d399",
            accent2: "#fbbf24",
            card: "rgba(255, 255, 255, 0.06)",
            border: "rgba(52, 211, 153, 0.25)",
            text: "#ecfdf5",
            muted: "#a7f3d0",
        },
        amapiano: {
            label: "Sunset Groove",
            bg1: "#140814",
            bg2: "#2a0d23",
            bg3: "#190a12",
            orb1: "rgba(244, 63, 94, 0.55)",
            orb2: "rgba(249, 115, 22, 0.42)",
            orb3: "rgba(168, 85, 247, 0.36)",
            accent: "#fb7185",
            accent2: "#fb923c",
            card: "rgba(255, 255, 255, 0.07)",
            border: "rgba(244, 63, 94, 0.28)",
            text: "#fff1f2",
            muted: "#fda4af",
        },
    };

    function roundRect(ctx, x, y, w, h, r) {
        ctx.beginPath();
        ctx.moveTo(x + r, y);
        ctx.arcTo(x + w, y, x + w, y + h, r);
        ctx.arcTo(x + w, y + h, x, y + h, r);
        ctx.arcTo(x, y + h, x, y, r);
        ctx.arcTo(x, y, x + w, y, r);
        ctx.closePath();
    }

    function truncText(ctx, text, maxW) {
        const s = String(text || "");
        if (ctx.measureText(s).width <= maxW) return s;
        let out = s;
        while (out.length > 1 && ctx.measureText(out + "…").width > maxW) {
            out = out.slice(0, -1);
        }
        return out + "…";
    }

    function loadImage(url) {
        return new Promise((resolve) => {
            if (!url) return resolve(null);
            const img = new Image();
            img.crossOrigin = "anonymous";
            img.onload = () => resolve(img);
            img.onerror = () => resolve(null);
            img.src = url;
        });
    }

    async function render(canvas, data, themeKey = "neon") {
        if (!canvas || !data) return;
        const theme = THEMES[themeKey] || THEMES.neon;
        const W = 1080;
        const H = 1920;
        canvas.width = W;
        canvas.height = H;
        const ctx = canvas.getContext("2d");

        // 1. Background gradient
        const bg = ctx.createLinearGradient(0, 0, W, H);
        bg.addColorStop(0, theme.bg1);
        bg.addColorStop(0.5, theme.bg2);
        bg.addColorStop(1, theme.bg3);
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, W, H);

        // Ambient glow orbs
        const drawOrb = (cx, cy, r, color) => {
            const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
            g.addColorStop(0, color);
            g.addColorStop(1, "rgba(0,0,0,0)");
            ctx.fillStyle = g;
            ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
        };
        drawOrb(180, 260, 520, theme.orb1);
        drawOrb(920, 940, 560, theme.orb2);
        drawOrb(420, 1720, 540, theme.orb3);

        // Outer subtle frame
        roundRect(ctx, 42, 42, W - 84, H - 84, 48);
        ctx.strokeStyle = theme.border;
        ctx.lineWidth = 3;
        ctx.stroke();

        // 2. Header Kicker & Brand
        ctx.fillStyle = theme.accent;
        ctx.font = "800 30px system-ui, sans-serif";
        ctx.fillText("MSPOT × OKUM • PURE MUSIC ARCHIVE", 92, 134);

        const titleGrad = ctx.createLinearGradient(92, 160, 860, 250);
        titleGrad.addColorStop(0, "#ffffff");
        titleGrad.addColorStop(0.55, theme.accent);
        titleGrad.addColorStop(1, theme.accent2);
        ctx.fillStyle = titleGrad;
        ctx.font = "900 104px system-ui, sans-serif";
        ctx.fillText("WRAPPED 2026", 88, 246);

        // 3. #1 Song Hero Card with Live Cover Art
        const top1 = (data.top_songs || [])[0];
        const heroImg = top1 ? await loadImage(top1.art_url) : null;

        roundRect(ctx, 88, 294, W - 176, 326, 36);
        ctx.fillStyle = theme.card;
        ctx.fill();
        ctx.strokeStyle = theme.border;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Cover art square
        const artX = 122, artY = 328, artS = 258;
        ctx.save();
        roundRect(ctx, artX, artY, artS, artS, 28);
        ctx.clip();
        if (heroImg) {
            ctx.drawImage(heroImg, artX, artY, artS, artS);
        } else {
            const fb = ctx.createLinearGradient(artX, artY, artX + artS, artY + artS);
            fb.addColorStop(0, theme.accent);
            fb.addColorStop(1, theme.accent2);
            ctx.fillStyle = fb;
            ctx.fillRect(artX, artY, artS, artS);
        }
        ctx.restore();

        // Hero text
        const tx = 416;
        const maxTW = W - 88 - tx - 28;
        ctx.fillStyle = theme.accent2;
        ctx.font = "800 26px system-ui, sans-serif";
        ctx.fillText("YOUR #1 ANTHEM OF 2026", tx, 382);

        ctx.fillStyle = theme.text;
        ctx.font = "900 46px system-ui, sans-serif";
        ctx.fillText(truncText(ctx, top1 ? top1.title : "—", maxTW), tx, 444);

        ctx.fillStyle = theme.muted;
        ctx.font = "700 34px system-ui, sans-serif";
        ctx.fillText(truncText(ctx, top1 ? top1.artist : "—", maxTW), tx, 496);

        if (top1) {
            ctx.fillStyle = theme.accent;
            ctx.font = "900 32px system-ui, sans-serif";
            ctx.fillText(`${top1.plays} PLAYS  •  ${Math.round(top1.minutes)} MINS`, tx, 560);
        }

        // 4. Two-Column Leaderboards (Top 5 Songs + Top 5 Artists)
        const colY = 660;
        const colW = (W - 176 - 28) / 2;
        const colH = 560;

        // Left: Top Songs
        roundRect(ctx, 88, colY, colW, colH, 32);
        ctx.fillStyle = theme.card;
        ctx.fill();
        ctx.strokeStyle = theme.border;
        ctx.stroke();

        ctx.fillStyle = theme.accent;
        ctx.font = "800 26px system-ui, sans-serif";
        ctx.fillText("TOP 5 SONGS", 122, colY + 58);

        (data.top_songs || []).slice(0, 5).forEach((s, idx) => {
            const ry = colY + 126 + idx * 86;
            ctx.fillStyle = idx === 0 ? "#fbbf24" : theme.accent2;
            ctx.font = "900 34px system-ui, sans-serif";
            ctx.fillText(String(idx + 1), 122, ry);

            ctx.fillStyle = theme.text;
            ctx.font = "800 27px system-ui, sans-serif";
            ctx.fillText(truncText(ctx, s.title, colW - 108), 166, ry - 6);

            ctx.fillStyle = theme.muted;
            ctx.font = "600 22px system-ui, sans-serif";
            ctx.fillText(truncText(ctx, `${s.artist} • ${s.plays}x`, colW - 108), 166, ry + 26);
        });

        // Right: Top Artists
        const rx = 88 + colW + 28;
        roundRect(ctx, rx, colY, colW, colH, 32);
        ctx.fillStyle = theme.card;
        ctx.fill();
        ctx.strokeStyle = theme.border;
        ctx.stroke();

        ctx.fillStyle = theme.accent2;
        ctx.font = "800 26px system-ui, sans-serif";
        ctx.fillText("TOP 5 ARTISTS", rx + 34, colY + 58);

        (data.top_artists || []).slice(0, 5).forEach((a, idx) => {
            const ry = colY + 126 + idx * 86;
            ctx.fillStyle = idx === 0 ? "#fbbf24" : theme.accent;
            ctx.font = "900 34px system-ui, sans-serif";
            ctx.fillText(String(idx + 1), rx + 34, ry);

            ctx.fillStyle = theme.text;
            ctx.font = "800 27px system-ui, sans-serif";
            ctx.fillText(truncText(ctx, a.artist, colW - 108), rx + 78, ry - 6);

            ctx.fillStyle = theme.muted;
            ctx.font = "600 22px system-ui, sans-serif";
            ctx.fillText(truncText(ctx, `${a.plays} plays • ${a.track_count} tracks`, colW - 108), rx + 78, ry + 26);
        });

        // 5. Big Headline Metrics Band
        const hl = data.headline || {};
        const metY = 1256;
        roundRect(ctx, 88, metY, W - 176, 224, 32);
        ctx.fillStyle = theme.card;
        ctx.fill();
        ctx.strokeStyle = theme.border;
        ctx.stroke();

        const metrics = [
            { val: Math.round(hl.total_minutes || 0).toLocaleString(), lbl: "MINUTES LISTENED" },
            { val: String(hl.total_hours || 0) + "h", lbl: "HOURS IN SOUND" },
            { val: (hl.total_plays || 0).toLocaleString(), lbl: "MERGED PLAYS" },
            { val: (hl.unique_tracks_played || 0).toLocaleString(), lbl: "SONGS EXPLORED" },
        ];
        const mW = (W - 176) / 4;
        metrics.forEach((m, i) => {
            const cx = 88 + mW * i + mW / 2;
            ctx.textAlign = "center";
            ctx.fillStyle = i % 2 === 0 ? theme.text : theme.accent;
            ctx.font = "900 54px system-ui, sans-serif";
            ctx.fillText(m.val, cx, metY + 114);
            ctx.fillStyle = theme.muted;
            ctx.font = "800 20px system-ui, sans-serif";
            ctx.fillText(m.lbl, cx, metY + 162);
        });
        ctx.textAlign = "left";

        // 6. Sound DNA Bar + Persona Footer
        const dnaY = 1516;
        roundRect(ctx, 88, dnaY, W - 176, 232, 32);
        ctx.fillStyle = theme.card;
        ctx.fill();
        ctx.strokeStyle = theme.border;
        ctx.stroke();

        const persona = data.persona || {};
        ctx.fillStyle = theme.accent2;
        ctx.font = "800 24px system-ui, sans-serif";
        ctx.fillText("2026 LISTENING PERSONA", 126, dnaY + 56);

        ctx.fillStyle = theme.text;
        ctx.font = "900 44px system-ui, sans-serif";
        ctx.fillText(truncText(ctx, persona.title || "Sound Architect", W - 260), 126, dnaY + 114);

        // DNA bar
        const barX = 126, barY = dnaY + 148, barW = W - 252, barH = 26;
        let curX = barX;
        (data.sound_dna || []).forEach((v) => {
            const segW = Math.max(12, (v.pct / 100) * barW);
            roundRect(ctx, curX, barY, Math.max(4, segW - 6), barH, 12);
            ctx.fillStyle = v.color || theme.accent;
            ctx.fill();
            curX += segW;
        });

        const topDna = (data.sound_dna || []).slice(0, 3).map((v) => `${v.vibe.split(" ")[0]} ${v.pct}%`).join("  •  ");
        ctx.fillStyle = theme.muted;
        ctx.font = "700 22px system-ui, sans-serif";
        ctx.fillText(topDna, 126, dnaY + 208);

        // 7. Ecosystem Footer Stamp
        ctx.fillStyle = theme.muted;
        ctx.font = "700 24px system-ui, sans-serif";
        ctx.fillText("OKUM DESKTOP  •  MSPOT WEB  •  GALAXY A17  •  MASTER PI 4 (BT3401)", 88, 1824);

        ctx.textAlign = "right";
        ctx.fillStyle = theme.accent;
        ctx.font = "800 24px system-ui, sans-serif";
        ctx.fillText(`${data.meta?.span_start || "2026"} → ${data.meta?.span_end || "2026"}`, W - 88, 1824);
        ctx.textAlign = "left";
    }

    function download(canvas, themeKey = "neon") {
        if (!canvas) return;
        const a = document.createElement("a");
        a.download = `MSpot_Okum_Wrapped_2026_${themeKey}.png`;
        a.href = canvas.toDataURL("image/png");
        document.body.appendChild(a);
        a.click();
        a.remove();
    }

    return { THEMES, render, download };
})();

