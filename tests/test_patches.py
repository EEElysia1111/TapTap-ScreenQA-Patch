"""Integration checks against a read-only TapTap 1.6.2 source tree."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
KT = Path("app/src/main/java/com/kieronquinn/app/taptap")
ACTION = KT / "components/columbus/actions/custom/LaunchAppAction.kt"
SERVICE = KT / "utils/extensions/Extensions+Service.kt"
DEFAULTS = KT / "repositories/actions/ActionsRepository.kt"
MANIFEST = Path("app/src/main/AndroidManifest.xml")
FILES = (SERVICE, ACTION, DEFAULTS, MANIFEST)


def bash():
    if os.name == "nt":
        git = shutil.which("git")
        if git:
            executable = Path(git).resolve().parents[1] / "bin/bash.exe"
            if executable.exists():
                return str(executable)
    return "bash"


class PatchContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("TAPTAP_SOURCE"):
            raise unittest.SkipTest("Set TAPTAP_SOURCE to the original TapTap 1.6.2 directory")
        cls.source = Path(os.environ["TAPTAP_SOURCE"]).resolve(strict=True)

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.target = Path(scratch.name) / "TapTap fixture"
        self.target.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.target, check=True)

    def copy(self, newline):
        for relative in FILES:
            path = self.target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = (self.source / relative).read_bytes().replace(b"\r\n", b"\n")
            path.write_bytes(raw.replace(b"\n", newline))

    def apply(self, success):
        command = [bash(), "scripts/apply.sh", self.target.as_posix()]
        if getattr(self, "fallback", False):
            # Git Bash has GNU patch under /usr/bin and Git under /mingw64/bin.
            command = [bash(), "-c", 'PATH=/usr/bin; source scripts/apply.sh "$1"',
                       "test", self.target.as_posix()]
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=40)
        self.assertEqual(proc.returncode == 0, success, proc.stderr.decode("utf-8", "replace"))

    def verify(self, newline):
        self.copy(newline)
        self.apply(True)
        source = (self.target / ACTION).read_text(encoding="utf-8")
        self.assertIn('isOpen.value && appPackageName != "com.dsh.screenqa"', source)
        self.assertIn('Intent("com.dsh.screenqa.CAPTURE").setPackage(appPackageName)', source)
        self.assertIn("SDK_INT >= 34", source)
        permission = "com.dsh.screenqa.permission.CAPTURE"
        self.assertIn(f'<uses-permission android:name="{permission}" />',
                      (self.target / MANIFEST).read_text(encoding="utf-8"))
        self.assertIn(permission, source)
        self.assertIn("checkSelfPermission(permission)", source)
        self.assertIn("PackageManager.SIGNATURE_MATCH", source)
        self.assertIn('setClassName(appPackageName, "com.dsh.screenqa.CaptureReceiver")', source)
        self.assertLess(source.index("checkSignatures("), source.index("context.sendBroadcast("))
        self.assertIn("setShareIdentityEnabled(true)", source)
        self.assertIn("sendBroadcast(trigger, null, options.toBundle())", source)
        self.assertIn("sendBroadcast(trigger)", source)
        self.assertIn("context.startActivity(launchIntent)", source)
        self.assertIn("FOREGROUND_SERVICE_TYPE_SPECIAL_USE", (self.target / SERVICE).read_text(encoding="utf-8"))
        self.assertIn('extraData = "com.dsh.screenqa"', (self.target / DEFAULTS).read_text(encoding="utf-8"))
        patched = [(self.target / f).read_bytes() for f in FILES]
        for data in patched:
            self.assertEqual(data, data.replace(b"\r\n", b"\n").replace(b"\n", newline))
        self.apply(False)
        self.assertEqual(patched, [(self.target / f).read_bytes() for f in FILES])

    def test_unix_line_endings(self):
        self.verify(b"\n")

    def test_windows_line_endings(self):
        self.verify(b"\r\n")

    def use_fallback(self):
        check = subprocess.run([bash(), "-c",
                                "PATH=/usr/bin; ! command -v git && command -v patch"],
                               capture_output=True, timeout=10)
        if check.returncode:
            self.skipTest("No standalone GNU patch under /usr/bin without Git")
        self.fallback = True

    def test_gnu_patch_with_unix_line_endings(self):
        self.use_fallback()
        self.verify(b"\n")

    def test_gnu_patch_with_windows_line_endings(self):
        self.use_fallback()
        self.verify(b"\r\n")

    def test_incompatible_manifest_keeps_all_kotlin_sources_intact(self):
        self.copy(b"\n")
        (self.target / MANIFEST).write_bytes(b"local manifest\n")
        before = [(self.target / f).read_bytes() for f in FILES]
        self.apply(False)
        self.assertEqual(before, [(self.target / f).read_bytes() for f in FILES])

    def test_incompatible_third_patch_does_not_partially_edit_other_files(self):
        self.copy(b"\r\n")
        (self.target / DEFAULTS).write_bytes(b"local edit\n")
        before = [(self.target / f).read_bytes() for f in FILES]
        self.apply(False)
        self.assertEqual(before, [(self.target / f).read_bytes() for f in FILES])


if __name__ == "__main__":
    unittest.main()
