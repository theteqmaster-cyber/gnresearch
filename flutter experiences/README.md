# Flutter Experiences — Learning & Debugging Workspace

Clean, headache-free mobile development playground for **Flutter 3.44** + **Android Studio** + **Android 15 Emulator (`Flutter_Pixel_7`)**.

## Starter Folders (Clean Stock Templates — Ready for Your Code)
- `lab_01_basics/` — First widgets, state, and Dart practice (`lib/main.dart`)
- `lab_02_layouts/` — Rows, Columns, Cards, ListViews, and styling (`lib/main.dart`)
- `lab_03_navigation/` — Multi-screen routing, forms, and user interaction (`lib/main.dart`)

> Need another folder anytime? Run `./new-lab.sh lab_04_my_topic`

---

## One-Line Commands (Run from This Folder)

| Action | Command |
| :--- | :--- |
| **Install/Recreate Android Emulator** | `./setup-emulator.sh` *(downloads Android 14 x86_64 image ~687 MB & creates `Flutter_Pixel_7`)* |
| **Start Android Emulator** | `./start-emulator.sh` |
| **Run & Debug on Android (or USB phone)** | `./debug-run.sh lab_01_basics` |
| **Run Fast on Linux Desktop (0 wait!)** | `./debug-run.sh lab_01_basics --linux` |
| **Open a Lab in Android Studio** | `./open-studio.sh lab_01_basics` |
| **Create a New Lab Folder** | `./new-lab.sh lab_04_forms` |

---

## Live Debug Hotkeys (While `flutter run` Is Active)
- `r` — **Hot Reload** (instant UI update, keeps your app state)
- `R` — **Hot Restart** (fresh app restart in ~1 second)
- `p` — **Debug Paint** (shows padding/margin/layout boxes on screen)
- `w` — Dump the current widget tree in terminal
- `v` — Open **Flutter DevTools** (visual widget inspector & performance profiler)
- `q` — Stop debugging

---

## Useful CLI Commands (Available in Any New Terminal)
```bash
flutter doctor -v            # Check SDK, Android Studio, and toolchain health
flutter devices              # List running emulators / USB phones / desktop targets
flutter emulators            # List installed Android emulators
flutter analyze              # Check Dart syntax & lint warnings before running
flutter pub get              # Fetch packages after editing pubspec.yaml
flutter clean                # Clear build cache if Gradle ever gets stuck
adb devices                  # Confirm emulator or USB Android phone connection
adb logcat *:E               # Watch Android error logs live
```

---

## One-Time Android Studio Check (20 Seconds)
1. In Android Studio: **Settings → Plugins → Marketplace** → search **Flutter** → **Install** *(automatically installs Dart)* → **Restart IDE**.
2. Confirm **Settings → Languages & Frameworks → Flutter → Flutter SDK path** is `/home/mphatic/development/flutter`.
3. Open any lab folder (e.g. `lab_01_basics`), pick **`Flutter_Pixel_7`** in the top device bar, and hit **Run (▶)** or **Debug (🐞)**!

