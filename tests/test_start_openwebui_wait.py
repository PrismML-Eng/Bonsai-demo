"""The Open WebUI launcher waits for a slow model load. No weights, servers, or network."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]

# The first $LOADING_POLLS requests to the model server get $LOADING_CODE (000: connection
# refused), the rest get 200. Nothing else is listening.
CURL = """#!/bin/sh
case "$*" in *:8080/health*|*:8081/v1/models*) ;; *) exit 7 ;; esac
read -r n < "$STUB_COUNT"
n=$((n + 1))
echo "$n" > "$STUB_COUNT"
code=200
[ "$n" -gt "$LOADING_POLLS" ] || code=$LOADING_CODE
case "$*" in *http_code*) printf %s "$code" ;; esac
case "$code $*" in 200*) ;; 000*) exit 7 ;; *-fsS*) exit 22 ;; esac
"""
UNAME = '#!/bin/sh\n[ "$1" = "-m" ] && echo arm64 || echo Darwin\n'
BACKENDS = {
    'llama': ('http://localhost:8080/v1', '.openwebui/logs/llama-server-'),
    'mlx': ('http://localhost:8081/v1', '.openwebui/logs/mlx-server-'),
}


class StartOpenWebUIWait(unittest.TestCase):
    def _setup_demo(self, backend, server, polls, code='000', **extra_env):
        tmp = tempfile.TemporaryDirectory(prefix='bonsai-openwebui-test-')
        self.addCleanup(tmp.cleanup)
        demo = Path(tmp.name)
        shutil.copytree(ROOT / 'scripts', demo / 'scripts')
        stubs = demo / '.venv/bin'
        files = {
            stubs / 'curl': CURL,
            stubs / 'sleep': '#!/bin/sh\n',
            stubs / 'open-webui': '#!/bin/sh\necho "WEBUI $OPENAI_API_BASE_URLS"\n',
            stubs / 'python': f'#!/bin/sh\ncase "$*" in *mlx_lm.server*) {server} ;; esac\n',
            demo / 'bin/cpu/llama-server': f'#!/bin/sh\n{server}\n',
            demo / 'count': '0\n',
            demo / 'models/ternary-gguf/27B/T-PQ2_0.gguf': '',
            demo / 'models/Ternary-Bonsai-27B-mlx-2bit/config.json': '{}',
        }
        if backend == 'mlx':
            files[stubs / 'uname'] = UNAME
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('BONSAI_', 'BRAVE_'))}
        env.update(PATH=f'{stubs}:{env["PATH"]}', VIRTUAL_ENV=str(demo / '.venv'),
                   BONSAI_FAMILY='ternary', BONSAI_BACKEND=backend, BONSAI_CTX='4096',
                   STUB_COUNT=str(demo / 'count'), LOADING_POLLS=str(polls),
                   LOADING_CODE=code, **extra_env)
        return demo, env

    def launch(self, backend, server, polls, code='000', **extra_env):
        demo, env = self._setup_demo(backend, server, polls, code=code, **extra_env)
        result = subprocess.run(['sh', 'scripts/start_openwebui.sh'], cwd=demo, env=env,
                                capture_output=True, text=True, timeout=60)
        return result.returncode, result.stdout + result.stderr

    def test_waits_for_a_slow_model_load(self):
        for backend, (url, _) in BACKENDS.items():
            with self.subTest(backend=backend):
                code, output = self.launch(backend, 'exec /bin/sleep 50', 150)
                self.assertEqual(code, 0, output)
                self.assertIn(f'WEBUI {url}', output)

    def test_reports_a_server_that_exits(self):
        for backend, (_, log) in BACKENDS.items():
            with self.subTest(backend=backend):
                code, output = self.launch(backend, 'exit 1', 10000)
                self.assertEqual(code, 1, output)
                self.assertIn('exited before it was ready', output)
                self.assertIn(log, output)
                self.assertNotIn('setup.sh', output)

    def test_waits_for_another_server_loading_on_the_same_port(self):
        code, output = self.launch('llama', 'exit 1', 8, code='503')
        self.assertEqual(code, 0, output)
        self.assertIn('WEBUI http://localhost:8080/v1', output)

    def test_no_log_path_when_logs_are_off(self):
        code, output = self.launch('llama', 'exit 1', 10000, BONSAI_LOG='0')
        self.assertEqual(code, 1, output)
        self.assertIn('exited before it was ready', output)
        self.assertNotIn('/dev/null', output)

    def test_signal_stops_wait_cleanly(self):
        cases = [
            ('own_server', 'exec /bin/sleep 50', '000'),
            ('other_server_503', 'exit 1', '503'),
        ]
        for label, server, code in cases:
            with self.subTest(case=label):
                demo, env = self._setup_demo('llama', server, 100000, code=code)
                (demo / '.venv/bin/sleep').write_text('#!/bin/sh\n/bin/sleep 0.05\n')
                proc = subprocess.Popen(
                    ['sh', 'scripts/start_openwebui.sh'],
                    cwd=demo, env=env,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                )
                try:
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline:
                        if int((demo / 'count').read_text().strip() or '0') >= 2:
                            break
                        time.sleep(0.02)
                    else:
                        self.fail('launcher did not enter wait loop')
                    proc.send_signal(signal.SIGINT)
                    try:
                        output, _ = proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        output, _ = proc.communicate()
                        self.fail(f'launcher did not exit after SIGINT:\n{output}')
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
                self.assertEqual(proc.returncode, 130, output)
                self.assertNotIn('exited before it was ready', output)
                self.assertEqual(output.count('Done.'), 1, output)


if __name__ == '__main__':
    unittest.main()
