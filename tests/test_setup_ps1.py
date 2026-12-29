"""Run setup.ps1 with fake tools; never download or install dependencies."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PWSH = shutil.which('pwsh')

# Functions win over cmdlets, so the script "downloads" and "unpacks" these.
RUN = '''
function global:Invoke-WebRequest { param($Uri, $OutFile, [switch]$UseBasicParsing) Set-Content $OutFile x }
function global:Expand-Archive { param($Path, $DestinationPath, [switch]$Force)
    Set-Content (Join-Path $DestinationPath "llama-cli.exe") x
    foreach ($dll in @("cudart64_13.dll", "cublas64_13.dll", "cublasLt64_13.dll")) {
        if ($env:TEST_MISSING_CUDA_DLL -ne $dll) { Set-Content (Join-Path $DestinationPath $dll) x }
    }
}
& ./setup.ps1
'''


@unittest.skipUnless(PWSH and os.name == 'posix', 'needs pwsh and POSIX fake tools')
class WindowsSetup(unittest.TestCase):
    def run_setup(self, backend, missing_dll=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tools = root / 'tools'
            log = root / 'calls'

            def executable(path, contents):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('#!/bin/sh\n' + contents)
                path.chmod(0o755)

            executable(tools / 'python3', 'echo "Python 3.12.0"\n')
            executable(tools / 'uv', 'exit 0\n')
            if backend == 'cuda':
                executable(tools / 'nvidia-smi', 'echo "CUDA Version: 13.3"\n')
            if backend == 'vulkan':
                executable(tools / 'vulkaninfo', 'exit 0\n')
            executable(root / '.venv/Scripts/python.exe', 'exit 0\n')
            # Log each --include pattern and create a file that matches it.
            executable(root / '.venv/Scripts/hf.exe', '''while [ $# -gt 0 ]; do
    case "$1" in
        --local-dir) dir=$2; shift ;;
        --include) echo "$2" >> "$CALLS"; : > "$dir/model${2#\\*}" ;;
    esac
    shift
done
''')
            shutil.copy(ROOT / 'setup.ps1', root)
            env = {k: v for k, v in os.environ.items()
                   if not k.startswith('BONSAI_') and k != 'HIP_PATH'}
            env.update(PATH=str(tools), CALLS=str(log))
            if missing_dll:
                env['TEST_MISSING_CUDA_DLL'] = missing_dll
            if backend == 'hip':
                env['HIP_PATH'] = str(tools)
            result = subprocess.run([PWSH, '-NoProfile', '-Command', RUN], cwd=root, env=env,
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True)
            if missing_dll:
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(missing_dll, result.stdout + result.stderr)
                self.assertFalse((root / 'bin/cuda/.llama_release').exists())
                self.assertFalse(log.exists(), 'model download must not start after runtime failure')
                return
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((root / 'bin' / backend / 'llama-cli.exe').exists(), result.stdout)
            return log.read_text().splitlines()

    def test_incomplete_cuda_runtime_stops_before_stamp_and_model_download(self):
        self.run_setup('cuda', missing_dll='cublas64_13.dll')

    def test_fresh_install_downloads_one_format_per_backend(self):
        for backend, quant in (('cuda', 'PTQ1_0'), ('hip', 'PTQ1_0'),
                               ('vulkan', 'PQ2_0'), ('cpu', 'PQ2_0')):
            with self.subTest(backend=backend):
                self.assertEqual(self.run_setup(backend),
                                 [f'*-{quant}-mtp.gguf', '*mmproj-Q8_0.gguf'])


if __name__ == '__main__':
    unittest.main()
