# Auto Typer (Putoper)

A small native Linux GTK3 application for text automation in applications where you have permission to do so, such as your own demos and local workflows. It uses Python and X11/XTest system libraries; the single-file executable is a Python zipapp, not a standalone binary containing system dependencies.

## Requirements

- Linux, Python 3, GTK3 Python bindings (`python3-gi` / `python-gobject`) and GTK3 typelib
- X11/XTest runtime libraries (`libx11-6`, `libxtst6` on Debian-family systems)
- A supported X11 session; XWayland/native Wayland behavior depends on the application/session and is not certified by packaging tests.

Only automate text entry in applications where you have authorization. Do not use it to bypass protected input fields, restrictions, security or anti-abuse controls. Do not enter sensitive text into an untrusted destination.

## Try package output

Check published versions at [Releases](https://github.com/ziuus/Putoper/releases). Published artifacts may differ from source under review.

For a downloaded or locally built portable executable, set its executable bit if required and run its dependency check first:

```sh
chmod +x AutoTyper
./AutoTyper --help
./AutoTyper --version
./AutoTyper --check-dependencies
```

The dependency check discovers GTK3 bindings/typelib and X11/XTest libraries without opening the typing UI or sending input. It is not a verification of display permissions or typing compatibility. A missing GTK runtime is reported with an actionable error. Only launch the GUI when you intend to use it in an authorized session.

## Build from source

```sh
git clone https://github.com/ziuus/Putoper.git
cd Putoper
bash create-packages.sh
```

The complete build requires Python 3 and `dpkg-deb` (Debian package builder); no package is installed or executed by the build. On success `packages/` contains the standalone `AutoTyper`, `AutoTyper-Linux-Portable.zip` and `auto-typer_1.0.0_all.deb`. Previous `packages/` directories are retained in uniquely named `.packages-backup.*` directories; a failed build leaves the prior packages untouched. Use `python3 build.py portable` to build only the portable files in `installers/` without `dpkg-deb`, `python3 build.py deb` for only the Debian archive, or `python3 build.py clean` for generated `dist/`, `build/` and `installers/` directories. Build commands report failure with nonzero exit status.

## Packaging tests

```sh
python3 -m unittest discover -s tests -v
bash -n create-packages.sh
```

The suite builds real zipapp, ZIP and `.deb` outputs in disposable checkout copies, inspects archive bytes and package metadata without installing anything, invokes packaged `--help`, `--version` and dependency/error paths with GTK deliberately unavailable, and checks build failure and prior-package preservation. It does not launch GTK/X11, type into any applications, or certify runtime behavior on a real desktop. Linux with `dpkg-deb` is needed for the complete packaging test.

## Source

- `auto_typing_gtk.py` — GTK3 UI
- `x11_input.py` — native keyboard input adapter
- `__main__.py` — zipapp entrypoint
- `build.py` / `create-packages.sh` — local package builders

MIT ([LICENSE](LICENSE)).
