"""Check missing native libraries using fake loader output, without binaries."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / 'scripts/common.sh').read_text()
HELPER = SOURCE[SOURCE.index('bonsai_check_cuda_runtime() ('):SOURCE.index('# ── Default context:')]

class CudaRuntimeDiagnostics(unittest.TestCase):
    def check(self, backend_missing=False, platform='Linux', inherited='/existing/runtime', executable='llama-server'):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bindir = root / 'cuda binaries'
            bindir.mkdir()
            for name in (executable, 'libggml-cuda.so'):
                (bindir / name).touch()
            log = root / 'paths'
            script = '''warn() { echo "$*"; }
uname() { echo "$TEST_PLATFORM"; }
ldd() {
    printf '%s\\n' "$LD_LIBRARY_PATH" >> "$PATH_LOG"
    case "$1" in
        */libggml-cuda.so) [ "$MISSING" != 1 ] || echo 'libcudart.so.13 => not found' ;;
    esac
    return 0
}
''' + HELPER + '\nbonsai_check_cuda_runtime "$TEST_BIN" "$TEST_EXECUTABLE"\n'
            env = dict(os.environ, TEST_PLATFORM=platform, MISSING=str(int(backend_missing)),
                       TEST_BIN=str(bindir), TEST_EXECUTABLE=executable, PATH_LOG=str(log), LD_LIBRARY_PATH=inherited)
            result = subprocess.run(['sh', '-c', script], env=env, capture_output=True, text=True)
            paths = log.read_text().splitlines() if log.exists() else []
            return result, paths, str(bindir)

    def test_backend_only_missing_dependency_is_reported(self):
        result, paths, bindir = self.check(True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('libcudart.so.13 => not found', result.stderr)
        self.assertIn('matching CUDA runtime', result.stdout)
        self.assertEqual(paths, [bindir + ':/existing/runtime'] * 2)

    def test_complete_runtime_is_quiet(self):
        result, paths, _ = self.check()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout + result.stderr, '')
        self.assertEqual(len(paths), 2)

    def test_non_linux_is_not_probed(self):
        result, paths, _ = self.check(True, platform='Darwin')
        self.assertEqual(result.stdout + result.stderr, '')
        self.assertEqual(paths, [])

    def test_empty_inherited_path_has_no_empty_search_entry(self):
        _, paths, bindir = self.check(inherited='')
        self.assertEqual(paths, [bindir] * 2)

    def test_cli_only_install_is_checked(self):
        result, paths, _ = self.check(True, executable='llama-cli')
        self.assertEqual(len(paths), 2)
        self.assertIn('libcudart.so.13 => not found', result.stderr)
