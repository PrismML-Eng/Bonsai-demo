#!/usr/bin/env bash
# Run one round of the Bonsai 2 agentic demo (AGENT-DEMO.md) against a running llama-server.
#
#   ./scripts/agent/run_agent_demo.sh round0                       # the brief -> agent-runs/sk16_skateboard_1/
#   ./scripts/agent/run_agent_demo.sh feedback <prev-run-dir> <feedback.md> [name]
#   ./scripts/agent/run_agent_demo.sh task <task.md> [name]        # any brief of your own
#
# Environment:
#   AGENT_SEED_DIR   game mode: starter files copied into the workspace before the run (default: none)
#   AGENT_UPSTREAM   host:port of llama-server            (default 127.0.0.1:8080)
#   AGENT_MODEL      model id to send / expect             (default: first id from /v1/models)
#   AGENT_TRACE      1 = put scripts/agent/logproxy.py between Hermes and the server: records every request
#                    and response to <run>/wire.jsonl and injects AGENT_SEED / AGENT_EFFORT per request.
#                    0 (default) = Hermes talks to llama-server directly; the seed is the server's -s
#                    (start_agent_server.sh sets -s 42) and the runner checks it before launching.
#   AGENT_SEED       expected sampler seed (default 42; empty = do not check / do not inject)
#   AGENT_EFFORT     reasoning effort: xhigh | medium (default: unset = template default, xhigh). Without
#                    AGENT_TRACE=1 pass it to the server instead: --chat-template-kwargs '{"reasoning_effort":"medium"}'
#   AGENT_CONFIG     Hermes config to use                  (default: round0 -> hermes-config-round0.yaml,
#                                                                    feedback -> hermes-config-feedback.yaml)
#   AGENT_VISION     how the model sees images (browser screenshots, vision_analyze): caption (default) = the model
#                    describes each image in its own auxiliary vision call and the agent gets the text; screenshot =
#                    images go to the main model natively (model.supports_vision). Both need the vision projector
#                    (mmproj) on the server. AGENT_CAPTION_TIMEOUT sets the caption call timeout (default 600 s).
#   AGENT_CTX        declared context in the Hermes config (default 131072; must be <= the server's -c)
#   AGENT_SERVED_CTX per-request context the server allows (default: llama-server /props, or vLLM's max_model_len)
#   AGENT_WORKSPACE_ROOT  absolute workspace root (default: bonsai-agent under the system temp directory)
#   AGENT_HOME_ROOT  where the run's private HERMES_HOME is created (default: agent-runs/, i.e. <run>/home)
#   AGENT_BROWSER_RENDER  gpu = (Linux + NVIDIA) WebGL in the agent's headless browser on the GPU via ANGLE/EGL;
#                    default = the browser's own choice (software rendering when headless). See "Browser rendering" below.
#   AGENT_MAX_TURNS  tool-call limit written into the run's Hermes config (default: game 150 from its config, others 90)
#   AGENT_COMPACT_THRESHOLD  compression.threshold written into the run's Hermes config (default: the config file's)
#   AGENT_RESEED     1 (default) = with AGENT_TRACE=1 the proxy gives a request that the patched Hermes marks as an
#                    empty-reply resample (header X-Agent-Resample) a different seed, so the resample can differ;
#                    unmarked requests always keep their seed; 0 = off
#   AGENT_SANDBOX_USER  1 = (Linux, root only) run Hermes and every tool it calls as a fresh unprivileged user for
#                    this run; see "4b" below. AGENT_SANDBOX_BROWSER_DIRS lists browser installs to link into its home.
#
# The working directory path, model id and skill list are part of the system prompt Hermes builds.
# The workspace is portable rather than tied to the recording machine. The run name, model alias
# and extra skill retain their recorded defaults. A different working directory can change the sample.
#
# What it does, in order: verifies the server answers with the expected model id (a stale or foreign
# server on the port is the classic silent failure), checks the server's sampler seed (or, with
# AGENT_TRACE=1, starts scripts/agent/logproxy.py so every request and response is written to
# <run>/wire.jsonl and the seed/effort are injected per request), prepares a workspace OUTSIDE any git repo (inside one, Hermes switches
# to its coding-agent profile and behaves differently), copies the brief in as TASK.md (and the previous
# round's files for a feedback round), then launches Hermes detached. Follow progress with
#   tail -f agent-runs/<name>/stdout.log  (wc -l agent-runs/<name>/wire.jsonl with AGENT_TRACE=1); the deliverable
#   lands in agent-runs/<name>/workspace/.
set -euo pipefail
MODE=${1:?round0 | feedback <prev-run> <feedback.md> [name] | task <task.md> [name] | game <name> [run-name]}
A="$(cd "$(dirname "$0")" && pwd)"; DEMO_DIR="$(cd "$A/../.." && pwd)"
VENV="$DEMO_DIR/.venv-hermes"; [ -x "$VENV/bin/python" ] || { echo "run ./scripts/agent/install_hermes.sh first"; exit 1; }
UP="${AGENT_UPSTREAM:-127.0.0.1:8080}"; UPH=${UP%:*}; UPP=${UP##*:}
case "$MODE" in
  round0)   TASK="$DEMO_DIR/demos/skateboard/skate-runner/prompts/round0.md"; NAME=${2:-sk16_skateboard_1}; SEED_DIR=""; CFG_DEFAULT=hermes-config-round0.yaml ;;
  feedback) PREV=${2:?previous run dir}; TASK=${3:?feedback .md}; NAME=${4:-$(basename "$PREV")_fb}; SEED_DIR="$PREV/workspace"; CFG_DEFAULT=hermes-config-feedback.yaml ;;
  task)     TASK=${2:?task .md}; NAME=${3:-task_$(date +%Y%m%dT%H%M%S)}; SEED_DIR=""; CFG_DEFAULT=hermes-config-round0.yaml ;;
  game)     G=${2:?game name, one of: $(ls "$DEMO_DIR/demos/games" | grep -v README | tr '\n' ' ')}; TASK="$DEMO_DIR/demos/games/$G/prompt.md"
            NAME=${3:-${G}_$(date +%Y%m%dT%H%M%S)}; SEED_DIR="${AGENT_SEED_DIR:-}"; CFG_DEFAULT=hermes-config-games.yaml
            # the game setting: 262144 context, reasoning kept across turns (needs the proxy), xhigh, empty-reply
            # resample and cut tool-call recovery (patched Hermes). Each can be overridden with the variable named here;
            # demos/games/README.md lists the overrides that reproduce the settings of each published game.
            : "${AGENT_CTX:=262144}"; : "${AGENT_PRESERVE:=1}"; : "${AGENT_EFFORT:=xhigh}"; : "${HERMES_EMPTY_RECOVERY:=resample}"
            : "${HERMES_PRISM_CUT_RECOVERY:=1}"
            GAME_MAXTOK_FROM_SERVER=1   # per-reply cap = the game profile's -n (game16 49152, game48 65536), in the config
            AGENT_TRACE=1               # and on every request (by the proxy); see the max_tokens note below
            export HERMES_EMPTY_RECOVERY HERMES_PRISM_CUT_RECOVERY ;;
  *) echo "unknown mode $MODE"; exit 1 ;;
esac
CFG="${AGENT_CONFIG:-$A/$CFG_DEFAULT}"
VISION="${AGENT_VISION:-caption}"
case "$VISION" in caption|screenshot) ;; *) echo "ABORT: AGENT_VISION must be caption or screenshot (got '$VISION')"; exit 1 ;; esac
# The run name becomes a directory under agent-runs/ and the workspace root.
# Require a plain name; existing directories are never reused or deleted.
[[ "$NAME" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] || { echo "ABORT: run name '$NAME' must match [A-Za-z0-9][A-Za-z0-9._-]*"; exit 1; }
RUN="$DEMO_DIR/agent-runs/$NAME"; { [ -e "$RUN" ] || [ -L "$RUN" ]; } && { echo "$RUN exists; pick another name"; exit 1; }

# Validate all input paths before starting a proxy or creating run state.
[ -f "$TASK" ] && [ -r "$TASK" ] || { echo "ABORT: task is not a readable file: $TASK"; exit 1; }
[ -f "$CFG" ] && [ -r "$CFG" ] || { echo "ABORT: config is not a readable file: $CFG"; exit 1; }
[ -z "$SEED_DIR" ] || [ -d "$SEED_DIR" ] || { [ "$MODE" = feedback ] && echo "ABORT: previous workspace is missing: $SEED_DIR" || echo "ABORT: seed directory (AGENT_SEED_DIR) is missing: $SEED_DIR"; exit 1; }
[ -z "${AGENT_COMPACT_THRESHOLD:-}" ] || [[ "$AGENT_COMPACT_THRESHOLD" =~ ^(0?\.[0-9]+|1(\.0*)?)$ ]] || { echo "ABORT: AGENT_COMPACT_THRESHOLD must be a number in (0, 1]"; exit 1; }
[ -z "${AGENT_MAX_TURNS:-}" ] || [[ "$AGENT_MAX_TURNS" =~ ^[1-9][0-9]{0,4}$ ]] || { echo "ABORT: AGENT_MAX_TURNS must be a positive integer"; exit 1; }
# macOS: the per-user temp dir resolves under /private/var/, where Hermes's file tools refuse to write, so use /tmp there
ROOT="${AGENT_WORKSPACE_ROOT:-$(python3 -c 'import os,tempfile; t=tempfile.gettempdir(); t="/tmp" if os.path.realpath(t).startswith("/private/var/") else t; print(os.path.join(t, "bonsai-agent"))')}"
case "$ROOT" in /*) ;; *) echo "ABORT: AGENT_WORKSPACE_ROOT must be an absolute path"; exit 1 ;; esac
WORK_PARENT="$ROOT/$NAME"
{ [ -e "$WORK_PARENT" ] || [ -L "$WORK_PARENT" ]; } && { echo "ABORT: $WORK_PARENT exists; pick another name or workspace root"; exit 1; }

# 1. the server must be ours (checked before anything is created, so a failed check leaves nothing behind)
TMPM=$(mktemp); trap 'rm -f "$TMPM"' EXIT
curl -sf --max-time 10 "http://$UP/v1/models" > "$TMPM" || { echo "ABORT: no OpenAI-compatible server (llama-server or vLLM) at $UP"; exit 1; }
MODEL="${AGENT_MODEL:-$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"][0]["id"])' "$TMPM")}"
grep -q "\"$MODEL\"" "$TMPM" || { echo "ABORT: $UP does not serve '$MODEL' (it serves: $(python3 -c 'import json,sys; print([m["id"] for m in json.load(open(sys.argv[1]))["data"]])' "$TMPM"))"; exit 1; }
# Per-request context the server allows. llama-server: /props n_ctx divided by its slots. vLLM has no /props and no
# slots: /v1/models reports max_model_len. AGENT_SERVED_CTX overrides both (some llama.cpp builds already report the
# per-slot n_ctx in /props, which the division would undercount).
if [ -n "${AGENT_SERVED_CTX:-}" ]; then case "$AGENT_SERVED_CTX" in *[!0-9]*) echo "ABORT: AGENT_SERVED_CTX must be a number of tokens (got '$AGENT_SERVED_CTX')"; exit 1 ;; esac; SERVED="$AGENT_SERVED_CTX"; echo "note: server context from AGENT_SERVED_CTX=$SERVED"
else
  SERVED=$(curl -sf --max-time 10 "http://$UP/props" | python3 -c 'import json,sys; d=json.load(sys.stdin); g=d.get("default_generation_settings") or {}; n=int(g.get("n_ctx") or d.get("n_ctx") or 0); print(n//max(1,int(d.get("total_slots") or 1)))' 2>/dev/null || echo 0)
  [ "${SERVED:-0}" -gt 0 ] || SERVED=$(python3 -c 'import json,sys; m=[x for x in json.load(open(sys.argv[1]))["data"] if x["id"]==sys.argv[2]]; print(int((m[0] if m else {}).get("max_model_len") or 0))' "$TMPM" "$MODEL" 2>/dev/null || echo 0)
fi
CTX="${AGENT_CTX:-131072}"
# Per-reply output cap. Hermes sends max_tokens from its config on every request, and a request's max_tokens overrides
# the server's -n. Hermes also places compaction at threshold x (context - config max_tokens). Game mode makes all three
# agree: the cap is written into the config as model.max_tokens and the proxy sets it as max_tokens on every request.
# game16 (49152) with the config's threshold 0.93907518 compacts at 0.93907518 x (262144 - 49152) = ~200k tokens.
# Where the cap comes from, first match wins: AGENT_MAX_TOKENS; the server's /props n_predict if positive; AGENT_N_PREDICT;
# the -n of AGENT_PROFILE (game16 | game48, default game16) from game_profiles.sh, the same source start_agent_server.sh
# uses. The demo's llama-server build reports n_predict -1 in /props whatever -n is, so with it the profile value is
# used: start the runner with the same AGENT_PROFILE / AGENT_N_PREDICT as the server. Other modes: AGENT_MAX_TOKENS
# rewrites the config value.
MAXTOK="${AGENT_MAX_TOKENS:-}"; MAXTOK_SRC=""
[ -z "$MAXTOK" ] || [[ "$MAXTOK" =~ ^[1-9][0-9]*$ ]] || { echo "ABORT: AGENT_MAX_TOKENS must be a positive integer"; exit 1; }
if [ "${GAME_MAXTOK_FROM_SERVER:-0}" = 1 ]; then
  PROPS_N=$(curl -sf --max-time 10 "http://$UP/props" | python3 -c 'import json,sys; d=json.load(sys.stdin); g=d.get("default_generation_settings") or {}; n=(g.get("params") or {}).get("n_predict", g.get("n_predict", -1)); print(n if isinstance(n,int) and n>0 else "")' 2>/dev/null || echo "")
  if [ -n "$MAXTOK" ]; then
    MAXTOK_SRC="AGENT_MAX_TOKENS"
    if [ -n "$PROPS_N" ] && [ "$PROPS_N" != "$MAXTOK" ]; then
      echo "note: the server reports -n $PROPS_N; AGENT_MAX_TOKENS=$MAXTOK is sent per request and overrides it"
    fi
  elif [ -n "$PROPS_N" ]; then
    MAXTOK="$PROPS_N"; MAXTOK_SRC="server /props n_predict"
  elif [ -n "${AGENT_N_PREDICT:-}" ]; then
    [[ "$AGENT_N_PREDICT" =~ ^[1-9][0-9]*$ ]] || { echo "ABORT: AGENT_N_PREDICT must be a positive integer"; exit 1; }
    MAXTOK="$AGENT_N_PREDICT"; MAXTOK_SRC="AGENT_N_PREDICT (server /props reports no -n)"
  else
    . "$A/game_profiles.sh"
    MAXTOK=$(game_profile_n_predict "${AGENT_PROFILE:-game16}") || { echo "ABORT: unknown AGENT_PROFILE '${AGENT_PROFILE}' (game16 | game48), or set AGENT_MAX_TOKENS"; exit 2; }
    MAXTOK_SRC="AGENT_PROFILE=${AGENT_PROFILE:-game16} -n from game_profiles.sh (server /props reports no -n)"
  fi
  echo "per-reply cap: $MAXTOK tokens (source: $MAXTOK_SRC)"
  INJECT_MAXTOK="$MAXTOK"; CFG_MAXTOK="$MAXTOK"
else
  INJECT_MAXTOK=""; CFG_MAXTOK="$MAXTOK"
fi
[ "$SERVED" -ge "$CTX" ] || { echo "ABORT: server slot context $SERVED < declared $CTX (start the server with BONSAI_CTX>=$CTX or lower AGENT_CTX)"; exit 2; }
mkdir -p "$DEMO_DIR/agent-runs"
# Atomic creation prevents another invocation from claiming the same run between checks.
mkdir "$RUN" || { echo "ABORT: cannot create $RUN; pick another name"; exit 1; }
mv "$TMPM" "$RUN/models.json"
# until Hermes is launched, any failure removes the run directory and stops the proxy
LAUNCHED=0; MADE_WORK=0; MADE_HOME=0
cleanup(){ [ "$LAUNCHED" = 1 ] && return 0
  { [ -f "$RUN/proxy.pid" ] && kill "$(cat "$RUN/proxy.pid")" 2>/dev/null; } || true
  [ "$MADE_HOME" = 1 ] && [ -n "${HH:-}" ] && [ "$HH" != "$RUN/home" ] && rm -rf -- "$HH" "$(dirname "$HH")" 2>/dev/null || true   # custom AGENT_HOME_ROOT: only what this run created
  [ "$MADE_WORK" = 1 ] && [ -n "${WORK_PARENT:-}" ] && rm -rf -- "$WORK_PARENT" || true
  rm -rf -- "$RUN" || true; echo "launch failed; $RUN and the directories it created were removed" >&2; }
trap cleanup EXIT
curl -sf --max-time 10 "http://$UP/props" > "$RUN/server-props.json" || cp "$RUN/models.json" "$RUN/server-props.json"   # vLLM has no /props: keep /v1/models

# 2. seed and (optionally) the wire proxy
TRACE="${AGENT_TRACE:-0}"; SEED="${AGENT_SEED-42}"; EFFORT="${AGENT_EFFORT:-}"; PRESERVE="${AGENT_PRESERVE:-0}"
# AGENT_PRESERVE=1: reasoning kept across turns. Hermes drops it from its history, so the proxy puts it back
# (logproxy.py PRESERVE_REASONING) and the template is told to render it (preserve_thinking); that needs the proxy.
[ "$PRESERVE" = 1 ] && TRACE=1
INJECT='{}'; BASE="http://$UP/v1"
if [ "$TRACE" = 1 ]; then
  PROXY_PORT=$(python3 -c 'import socket,random
for p in range(10000+random.randint(0,1500),13000):
    s=socket.socket()
    try: s.bind(("127.0.0.1",p)); s.close(); print(p); break
    except OSError: pass')
  INJECT=$(SEED="$SEED" EFFORT="$EFFORT" PRESERVE="$PRESERVE" MAXTOK="$INJECT_MAXTOK" python3 -c "import json,os; d={}; s=os.environ.get('SEED',''); e=os.environ.get('EFFORT','');
k={'reasoning_effort':e} if e else {}; k.update({'preserve_thinking':True} if os.environ.get('PRESERVE')=='1' else {})
d.update({'seed':int(s)} if s else {}); d.update({'chat_template_kwargs':k} if k else {}); m=os.environ.get('MAXTOK',''); d.update({'max_tokens':int(m)} if m else {}); print(json.dumps(d))")
  SEED="$SEED" EFFORT="$EFFORT" INJECT_BODY="$INJECT" PRESERVE_REASONING="$PRESERVE" RESEED_REPEATS="${AGENT_RESEED:-1}" python3 "$A/logproxy.py" "$PROXY_PORT" "$UPH" "$UPP" "$RUN/wire.jsonl" > "$RUN/proxy.log" 2>&1 &
  echo $! > "$RUN/proxy.pid"; sleep 2
  curl -sf --max-time 10 "http://127.0.0.1:$PROXY_PORT/v1/models" >/dev/null || { echo "ABORT: proxy not relaying"; exit 3; }
  BASE="http://127.0.0.1:$PROXY_PORT/v1"
else
  # no proxy: the seed has to be the server's. llama-server reports its -s in /props (4294967295 = none)
  SERVER_SEED=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print((d.get("default_generation_settings") or {}).get("params",{}).get("seed",""))' "$RUN/server-props.json" 2>/dev/null || echo "")
  if [ -n "$SEED" ] && [ "$SERVER_SEED" != "$SEED" ]; then
    echo "ABORT: expected sampler seed $SEED but the server runs with seed ${SERVER_SEED:-unknown}. Start it with AGENT_SERVER_SEED=$SEED (start_agent_server.sh default), or run with AGENT_TRACE=1 to inject the seed per request, or AGENT_SEED= to skip this check."; exit 5
  fi
  [ -n "$EFFORT" ] && { echo "ABORT: AGENT_EFFORT needs AGENT_TRACE=1, or pass --chat-template-kwargs '{\"reasoning_effort\":\"$EFFORT\"}' to the server."; exit 5; }
fi

# 3. a private HERMES_HOME with the recorded config; stock skills from the pinned checkout plus the one
#    extra skill that was present when the demo was recorded (it is named in the system prompt)
HR="${AGENT_HOME_ROOT:-$DEMO_DIR/agent-runs}"; case "$HR" in /*) ;; *) HR="$PWD/$HR" ;; esac   # Hermes gets this path after a cd, so make it absolute here
HH="$HR/$NAME/home"; mkdir -p "$HR/$NAME"
mkdir "$HH" || { echo "ABORT: cannot create private Hermes home $HH; choose a fresh name"; exit 1; }
MADE_HOME=1
[ "$HH" = "$RUN/home" ] || ln -s "$HH" "$RUN/home"
[ -d "$DEMO_DIR/.hermes-agent/skills" ] && cp -a "$DEMO_DIR/.hermes-agent/skills" "$HH/skills"
[ -d "$A/skills" ] && cp -a "$A/skills"/. "$HH/skills"/
# non-game modes: the skateboard recordings ran at stock one-shot Hermes's 90 calls (their configs' 16/8 were never read);
# with hermes_prism_oneshot_max_turns.patch the config value is honoured, so pin 90 to keep those runs reproducible
[ "${GAME_MAXTOK_FROM_SERVER:-0}" = 1 ] || FORCE_TURNS="${AGENT_MAX_TURNS:-90}"
[ -n "${AGENT_MAX_TURNS:-}" ] && FORCE_TURNS="$AGENT_MAX_TURNS"
MODEL_SED=$(printf '%s' "$MODEL" | sed 's|[\\/&]|\\&|g')   # vLLM reports org/name or a path as the id; escape it for the s/// below
sed ${FORCE_TURNS:+-e "s/^  max_turns: [0-9]*/  max_turns: ${FORCE_TURNS}/"} ${AGENT_COMPACT_THRESHOLD:+-e "s/^  threshold: .*/  threshold: ${AGENT_COMPACT_THRESHOLD}/"} -e "s/^  default: .*/  default: ${MODEL_SED}/" -e "s#base_url: http://localhost:[0-9]*/v1#base_url: ${BASE}#" -e "s/^  context_length: .*/  context_length: ${CTX}/" ${CFG_MAXTOK:+-e "s/^  max_tokens: .*/  max_tokens: ${CFG_MAXTOK}/"} "$CFG" > "$HH/config.yaml"
# Vision mode, enforced in the run's config. Hermes routes images by agent.image_input_mode (auto | native | text; in auto
# it follows model.supports_vision), so the mode is set explicitly: a config that declares supports_vision cannot send
# screenshots in caption mode, and one that says text cannot caption in screenshot mode.
# caption: image_input_mode text; Hermes' auxiliary vision client calls the same endpoint (the model captions its own
#   screenshots). With thinking on a caption call can outlast Hermes' 120 s default, so auxiliary.vision.timeout is set to
#   AGENT_CAPTION_TIMEOUT (default 600) unless the config sets one.
# screenshot: image_input_mode native and model.supports_vision true, so images are attached to the main model.
# The mode Hermes resolves from the final config is recorded in run.txt (image_input_mode=) and must match.
"$VENV/bin/python" - "$HH/config.yaml" "$VISION" "${AGENT_CAPTION_TIMEOUT:-600}" <<'PY' || { echo "ABORT: could not set the vision mode in $CFG"; exit 1; }
import sys, yaml
p, vision, timeout = sys.argv[1], sys.argv[2], int(sys.argv[3])
c = yaml.safe_load(open(p)) or {}
c.setdefault("agent", {})["image_input_mode"] = "native" if vision == "screenshot" else "text"
if vision == "screenshot":
    if not isinstance(c.get("model"), dict): sys.exit("config has no model: block")
    c["model"]["supports_vision"] = True
else:
    v = c.setdefault("auxiliary", {}).setdefault("vision", {})
    v.setdefault("timeout", timeout)
yaml.safe_dump(c, open(p, "w"), sort_keys=False, allow_unicode=True)
PY
IMG_MODE=$(HERMES_HOME="$HH" "$VENV/bin/python" -c '
import sys, yaml
from agent.image_routing import decide_image_input_mode
c = yaml.safe_load(open(sys.argv[1])); m = c.get("model") or {}
print(decide_image_input_mode(m.get("provider") or "custom", m.get("default") or sys.argv[2], c))' "$HH/config.yaml" "$MODEL" 2>/dev/null | tail -1) || IMG_MODE=
case "$VISION:$IMG_MODE" in screenshot:native|caption:text) ;; *) echo "ABORT: AGENT_VISION=$VISION but Hermes resolves image_input_mode=${IMG_MODE:-(could not determine: decide_image_input_mode failed; check HERMES_REF)}"; exit 1 ;; esac

# 4. Claim a fresh workspace atomically; never remove or reuse existing work.
mkdir -p "$ROOT"
mkdir "$WORK_PARENT" || { echo "ABORT: cannot create $WORK_PARENT; pick another name or workspace root"; exit 1; }
MADE_WORK=1
WORK="$WORK_PARENT/workspace"; mkdir "$WORK"; ln -s "$WORK" "$RUN/workspace"
[ -n "$SEED_DIR" ] && cp -a "$SEED_DIR"/. "$WORK"/ && rm -f "$WORK/TASK.md"
cp "$TASK" "$WORK/TASK.md"
{ echo "model=$MODEL"; echo "upstream=$UP"; echo "base_url=$BASE"; echo "trace=$TRACE"; echo "preserve_reasoning=$PRESERVE"; echo "hermes_empty_recovery=${HERMES_EMPTY_RECOVERY:-off}"; echo "hermes_cut_recovery=$([ "${HERMES_PRISM_CUT_RECOVERY:-}" = 1 ] && echo on || echo off)"; echo "reseed_repeats=$([ "$TRACE" = 1 ] && [ "${AGENT_RESEED:-1}" != 0 ] && echo on || echo off)"; echo "seed=${SEED:-none} ($([ "$TRACE" = 1 ] && echo injected-per-request || echo server -s))"; echo "inject=$INJECT"; echo "config=$(basename "$CFG")"; echo "vision=$VISION"; echo "image_input_mode=$IMG_MODE"; echo "max_turns=$(sed -n "s/^  max_turns: \([0-9]*\).*/\1/p" "$HH/config.yaml")"; echo "compaction_threshold=$(sed -n "s/^  threshold: //p" "$HH/config.yaml")"; echo "declared_ctx=$CTX"; echo "max_tokens=${INJECT_MAXTOK:+$INJECT_MAXTOK per request (proxy), config }$(sed -n "s/^  max_tokens: //p" "$HH/config.yaml")"; [ -n "$MAXTOK_SRC" ] && echo "max_tokens_source=$MAXTOK_SRC"; echo "server_ctx_per_slot=$SERVED"; echo "task=$TASK"; [ -n "$SEED_DIR" ] && echo "seeded_from=$SEED_DIR"; echo "hermes=$(git -C "$DEMO_DIR/.hermes-agent" rev-parse --short HEAD 2>/dev/null)"; echo "hermes_home=$HH"; echo "workspace=$WORK"; echo "agent_browser=$( { [ -x "$DEMO_DIR/.agent-browser/node_modules/.bin/agent-browser" ] && "$DEMO_DIR/.agent-browser/node_modules/.bin/agent-browser" --version; } 2>/dev/null || echo unpinned-npx)"; echo "started=$(date -u +%FT%TZ)"; } > "$RUN/run.txt"

# 4b. Optional sandbox (AGENT_SANDBOX_USER=1; Linux, run as root). The agent runs shell commands with --yolo, and as root
#     a command such as `rm -rf` outside the workspace can damage the host or this checkout. With the sandbox, Hermes and
#     every tool it runs (terminal, code, files, browser) run as a fresh per-run user (uid 61000-64999, own group, no
#     supplementary groups, no capabilities). Users are never removed: removing one would free its uid for reuse, and the
#     next user with that uid would own the old run's workspace. When the range is used up the launch aborts with a
#     message; remove old bagentNNNNN users (userdel) together with their runs' workspaces to free uids. It can write only its workspace, its Hermes home, its own HOME, the two
#     recovery logs, /tmp and /dev/shm; the run dir, wire.jsonl and the proxy stay owned by root. The demo checkout and
#     the Hermes venv must be readable by other users. Browsers installed for root (agent-browser, Playwright) usually
#     live in root's private home: move or copy them to a readable place and list them in AGENT_SANDBOX_BROWSER_DIRS as
#     <dir>=<path under the user's HOME> pairs (default: /opt/agent-browser-browsers=.agent-browser/browsers and
#     /opt/ms-playwright=.cache/ms-playwright, each linked only if it exists).
#     /tmp stays shared (a private mount namespace needs CAP_SYS_ADMIN, which containers usually lack), and /tmp is sticky:
#     a file another sandbox user created there cannot be replaced, so an agent writing a fixed name such as
#     /tmp/game.js would hit "Permission denied" on a leftover from an earlier run. So, before each launch, entries in
#     /tmp and /dev/shm owned by sandbox users (uid 61000-64999) with no running process are removed, and the run's
#     TMPDIR/TMP/TEMP point into its own HOME. Two runs alive at once can still collide on the same fixed /tmp name.
RUNAS=()
if [ "${AGENT_SANDBOX_USER:-0}" = 1 ]; then
  [ "$(uname -s)" = Linux ] && [ "$(id -u)" = 0 ] || { echo "ABORT: AGENT_SANDBOX_USER=1 needs Linux and root"; exit 6; }
  for c in useradd setpriv flock getent pgrep; do command -v $c >/dev/null || { echo "ABORT: AGENT_SANDBOX_USER=1 needs $c"; exit 6; }; done
  for u in $(find /tmp /dev/shm -mindepth 1 -maxdepth 1 -uid +60999 -uid -65000 -printf '%U\n' 2>/dev/null | sort -u); do
    pgrep -u "$u" >/dev/null && continue   # that run is still alive
    find /tmp /dev/shm -mindepth 1 -maxdepth 1 -uid "$u" -exec rm -rf -- {} + 2>/dev/null || true; done
  LOCKD=/run; [ -d $LOCKD ] && [ -w $LOCKD ] || LOCKD=/var/lock   # root-only dir: a sandbox user cannot plant a symlink there
  SBU=$( ( flock 9; for u in $(seq 61000 64999); do getent passwd $u >/dev/null || getent group $u >/dev/null || { useradd -M -U -u $u -d "/home/bagent$u" -s /bin/bash "bagent$u" >/dev/null 2>&1 && echo $u && break; }; done ) 9>>"$LOCKD/bonsai_agent_useradd.lock" ) || SBU=
  [ -n "$SBU" ] || { echo "ABORT: could not create a sandbox user (uids 61000-64999 used up, or useradd failed)"; exit 6; }
  # HOME lives outside the run dir, so archiving a run does not follow the browser links into the browser installs
  UHOME="/home/bagent$SBU"; mkdir -p "$UHOME/tmp"
  for pair in ${AGENT_SANDBOX_BROWSER_DIRS:-/opt/agent-browser-browsers=.agent-browser/browsers /opt/ms-playwright=.cache/ms-playwright}; do
    src=${pair%%=*}; dst="$UHOME/${pair#*=}"; [ -d "$src" ] || continue; mkdir -p "$(dirname "$dst")"; ln -s "$src" "$dst"; done
  touch "$RUN/empty_recovery.jsonl" "$RUN/cut_recovery.jsonl"
  chown -R "$SBU:$SBU" "$HH" "$UHOME" "$WORK" "$RUN/empty_recovery.jsonl" "$RUN/cut_recovery.jsonl"
  chmod 700 "$WORK" "$UHOME" "$HH"
  # the run dir (wire.jsonl, logs) and the workspace parent stay root-owned; only root and this run's own group can
  # enter them, so another run's sandbox user cannot read this run's transcript, config or game
  chgrp "$SBU" "$RUN" "$HR/$NAME" "$WORK_PARENT"; chmod 750 "$RUN" "$HR/$NAME" "$WORK_PARENT"
  RUNAS=(setpriv --reuid="$SBU" --regid="$SBU" --clear-groups --inh-caps=-all --bounding-set=-all --no-new-privs env HOME="$UHOME" USER="bagent$SBU" LOGNAME="bagent$SBU" TMPDIR="$UHOME/tmp" TMP="$UHOME/tmp" TEMP="$UHOME/tmp")
  echo "sandbox_user=bagent$SBU uid=$SBU home=$UHOME" >> "$RUN/run.txt"
fi

# 5. launch Hermes detached; the task text is read from a file so it never sits in argv. The pinned
#    agent-browser (install_hermes.sh) goes first on PATH so Hermes does not fall back to npx.
[ -x "$DEMO_DIR/.agent-browser/node_modules/.bin/agent-browser" ] && export PATH="$DEMO_DIR/.agent-browser/node_modules/.bin:$PATH"
# Browser rendering (AGENT_BROWSER_RENDER). A headless Chrome falls back to software WebGL (SwiftShader); 3D games the
#     agent tests in the browser then run at a few frames per second and take several CPU cores each, which slows its
#     play-testing and, with several runs per machine, starves the CPU. gpu = render WebGL on the GPU through ANGLE over
#     EGL (Linux with the NVIDIA driver and libEGL, e.g. Debian/Ubuntu libegl1). Recorded in run.txt (browser_render=).
#     Hermes adds --no-sandbox,--disable-dev-shm-usage itself only while AGENT_BROWSER_ARGS is unset (as root, in Docker,
#     or where AppArmor restricts user namespaces), so setting the variable here repeats that check to keep them.
case "${AGENT_BROWSER_RENDER:-default}" in gpu|default) ;; *) echo "ABORT: AGENT_BROWSER_RENDER must be gpu or default (got '$AGENT_BROWSER_RENDER')"; exit 1 ;; esac
if [ "${AGENT_BROWSER_RENDER:-default}" = gpu ]; then
  if [ -z "${AGENT_BROWSER_ARGS:-}" ] && { { [ "$(id -u)" = 0 ] && [ "${AGENT_SANDBOX_USER:-0}" != 1 ]; } || [ -f /.dockerenv ] \
       || [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null)" = 1 ]; }; then
    AGENT_BROWSER_ARGS="--no-sandbox,--disable-dev-shm-usage"
  fi
  export AGENT_BROWSER_ARGS="${AGENT_BROWSER_ARGS:+$AGENT_BROWSER_ARGS,}--use-angle=gl-egl,--enable-gpu,--ignore-gpu-blocklist"
  echo "browser_render=gpu args=$AGENT_BROWSER_ARGS" >> "$RUN/run.txt"
else
  echo "browser_render=default" >> "$RUN/run.txt"
fi
cd "$WORK"
# Harness version, so runs can later be filtered by the exact runner/proxy they used.
{ echo "harness_git=$(git -C "$DEMO_DIR" describe --always --dirty --abbrev=12 2>/dev/null || echo unknown)"
  echo "logproxy_sha256=$( { command -v sha256sum >/dev/null && sha256sum "$A/logproxy.py" || shasum -a 256 "$A/logproxy.py"; } | cut -d' ' -f1)"; } >> "$RUN/run.txt"
HERMES_HOME="$HH" HERMES_EMPTY_RECOVERY_LOG="$RUN/empty_recovery.jsonl" HERMES_PRISM_CUT_RECOVERY_LOG="$RUN/cut_recovery.jsonl" \
  "$VENV/bin/python" "$A/daemonize.py" "$RUN/hermes.pid" "$RUN/stdout.log" "$RUN/stderr.log" \
  ${RUNAS[@]+"${RUNAS[@]}"} "$VENV/bin/python" "$A/hermes_z.py" "$WORK/TASK.md" -m "$MODEL" --provider custom -t file,terminal,coding,web,search,browser --yolo --cli
# daemonize.py returns before Hermes execs: wait for the pid file, then require the process to survive a few seconds
HPID=""; for _ in $(seq 1 50); do [ -s "$RUN/hermes.pid" ] && HPID=$(cat "$RUN/hermes.pid") && break; sleep 0.2; done
sleep 4
if [ -z "$HPID" ] || ! kill -0 "$HPID" 2>/dev/null; then
  echo "ABORT: Hermes did not start or exited within 4 s. stderr tail:" >&2; { tail -n 20 "$RUN/stderr.log" >&2; } 2>/dev/null || true; exit 4
fi
LAUNCHED=1; trap - EXIT
# trace mode: the proxy must not outlive Hermes; a detached reaper stops it once the Hermes pid is gone
if [ "$TRACE" = 1 ]; then
  "$VENV/bin/python" "$A/daemonize.py" "$RUN/reaper.pid" /dev/null /dev/null \
    /bin/sh -c "while kill -0 $HPID 2>/dev/null; do sleep 5; done; kill \$(cat '$RUN/proxy.pid') 2>/dev/null"
fi
echo "launched: $NAME  (hermes pid $HPID${TRACE:+$([ "$TRACE" = 1 ] && echo ", proxy pid $(cat "$RUN/proxy.pid")")})"; sed 's/^/  /' "$RUN/run.txt"
if [ "$TRACE" = 1 ]; then echo "watch:  wc -l $RUN/wire.jsonl        deliverable: $RUN/workspace/"; else echo "watch:  tail -f $RUN/stdout.log        deliverable: $RUN/workspace/"; fi
echo "stop:   kill \$(cat $RUN/hermes.pid)$([ "$TRACE" = 1 ] && echo " \$(cat $RUN/proxy.pid)")"
