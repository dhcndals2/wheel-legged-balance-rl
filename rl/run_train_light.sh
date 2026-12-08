#!/bin/bash
set -euo pipefail

if [ -z "${TERM:-}" ] || [ "${TERM}" = "dumb" ]; then
  export TERM=xterm
fi

ROOT="/workspace/isaaclab"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="${SCRIPT_DIR}/scripts/co_rl/train.py"
export PYTHONPATH="${SCRIPT_DIR}:${PYTHONPATH:-}"

TASK="Isaac-Velocity-Flat-Flamingo-Light-v1-ppo"
ALGO="ppo"
NUM_ENVS=128
HEADLESS=0
MAX_ITERS=""
RUN_NAME=""
SEED=""
NUM_POLICY_STACKS=2
NUM_CRITIC_STACKS=2
EXTRA_ARGS=()

print_help() {
  cat <<'EOH'
Usage:
  ./run_train_light.sh [options]

Options:
  -t, --task <name>                 Task name (default: Isaac-Velocity-Flat-Flamingo-Light-v1-ppo)
  -a, --algo <name>                 Algorithm name (default: ppo)
  -n, --num-envs <int>              Number of environments (default: 4096)
  --max-iters <int>                 Override max training iterations
  --run-name <name>                 Run name suffix
  --seed <int>                      Random seed
  --num-policy-stacks <int>         Policy observation stack count (default: 2)
  --num-critic-stacks <int>         Critic observation stack count (default: 2)
  --headless                        Headless mode (default)
  --no-headless                     Viewer mode
  -h, --help                        Show this help

Examples:
  ./run_train_light.sh
  ./run_train_light.sh -n 1024 --max-iters 5000
  ./run_train_light.sh --task Isaac-Velocity-Flat-Flamingo-Light-v1-ppo --num-policy-stacks 2 --num-critic-stacks 2
EOH
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -t|--task)
      TASK="$2"; shift 2 ;;
    -a|--algo)
      ALGO="$2"; shift 2 ;;
    -n|--num-envs)
      NUM_ENVS="$2"; shift 2 ;;
    --max-iters)
      MAX_ITERS="$2"; shift 2 ;;
    --run-name)
      RUN_NAME="$2"; shift 2 ;;
    --seed)
      SEED="$2"; shift 2 ;;
    --num-policy-stacks)
      NUM_POLICY_STACKS="$2"; shift 2 ;;
    --num-critic-stacks)
      NUM_CRITIC_STACKS="$2"; shift 2 ;;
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

ARGS=(
  --task "${TASK}"
  --algo "${ALGO}"
  --num_envs "${NUM_ENVS}"
  --num_policy_stacks "${NUM_POLICY_STACKS}"
  --num_critic_stacks "${NUM_CRITIC_STACKS}"
)
if [[ "${HEADLESS}" -eq 1 ]]; then
  ARGS+=(--headless)
fi
if [[ -n "${MAX_ITERS}" ]]; then
  ARGS+=(--max_iterations "${MAX_ITERS}")
fi
if [[ -n "${RUN_NAME}" ]]; then
  ARGS+=(--run_name "${RUN_NAME}")
fi
if [[ -n "${SEED}" ]]; then
  ARGS+=(--seed "${SEED}")
fi
ARGS+=("${EXTRA_ARGS[@]}")

echo ">> Flamingo-Light training"
echo ">> task: ${TASK}"
echo ">> algo: ${ALGO}"
echo ">> num_envs: ${NUM_ENVS}"
echo ">> stacks(policy/critic): ${NUM_POLICY_STACKS}/${NUM_CRITIC_STACKS}"
[[ -n "${MAX_ITERS}" ]] && echo ">> max_iterations: ${MAX_ITERS}"
[[ -n "${RUN_NAME}" ]] && echo ">> run_name: ${RUN_NAME}"

cd "${ROOT}"
./isaaclab.sh -p "${SCRIPT}" "${ARGS[@]}"
