"""Build real zipapp/portable/deb artifacts in disposable copies. Never launch GTK/X11 or install a package."""
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = ['__main__.py','auto_typing_gtk.py','x11_input.py','build.py','create-packages.sh','README.md','LICENSE']

class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='putoper-fixture-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.project = self.base / 'source with spaces'
        self.project.mkdir()
        for filename in FILES:
            shutil.copy2(ROOT / filename, self.project / filename)
        self.bin = self.base / 'bin'; self.bin.mkdir()
        self.home = self.base / 'home'; self.home.mkdir()
        self.shim = self.base / 'no-gtk';self.shim.mkdir()
        (self.shim/'gi.py').write_text("raise ImportError('Synthetic absence of GTK binding; never open a display')\n")
        self.env = {'PATH': f'{self.bin}:{Path(sys.executable).parent}:/usr/bin:/bin', 'HOME': str(self.home), 'PYTHONNOUSERSITE':'1', 'PYTHONPATH':str(self.shim)}

    def command(self, *args, umask=0o022):
        return subprocess.run(args,cwd=self.project,env=self.env,text=True,capture_output=True,timeout=40,umask=umask)

    def mock(self,name,body):
        path=self.bin/name;path.write_text('#!/bin/sh\n'+body+'\n');path.chmod(0o700)

    def full(self, **kwargs):
        return self.command('/bin/bash',str(self.project/'create-packages.sh'),**kwargs)

    def test_portable_command_builds_actual_archive_without_external_zip_or_dpkg(self):
        self.mock('zip','exit 71')
        self.mock('dpkg-deb','exit 72')
        r=self.command(sys.executable,'build.py','portable');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        app=self.project/'dist/AutoTyper';archive=self.project/'installers/AutoTyper-Linux-Portable.zip'
        self.assertTrue(app.is_file());self.assertTrue(archive.is_file())
        with zipfile.ZipFile(app) as z:
            self.assertEqual(set(z.namelist()),{'__main__.py','auto_typing_gtk.py','x11_input.py'})
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.namelist(),['AutoTyper']);self.assertEqual(z.read('AutoTyper'),app.read_bytes())
        self.assertTrue(app.stat().st_mode & 0o100)

    def test_complete_package_build_and_native_deb_contents_match_portable(self):
        r=self.full(umask=0o077);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        packages=self.project/'packages';app=packages/'AutoTyper';archive=packages/'AutoTyper-Linux-Portable.zip';deb=packages/'auto-typer_1.0.0_all.deb'
        self.assertTrue(app.is_file());self.assertTrue(archive.is_file());self.assertTrue(deb.is_file())
        with zipfile.ZipFile(archive) as z:self.assertEqual(z.read('AutoTyper'),app.read_bytes())
        # Inspect the actual package without installing it.
        raw=subprocess.check_output(['/usr/bin/dpkg-deb','--fsys-tarfile',str(deb)],env=self.env)
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:*') as tar:
            member=tar.getmember('./usr/bin/auto-typer');self.assertEqual(member.uid,0);self.assertEqual(member.gid,0)
            self.assertTrue(member.mode & 0o100);self.assertEqual(tar.extractfile(member).read(),app.read_bytes())
            for directory in ['./usr','./usr/bin','./usr/share','./usr/share/applications']:
                entry=next(m for m in tar.getmembers() if m.name.rstrip('/')==directory);self.assertEqual(entry.mode & 0o777,0o755)
            self.assertEqual(tar.getmember('./usr/share/applications/auto-typer.desktop').mode & 0o777,0o644)
            self.assertIn('Exec=auto-typer',tar.extractfile('./usr/share/applications/auto-typer.desktop').read().decode())
        depends=subprocess.check_output(['/usr/bin/dpkg-deb','-f',str(deb),'Depends'],text=True,env=self.env)
        for name in ['python3','python3-gi','gir1.2-gtk-3.0','libx11-6','libxtst6']:self.assertIn(name,depends)
        # Actual packaged entrypoint: synthetic missing GTK import is guaranteed.
        result=self.command(str(app),'--help');self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('--check-dependencies',result.stdout)
        result=self.command(str(app),'--version');self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('1.0.0',result.stdout)
        result=self.command(str(app),'--check-dependencies');self.assertNotEqual(result.returncode,0);self.assertIn('GTK',result.stdout+result.stderr);self.assertNotIn('Traceback',result.stdout+result.stderr)
        result=self.command(str(app));self.assertNotEqual(result.returncode,0);self.assertIn('--check-dependencies',result.stderr);self.assertNotIn('Traceback',result.stderr)

    def test_failed_full_build_preserves_previous_packages_and_reports_failure(self):
        previous=self.project/'packages';previous.mkdir();(previous/'prior.txt').write_text('previous artifact')
        self.mock('dpkg-deb','exit 71')
        r=self.full();self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual((previous/'prior.txt').read_text(),'previous artifact')
        self.assertNotIn('Ready for distribution',r.stdout)

    def test_successful_rebuild_keeps_previous_directory_in_unique_backup(self):
        previous=self.project/'packages';previous.mkdir();(previous/'prior.txt').write_text('prior artifact')
        r=self.full();self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        backups=list(self.project.glob('.packages-backup.*'))
        self.assertEqual(len(backups),1);self.assertEqual((backups[0]/'packages/prior.txt').read_text(),'prior artifact')
        self.assertTrue((self.project/'packages/AutoTyper').is_file())

    def test_unknown_build_command_is_not_success(self):
        r=self.command(sys.executable,'build.py','no-such-command');self.assertNotEqual(r.returncode,0)

if __name__ == '__main__':
    unittest.main()
