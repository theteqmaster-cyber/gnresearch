# Technovation I See NUST 5D — v2 (Reality & Dimensions First)

**NUST 3D & VR Club — 1:1 Google Earth Calibrated Modular Twin & Offline Architectural Studio**  
True-scale **1:1 metric Blender 4.2.9 LTS** greybox architectural twin of the **NUST Technovation Centre**, **Pedestrian Boulevard**, **South Roundabout & White-Sphere Garden**, and the **Unfinished NUST Library** (visual backdrop across the boulevard), paired with a **100% offline Architectural Studio** and **Restricted Real-Life WebXR Walkthrough** built for Intel i5 / Intel UHD 620 laptops.

---

## Quick Launch Commands

Run from `/home/mphatic/Desktop/gnresearch/tehcnovation i see nust 5d/`:

1. **Launch 100% Offline Studio & Walkthrough Server (`http://127.0.0.1:8095`)**
   ```bash
   ./viewer/serve.sh
   ```
   - **NUST 5D Architectural Studio** → **http://127.0.0.1:8095/studio/**
     - Toggle the **1:1 Calibrated Google Earth Satellite Underlay** (`0%–100%` opacity) right beneath all 10 modular `.glb` zones!
     - Jump to **8 Real Photo-Match Camera Pins** with side-by-side reference photos (`134617`, `134640`, `134643`, `134648`, `134704`, `132837`, Unfinished Library).
     - Inspect **`1.72 m` Human Scale Dummies**, **10 m metric grid**, walkable zone bounds, live module dimensions, and **live Studio Fine-Tuning** (X/Y/Z, yaw, scale, height scale) that saves straight to the live Walkthrough Viewer!
     - Runs on **0-FPS Idle On-Demand Rendering** (0% GPU while inspecting).
   - **Restricted 1:1 Offline Walkthrough & WebXR VR** → **http://127.0.0.1:8095/viewer/**
     - Walk freely up & down **Pedestrian Boulevard** between the Technovation Centre and the colossal **Unfinished NUST Library**, climb the **`7.21 m` front steps**, walk through the **5.2 m double-height breezeway** past the **real 3D Monument Wall** & **VR Lab storefront**, and stand right at the **`0.95 m` short brick blocking wall** overlooking the entire split-level courtyard (**Giant Chessboard, 7 benches, Raised Stage Plaza, Circular Turf Drum & Double-Height Turquoise Glass Atrium**).
     - **Zero fake yellow caution tape** — natural axis-slide collision boundaries enforce real-life unfinished access smoothly.
     - **Zero external CDN links** — 100% offline vendored Three.js r160, native WebXR `Enter VR`, split-screen `Cardboard VR`, `Eco 30 FPS`, and `0-FPS` tab sleep.

2. **Open Master Modular Blender File (`10 Outliner Collections`)**
   ```bash
   ./open-blender-v2.sh
   ```

3. **Rebuild All 10 Modular GLBs from Script**
   ```bash
   ./rebuild-v2.sh
   ```

---

## 10 Modular 1:1 Architectural Zones (`exports/modules/`)

| Module | Real Measured Scope |
|---|---|
| `01_site_boulevard_roundabout.glb` | Calibrated `260×220 m` site plinth, `84 m` Pedestrian Boulevard, `7.21 m` entrance walkway, South Roundabout & SE White-Sphere Garden |
| `02_tech_east_entrance_wing.glb` | `74 m` East frontage, 9 terrazzo steps, opening plaque, black-plinth colonnade, `5.2 m` sloped breezeway, 3D stepped-rib Monument Wall, VR Lab storefront & `0.95 m` short blocking brick wall |
| `03_tech_courtyard_lower_chess.glb` | Sunken courtyard (`-0.15 m`), giant 8×8 outdoor chessboard, triangular turf wedges, South yellow-plinth cream colonnade & 7 benches |
| `04_tech_courtyard_upper_stage.glb` | Retaining wall, 5 concrete steps, raised tiled stage plaza (`+0.85 m`) & circular stone-clad turf drum |
| `05_tech_courtyard_glass_atrium.glb` | North 3-bay double-height turquoise glass curtain wall atrium (steps + ramp) & West 3-bay recessed red-brick courtyard wing |
| `06_tech_nw_curved_arc_wing.glb` | Iconic `105 m` sweeping curved NW arc wing & triangular silver roof wedge |
| `07_tech_sw_wing_and_skylight_hall.glb` | `68 m` angled SW wing (`-30°`), `3 × 2` skylight exhibition hall & SE upper corner balcony overlooking the White-Sphere Garden |
| `08_tech_stairs_and_upper_galleries.glb` | Upper floor slabs (`+5.2 m`), turquoise horizontal-bar railings & open courtyard gallery staircase |
| `09_tech_elevated_truss_roofs.glb` | `66 m` arched silver East roof & U-shaped elevated blue steel-truss courtyard canopies |
| `10_unfinished_nust_library.glb` | Visual-only `11,449 m²` Unfinished NUST Library across Pedestrian Boulevard — stepped 4-storey concrete/brick West facade, `30 m` open circular rotunda & sweeping radial fan slabs |
