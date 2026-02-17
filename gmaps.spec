# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for gmaps-scraper
Handles all hidden imports and data files properly
"""
import os
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

# Base configuration - assume spec is run from project root
ROOT_DIR = os.getcwd()
ENTRY_POINT = os.path.join(ROOT_DIR, 'scripts', 'entry_point.py')

# Collect all data files and binaries
datas = []
binaries = []
hiddenimports = []

# Collect Textual (already working)
tmp_ret = collect_all('textual')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

# Collect Rich (fixes Unicode data issue)
tmp_ret = collect_all('rich')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

# Additional Rich hidden imports for Unicode data
hiddenimports += [
    'rich._unicode_data.unicode17-0-0',
    'rich._unicode_data.unicode16-0-0',
    'rich._unicode_data.unicode15-0-0',
    'rich._unicode_data.unicode14-0-0',
    'rich._unicode_data.unicode13-0-0',
    'rich._unicode_data.unicode12-1-0',
    'rich._unicode_data.unicode12-0-0',
    'rich._unicode_data.unicode11-0-0',
    'rich._unicode_data.unicode10-0-0',
    'rich._unicode_data.unicode9-0-0',
    'rich._unicode_data.unicode8-0-0',
    'rich._unicode_data.unicode7-0-0',
    'rich._unicode_data.unicode6-2-0',
    'rich._unicode_data.unicode6-1-0',
    'rich._unicode_data.unicode6-0-0',
    'rich._unicode_data.unicode5-2-0',
    'rich._unicode_data.unicode5-1-0',
    'rich._unicode_data.unicode5-0-0',
]

# Collect other packages
for pkg in ['click', 'questionary', 'pydantic', 'playwright']:
    try:
        tmp_ret = collect_all(pkg)
        datas += tmp_ret[0]
        binaries += tmp_ret[1]
        hiddenimports += tmp_ret[2]
    except Exception:
        pass  # Package might not be installed

# Additional hidden imports
hiddenimports += [
    'gmaps_scraper.models',
    'gmaps_scraper.database',
    'gmaps_scraper.scraper',
    'gmaps_scraper.presets',
    'gmaps_scraper.tui',
    'gmaps_scraper.cli',
]

# Pydantic hidden imports
hiddenimports += collect_submodules('pydantic')
hiddenimports += [
    'pydantic.deprecated.decorator',
    'pydantic.json_schema',
    'pydantic.v1',
]

# Playwright hidden imports
hiddenimports += [
    'playwright.sync_api',
    'playwright.async_api',
    'playwright._impl._driver',
    'playwright._impl._connection',
    'playwright._impl._browser',
    'playwright._impl._page',
]

# Optional: Bundle Playwright browsers
if os.environ.get('BUNDLE_PLAYWRIGHT') == '1':
    print("[spec] Bundling Playwright browsers...")
    BROWSERS_DIR = os.path.join(ROOT_DIR, '.build', 'playwright-browsers')
    if os.path.exists(BROWSERS_DIR):
        datas.append((BROWSERS_DIR, 'playwright-browsers'))
        print(f"[spec] Added browsers from {BROWSERS_DIR}")
    else:
        print(f"[spec] Warning: Browsers directory not found at {BROWSERS_DIR}")
        print("[spec] Run: PLAYWRIGHT_BROWSERS_PATH=.build/playwright-browsers playwright install chromium")

# Create Analysis
a = Analysis(
    [ENTRY_POINT],
    pathex=[os.path.join(ROOT_DIR, 'src')],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='gmaps',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
