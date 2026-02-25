""" 
Build Script for 7Star Battery Shop POS v2.5
Creates a standalone executable using PyInstaller (--onedir mode)

Usage:
    python exe.py

This will create a 'dist/7StarBatteryShop' folder containing:
    - 7StarBatteryShop.exe (main executable)
    - config.py (shop configuration)
    - icons/ folder (with logo and icon)
    - bills/ folder (for storing generated bills)
    - khata_statements/ folder (for khata PDF statements)
    - All required DLLs and dependencies

Version: 2.5 (February 25, 2026)
Changes:
    - Day Book payment method filter (Cash, Card, Online, Khata)
    - Bill Back only restocks (no warranty record created)
    - Warranty PDF header matches standard bills
    - User name field in bills (shows on invoice)
    - Khata bills search by bill number and status filter (Due/Partial/Paid)
    - All text wrapped in warranty PDF table
    - Production ready for multi-shop deployment
"""

import os
import sys
import shutil
import subprocess

# Fix Unicode output on Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')


def build_exe():
    """Build the executable using PyInstaller"""

    # Get the current directory
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Clean previous builds
    dist_dir = os.path.join(base_dir, "dist")
    build_dir = os.path.join(base_dir, "build")

    print("=" * 60)
    print("  7Star Battery Shop - EXE Builder v2.5")
    print("=" * 60)

    # Clean old builds
    print("\n[1/6] Cleaning previous builds...")
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
        print("  ✓ Removed old dist folder")
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)
        print("  ✓ Removed old build folder")
    
    # Clean old spec file
    spec_file = os.path.join(base_dir, "7StarBatteryShop.spec")
    if os.path.exists(spec_file):
        os.remove(spec_file)
        print("  ✓ Removed old spec file")

    # PyInstaller command for --onedir mode
    print("\n[2/6] Running PyInstaller...")

    pyinstaller_cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=7StarBatteryShop",
        "--onedir",                          # Create a directory with exe and dependencies
        "--windowed",                        # No console window
        "--icon=icons/7star.ico",            # Application icon

        # Add data files
        "--add-data=icons;icons",            # Include icons folder
        "--add-data=config.py;.",            # Include config.py in root
        "--add-data=config_loader.py;.",    # Include config_loader module
        "--add-data=database;database",      # Include database folder (for models)
        "--add-data=windows;windows",        # Include windows folder

        # Hidden imports - Core
        "--hidden-import=config",            # Shop configuration (fallback)
        "--hidden-import=config_loader",     # Dynamic config loader

        # Hidden imports - PySide6
        "--hidden-import=PySide6",
        "--hidden-import=PySide6.QtCore",
        "--hidden-import=PySide6.QtGui",
        "--hidden-import=PySide6.QtWidgets",
        "--hidden-import=PySide6.QtPrintSupport",

        # Hidden imports - SQLAlchemy
        "--hidden-import=sqlalchemy",
        "--hidden-import=sqlalchemy.orm",
        "--hidden-import=sqlalchemy.orm.query",
        "--hidden-import=sqlalchemy.orm.session",
        "--hidden-import=sqlalchemy.orm.relationships",
        "--hidden-import=sqlalchemy.engine",
        "--hidden-import=sqlalchemy.dialects.sqlite",

        # Hidden imports - openpyxl (Excel support)
        "--hidden-import=openpyxl",
        "--hidden-import=openpyxl.styles",
        "--hidden-import=openpyxl.styles.fonts",
        "--hidden-import=openpyxl.styles.fills",
        "--hidden-import=openpyxl.styles.borders",
        "--hidden-import=openpyxl.styles.alignment",
        "--hidden-import=openpyxl.utils",
        "--hidden-import=openpyxl.workbook",
        "--hidden-import=openpyxl.worksheet",
        "--hidden-import=openpyxl.drawing",
        "--hidden-import=openpyxl.drawing.image",

        # Hidden imports - reportlab (PDF generation)
        "--hidden-import=reportlab",
        "--hidden-import=reportlab.lib",
        "--hidden-import=reportlab.lib.colors",
        "--hidden-import=reportlab.lib.pagesizes",
        "--hidden-import=reportlab.lib.styles",
        "--hidden-import=reportlab.lib.units",
        "--hidden-import=reportlab.lib.enums",
        "--hidden-import=reportlab.platypus",
        "--hidden-import=reportlab.platypus.tables",
        "--hidden-import=reportlab.platypus.paragraph",
        "--hidden-import=reportlab.platypus.flowables",
        "--hidden-import=reportlab.pdfgen",
        "--hidden-import=reportlab.pdfgen.canvas",
        "--hidden-import=reportlab.pdfbase",
        "--hidden-import=reportlab.pdfbase.pdfmetrics",

        # Hidden imports - Windows modules (all dialogs and windows)
        "--hidden-import=windows",
        "--hidden-import=windows.main_window",
        "--hidden-import=windows.bill_dialog",
        "--hidden-import=windows.bill_preview",
        "--hidden-import=windows.bill_printer",
        "--hidden-import=windows.bill_history",
        "--hidden-import=windows.bill_back",
        "--hidden-import=windows.day_book",
        "--hidden-import=windows.stock_in_report",
        "--hidden-import=windows.stock_out_report",
        "--hidden-import=windows.low_stock_report",
        "--hidden-import=windows.excel_import_dialog",
        "--hidden-import=windows.admin_auth",
        "--hidden-import=windows.customer_khata_dialog",
        "--hidden-import=windows.permanent_customer_dialog",
        "--hidden-import=windows.khata_pdf_generator",
        "--hidden-import=windows.expenses_dialog",

        # Hidden imports - Database
        "--hidden-import=database",
        "--hidden-import=database.db",
        "--hidden-import=database.models",

        # Don't confirm overwrite
        "--noconfirm",

        # Clean build
        "--clean",

        # Entry point
        "app.py"
    ]

    # Run PyInstaller
    print("  Running PyInstaller (this may take a few minutes)...")
    result = subprocess.run(pyinstaller_cmd, cwd=base_dir)

    if result.returncode != 0:
        print("\n  ✗ [ERROR] PyInstaller failed!")
        return False

    print("  ✓ PyInstaller completed successfully")

    # App directory
    app_dir = os.path.join(dist_dir, "7StarBatteryShop")

    # Create data folders
    print("\n[3/6] Creating data folders...")
    
    bills_dir = os.path.join(app_dir, "bills")
    os.makedirs(bills_dir, exist_ok=True)
    print(f"  ✓ Created: bills/")

    khata_dir = os.path.join(app_dir, "khata_statements")
    os.makedirs(khata_dir, exist_ok=True)
    print(f"  ✓ Created: khata_statements/")

    # Verify config.py is in _internal
    print("\n[4/6] Verifying config.py...")
    config_internal = os.path.join(app_dir, "_internal", "config.py")
    if os.path.exists(config_internal):
        print("  ✓ config.py in _internal folder (edit this file to change shop settings)")
    else:
        print("  ✗ [WARNING] config.py not found in _internal!")

    # Verify icons are included
    print("\n[5/6] Verifying files...")
    icons_dir = os.path.join(app_dir, "_internal", "icons")
    if not os.path.exists(icons_dir):
        icons_dir = os.path.join(app_dir, "icons")
    
    if os.path.exists(icons_dir):
        print(f"  ✓ Icons folder found")
        for f in os.listdir(icons_dir):
            print(f"    - {f}")
    else:
        print(f"  ⚠ Icons folder not found, copying manually...")
        src_icons = os.path.join(base_dir, "icons")
        dst_icons = os.path.join(app_dir, "icons")
        if os.path.exists(src_icons):
            shutil.copytree(src_icons, dst_icons)
            print(f"  ✓ Copied icons folder manually")

    # Check exe exists
    exe_path = os.path.join(app_dir, "7StarBatteryShop.exe")
    if os.path.exists(exe_path):
        exe_size = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"  ✓ Executable: 7StarBatteryShop.exe ({exe_size:.1f} MB)")
    else:
        print(f"  ✗ [ERROR] Executable not found!")
        return False

    # Calculate total folder size
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(app_dir):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            total_size += os.path.getsize(fp)
    total_size_mb = total_size / (1024 * 1024)

    # Summary
    print("\n[6/6] Build Complete!")
    print("=" * 60)
    print(f"\n  Output folder: {app_dir}")
    print(f"  Total size: {total_size_mb:.1f} MB")
    print("\n  Folder contents:")

    # List main files/folders
    for item in sorted(os.listdir(app_dir)):
        item_path = os.path.join(app_dir, item)
        if os.path.isdir(item_path):
            # Count items in directory
            try:
                item_count = len(os.listdir(item_path))
                print(f"    [DIR]  {item}/ ({item_count} items)")
            except:
                print(f"    [DIR]  {item}/")
        else:
            size = os.path.getsize(item_path)
            if size > 1024 * 1024:
                print(f"    [FILE] {item} ({size/(1024*1024):.1f} MB)")
            elif size > 1024:
                print(f"    [FILE] {item} ({size/1024:.0f} KB)")
            else:
                print(f"    [FILE] {item} ({size} bytes)")

    print("\n" + "=" * 60)
    print("  HOW TO RUN:")
    print(f'    1. Go to: dist\\7StarBatteryShop\\')
    print(f'    2. Double-click: 7StarBatteryShop.exe')
    print("")
    print("  TO CHANGE SHOP NAME/ADDRESS/CONTACT:")
    print(f'    Edit: dist\\7StarBatteryShop\\_internal\\config.py')
    print("    (Changes apply to all PDFs, reports, and bills)")
    print("=" * 60)

    return True


def check_requirements():
    """Check if required packages are installed"""
    print("Checking requirements...")
    all_ok = True

    # PyInstaller
    try:
        import PyInstaller
        print(f"  ✓ PyInstaller: {PyInstaller.__version__}")
    except ImportError:
        print("  ✗ PyInstaller: NOT FOUND")
        print("\n    Please install PyInstaller first:")
        print("    pip install pyinstaller")
        all_ok = False

    # PySide6
    try:
        import PySide6
        from PySide6 import __version__ as pyside_version
        print(f"  ✓ PySide6: {pyside_version}")
    except ImportError:
        print("  ✗ PySide6: NOT FOUND")
        all_ok = False

    # SQLAlchemy
    try:
        import sqlalchemy
        print(f"  ✓ SQLAlchemy: {sqlalchemy.__version__}")
    except ImportError:
        print("  ✗ SQLAlchemy: NOT FOUND")
        all_ok = False

    # openpyxl
    try:
        import openpyxl
        print(f"  ✓ openpyxl: {openpyxl.__version__}")
    except ImportError:
        print("  ⚠ openpyxl: NOT FOUND (required for Excel import/export)")
        all_ok = False

    # reportlab
    try:
        import reportlab
        print(f"  ✓ reportlab: {reportlab.Version}")
    except ImportError:
        print("  ⚠ reportlab: NOT FOUND (required for PDF generation)")
        all_ok = False

    # pywin32
    try:
        import win32api
        print(f"  ✓ pywin32: OK")
    except ImportError:
        print("  ⚠ pywin32: NOT FOUND (optional - for Windows printing)")

    # Check config.py exists
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, "config.py")
    if os.path.exists(config_path):
        print(f"  ✓ config.py: Found")
    else:
        print(f"  ✗ config.py: NOT FOUND")
        all_ok = False

    return all_ok


if __name__ == "__main__":
    print("\n")

    # Check requirements first
    if not check_requirements():
        print("\n" + "=" * 60)
        print("  Missing requirements. Please install them first:")
        print("    pip install -r requirements.txt")
        print("=" * 60)
        sys.exit(1)

    print("\n")

    # Build the executable
    success = build_exe()

    if success:
        print("\n✓ Build successful!")
    else:
        print("\n✗ Build failed!")
        sys.exit(1)
