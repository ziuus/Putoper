#!/usr/bin/env python3
"""Zipapp entrypoint; help and dependency checks never open the typing UI."""
import argparse
import ctypes.util
import sys

VERSION = '1.0.0'


def dependency_check():
    """Check binding/typelib and library discovery only, without connecting to a display."""
    missing = []
    try:
        import gi
        gi.require_version('Gtk', '3.0')
    except (ImportError, ValueError, OSError):
        missing.append('GTK3 Python bindings/typelib (python3-gi or python-gobject, GTK3)')
    for library, label in [('X11', 'X11 runtime library (libx11-6)'), ('Xtst', 'XTest runtime library (libxtst6)')]:
        if ctypes.util.find_library(library) is None:
            missing.append(label)
    if missing:
        print('Missing or unavailable dependencies:', file=sys.stderr)
        for label in missing:
            print(f' - {label}', file=sys.stderr)
        print('Install the matching system packages before launching.', file=sys.stderr)
        return 1
    print('GTK3 typelib and X11/XTest library discovery checks passed. No display was opened; typing compatibility was not tested.')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Auto Typer — native Linux text automation for authorized applications')
    parser.add_argument('--version', action='version', version=f'Auto Typer {VERSION}')
    parser.add_argument('--check-dependencies', action='store_true', help='Check runtime dependency discovery without opening the GUI or sending input')
    args = parser.parse_args(argv)
    if args.check_dependencies:
        return dependency_check()
    try:
        import gi
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk
        from auto_typing_gtk import AutoTyperWindow
    except (ImportError, ValueError, OSError):
        print('Could not load GTK3 runtime. Run --check-dependencies and install the required system packages.', file=sys.stderr)
        return 1
    win = AutoTyperWindow()
    win.connect('destroy', Gtk.main_quit)
    win.show_all()
    Gtk.main()
    return 0


if __name__ == '__main__':
    sys.exit(main())
