# iDevMight29K — Vercel Deployment & Google Search Indexing Checklist

## 1. Deploy All 5 Repos on Vercel (`$0` Free Hobby Tier)

Log into **https://vercel.com** → **Add New → Project** → import each GitHub repo under `theteqmaster-cyber`:

| GitHub Repo | Framework Preset | Build Command | Output Directory | Target Vercel Project Name / URL |
|---|---|---|---|---|
| `idevmight29k` | **Other** (Static) | *(leave blank)* | *(leave blank / `.`)* | `idevmight29k` → `https://idevmight29k.vercel.app` |
| `idevmight29kblog` | **Other** (Static) | *(leave blank)* | *(leave blank / `.`)* | `idevmight29kblog` → `https://idevmight29kblog.vercel.app` |
| `mphathisim` | **Other** (Static) | *(leave blank)* | *(leave blank / `.`)* | `mphathisim` → `https://mphathisim.vercel.app` |
| `siyapk` | **Other** (Static) | *(leave blank)* | *(leave blank / `.`)* | `siyapk` → `https://siyapk.vercel.app` |
| `vongaim` | **Other** (Static) | *(leave blank)* | *(leave blank / `.`)* | `vongaim` → `https://vongaim.vercel.app` |

> **Tip if a short Vercel name is taken:** If `siya.vercel.app` or `vongai.vercel.app` is already claimed globally on Vercel, just deploy as `siyapk.vercel.app` / `vongaim.vercel.app`, update that single URL in `data/ecosystem.json` + `data/team.json`, run `php build.php`, and run `./publish.sh push all "Sync live Vercel URLs"` — all 5 sites, cross-links, sitemaps, and JSON-LD graphs update automatically in 5 seconds!

---

## 2. Fast-Track Google Indexing (Google Search Console)

Once all 5 sites are live on Vercel:

1. Open **https://search.google.com/search-console** and add each live `https://...vercel.app` as a **URL Prefix** property.
2. Verify ownership using the **HTML tag** (`<meta name="google-site-verification" ...>`) — drop the verification tag into `templates/partials/head.php`, rebuild with `php build.php`, and push!
3. Under **Sitemaps** for each property, submit:
   - `https://idevmight29k.vercel.app/sitemap.xml`
   - `https://idevmight29kblog.vercel.app/sitemap.xml` *(indexes the homepage + every individual `/posts/<slug>/` article!)*
   - `https://mphathisim.vercel.app/sitemap.xml`
   - `https://siyapk.vercel.app/sitemap.xml`
   - `https://vongaim.vercel.app/sitemap.xml`
4. Use **URL Inspection → Request Indexing** on the homepage of all 5 sites + your top blog articles.
5. Link `https://idevmight29k.vercel.app` from your **`@idevmight29k`** bio on **LinkedIn, X/Twitter, TikTok, Instagram, and Facebook** — those external `sameAs` links confirm the Entity Knowledge Graph for Google!

