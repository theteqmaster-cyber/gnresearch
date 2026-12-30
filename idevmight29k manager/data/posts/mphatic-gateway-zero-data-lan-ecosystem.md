Mobile data is expensive, yet most modern tools bounce files, music, study PDFs, and whiteboard sketches through distant overseas servers — even when your laptop and phone are sitting 30 centimeters apart on the same Wi-Fi hotspot.

[Mphatic Gateway](https://github.com/theteqmaster-cyber/mphatic-gateway) flips that model completely. Built on a lightweight Linux + Apache + PHP + Python stack (`mphatic.local`), it turns a single laptop into a high-speed, zero-data local cloud serving **both browser studios and 7 native Flutter Android companion apps**.

## One Command Deck, Every Local Service

When you open the Gateway dashboard, you get live Central Intelligence telemetry (CPU, RAM, disk, and LAN nodes), **The Morning Press** (a 24-hour cached AI daily brief), a live 48-hour **Timio** study mirror synced from Zwanane, and one-click access to every local service:

- **iLearn Bridge & Cannai mRead:** Read-only mirror of Zwanane/NoTak/Ulwazi paired with [ilearn-flutter](https://github.com/theteqmaster-cyber/ilearn-flutter) and [mread-flutter](https://github.com/theteqmaster-cyber/mread-flutter).
- **MSpot & MFlix:** Zero-data local music and cinema streaming paired with [mspot-flutter](https://github.com/theteqmaster-cyber/mspot-flutter) (featuring QLinker smart queues) and [mflix-flutter](https://github.com/theteqmaster-cyber/mflix-flutter).
- **MShare & mBoard:** Instant Wi-Fi file rooms for print-shop speed ([mshare-flutter](https://github.com/theteqmaster-cyber/mshare-flutter)) and zero-latency WebSocket whiteboard syncing ([mboard-flutter](https://github.com/theteqmaster-cyber/mboard-flutter)).
- **MSpin & SoarT:** Offline NUST Computer Science exam drill decks ([mspin](https://github.com/theteqmaster-cyber/mspin) / [mspin-flutter](https://github.com/theteqmaster-cyber/mspin-flutter)) and a Three.js + Blender 3D browser game studio ([soart](https://github.com/theteqmaster-cyber/soart)).

## Solving Real LAN Friction: ARP Warmup & Offline SVG QR Pairing

Local-network apps usually fail because typing raw IP addresses like `192.168.0.10` on a phone is painful, and Android mDNS discovery can stall on budget routers.

To make pairing instant, we engineered:

- **Offline HMAC-Signed QR Tickets:** Authenticated PC sessions mint short-lived HMAC-SHA256 pairing URIs rendered locally as crisp inline SVGs — scan once with any companion Flutter app and you are paired.
- **Strict LAN-Only Pairing Guard:** Even when remote tunnel access is enabled, pairing is strictly locked to physical local LAN subnets (`enforcePairingLocalOnly`) so no external internet client can ever initiate a handshake.
- **Outside-Webroot Secret Hygiene:** Master authentication secrets are loaded strictly from outside the Apache document root so configuration files can never be served over HTTP.

> Designing for constrained networks forces cleaner engineering: smaller payloads, tighter caching, stronger local security, and sub-second latency.

Browse the Gateway Core at [github.com/theteqmaster-cyber/mphatic-gateway](https://github.com/theteqmaster-cyber/mphatic-gateway) and see the full portfolio at [mphathisi.com](https://mphathisi.com).
