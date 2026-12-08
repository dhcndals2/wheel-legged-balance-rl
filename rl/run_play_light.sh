#!/bin/bash
set -euo pipefail

if [ -z "${TERM:-}" ] || [ "${TERM}" = "dumb" ]; then
  export TERM=xterm
fi

ROOT="/workspace/isaaclab"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="${SCRIPT_DIR}/scripts/co_rl/play.py"
LOG_BASE="${SCRIPT_DIR}/logs/co_rl"
export PYTHONPATH="${SCRIPT_DIR}:${PYTHONPATH:-}"

TASK="Isaac-Velocity-Flat-Flamingo-Light-Play-v1-ppo"
ALGO="ppo"
NUM_ENVS=64
HEADLESS=0
REAL_TIME=0
PLOT="False"
LOAD_RUN=""
CHECKPOINT=""
NUM_POLICY_STACKS=2
NUM_CRITIC_STACKS=2
EXTRA_ARGS=()

print_help() {
  cat <<'EOH'
Usage:
  ./run_play_light.sh [options]

Options:
  -t, --task <name>                 Task name (default: Isaac-Velocity-Flat-Flamingo-Light-Play-v1-ppo)
  -a, --algo <name>                 Algorithm name (default: ppo)
  -r, --run <run_name>              Run folder name (default: latest)
  -c, --checkpoint <file>           Checkpoint file (default: latest model_*.pt)
  -n, --num-envs <int>              Number of envs for playback (default: 64)
  --num-policy-stacks <int>         Policy observation stack count (default: 2)
  --num-critic-stacks <int>         Critic observation stack count (default: 2)
  --plot <True|False>               Plot option passed to play.py (default: False)
  --real-time                       Enable real-time playback
  --headless                        Headless mode
  --no-headless                     Viewer mode (default)
  -h, --help                        Show this help

Examples:
  ./run_play_light.sh
  ./run_play_light.sh -r 2026-03-16_17-09-35 -c model_500.pt
  ./run_play_light.sh --real-time --num-envs 1
EOH
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -t|--task)
      TASK="$2"; shift 2 ;;
    -a|--algo)
      ALGO="$2"; shift 2 ;;
    -r|--run)
      LOAD_RUN="$2"; shift 2 ;;
    -c|--checkpoint)
      CHECKPOINT="$2"; shift 2 ;;
    -n|--num-envs)
      NUM_ENVS="$2"; shift 2 ;;
    --num-policy-stacks)
      NUM_POLICY_STACKS="$2"; shift 2 ;;
    --num-critic-stacks)
      NUM_CRITIC_STACKS="$2"; shift 2 ;;
    --plot)
      PLOT="$2"; shift 2 ;;
    --real-time)
      REAL_TIME=1; shift ;;
    --headless)
      HEADLESS=1; shift ;;
    --no-headless)
      HEADLESS=0; shift ;;
    -h|--help)
      print_help; exit 0 ;;
    *)
      EXTRA_ARGS+=("$1"); shift ;;
  esac
done

if [[ ! -d "${LOG_BASE}" ]]; then
  echo "[ERROR] No logs found: ${LOG_BASE}"
  echo "        Run training first with ./run_train_light.sh"
  exit 1
fi

LATEST_RUN_PATH=""
if [[ -z "${LOAD_RUN}" ]]; then
  LATEST_RUN_PATH="$(ls -1dt "${LOG_BASE}"/*/"${ALGO}"/*/ 2>/dev/null | head -n 1 || true)"
  if [[ -z "${LATEST_RUN_PATH}" ]]; then
    echo "[ERROR] Could not find run directory under ${LOG_BASE}/*/${ALGO}/*"
    exit 1
  fi
  LOAD_RUN="$(basename "${LATEST_RUN_PATH}")"
else
  LATEST_RUN_PATH="$(find "${LOG_BASE}" -mindepth 3 -maxdepth 3 -type d -name "${LOAD_RUN}" | head -n 1 || true)"
  if [[ -z "${LATEST_RUN_PATH}" ]]; then
    echo "[ERROR] Could not find run '${LOAD_RUN}' under ${LOG_BASE}"
    exit 1
  fi
fi

if [[ -z "${CHECKPOINT}" ]]; then
  CKPT_PATH="$(ls -1 "${LATEST_RUN_PATH}"/model_*.pt 2>/dev/null | sort -V | tail -n 1 || true)"
  if [[ -z "${CKPT_PATH}" ]]; then
    echo "[ERROR] No checkpoint found in ${LATEST_RUN_PATH}"
    exit 1
  fi
  CHECKPOINT="$(basename "${CKPT_PATH}")"
else
  CKPT_PATH="${LATEST_RUN_PATH}/${CHECKPOINT}"
  if [[ ! -f "${CKPT_PATH}" ]]; then
    echo "[ERROR] Checkpoint not found: ${CKPT_PATH}"
    exit 1
  fi
fi

ARGS=(
  --task "${TASK}"
  --algo "${ALGO}"
  --num_envs "${NUM_ENVS}"
  --num_policy_stacks "${NUM_POLICY_STACKS}"
  --num_critic_stacks "${NUM_CRITIC_STACKS}"
  --load_run "${LOAD_RUN}"
  --checkpoint "${CHECKPOINT}"
  --plot "${PLOT}"
)
if [[ "${HEADLESS}" -eq 1 ]]; then
  ARGS+=(--headless)
fi
if [[ "${REAL_TIME}" -eq 1 ]]; then
  ARGS+=(--real-time)
fi
ARGS+=("${EXTRA_ARGS[@]}")

echo ">> Flamingo-Light play"
echo ">> task: ${TASK}"
echo ">> algo: ${ALGO}"
echo ">> run: ${LOAD_RUN}"
echo ">> checkpoint: ${CHECKPOINT}"
echo ">> num_envs: ${NUM_ENVS}"
echo ">> stacks(policy/critic): ${NUM_POLICY_STACKS}/${NUM_CRITIC_STACKS}"

cd "${ROOT}"
./isaaclab.sh -p "${SCRIPT}" "${ARGS[@]}"
