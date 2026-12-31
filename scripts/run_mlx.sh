#!/bin/sh
# Run Bonsai model with MLX (Apple Silicon only)
# Usage: ./scripts/run_mlx.sh -p "Your prompt" [--image photo.jpg] [--stats]
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
. "$SCRIPT_DIR/common.sh"
assert_valid_model
DEMO_DIR="$(resolve_demo_dir)"
cd "$DEMO_DIR"

if [ "$(uname -s)" != "Darwin" ]; then
    err "MLX only runs on Apple Silicon (macOS). Use ./scripts/run_llama.sh instead."
    exit 1
fi

assert_mlx_downloaded

MODEL="$MLX_MODEL_DIR"
PROMPT=""

# Only Bonsai 2 has an MLX vision tower (the Bonsai 2.5 MLX pack is text-only);
# Bonsai 2.x shares the thinking phase and generator flags (top-k, min-p, etc.).
# Earlier families go to mlx_generate.py, which would abort in argparse on these
# options, so refuse them here with a message that says why.
_BONSAI2_ONLY=" --top-k --min-p --no-think --stats --presence-penalty --presence-context-size --repetition-penalty "

# Rebuild the passthrough flags as real positional parameters. Collecting them into a
# string and expanding it unquoted would split paths on whitespace, so `--image "my cat.jpg"`
# would arrive as two arguments.
# The marker stops the loop: rotated arguments land after it, so when it reaches the
# front every original argument has been seen and what follows is the collected set.
set -- "$@" "--end-of-args--"
while [ "$1" != "--end-of-args--" ]; do
    if [ "$1" = "--image" ] && [ "$BONSAI_FAMILY" != "bonsai2" ]; then
        if [ "$BONSAI_FAMILY" = "bonsai25" ]; then
            err "--image is not supported for ${BONSAI_DISPLAY} on MLX (the Bonsai 2.5 MLX pack is text-only)."
        else
            err "--image is a Bonsai 2 option; ${BONSAI_DISPLAY} on MLX does not support it."
        fi
        echo "  Drop it, or use Bonsai 2:  BONSAI_FAMILY=bonsai2 $0 -p \"...\" --image ..." >&2
        exit 1
    fi
    if ! bonsai2_gen; then
        case "$_BONSAI2_ONLY" in
            *" $1 "*)
                err "$1 is a Bonsai 2.x option; ${BONSAI_DISPLAY} on MLX does not support it."
                echo "  Drop it, or use the default family:  $0 -p \"...\" $1" >&2
                exit 1
                ;;
        esac
    fi
    case "$1" in
        -p) PROMPT="$2"; shift 2 ;;
        --image|-n|--temp|--top-p|--top-k|--min-p|--presence-penalty|--presence-context-size|--repetition-penalty) set -- "$@" "$1" "$2"; shift 2 ;;
        --no-think|--stats) set -- "$@" "$1"; shift ;;
        *) shift ;;
    esac
done
shift

if [ -z "$PROMPT" ]; then
    PROMPT="What is Capital of France?"
fi

# Native Bonsai 2.x support uses stock MLX in .venv-vlm; .venv is for 1-bit.
# Note: the Bonsai 2.5 MLX pack is text-only; --image works on Bonsai 2 only.
if bonsai2_gen; then
    if bonsai2_small_profile; then
        set -- --sampling-profile small "$@"
        if [ "${BONSAI_THINKING:-1}" = "0" ]; then
            set -- --no-think "$@"
        fi
    fi
    require_bonsai2_mlx_vlm "$DEMO_DIR"
    _vlm_py="$DEMO_DIR/.venv-vlm/bin/python"
    exec "$_vlm_py" "$SCRIPT_DIR/mlx_generate_bonsai2.py" \
        --model "$MODEL" \
        -p "$PROMPT" \
        "$@"
fi

ensure_venv "$DEMO_DIR"

python "$SCRIPT_DIR/mlx_generate.py" \
    --model "$MODEL" \
    -p "$PROMPT" \
    "$@"
