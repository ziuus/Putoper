#!/usr/bin/env python3
"""Build native Linux distributions; never install or launch the app."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import zipapp
import zipfile


class AutoTyperBuilder:
    def __init__(self):
        self.project_dir = Path(__file__).resolve().parent
        self.dist_dir = self.project_dir / 'dist'
        self.build_dir = self.project_dir / 'build'
        self.installer_dir = self.project_dir / 'installers'
        self.version = '1.0.0'
        self.app = self.dist_dir / 'AutoTyper'

    def clean(self):
        for path in [self.dist_dir, self.build_dir, self.installer_dir]:
            if path.exists():
                shutil.rmtree(path)

    def create_zipapp(self):
        self.dist_dir.mkdir(exist_ok=True)
        self.build_dir.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='bundle-', dir=self.build_dir) as bundle, tempfile.TemporaryDirectory(prefix='.zipapp-', dir=self.dist_dir) as stage:
            for name in ['auto_typing_gtk.py', 'x11_input.py', '__main__.py']:
                shutil.copy2(self.project_dir / name, Path(bundle) / name)
            target = Path(stage) / self.app.name
            zipapp.create_archive(bundle, target, interpreter='/usr/bin/env python3', compressed=True)
            target.chmod(0o755)
            os.replace(target, self.app)
        print(f'Created {self.app}')

    def create_native_deb(self):
        if platform.system() != 'Linux':
            raise RuntimeError('Debian package building is supported on Linux only')
        if not shutil.which('dpkg-deb'):
            raise RuntimeError('dpkg-deb is required for a .deb build; use the portable command for the standalone archive')
        self.installer_dir.mkdir(exist_ok=True)
        self.build_dir.mkdir(exist_ok=True)
        filename = f'auto-typer_{self.version}_all.deb'
        with tempfile.TemporaryDirectory(prefix='deb-', dir=self.build_dir) as stage, tempfile.TemporaryDirectory(prefix='.deb-', dir=self.installer_dir) as output:
            pkg_dir = Path(stage) / 'package'
            debian_dir = pkg_dir / 'DEBIAN'
            bin_dir = pkg_dir / 'usr/bin'
            apps_dir = pkg_dir / 'usr/share/applications'
            for path in [debian_dir, bin_dir, apps_dir]:
                path.mkdir(parents=True, exist_ok=True, mode=0o755)
            # Package contents must be usable even when the builder has a restrictive umask.
            for directory in [pkg_dir, debian_dir, pkg_dir / 'usr', bin_dir, pkg_dir / 'usr/share', apps_dir]:
                directory.chmod(0o755)
            shutil.copy2(self.app, bin_dir / 'auto-typer')
            (bin_dir / 'auto-typer').chmod(0o755)
            (debian_dir / 'control').write_text(f'''Package: auto-typer
Version: {self.version}
Section: utils
Priority: optional
Architecture: all
Depends: python3, python3-gi, gir1.2-gtk-3.0, libx11-6, libxtst6
Maintainer: Auto Typer Team <team@autotyper.com>
Description: Linux native text automation tool
 Uses native GTK3 and X11/XTest system libraries.
''', encoding='utf-8')
            (apps_dir / 'auto-typer.desktop').write_text('''[Desktop Entry]
Name=Auto Typer
Comment=Native text automation tool
Exec=auto-typer
Icon=input-keyboard
Terminal=false
Type=Application
Categories=Utility;
StartupWMClass=AutoTyper
''', encoding='utf-8')
            (debian_dir / 'control').chmod(0o644)
            (apps_dir / 'auto-typer.desktop').chmod(0o644)
            target = Path(output) / filename
            subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(pkg_dir), str(target)], check=True)
            os.replace(target, self.installer_dir / filename)
        print(f'Created {self.installer_dir / filename}')

    def create_portable_zip(self):
        self.installer_dir.mkdir(exist_ok=True)
        filename = 'AutoTyper-Linux-Portable.zip'
        with tempfile.TemporaryDirectory(prefix='.portable-', dir=self.installer_dir) as stage:
            target = Path(stage) / filename
            with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                archive.write(self.app, arcname='AutoTyper')
            copy = Path(stage) / 'AutoTyper'
            shutil.copy2(self.app, copy)
            os.replace(target, self.installer_dir / filename)
            os.replace(copy, self.installer_dir / 'AutoTyper')
        print(f'Created {self.installer_dir / filename} and standalone executable')

    def build_all(self):
        self.clean()
        self.create_zipapp()
        self.create_native_deb()
        self.create_portable_zip()
        print('Build complete: standalone executable, portable ZIP and Debian package.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', choices=['all', 'clean', 'deb', 'portable'], default='all')
    args = parser.parse_args(argv)
    builder = AutoTyperBuilder()
    try:
        if args.command == 'all':
            builder.build_all()
        elif args.command == 'clean':
            builder.clean()
        elif args.command == 'deb':
            builder.create_zipapp()
            builder.create_native_deb()
        elif args.command == 'portable':
            builder.create_zipapp()
            builder.create_portable_zip()
    except (OSError, RuntimeError, subprocess.CalledProcessError, zipapp.ZipAppError) as exc:
        print(f'Build failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
