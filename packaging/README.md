# Building a standalone executable

This bundles `app_qt.py` (the current, actively maintained Qt UI) into a
standalone folder that runs without a separate Python install — see
`update-checklist.md` Phase 7.

## Build

```bash
pip install pyinstaller
pyinstaller packaging/app_qt.spec
```

The result is `dist/FootballSimulator/` — copy that whole folder to distribute
it; `FootballSimulator` (or `FootballSimulator.exe` on Windows) inside it is the
executable. `dist/` and `build/` are git-ignored (they're large, platform-specific
build output, not source).

## Platform notes

- **Build on the OS you're shipping to.** PyInstaller bundles native libraries;
  a Linux build won't run on Windows/macOS and vice versa.
- **Linux:** if the built executable fails to start with a missing
  `libxcb-cursor.so.0` or `libtiff.so.5` error, install the system packages
  Qt's platform plugin needs (Debian/Ubuntu: `sudo apt install libxcb-cursor0
  libtiff6`) — these are OS-level shared libraries PyInstaller can't bundle,
  not a build error. The build itself was validated end-to-end on Debian/Ubuntu
  (build + real launch, `QT_QPA_PLATFORM=offscreen ./dist/FootballSimulator/
  FootballSimulator` confirmed the process starts and stays running).
- The example teams in `team_data/` are bundled alongside the executable in
  `dist/FootballSimulator/_internal/team_data/`; a coach's own saves go to a
  `team_data/` folder created next to wherever they run the executable from.
