## Inspiration

Across Zimbabwe, two silent everyday problems drain household savings and put families at risk:

1. **Mobile-money social engineering & brand impersonation**: Fraudsters spoof official **Econet** and **EcoCash** alerts from personal `+263` numbers, circulate fake *"20GB Free Birthday Data"* links and bogus *"24-hour EcoCash investment"* posts on WhatsApp and Facebook, and disguise `*151*` USSD debit codes to harvest PINs and OTPs.
2. **Counterfeit everyday goods**: Counterfeit drinks (such as refilled Mazoe cordials), repackaged groceries, and toxic skin creams bearing fake *"MCAZ Approved"* stamps cost Zimbabwe an estimated **\$1.2B annually** (~8.12% of GDP), with over **21% of consumers** having unknowingly used fake goods.

Global security apps don't understand Zimbabwean shortcodes (`151`, `114`, `111`), local factory lot grammars, wholesale pricing floors, or Zimbabwe's linguistic diversity. **EXORNET** was built to turn trust verification into a simple, two-second habit anyone in Zimbabwe can use—in their own language.

## What it does

**EXORNET** is a conversational web and mobile-web consumer safety shield ([idevmight.mphathisi.com](https://idevmight.mphathisi.com)) that protects Zimbabweans across two core pillars:

- **Verify a Scam / Message**: Paste a suspicious SMS, link, caller story, or upload a **WhatsApp/Facebook screenshot**. EXORNET scrubs sensitive EcoCash PINs/OTPs and Zimbabwe National IDs on-edge before checking, reads text directly inside uploaded screenshots via **in-browser OCR**, and scores sender spoofing, lookalike phishing domains (`.live`, `.shop`, `.xyz`, `.top`), disguised `*151*` USSD debits, giveaway/investment traps, and urgency pressure.
- **Verify a Product**: Upload a product photo, scan a barcode/QR code (via native `BarcodeDetector` plus a **ZXing JS fallback** for Firefox), or enter a batch code, hologram serial, or price paid across **14 everyday Zimbabwean SKUs** (Mazoe Orange & Blackberry, Coca-Cola, Cascade, Nivea, Vaseline, Pfuko Maheu, Huletts Sugar, ZimGold & D'Lite Cooking Oil, Gloria Flour, Cerevita, Paracetamol, and Amoxicillin). EXORNET checks GS1 EAN-13 modulo-10 math, factory lot regexes, cloned hologram scan velocity across cities, wholesale price floors, MCAZ-banned ingredients (`hydroquinone`, `mercury`), and visual authenticity checkpoints—**never issuing a false "Likely Genuine" score** from a front-bottle photo alone.
- **Calm, Single-Color Risk Index & All 16 Official Languages of Zimbabwe**: Every verification returns a clear, single-color `0–100` likelihood meter (`emerald`, `teal`, `amber`, `orange`, `rose`) with 2–3 plain-language reasons—switching cleanly across **all 16 official languages of Zimbabwe** (Constitution Section 6: English, Shona, Ndebele, Chewa, Chibarwe, Kalanga, Koisan, Nambya, Ndau, Shangani, Zimbabwean Sign Language Visual Mode, Sotho, Tonga, Tswana, Venda, and Xhosa).
- **Sustainable Access & Anti-Abuse Protection**: Guests get **10 free daily checks** without signing in, protected by a multi-layer IP, `/24` subnet, signed `HttpOnly` cookie, and browser-fingerprint guard, plus escalating burst cooldowns and a per-IP AI token fuse. Creating a free account unlocks **25 checks/day**, with **Exornet Plus (\$2/mo via EcoCash/ZiG)** and **Business & Brand Shield (\$19/mo)** supporting sustainable commercial growth.

## How we built it

- **Backend & Sovereign AI Architecture**: Lightweight pure **PHP 8.3+** deployed on **Vercel Serverless (`vercel-php`)** with an embedded **SQLite WAL** registry (`products`, `recalled_batches`, `unit_serials`, `serial_scans`, `threat_indicators`, `ai_cache`, `users`, `quota_daily`, `ip_blocks`).
- **4-Gate Verification Pipeline**:
  1. **Gate 0 (CDPA On-Edge Privacy)**: Redacts PINs, OTPs, balances, and Zim National IDs and hashes reporter/IP identifiers with salted HMAC-SHA256.
  2. **Gate 1 (Zero-Token Deterministic Forensics)**: Instant shortcode/domain/USSD analysis, GS1 EAN-13 checksums, factory lot regexes, multi-city cloned-QR velocity checks, and curved-bottle OCR noise filtering.
  3. **Gate 2 (Token-Frugal CAIMEx Router)**: Integrates with **Cassava AI's CAIMEx API** (`api.caimex.ai/v1`) with SQLite response caching and a hard per-IP live-token fuse so repeated queries cost zero tokens and no single user can drain API credits.
  4. **Gate 3 (Interactive Multi-Turn Assistant)**: Separates natural conversation (*"hi"*, *"mhoro"*, *"why?"*, *"in Shona"*) from checks, auto-routes cross-mode queries, and remembers the active product brand across follow-up turns.
- **Frontend & On-Device Vision**: Responsive Swiss-Line UI with dark/light modes, Flutter-inspired mobile navigation dock, contrast-enhanced in-browser **Tesseract.js** OCR, native `BarcodeDetector` + **ZXing** barcode scanning, and zero heavy JS frameworks.

## Challenges we ran into

- **Curved-bottle OCR noise causing false confidence**: Early product photo tests showed raw OCR reading symbol noise off curved Mazoe bottles and falsely defaulting to `0/100 Likely Genuine`. We built a dedicated OCR noise filter (`exr_filter_ocr_text`) and a strict **zero-false-genuine integrity rule** that requires mathematical, registry, or guided physical proof—offering tailored Mazoe *"Original"* banner & seal follow-up buttons when only a front label is visible.
- **Cross-browser barcode scanning**: Firefox lacks the native `BarcodeDetector` API, so we added lazy-loaded `@zxing/library` decoding plus contrast preprocessing directly in the browser.
- **Preventing quota bypass & AI token burn on serverless**: On stateless serverless functions, `localStorage` counters are trivial to clear and `/tmp` resets on cold starts. We combined server-side SQLite IP + `/24` subnet tracking with **HMAC-signed `HttpOnly` quota & device cookies**, sliding-window burst blocks, and a live CAIMEx token fuse.

## Accomplishments that we're proud of

- Shipping a **live, fast, mobile-ready production web app** at [idevmight.mphathisi.com](https://idevmight.mphathisi.com) with a dedicated demo, video showcase, 5-slide pitch deck, and transparent pricing page.
- Supporting **all 16 official languages of Zimbabwe**—including a dedicated **Zimbabwean Sign Language (ZSL) Visual Mode**—across both the UI and safety verdicts.
- Passing **16/16 automated end-to-end verification tests** covering real Zimbabwean scam screenshots, noisy curved-bottle Mazoe photos, cloned QR velocity, all 16 languages, 10/day guest quota enforcement, Incognito IP anti-bypass, account upgrades, and burst flood blocking.
- Staying **100% honest about scope**: clearly distinguishing our working Web & Mobile Web App built today from our upcoming **WhatsApp Bot & Zero-Data USSD** roadmap.

## What we learned

- Combining deterministic local forensics (shortcodes, EAN-13 checksums, lot regexes, scan velocity, OCR noise filtering) **before** LLM reasoning makes sovereign AI faster, far cheaper, more transparent, and immune to dangerous hallucinations.
- Honest uncertainty (*"Need Back Label / Proof"* with clear next steps) builds far more real consumer trust than guessing *"Genuine"* from a blurry photo.
- Designing unit economics and IP-level abuse protection from Day 1 is essential when building public-facing AI tools in emerging markets.

## What's next for EXORNET

- **WhatsApp Verification Bot**: Forward suspicious messages or product photos directly inside WhatsApp for instant replies in any of Zimbabwe's 16 official languages.
- **Zero-Data USSD Channel (`*xxx#`)**: Extend scam number & batch-code verification to feature-phone and rural users with zero mobile data required.
- **Manufacturer & Regulator Pilots**: Partner with Econet, EcoCash Risk Ops, local Zimbabwean FMCG brands, CPC, MCAZ, and SAZ to onboard live factory batch feeds and real-time counterfeit hotspot alerts.

