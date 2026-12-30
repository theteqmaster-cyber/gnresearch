Most indie browser games either settle for flat 2D sprites or ship 150 MB asset bundles that never finish loading over mobile Wi-Fi. When we built [SoarT](https://github.com/theteqmaster-cyber/soart), we wanted full 3D maritime world exploration, procedural ocean physics, animated characters, a cabin diary, and interactive cinema scenes running smoothly right in a local browser.

## Procedural Blender Pipelines Over Bloated Hand-Packed Scenes

Instead of manually clicking through dozens of one-off meshes, SoarT uses **13 deterministic Python scripts for Blender** (`build_ship.py`, `build_island.py`, `build_cabin_v4.py`, `build_pirate_ship.py`, `build_staff_3d.py`, and more) to synthesize modular geometry and export optimized `.glb` assets cleanly.

- **Reproducible Geometry:** Changing hull proportions, mast rigging, or cabin lighting is a code edit and re-run rather than hours of destructive mesh sculpting.
- **Clean Git Hygiene:** Heavy rendered textures, audio stems, and large binary `.glb` exports stay outside source control while every procedural generator script and Three.js renderer stays versioned cleanly.

## Layered Three.js WebGL Architecture

Inside the browser runtime, SoarT separates world simulation from individual experience renderers:

- **Ocean & Ship Core:** Custom WebGL ocean surface simulation paired with modular ship, pirate fleet, and island scene renderers.
- **Interactive Storytelling Surfaces:** Dedicated cabin interior, crew diary, sea map, cinema sequence, and staff renderers let gameplay flow directly into narrative moments without jarring page reloads.
- **Built-In QA Studio:** A lightweight local Python game server and browser QA harness let us inspect shaders, inspect camera rigs, and verify performance frames locally on standard laptop integrated graphics.

> Procedural pipelines let a single systems architect build rich 3D worlds without needing a 40-person art department.

Explore the full Three.js engine and Blender script suite at [github.com/theteqmaster-cyber/soart](https://github.com/theteqmaster-cyber/soart) or visit [mphathisi.com](https://mphathisi.com).
