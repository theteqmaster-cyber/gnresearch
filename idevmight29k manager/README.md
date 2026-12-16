# iDevMight29K Manager — Single-Source-of-Truth Static Build Tower

Control Tower for the **iDevMight29K Innovation Foundation** (under **MPAS**). Edit content, branding, or shared layout **once** here, then compile ultra-snappy (`17–22 KB` gzipped), `$0` Vercel-ready static HTML + pre-compiled Tailwind v4 CSS + Google Knowledge Graph SEO into all **5** repositories in `/home/mphatic/Desktop/idevmight29k/`.

---

## Ecosystem Map (All 5 Live on Vercel & Verified in Google Search Console)

| Property | Repo (`Desktop/idevmight29k/...`) | Target Vercel URL | Local Preview Port |
|---|---|---|---|
| **Official Hub** | `idevmight29k/` | `https://idevmight29k.vercel.app` | `http://127.0.0.1:29100/` |
| **Official Blog** | `idevmight29kblog/` | `https://idevmight29kblog.vercel.app` | `http://127.0.0.1:29101/` |
| **Mphathisi Ndlovu (Team Lead)** | `mphathisim/` | `https://mphathisim.vercel.app` | `http://127.0.0.1:29102/` |
| **Siyabonga P. Khumalo (Product Manager)** | `siyapk/` | `https://siyapk.vercel.app` | `http://127.0.0.1:29103/` |
| **Vongai Mukwakwambi (Research Lead)** | `vongaim/` | `https://vongaim.vercel.app` | `http://127.0.0.1:29104/` |

---

## Quick Commands

Run from `/home/mphatic/Desktop/gnresearch/idevmight29k manager/`:

1. **Rebuild ALL 5 sites cleanly after any edit (Change Once → Change Everywhere):**
   ```bash
   php build.php
   ```
2. **Preview all 5 sites simultaneously locally:**
   ```bash
   ./preview-all.sh
   ```
   *(Or preview a single site: `./preview.sh idevmight29kblog`)*
3. **Check git status across all 5 repos / push when ready:**
   ```bash
   ./publish.sh status
   ./publish.sh push all "Launch iDevMight29K ecosystem v1"
   ```

---

## Brand Assets (`assets/brand_pack/`)
Locked-in **Isometric 29K Prism** identity exported ready for `@idevmight29k` social channels (TikTok, X, Instagram, LinkedIn, Facebook):
- `assets/logo.svg` — Pure vector Isometric 29K Prism
- `assets/brand_pack/idevmight29k-avatar-1024.png` (`1024×1024`) & `512×512`
- `assets/brand_pack/idevmight29k-og-1200x630.png` — Universal Open Graph preview card (auto-copied into all 5 repos)
