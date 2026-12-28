"""Exercise scripts/fetch_gguf.sh with fake curl and hf tools."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'fetch_gguf.sh'

HUB_JSON = (
    '['
    '{"type":"file","path":"model-PQ2_0.gguf","size":1073741824},'
    '{"type":"file","path":"mmproj-Q8_0.gguf","size":536870912}'
    ']'
)


class FetchGgufTests(unittest.TestCase):
    def run_fetch(self, *args, require_redirect_flag=False, cwd_files=()):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tools = root / 'tools'
            dest = root / 'out'
            tools.mkdir()
            for name in cwd_files:
                (root / name).write_text('')
            hf_log = root / 'hf.args'
            curl_log = root / 'curl.args'

            def executable(path, contents):
                path.write_text('#!/bin/sh\n' + contents)
                path.chmod(0o755)

            executable(tools / 'curl', f'''printf '%s\\n' "$*" > "$CURL_LOG"
has_L=0
for a in "$@"; do
    case "$a" in
        -*L*) has_L=1 ;;
    esac
done
if [ "$REQUIRE_L" = 1 ] && [ "$has_L" != 1 ]; then
    printf 'Moved Permanently'
    exit 0
fi
printf '%s' '{HUB_JSON}'
''')

            executable(tools / 'hf', '''printf '%s\\n' "$@" >> "$HF_LOG"
shift # download
shift # repo
names=""
includes=""
local_dir=""
while [ $# -gt 0 ]; do
    case "$1" in
        --include) includes="$includes $2"; shift 2 ;;
        --local-dir) local_dir="$2"; shift 2 ;;
        --revision|--token) shift 2 ;;
        --*) shift ;;
        *) names="$names $1"; shift ;;
    esac
done
# Mirror huggingface_hub CLI: explicit filenames ignore --include.
if [ -n "$names" ]; then
    for n in $names; do
        case "$n" in
            model-PQ2_0.gguf|mmproj-Q8_0.gguf) : > "$local_dir/$n" ;;
            *) echo "File not found in repository: $n" >&2; exit 1 ;;
        esac
    done
else
    set -f
    for pat in $includes; do
        for f in model-PQ2_0.gguf mmproj-Q8_0.gguf; do
            case "$f" in
                $pat) : > "$local_dir/$f" ;;
            esac
        done
    done
fi
''')

            env = dict(
                os.environ,
                PATH=f'{tools}:/usr/bin:/bin',
                HF_LOG=str(hf_log),
                CURL_LOG=str(curl_log),
                REQUIRE_L='1' if require_redirect_flag else '0',
            )
            cmd = ['sh', str(SCRIPT)]
            if len(args) > 1:
                cmd += ['--dest', str(dest)]
            cmd += list(args)
            result = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True)
            hf_args = hf_log.read_text().splitlines() if hf_log.exists() else []
            curl_args = curl_log.read_text().strip() if curl_log.exists() else ''
            downloaded = sorted(p.name for p in dest.glob('*.gguf')) if dest.exists() else []
            return result, hf_args, curl_args, downloaded

    def test_exact_name_and_pattern_download_both(self):
        result, _, _, downloaded = self.run_fetch(
            'prism-ml/Bonsai-27B-gguf', 'model-PQ2_0.gguf', '*mmproj*'
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(downloaded, ['mmproj-Q8_0.gguf', 'model-PQ2_0.gguf'])
        self.assertIn('BONSAI_GGUF=', result.stdout)
        self.assertIn('BONSAI_MMPROJ=', result.stdout)

    def test_pattern_not_expanded_against_cwd(self):
        result, _, _, downloaded = self.run_fetch(
            'prism-ml/Bonsai-27B-gguf',
            'model-PQ2_0.gguf',
            '*mmproj*',
            cwd_files=('a-mmproj.gguf', 'b-mmproj.gguf'),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(downloaded, ['mmproj-Q8_0.gguf', 'model-PQ2_0.gguf'])
        self.assertIn('BONSAI_GGUF=', result.stdout)
        self.assertIn('BONSAI_MMPROJ=', result.stdout)

    def test_multiple_exact_names_without_include(self):
        result, hf_args, _, downloaded = self.run_fetch(
            'prism-ml/Bonsai-27B-gguf', 'model-PQ2_0.gguf', 'mmproj-Q8_0.gguf'
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(downloaded, ['mmproj-Q8_0.gguf', 'model-PQ2_0.gguf'])
        self.assertNotIn('--include', hf_args)

    def test_exact_name_only(self):
        result, _, _, downloaded = self.run_fetch(
            'prism-ml/Bonsai-27B-gguf', 'model-PQ2_0.gguf'
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(downloaded, ['model-PQ2_0.gguf'])
        self.assertIn('BONSAI_GGUF=', result.stdout)
        self.assertNotIn('BONSAI_MMPROJ=', result.stdout)

    def test_pattern_only(self):
        result, _, _, downloaded = self.run_fetch(
            'prism-ml/Bonsai-27B-gguf', '*PQ2_0*'
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(downloaded, ['model-PQ2_0.gguf'])
        self.assertIn('BONSAI_GGUF=', result.stdout)

    def test_follows_hub_redirect_when_listing(self):
        result, _, curl_args, _ = self.run_fetch(
            'prism-ml/Bonsai-27B-GGUF', require_redirect_flag=True
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('model-PQ2_0.gguf', result.stdout)
        self.assertIn('L', curl_args)


if __name__ == '__main__':
    unittest.main()
