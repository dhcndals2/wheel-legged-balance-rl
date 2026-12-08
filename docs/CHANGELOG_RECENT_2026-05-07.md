# Recent Changes (2026-05-07)

이 문서는 최근 대화에서 반영된 Flamingo Light 2WL 학습/재생 관련 변경사항을 요약한다.

## 1) 공유 USD 적용 및 복구

- 공유 USD 압축 해제 후 학습/재생 기본 경로로 연결.
- 공유 USD의 누락 payload(`configuration/*.usd`) 문제를 보완해 로드 가능 상태로 맞춤.
- 기본 사용 USD:
  - `share_usd_flamingo_light_20260506_083659/flamingo_light_v01_2_1_merge_joints.usd`

## 2) Train/Play 디버그 로그 강화

- `scripts/co_rl/train.py`
  - env0(robot1) 기준 입력/출력/action/cmd/base_height/base_z 출력 추가.
  - `rpy_deg`(roll/pitch deg) 로그 추가.
  - Gymnasium 5-튜플 step 반환 형식에 맞게 언패킹 수정(too many values to unpack 오류 수정).
- `scripts/co_rl/play.py`
  - env0 기준 `imu`, `rpy_deg`, `base_height`, `base_z`, `cmd`, `joint_pos/vel`, `action_raw/clip`, `target` 출력 추가.
  - 로그를 멀티라인 포맷으로 변경해 가독성 개선.

## 3) Runner import/로그 수정

- `scripts/co_rl/core/runners/on_policy_runner.py`
  - `isaaclab.utils.math` 조기 import 제거(`pxr` import 오류 회피).
  - 자세 로그 계산을 내부 torch 수식 기반으로 처리.
  - `rp_rms_Deg` 대신 방향성 확인용 지표 추가:
    - `Metrics/attitude/roll_deg_mean`
    - `Metrics/attitude/pitch_deg_mean`

## 4) 2WL Flat/Rough 스크립트 및 USD 정렬

- `run_train_light_2wl.sh`, `run_play_light_2wl.sh`
  - shared USD 기본 사용(`USE_SHARED_USD=1`) + fallback 경로 유지.
- `run_train_light_2wl_rough_random_mix.sh`, `run_play_light_2wl_rough_random_mix.sh`
  - shared USD 경로 반영 및 관련 환경변수 정리.

## 5) Spawn/초기자세 관련 반영

- rough 2wl random-mix 기준 spawn pitch 기본값을 `0.0`으로 운용:
  - `FLAMINGO_SPAWN_PITCH_RAD=0.0`
- shoulder reset 범위 유지:
  - `left/right_shoulder_joint in [-0.5236, -0.05]` (좌우 tied)

## 6) 제어 주기(HZ) 분리 스크립트 추가

- 신규 스크립트:
  - `run_train_light_2wl_100hz.sh`
  - `run_play_light_2wl_100hz.sh`
  - `run_train_light_2wl_200hz.sh`
  - `run_play_light_2wl_200hz.sh`
- 로그 루트 분리:
  - `logs/co_rl_new_100hz`
  - `logs/co_rl_new_200hz`
- 제어 주기 오버라이드:
  - `FLAMINGO_CONTROL_DECIMATION=2` (100Hz)
  - `FLAMINGO_CONTROL_DECIMATION=1` (200Hz)
- 공통 기반:
  - physics `dt=0.005s`, decimation으로 control rate 조정.

## 7) Height/Attitude 튜닝 반영

- flat 2wl base height reward target 변경:
  - 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
  - `target_height: 0.31 -> 0.24`

## 8) Wheel damping 변경

- 파일: `lab/flamingo/assets/flamingo/flamingo_light_v1_2wl.py`
- 변경:
  - `wheels damping: 0.3 -> 0.15`

## 9) 참고 메모

- delay randomization(`min/max_delay`)은 physics step(5ms) 기준이므로,
  - 0~4 step = 0~20ms는 50/100/200Hz 모두 동일 시간폭.
  - 단, 100Hz/200Hz일수록 control tick 대비 상대 지연은 더 크게 느껴짐.
