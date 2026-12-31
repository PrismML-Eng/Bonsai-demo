"""Bonsai 2.5 MLX pack is text-only: no Open WebUI vision flag, no run_mlx --image."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

UNAME = '#!/bin/sh\n[ "$1" = "-m" ] && echo arm64 || echo Darwin\n'

CURL = """#!/bin/sh
case "$*" in
    *:8081/v1/models*)
        case "$*" in
            *http_code*)
                [ -f "$MLX_STARTED" ] && printf 200 || printf 000
                exit 0
                ;;
            *)
                [ -f "$MLX_STARTED" ] && exit 0 || exit 7
                ;;
        esac
        ;;
    *:9090*)
        exit 0
        ;;
    *)
        exit 7
        ;;
esac
"""


class MLXBonsai25VisionTests(unittest.TestCase):
    def _make_demo(self):
        tmp = tempfile.TemporaryDirectory(prefix='bonsai-mlx-vision-test-')
        self.addCleanup(tmp.cleanup)
        demo = Path(tmp.name)
        shutil.copytree(ROOT / 'scripts', demo / 'scripts')
        for rel in (
            'models/Ternary-Bonsai-2.5-27B-mlx-2bit/config.json',
            'models/Ternary-Bonsai-2-27B-mlx-2bit/config.json',
            'models/Ternary-Bonsai-27B-mlx-2bit/config.json',
            'models/Bonsai-27B-mlx/config.json',
        ):
            p = demo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{"model_type": "prism_hadamard_qwen35"}\n')
        return demo

    def _base_env(self, demo, stubs, family=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith(('BONSAI_', 'BRAVE_'))}
        env.update(
            PATH=f'{stubs}:{env["PATH"]}',
            VIRTUAL_ENV=str(demo / '.venv'),
            BONSAI_CTX='4096',
        )
        if family is not None:
            env['BONSAI_FAMILY'] = family
        return env

    def _run_openwebui_seed_args(self, family=None):
        demo = self._make_demo()
        stubs = demo / '.venv/bin'
        vlm_py = demo / '.venv-vlm/bin/python'
        seed_log = demo / 'seed_args.txt'
        seed_done = demo / 'seed_done'
        mlx_started = demo / 'mlx_started'
        files = {
            stubs / 'uname': UNAME,
            stubs / 'curl': CURL,
            stubs / 'lsof': '#!/bin/sh\nexit 1\n',
            stubs / 'open': '#!/bin/sh\nexit 0\n',
            stubs / 'sleep': '#!/bin/sh\n/bin/sleep 0.05\n',
            stubs / 'open-webui': (
                '#!/bin/sh\n'
                'i=0\n'
                'while [ "$i" -lt 100 ]; do\n'
                '    [ -f "$SEED_DONE" ] && exit 0\n'
                '    /bin/sleep 0.05\n'
                '    i=$((i + 1))\n'
                'done\n'
                'exit 1\n'
            ),
            stubs / 'python': (
                '#!/bin/sh\n'
                'case "$*" in\n'
                '    *seed_openwebui.py*)\n'
                '        printf "%s\\n" "$*" > "$SEED_LOG"\n'
                '        : > "$SEED_DONE"\n'
                '        ;;\n'
                'esac\n'
            ),
            vlm_py: (
                '#!/bin/sh\n'
                'case "$*" in\n'
                '    *mlx_vlm.server*)\n'
                '        : > "$MLX_STARTED"\n'
                '        exec /bin/sleep 50\n'
                '        ;;\n'
                'esac\n'
                'exit 0\n'
            ),
        }
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o755)
        env = self._base_env(demo, stubs, family=family)
        env.update(
            BONSAI_BACKEND='mlx',
            BONSAI_CODE_INTERPRETER='0',
            BONSAI_WEB_SEARCH='none',
            BONSAI_LOG='0',
            SEED_LOG=str(seed_log),
            SEED_DONE=str(seed_done),
            MLX_STARTED=str(mlx_started),
        )
        res = subprocess.run(
            ['sh', 'scripts/start_openwebui.sh'],
            cwd=demo, env=env, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue(seed_log.exists(), res.stdout + res.stderr)
        return seed_log.read_text().strip()

    def _run_mlx(self, args, family=None):
        demo = self._make_demo()
        stubs = demo / '.venv/bin'
        vlm_py = demo / '.venv-vlm/bin/python'
        invoked = demo / 'invoked.txt'
        files = {
            stubs / 'uname': UNAME,
            stubs / 'python': (
                '#!/bin/sh\n'
                'printf "legacy:%s\\n" "$*" > "$INVOKED"\n'
            ),
            vlm_py: (
                '#!/bin/sh\n'
                'case "$*" in\n'
                '    *mlx_generate_bonsai2.py*)\n'
                '        for a in "$@"; do printf "%s\\n" "$a"; done > "$INVOKED"\n'
                '        ;;\n'
                'esac\n'
                'exit 0\n'
            ),
        }
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o755)
        env = self._base_env(demo, stubs, family=family)
        env['INVOKED'] = str(invoked)
        res = subprocess.run(
            ['sh', 'scripts/run_mlx.sh', *args],
            cwd=demo, env=env, capture_output=True, text=True, timeout=30,
        )
        called = invoked.read_text().splitlines() if invoked.exists() else []
        return res, called

    def test_openwebui_omits_mlx_vision_for_bonsai25_and_default(self):
        for family in (None, 'bonsai25'):
            with self.subTest(family=family):
                seed_args = self._run_openwebui_seed_args(family=family)
                self.assertIn('--mlx-url http://localhost:8081/v1', seed_args)
                self.assertNotIn('--mlx-vision', seed_args)

    def test_openwebui_keeps_mlx_vision_for_bonsai2_and_ternary(self):
        for family in ('bonsai2', 'ternary'):
            with self.subTest(family=family):
                seed_args = self._run_openwebui_seed_args(family=family)
                self.assertIn('--mlx-vision', seed_args)

    def test_run_mlx_rejects_image_for_bonsai25_and_default(self):
        for family in (None, 'bonsai25'):
            with self.subTest(family=family):
                res, called = self._run_mlx(['-p', 'describe', '--image', 'cat.jpg'], family=family)
                self.assertNotEqual(res.returncode, 0)
                self.assertEqual(called, [])
                out = res.stdout + res.stderr
                self.assertIn('text-only', out)
                self.assertIn('BONSAI_FAMILY=bonsai2', out)

    def test_run_mlx_still_runs_text_for_bonsai25(self):
        res, called = self._run_mlx(['-p', 'hello', '--no-think', '--stats'], family='bonsai25')
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn('--no-think', called)
        self.assertIn('--stats', called)

    def test_run_mlx_still_passes_image_for_bonsai2(self):
        res, called = self._run_mlx(['-p', 'describe', '--image', 'my cat.jpg'], family='bonsai2')
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn('--image', called)
        self.assertIn('my cat.jpg', called)

    def test_run_mlx_older_families_suggest_bonsai2_for_image(self):
        for family in ('ternary', 'bonsai'):
            with self.subTest(family=family):
                res, called = self._run_mlx(['-p', 'describe', '--image', 'cat.jpg'], family=family)
                self.assertNotEqual(res.returncode, 0)
                self.assertEqual(called, [])
                out = res.stdout + res.stderr
                self.assertIn('BONSAI_FAMILY=bonsai2', out)
                self.assertNotIn('default family', out)

    def test_run_mlx_older_families_keep_default_hint_for_other_flags(self):
        res, called = self._run_mlx(['-p', 'hi', '--no-think'], family='ternary')
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(called, [])
        self.assertIn('default family', res.stdout + res.stderr)


if __name__ == '__main__':
    unittest.main()
