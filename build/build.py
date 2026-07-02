#!/usr/bin/env python3
"""
Automated Build Script for Poker GTO Trainer
Handles PyInstaller packaging and verification
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path


def log(message):
    """Print formatted log message."""
    print(f"[BUILD] {message}")


def run_command(cmd, cwd=None):
    """Run a shell command and return result."""
    log(f"Running: {' '.join(cmd)}")
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True
    )

    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)

    if result.returncode != 0:
        log(f"Command failed with exit code {result.returncode}")
        return False
    return True


def check_dependencies():
    """Check if required dependencies are installed."""
    log("Checking dependencies...")

    # Check PyInstaller
    try:
        import PyInstaller
        log(f"PyInstaller version: {PyInstaller.__version__}")
    except ImportError:
        log("ERROR: PyInstaller not installed")
        log("Install with: pip install pyinstaller")
        return False

    # Check project dependencies
    required_packages = [
        'PyQt6', 'treys', 'rich', 'matplotlib'
    ]

    for package in required_packages:
        try:
            __import__(package.lower() if package != 'PyQt6' else 'PyQt6')
            log(f"  ✓ {package}")
        except ImportError:
            log(f"  ✗ {package} not found")
            return False

    return True


def clean_build_dirs():
    """Remove previous build artifacts."""
    log("Cleaning previous build artifacts...")

    project_root = Path(__file__).parent.parent
    dirs_to_remove = [
        project_root / 'build',
        project_root / 'dist',
    ]

    for dir_path in dirs_to_remove:
        if dir_path.exists():
            log(f"  Removing: {dir_path}")
            shutil.rmtree(dir_path)

    log("Clean complete")


def create_simple_icon():
    """Create a simple placeholder icon if icon.ico doesn't exist."""
    icon_path = Path(__file__).parent / 'icon.ico'

    if not icon_path.exists():
        log("Creating placeholder icon...")
        log("  For production, replace icon.ico with your actual icon")

        # Create a placeholder text file
        with open(icon_path, 'w') as f:
            f.write("PLACEHOLDER_ICON")

        return False

    return True


def build_executable():
    """Build the executable using PyInstaller."""
    log("Building executable with PyInstaller...")

    spec_file = Path(__file__).parent / 'build.spec'

    if not spec_file.exists():
        log(f"ERROR: Spec file not found: {spec_file}")
        return False

    if not run_command([sys.executable, '-m', 'PyInstaller', str(spec_file)]):
        return False

    log("Build complete")
    return True


def verify_build():
    """Verify the build was successful."""
    log("Verifying build...")

    dist_dir = Path(__file__).parent.parent / 'dist'
    exe_path = dist_dir / 'PokerGTOTrainer.exe'

    if not exe_path.exists():
        log(f"ERROR: Executable not found: {exe_path}")
        return False

    file_size = exe_path.stat().st_size
    log(f"  ✓ Executable created: {exe_path}")
    log(f"  ✓ Size: {file_size / (1024*1024):.2f} MB")

    # Check if data directory was copied
    data_in_dist = dist_dir / 'data'
    if data_in_dist.exists():
        log(f"  ✓ Data directory included")

        # Count data files
        data_files = sum(1 for _ in data_in_dist.rglob('*') if _.is_file())
        log(f"  ✓ {data_files} data files included")
    else:
        log(f"  ⚠ Data directory not found in distribution")

    return True


def create_release_package():
    """Create a release package zip."""
    log("Creating release package...")

    import zipfile
    from datetime import datetime

    dist_dir = Path(__file__).parent.parent / 'dist'
    exe_path = dist_dir / 'PokerGTOTrainer.exe'

    if not exe_path.exists():
        log("ERROR: Executable not found, cannot create package")
        return False

    # Create release filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d")
    release_zip = dist_dir.parent / f"PokerGTOTrainer_v1.0.0_{timestamp}.zip"

    log(f"  Creating: {release_zip}")

    with zipfile.ZipFile(release_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Add executable
        zf.write(exe_path, 'PokerGTOTrainer.exe')

        # Add data directory
        data_dir = dist_dir / 'data'
        if data_dir.exists():
            for file_path in data_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(dist_dir)
                    zf.write(file_path, arcname)

        # Add README
        readme_path = dist_dir.parent / 'README.md'
        if readme_path.exists():
            zf.write(readme_path, 'README.md')

    log(f"  ✓ Release package created: {release_zip}")

    return True


def main():
    """Main build process."""
    log("=" * 60)
    log("Poker GTO Trainer - Automated Build Script")
    log("=" * 60)
    print()

    # Check dependencies
    if not check_dependencies():
        log("ERROR: Dependency check failed")
        sys.exit(1)

    print()

    # Clean previous builds
    clean_build_dirs()
    print()

    # Create placeholder icon if needed
    create_simple_icon()
    print()

    # Build executable
    if not build_executable():
        log("ERROR: Build failed")
        sys.exit(1)

    print()

    # Verify build
    if not verify_build():
        log("ERROR: Build verification failed")
        sys.exit(1)

    print()

    # Create release package
    if create_release_package():
        print()
        log("=" * 60)
        log("Build completed successfully!")
        log("=" * 60)
        log("Location: dist/PokerGTOTrainer.exe")
        log("To run the application:")
        log("  cd dist")
        log("  ./PokerGTOTrainer.exe --gui    # Run GUI version")
        log("  ./PokerGTOTrainer.exe --console # Run console version")
    else:
        log("WARNING: Could not create release package")
        log("But the executable was built successfully")


if __name__ == "__main__":
    main()