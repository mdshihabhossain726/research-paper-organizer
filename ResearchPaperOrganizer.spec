# PyInstaller spec for Research Paper Organizer .
# Build with: python -m PyInstaller --noconfirm --clean ResearchPaperOrganizer.spec
# PyQt6 WebEngine resources are collected explicitly for reliable Windows builds.
from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = []
binaries = []
hiddenimports = ["docx", "lxml.etree", "PyQt6.QtSvg"]
datas += collect_data_files("docx")   # python-docx default templates
for package in ("PyQt6.QtWebEngineCore", "PyQt6.QtWebEngineWidgets"):
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports

a = Analysis(
    ["main.py"],
    pathex=["member1_core_data", "member2_visuals", "member3_shortcodes_preview_editor",
            "member4_leader_app_ui", "member5_citations_export"],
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
    [],
    exclude_binaries=True,
    name="ResearchPaperOrganizer",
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
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ResearchPaperOrganizer",
)
