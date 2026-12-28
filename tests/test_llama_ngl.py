"""Exercise bonsai_llama_ngl and its shell callers with fake binaries and a minimal PATH."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASIC_TOOLS = (
    'sh', 'env', 'cat', 'sed', 'dirname', 'basename', 'awk', 'grep',
    'tr', 'head', 'cut', 'mktemp', 'rm', 'ls', 'sleep', 'mkdir',
)


def _setup_minimal_path(tools_dir, extra_tools=(), uname_s='Linux', uname_m='x86_64'):
    tools_dir.mkdir(parents=True, exist_ok=True)
    for name in BASIC_TOOLS:
        src = shutil.which(name)
        if src:
            (tools_dir / name).symlink_to(src)
    uname = tools_dir / 'uname'
    uname.write_text(
        '#!/bin/sh\n'
        f'case "$1" in -s) echo "{uname_s}" ;; -m) echo "{uname_m}" ;; '
        f'*) echo "{uname_s}" ;; esac\n'
    )
    uname.chmod(0o755)
    for name in extra_tools:
        tool = tools_dir / name
        tool.write_text('#!/bin/sh\nexit 0\n')
        tool.chmod(0o755)


def _run_launcher(script_name, bin_rel, extra_tools=(), extra_env=None):
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        demo = tmp_path / 'demo'
        shutil.copytree(ROOT / 'scripts', demo / 'scripts')

        tools_dir = tmp_path / 'tools'
        _setup_minimal_path(tools_dir, extra_tools=extra_tools)

        bin_dir = (tmp_path / bin_rel.lstrip('/')) if bin_rel.startswith('/') else (demo / bin_rel)
        bin_dir.mkdir(parents=True, exist_ok=True)
        for name in ('llama-cli', 'llama-server', 'llama-kv-mean-center'):
            exe = bin_dir / name
            exe.write_text('#!/bin/sh\necho "RAN $*"\n')
            exe.chmod(0o755)

        env = {
            'PATH': str(tools_dir),
            'HOME': tmp,
            'BONSAI_FAMILY': 'ternary',
            'BONSAI_MODEL': '27B',
            'PORT': '18999',
        }
        if extra_env:
            for k, v in extra_env.items():
                env[k] = v.replace('@TMP@', tmp)

        gguf_dir = subprocess.run(
            ['sh', '-c', '. scripts/common.sh; echo "$GGUF_MODEL_DIR"'],
            cwd=demo, env=env, capture_output=True, text=True, check=True,
        ).stdout.strip()
        (demo / gguf_dir).mkdir(parents=True, exist_ok=True)
        for fname in ('X-PQ2_0.gguf', 'X-g64.gguf'):
            (demo / gguf_dir / fname).write_text('')

        res = subprocess.run(
            ['sh', str(demo / 'scripts' / script_name)],
            cwd=demo, env=env, capture_output=True, text=True, timeout=30,
        )
        output = res.stdout + res.stderr
        ran = [line for line in output.splitlines() if line.startswith('RAN ')]
        if not ran:
            raise AssertionError(f'{script_name} did not invoke binary: {output[-300:]}')
        return ran[0].split('-ngl ')[1].split()[0]


class LlamaNglTests(unittest.TestCase):
    def _eval_ngl(self, arg='', extra_tools=(), env_extra=None, uname_s='Linux', uname_m='x86_64'):
        with tempfile.TemporaryDirectory() as tmp:
            tools_dir = Path(tmp) / 'tools'
            _setup_minimal_path(tools_dir, extra_tools=extra_tools, uname_s=uname_s, uname_m=uname_m)
            env = {'PATH': str(tools_dir), 'HOME': tmp}
            if env_extra:
                env.update(env_extra)
            cmd = f'. "{ROOT / "scripts/common.sh"}"; bonsai_llama_ngl {arg}'
            res = subprocess.run(['sh', '-c', cmd], env=env, capture_output=True, text=True, check=True)
            return res.stdout.strip()

    def test_bonsai_llama_ngl_by_backend(self):
        self.assertEqual(self._eval_ngl('cpu'), '0')
        self.assertEqual(self._eval_ngl('cpu', extra_tools=('vulkaninfo',)), '0')
        self.assertEqual(self._eval_ngl('vulkan'), '99')
        self.assertEqual(self._eval_ngl('rocm', extra_tools=('rocm-smi',)), '99')
        self.assertEqual(self._eval_ngl('cuda'), '99')
        self.assertEqual(self._eval_ngl(''), '99')

    def test_bonsai_llama_ngl_overrides_and_mac(self):
        self.assertEqual(self._eval_ngl('cpu', env_extra={'BONSAI_NGL': '7'}), '7')
        self.assertEqual(self._eval_ngl('vulkan', env_extra={'BONSAI_NGL': '0'}), '0')
        self.assertEqual(self._eval_ngl('mac', uname_s='Darwin', uname_m='x86_64'), '0')
        self.assertEqual(self._eval_ngl('mac', uname_s='Darwin', uname_m='arm64'), '99')
        self.assertEqual(self._eval_ngl('cpu', uname_s='Darwin', uname_m='arm64'), '0')

    def test_launchers_pick_ngl_from_selected_binary(self):
        cases = [
            ('llama.cpp/build/bin', (), {}, '99'),
            ('bin/rocm', ('rocm-smi',), {}, '99'),
            ('bin/cpu', (), {}, '0'),
            ('bin/cpu', ('vulkaninfo',), {}, '0'),
            ('bin/vulkan', (), {'BONSAI_NGL': '7'}, '7'),
        ]
        for script in ('run_llama.sh', 'start_llama_server.sh', 'make_kv_bias.sh'):
            for bin_rel, tools, extra_env, expected in cases:
                with self.subTest(script=script, bin_rel=bin_rel, tools=tools, extra_env=extra_env):
                    self.assertEqual(_run_launcher(script, bin_rel, tools, extra_env), expected)

    def test_start_llama_server_custom_bin_env(self):
        got = _run_launcher(
            'start_llama_server.sh',
            '/ext',
            extra_env={'BONSAI_LLAMA_BIN': '@TMP@/ext'},
        )
        self.assertEqual(got, '99')

    def test_start_openwebui_picks_ngl_from_selected_binary(self):
        cases = [
            ('llama.cpp/build/bin', (), '99'),
            ('bin/cpu', ('vulkaninfo',), '0'),
        ]
        for bin_rel, extra_tools, expected in cases:
            with self.subTest(bin_rel=bin_rel, tools=extra_tools):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    demo = tmp_path / 'demo'
                    shutil.copytree(ROOT / 'scripts', demo / 'scripts')

                    tools_dir = tmp_path / 'tools'
                    _setup_minimal_path(tools_dir, extra_tools=extra_tools)
                    for name in ('date', 'python3'):
                        src = shutil.which(name)
                        if src:
                            (tools_dir / name).symlink_to(src)

                    ran_file = tmp_path / 'ran'
                    (tools_dir / 'curl').write_text(f'#!/bin/sh\n[ -f "{ran_file}" ]\n')
                    (tools_dir / 'lsof').write_text('#!/bin/sh\nexit 1\n')
                    (tools_dir / 'open-webui').write_text('#!/bin/sh\nexit 0\n')
                    (tools_dir / 'python').write_text('#!/bin/sh\nexit 0\n')
                    for name in ('curl', 'lsof', 'open-webui', 'python'):
                        (tools_dir / name).chmod(0o755)

                    bin_dir = demo / bin_rel
                    bin_dir.mkdir(parents=True, exist_ok=True)
                    srv = bin_dir / 'llama-server'
                    srv.write_text(f'#!/bin/sh\necho "RAN $*" > "{ran_file}"\n')
                    srv.chmod(0o755)

                    (demo / '.venv/bin').mkdir(parents=True, exist_ok=True)
                    (demo / '.venv/bin/activate').write_text('')

                    env = {
                        'PATH': str(tools_dir),
                        'HOME': tmp,
                        'BONSAI_FAMILY': 'ternary',
                        'BONSAI_MODEL': '27B',
                        'VIRTUAL_ENV': tmp,
                    }
                    gguf_dir = subprocess.run(
                        ['sh', '-c', '. scripts/common.sh; echo "$GGUF_MODEL_DIR"'],
                        cwd=demo, env=env, capture_output=True, text=True, check=True,
                    ).stdout.strip()
                    (demo / gguf_dir).mkdir(parents=True, exist_ok=True)
                    for fname in ('X-PQ2_0.gguf', 'X-g64.gguf'):
                        (demo / gguf_dir / fname).write_text('')

                    res = subprocess.run(
                        ['sh', str(demo / 'scripts/start_openwebui.sh')],
                        cwd=demo, env=env, capture_output=True, text=True, timeout=40,
                    )
                    if not ran_file.exists():
                        raise AssertionError(
                            f'start_openwebui.sh did not invoke llama-server: {(res.stdout + res.stderr)[-300:]}'
                        )
                    got = ran_file.read_text().split('-ngl ')[1].split()[0]
                    self.assertEqual(got, expected)


if __name__ == '__main__':
    unittest.main()
