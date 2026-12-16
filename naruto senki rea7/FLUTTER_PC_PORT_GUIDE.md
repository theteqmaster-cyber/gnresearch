# Naruto Senki - Flutter Linux & PC Port Guide

## Why a Flutter Port is the Perfect Choice
The original *Naruto Senki* Android game is bound to a 2014 32-bit ARM binary (`libcocos2dcpp.so`), preventing it from running natively on 64-bit Linux PC or 64-bit-only modern smartphones without complex emulators.

However, the game's actual content—characters, animations, hitboxes, skills, audio, and maps—is **100% data-driven** via standard modular files:
1. **Character Mechanics & Animation Sequencing**: `assets/Element/<Character>/<Character>.xml`
2. **Character & FX Texture Atlases**: `assets/Element/<Character>/<Character>.plist` + `.png`
3. **Sound Effects & Voice Lines**: `assets/Audio/<Character>/*.ogg`
4. **Battlefields & Stages**: `assets/*.tmx` (Tiled Map format)

By porting the engine runner to **Flutter** (using Flutter's Canvas or the **Flame** 2D engine):
- It runs natively on **Linux Desktop** (`flutter run -d linux`), Windows, macOS, Android (both 32-bit and 64-bit ARM64), and iOS.
- Direct keyboard support (WASD to move, J for combo, U/I/O for skills, Space for Ougi/Ultimate).
- Native 60/120 FPS rendering on modern displays with zero letterboxing or stretching.

---

## 1. Data Schema Reverse-Engineered

### A. Character Moveset XML (`<Character>.xml`)
Each character file contains an `<animation>` root with `<action>` tags:

```xml
<animation>
  <!-- Idle State & Base Character Attributes -->
  <action value="Idle">
    <date>
      <dateName type="attackType">Choji</dateName>
      <dateName type="attackValue">6000</dateName>    <!-- Base HP -->
      <dateName type="attackRangeX">51</dateName>     <!-- Hitbox Width -->
      <dateName type="attackRangeY">80</dateName>     <!-- Hitbox Height -->
      <coldName type="coldDown">224</coldName>        <!-- Cooldown / Recovery -->
    </date>
    <frame>
      <frameName>Choji_Idle_01.png</frameName>
      <eventName type="setDelay">10</eventName>       <!-- Frame duration in ticks -->
      <frameName>Choji_Idle_02.png</frameName>
      <eventName type="setDelay">10</eventName>
      <frameName>Choji_Idle_03.png</frameName>
      <eventName type="setDelay">10</eventName>
    </frame>
  </action>

  <!-- Walk Cycle -->
  <action value="Walk">
    <frame>
      <frameName>Choji_Walk_01.png</frameName>
      ...
    </frame>
  </action>

  <!-- Normal Attack Combo -->
  <action value="nAttack">
    <date>
      <dateName type="attackType">nAttack</dateName>
      <dateName type="attackValue">60</dateName>      <!-- Damage -->
      <dateName type="attackRangeX">0</dateName>
      <dateName type="attackRangeY">16</dateName>
    </date>
    ...
  </action>

  <!-- Special Skills (skill01 to skill05) -->
  <action value="skill01">
    <date>
      <dateName type="attackType">cBuff</dateName>
      <dateName type="attackValue">0</dateName>
      <coldName type="coldDown">15</coldName>         <!-- 15s cooldown -->
    </date>
    ...
  </action>
</animation>
```

### B. Texture Atlas (`.plist`)
Format: Standard Cocos2d TexturePacker format:
- `<key>frame</key><string>{{x, y}, {width, height}}</string>`
- `<key>offset</key><string>{offsetX, offsetY}</string>`
- `<key>sourceSize</key><string>{w, h}</string>`

---

## 2. Flutter Architecture Plan

```
lib/
├── core/
│   ├── atlas/
│   │   ├── plist_parser.dart        # Extracts sub-rectangles from .plist
│   │   └── sprite_atlas.dart        # Holds loaded dart:ui.Image + frames
│   ├── parser/
│   │   ├── character_xml_parser.dart# Parses <action>, frames, cooldowns, stats
│   │   └── action_model.dart        # CharacterAction, FrameInfo, HitboxData
│   └── audio/
│       └── sfx_manager.dart         # Plays .ogg clips via audioplayers / soloud
├── game/
│   ├── components/
│   │   ├── fighter_entity.dart      # State machine (Idle, Walk, Attack, Hurt, Dead)
│   │   ├── hitbox.dart              # Collision detection
│   │   └── projectile_entity.dart   # Bullets (Rasengan, Shuriken, Kunai)
│   ├── stage/
│   │   └── battlefield.dart         # Scrolling 2D background / lane
│   └── naruto_game_widget.dart      # Flutter CustomPainter / Flame game loop
└── ui/
    ├── hud_overlay.dart             # HP bar, Chakra bar, Skill buttons + cooldown timers
    └── keyboard_controller.dart     # Desktop input mapping
```

---

## 3. Desktop Keymapping
- **Movement**: `W`, `A`, `S`, `D` or `Arrow Keys`
- **Normal Attack (Combo)**: `J`
- **Skill 1**: `U`
- **Skill 2**: `I`
- **Skill 3**: `O`
- **Ougi / Ultimate 1**: `L`
- **Ougi / Ultimate 2**: `K`
