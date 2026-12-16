# M.P.A.S Ecosystem — Cloudflare Subdomains & Codebase Mapping

| Subdomain | Type | Target / Provider | Local Codebase Path | Git Remote | Framework / Stack | Role / Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **mphathisi.com** / **www** | CNAME (DNS only) | Vercel (`db98f11e...`) | `/home/mphatic/Desktop/teqmaster` | `theteqmaster-cyber/teqmaster.git` | Vanilla HTML5 / CSS3 / Modern JS | Master Digital Identity Hub & Portfolio |
| **cv.mphathisi.com** | CNAME (DNS only) | Vercel (`3fb424ef...`) | `/home/mphatic/Desktop/old 1/mphathisi` | `theteqmaster-cyber/mphathisi.git` | PHP (Vercel Serverless `vercel-php`) | Interactive CV & Credentials Showcase |
| **idevmight.mphathisi.com** | CNAME (DNS only) | Vercel (`6dbb9883...`) | `/home/mphatic/Desktop/idevmight` | `theteqmaster-cyber/idevmight.git` | React + Vite + Tailwind CSS | Developer Tutorials, Demos & Yallo AI companion |
| **notak.mphathisi.com** | Tunnel (Proxied) | Cloudflare Tunnel (`gateway-tunnel`) | `/var/www/html/` (Gateway) & `/home/mphatic/Desktop/notak3` | `theteqmaster-cyber/notak3.git` | Apache / PHP Gateway (Proxy) & React Markdown | Local Gateway / WebApp Portal & Note Workspace |
| **notak2.mphathisi.com** | R2 (Proxied) | Cloudflare R2 Bucket (`notak2`) | *N/A (Cloud Storage)* | Cloudflare R2 | S3-Compatible Object Store | Media Assets & Streaming Zero-Egress Vault |
| **okotunes.mphathisi.com** | CNAME (Proxied) | Render (`okotunes.onrender.com`) | `/home/mphatic/Desktop/okotunes` | `theteqmaster-cyber/okotunes.git` | PHP 8.2 + Web Audio DSP + Lore AI | Spatial 3D Audio & Sovereign Intelligence Studio |
| **service.mphathisi.com** | CNAME (DNS only) | Vercel (`286f6952...`) | `/home/mphatic/Desktop/uptime` | `theteqmaster-cyber/uptime.git` | Next.js 14 (App Router) + TypeScript | Real-Time Fleet Health & Uptime Dashboard |
| **studybreak.mphathisi.com** | CNAME (DNS only) | Vercel (`bbae37d3...`) | `/home/mphatic/Desktop/studybreak` | `theteqmaster-cyber/studybreak.git` | Vanilla JS / PWA + LocalStorage | Kyūkei (休憩) Deep Study Sprint Timer |
| **mphathisi.com (MX)** | MX (DNS only) | Cloudflare Mail Routing | *Cloudflare MX* | *N/A* | Cloudflare Email Routing | `dev@mphathisi.com` inbound email forwarding |

