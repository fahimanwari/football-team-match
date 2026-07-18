# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for the Qt entry point (app_qt.py) — see
update-checklist.md Phase 7. This bundles app_qt.py (the current, actively
maintained UI), not the legacy app.py (Tkinter).

Run from the repo root:
    pyinstaller packaging/app_qt.spec

Produces a standalone folder build in dist/FootballSimulator/ with an executable
that runs without a separate Python/PySide6/matplotlib install on the target
machine. The build is platform-specific — build on the OS you're shipping to
(a Linux build won't run on Windows/macOS and vice versa).
"""

from pathlib import Path

block_cipher = None

# packaging/app_qt.spec -> repo root is one level up.
REPO_ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(REPO_ROOT / 'app_qt.py')],
    pathex=[str(REPO_ROOT)],
    binaries=[],
    datas=[
        # Bundles the example saved teams as a starting point; a coach's own
        # saves still go to a team_data/ folder next to the built executable
        # (persistence.team_storage.TeamStorage defaults to a relative path).
        (str(REPO_ROOT / 'team_data'), 'team_data'),
    ],
    hiddenimports=[
        'matplotlib.backends.backend_qtagg',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='FootballSimulator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='FootballSimulator',
)
