#!/usr/bin/env python3
"""
Build script for Go Notes Helper
Compiles the Python application into a standalone Windows executable using PyInstaller.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

def clean_build_artifacts():
    """Remove previous build artifacts and temporary files."""
    print("🧹 Cleaning previous build artifacts...")
    
    # Directories to clean
    dirs_to_clean = ['build', 'dist', '__pycache__']
    
    for dir_name in dirs_to_clean:
        if os.path.exists(dir_name):
            print(f"   Removing {dir_name}/")
            shutil.rmtree(dir_name)
    
    # Files to clean
    spec_files = list(Path('.').glob('*.spec'))
    for spec_file in spec_files:
        print(f"   Removing {spec_file}")
        spec_file.unlink()
    
    print("✅ Cleanup complete!")

def check_dependencies():
    """Check if required dependencies are installed."""
    print("🔍 Checking dependencies...")
    
    # Map package names to their import names
    packages_to_check = {
        'PyInstaller': 'PyInstaller',
        'psutil': 'psutil',
        'pywin32': 'win32api'
    }
    
    missing_packages = []
    
    for package_name, import_name in packages_to_check.items():
        try:
            __import__(import_name)
            print(f"   ✅ {package_name}")
        except ImportError:
            missing_packages.append(package_name)
            print(f"   ❌ {package_name}")
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("Install them with: pip install " + " ".join(missing_packages))
        return False
    
    print("✅ All dependencies found!")
    return True

def build_executable():
    """Build the executable using PyInstaller."""
    print("🔨 Building executable...")
    
    # PyInstaller command
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile',                    # Single executable file
        '--windowed',                   # No console window
        '--name', 'Go_Notes_Helper',    # Custom executable name
        '--clean',                      # Clean PyInstaller cache
        'go_notes_helper.py'           # Source file
    ]
    
    print(f"   Running: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Build completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Build failed with exit code {e.returncode}")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False

def show_build_info():
    """Display information about the built executable."""
    exe_path = Path('dist') / 'Go_Notes_Helper.exe'
    
    if exe_path.exists():
        file_size = exe_path.stat().st_size
        file_size_mb = file_size / (1024 * 1024)
        
        print("\n🎉 Build Summary:")
        print(f"   📁 Location: {exe_path.absolute()}")
        print(f"   📏 Size: {file_size_mb:.1f} MB ({file_size:,} bytes)")
        print(f"   🏃 Ready to run: Just double-click the executable!")
        
        return True
    else:
        print("❌ Executable not found in dist/ folder")
        return False

def main():
    """Main build process."""
    print("🚀 Go Notes Helper Build Script")
    print("=" * 40)
    
    # Check if source file exists
    if not os.path.exists('go_notes_helper.py'):
        print("❌ Source file 'go_notes_helper.py' not found!")
        print("   Make sure you're running this script from the correct directory.")
        sys.exit(1)
    
    # Build process steps
    steps = [
        ("Checking dependencies", check_dependencies),
        ("Cleaning artifacts", lambda: (clean_build_artifacts(), True)[1]),
        ("Building executable", build_executable),
        ("Showing build info", show_build_info)
    ]
    
    for step_name, step_func in steps:
        print(f"\n📋 {step_name}...")
        if not step_func():
            print(f"❌ Failed at step: {step_name}")
            sys.exit(1)
    
    print("\n🎉 Build process completed successfully!")
    print("\nYou can now run the executable from:")
    print(f"   {Path('dist/Go_Notes_Helper.exe').absolute()}")

if __name__ == "__main__":
    main()
