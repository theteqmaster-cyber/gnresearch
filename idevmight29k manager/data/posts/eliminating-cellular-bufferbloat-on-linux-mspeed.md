When your terminal freezes for 12 full seconds every time a background git push or package upload starts, it is tempting to blame raw ISP bandwidth. During a deep Linux network audit on a TelOne Zimbabwe 4G LTE uplink (`ZTE MF935`), we discovered the real culprit was **severe cellular bufferbloat**, **Wi-Fi power-save cycling**, and **dual-interface ARP flux** — not raw line speed.

We packaged the entire diagnosis and reproducible fix toolkit into [MSpeed](https://github.com/theteqmaster-cyber/mspeed).

## What the Telemetry Actually Showed

Running `mspeed-diag.sh` exposed four compounding bottlenecks:

- **12.3-Second Bufferbloat Under Load:** Idle ping to `1.1.1.1` was a crisp ~26 ms, yet as soon as ~190 KB queued inside Linux's default `cubic` TCP socket Send-Q, latency exploded to **10,337–12,360 ms**.
- **Dual-Interface ARP Flux:** Having USB tethering and Wi-Fi connected simultaneously to the same LTE router created asymmetric routing where Wi-Fi throughput collapsed to `0 B/s`.
- **Intel Wi-Fi Power-Save Spikes:** Power management sleep/wake cycles caused **45.8 ms** local gateway jitter on a router sitting inches away.
- **Modem DNS Relay Lag:** Proxying uncached lookups through the router's lightweight `192.168.0.1:53` relay added **80–120 ms** to every first connection.

## The Linux Kernel Fixes That Worked

Applying `optimize-network.sh` transformed interactive responsiveness immediately without changing ISP plans:

- **TCP BBR + `fq` Queue Discipline + `tcp_notsent_lowat`:** Switching congestion control from `cubic` to `bbr` and capping unsent kernel socket buffers dropped ping under upload from **12,360 ms down to ~35–55 ms**.
- **Disable Wi-Fi Power Management:** Cut local gateway ping from **45.8 ms to 3.1 ms**.
- **Single Active Uplink + Direct DNS + Cellular Keepalive:** Eliminated ARP flux, shaved ~100 ms off DNS lookups, and kept LTE radio states warm with `telone-keepalive.sh` — with a clean `restore-defaults.sh` rollback script always ready.

> Fast internet is not only about megabits per second — on cellular uplinks, controlling queue depth and latency is what makes remote engineering feel instant.

Inspect the full benchmark report and Linux tuning scripts at [github.com/theteqmaster-cyber/mspeed](https://github.com/theteqmaster-cyber/mspeed) and explore related dual-interface experiments in [SpecSpan](https://github.com/theteqmaster-cyber/specspan) or [mphathisi.com](https://mphathisi.com).
