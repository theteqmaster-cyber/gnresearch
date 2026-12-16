# Naruto Senki: Ultimate Ninja Storm 4 (Reverse Engineering & Modernization Plan)

## 1. APK Architecture Dissected

- **Game Engine**: Cocos2d-x (C++ native engine compiled as `lib/armeabi/libcocos2dcpp.so`).
- **Target Platform**: Android 2.2+ (`minSdkVersion: 8`, no explicit `targetSdkVersion`).
- **Mod Base**: "V2 Hacked by Tiger" (a community mod of Zakume's original *Naruto Senki*).
- **Mod Mechanism**:
  - Unlocked characters and pre-set save data are packed inside `assets/res.bin` (which unzips into `/data/data/net.Zakume.game/` on first run).
  - Character stats, skills, attack ranges, bullet trajectories, and cooldowns are stored in **clean XML files** in `assets/Element/`.
  - Sprites and textures are Cocos2d-x PNG and plist files in `assets/`.
  - Smali Java wrapper: `net.zakume.game.NarutoSenki` extends `org.cocos2dx.lib.Cocos2dxActivity`.

---

## 2. Issues on Modern Android Devices & Solutions

| Issue | Cause | Fix / Solution |
| :--- | :--- | :--- |
| **Install Blocked on Android 14+** | `minSdkVersion: 8` with no target SDK triggers `INSTALL_FAILED_DEPRECATED_SDK_VERSION`. | Set `targetSdkVersion` to 28-33 in `AndroidManifest.xml` and `apktool.yml`. |
| **Black Borders / Letterboxing** | Modern phones are 19.5:9 or 20:9. Android assumes old 4:3 or 16:9 bounds for legacy apps. | Add `<meta-data android:name="android.max_aspect" android:value="2.4" />` and `android:resizeableActivity="true"` in the Manifest. |
| **Display Cutout / Notch Overlap** | Camera punch-holes can cut off game UI elements or health bars. | Configure window flags for `LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES` or enable sticky immersive full-screen. |
| **Adware Crashes & Permission Bloat** | Old 2014 Chinese adware (`net.youmi.android`) requests location, phone state, etc., and crashes when servers don't respond. | Strip out the Youmi ad receivers, services, and unnecessary permissions (`ACCESS_FINE_LOCATION`, `READ_PHONE_STATE`). |
| **Save Data Pathing (`TigerRestore`)** | Hardcodes `/data/data/` which can fail on Android with multi-user storage (`/data/user/0/`). | Update Smali to use `Context.getFilesDir()` / `getApplicationInfo().dataDir`. |
| **32-bit Architecture (`armeabi`)** | Modern flagship phones (Pixel 7+, Galaxy S24 Snapdragon) are 64-bit-only. | Can be run on devices supporting 32-bit ARM (Dimensity, earlier Snapdragons) or via 32-bit translation environments. |

---

## 3. What You Can Tweak & Customize

1. **Character Mechanics & Balancing**:
   - `assets/Element/<Character>/<Character>.xml`: Edit base HP, attack power, cooldown delays (`coldDown`), range, skill effects.
   - Example (`assets/Element/Choji/Choji.xml`): Modify `<dateName type="attackValue">6000</dateName>` or `<coldName type="coldDown">224</coldName>`.
2. **Visuals & Audio**:
   - Add/replace character sprite sheets (`.png` / `.plist`).
   - Swap voice lines and sound effects (`assets/Audio/`).
3. **UI & Menus**:
   - Clean up the launcher dialogs and ad banners.
