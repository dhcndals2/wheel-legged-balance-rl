# Jetson Orin Nano Deployment Spec (Flamingo Light 2WL Rough RandomMix)

기준 날짜: 2026-04-30  
기준 코드 루트: `/workspace/isaaclab/my_work/external/Isaac-RL-Two-wheel-Legged-Bot`

이 문서는 **Jetson Orin Nano 실기 구동**을 위해 필요한 입력/출력/주기/범위/랜덤화 정보를 현재 코드 기준으로 정리한 운영 문서다.

## 1) 대상 태스크/실행 기준
- 학습 태스크: `Isaac-Velocity-Rough-Flamingo-Light-2WL-FlatReward-Random-v1-ppo`
- 실행 스크립트:
  - `run_train_light_2wl_rough_random_mix.sh`
  - `run_play_light_2wl_rough_random_mix.sh`
- 정책 스택:
  - `num_policy_stacks=2`
  - `num_critic_stacks=2`

## 2) 제어/시뮬레이션 주기
- Physics dt: `0.005 s` (200 Hz)
- Decimation: `4`
- Policy/Env step dt: `0.02 s` (50 Hz)
- Episode length: `20.0 s`
- Command resampling time: `6.0 ~ 8.0 s`

해석:
- 정책은 50 Hz로 액션 출력.
- 액추에이터 지연(`0~4` physics step)은 `0~20 ms`에 해당.

## 3) 명령(Command) 스펙
명령 벡터: `base_velocity = [lin_vel_x, lin_vel_y, ang_vel_z, pos_z]`

- `lin_vel_x`: `0.0 ~ 1.0 m/s`
- `lin_vel_y`: `0.0 ~ 0.0 m/s`
- `ang_vel_z`: `-1.0 ~ 1.0 rad/s`
- `pos_z`: `0.0 ~ 0.0` (현재 비활성)
- standing env 비율: `0.1`
- 초기 phase time: `1.0 s`

## 4) 액션(Action) 스펙 (정책 출력 -> 모터 참조)
정책 출력 액션 순서:
1. `left_shoulder_joint` position action
2. `right_shoulder_joint` position action
3. `left_wheel_joint` velocity action
4. `right_wheel_joint` velocity action

정책 출력은 `[-1, 1]`로 clamp됨.

- Shoulder action scale: `1.0`
- Wheel velocity action scale: `40.0`

실기 변환 권장:
- shoulder: 정책 출력을 원하는 목표각(rad)로 매핑(학습 시 joint position action)
- wheel: `wheel_ref_rad_s ~= action * 40.0`

## 5) 모터/액추에이터 파라미터
자산 파일 기준: `lab/flamingo/assets/flamingo/flamingo_light_v1_2wl.py`

### Shoulder joints
- `effort_limit=17.0`
- `velocity_limit=40.0`
- `stiffness=35.0`
- `damping=0.45`
- `friction=0.0`
- `armature=0.01`
- delay: `min_delay=0`, `max_delay=4` physics step

### Wheel joints
- `effort_limit=17.0`
- `velocity_limit=40.0`
- `stiffness=0.0`
- `damping=0.3`
- `friction=0.0`
- `armature=0.01`
- delay: `min_delay=0`, `max_delay=4` physics step

## 6) 초기 자세 / 리스폰 랜덤화
### 초기 자세(init_state)
- base pos: `(0.0, 0.0, 0.2)`
- joint pos:
  - `left_shoulder_joint=-0.5236 rad`
  - `right_shoulder_joint=-0.5236 rad`
  - `left_wheel_joint=0.0`
  - `right_wheel_joint=0.0`
- joint vel: all `0.0`

### rough 2wl reset(randomization)
- `reset_robot_joints.position_range = (-0.1, 0.1)`
- `reset_robot_joints.velocity_range = (0.0, 0.0)`
- reset pose:
  - roll: `0`
  - pitch: `FLAMINGO_SPAWN_PITCH_RAD` (스크립트 기본 `0.7 rad`)
  - yaw: `[-pi, pi]` (360도 랜덤)
- reset velocity: all `0`
- spawn terrain row/col random: enabled

### Shoulder 시작값 랜덤화 프로파일 (태스크별)
- `RandomMix` (`Isaac-Velocity-Rough-Flamingo-Light-2WL-FlatReward-Random-v1-ppo`)
  - reset 방식: `reset_joints_by_offset`
  - shoulder는 기본 자세(`-0.5236 rad`) 기준으로 `position_range=(-0.1, 0.1)` 오프셋 랜덤
- `StageMix` (`Isaac-Velocity-Rough-Flamingo-Light-2WL-FlatReward-StageMix-v1-ppo`)
  - reset 방식: `reset_joints_with_targets`
  - shoulder 목표값을 직접 랜덤 샘플: `-0.30 ~ -0.05 rad`
  - stage mix init shoulder: `-0.175 rad` (중간값)

## 7) 물리 랜덤화(실기 mismatch 대응)
rough cfg 기준:
- base mass add: `(-0.5, +1.0) kg` on `base_link`
- friction range:
  - static: `0.4 ~ 1.1`
  - dynamic: `0.3 ~ 0.9`
- push disturbance interval: `12 ~ 16 s`
- push velocity range:
  - x: `-0.5 ~ 0.5`
  - y: `-0.35 ~ 0.35`
  - z: `-0.35 ~ 0.35`

## 8) 지형(Terrain) 스펙
RandomMix에서 실제 사용 지형 4종:
- `flat_spawn`
- `smooth_ramp_up`
- `smooth_ramp_down`
- `grid_curbs`

각 지형 비율: 균등(현재 4종)

공통 generator:
- tile size: `10m x 10m`
- grid: `num_rows=10`, `num_cols=8`
- heightfield resolution:
  - `horizontal_scale=0.05 m`
  - `vertical_scale=0.001 m`

Ramps:
- height diff range: `0.20 ~ 1.20 m`
- center safe flat half-width: `0.70 m`

Grid curbs:
- curb height: `0.02 ~ 0.045 m`
- curb width: `0.22 m`

참고: `pyramid_drop_steps` 지형 정의는 파일에 존재하지만 현재 RandomMix selected_keys에서 비활성화됨.

## 9) 관측(실기 수집 데이터) 목록
실기 배포 시 정책 입력 재현을 위해 최소 아래 항목이 필요.

### 필수(권장 하드 실시간)
- IMU base ang vel (x,y,z) [rad/s]
- gravity/projected gravity or base orientation proxy
- shoulder joint pos [rad]
- shoulder + wheel joint vel [rad/s]
- previous action (4-dim)
- command (`lin_vel_x`, `lin_vel_y`, `ang_vel_z`, `pos_z`)

### 선택/확장
- wheel contact (binary/force threshold)
- caster contact time
- base linear velocity estimates
- relative base height

주의:
- rough 2wl cfg는 height-scan 계열 센서를 비활성화한 정책 구성을 사용 중.
- 실기 입력 파이프라인은 학습 때 활성화된 관측과 차원/순서를 정확히 맞춰야 함.

### 9-1) 학습 시 관측 노이즈(Observation Noise) 정리
기준: `rough_random_mix` train (play는 corruption 비활성 가능)

정책 `stack_policy`에 적용되는 노이즈:
- `joint_pos` (shoulder): `Uniform[-0.05, +0.05] rad`
  - 퍼센트 기준 A (shoulder 동작 범위 대략 `-0.75 ~ 0.0 rad`, 폭 `0.75 rad`): `±6.67%`
  - 퍼센트 기준 B (절대 최대각 `0.75 rad` 대비): `±6.67%`
- `joint_vel` (shoulder + wheel): `Uniform[-1.0, +1.0] rad/s`
  - 퍼센트 기준 (actuator `velocity_limit=40 rad/s`): `±2.5%`
- `base_ang_vel`: `Uniform[-0.15, +0.15] rad/s` (term scale 0.25 별도)
  - 퍼센트 기준 A (현재 yaw command 범위 `±1.0 rad/s`): `±15%`
  - 퍼센트 기준 B (actuator `velocity_limit=40 rad/s`와 비교 시): `±0.375%` (해석 의미는 낮음)
- `base_projected_gravity`: `Uniform[-0.05, +0.05]` (무차원 벡터 성분)
  - 퍼센트 기준 (중력 단위벡터 성분 스케일 `[-1, 1]`): `±5%`

정책 `none_stack_policy` 노이즈:
- 기본 정의에는 `height_scan: Uniform[-0.1, +0.1]`가 있으나,
- 현재 rough 2wl 설정에서 `none_stack_policy.height_scan = None`으로 비활성화됨.
  - 참고 퍼센트(정의상 clip `[-1, 1]` 기준): `±10%`

현재 rough 2wl에서 비활성/제거된 none-stack 관측:
- `base_lin_vel`, `base_pos_z`, `current_reward`, `is_contact`, `lift_mask`, `height_scan`
- `roll_pitch_commands`, `event_commands`

비고:
- Critic 그룹은 기본적으로 `enable_corruption=False`(노이즈 미적용).
- Play cfg에서는 `stack_policy` / `none_stack_policy` corruption을 끄도록 설정 가능.
- 퍼센트는 비교 기준에 따라 값이 달라질 수 있으므로, 보고서에는 반드시 기준(A/B)을 함께 표기.

## 10) 로깅(수집 데이터) 스키마 제안
아래 항목을 50 Hz(최소 25 Hz)로 저장 권장.

- timestamp [s]
- command: `vx_cmd [m/s], vy_cmd [m/s], wz_cmd [rad/s], z_cmd`
- state:
  - `imu_wx, imu_wy, imu_wz [rad/s]`
  - `joint_pos_shoulder_l/r [rad]`
  - `joint_vel_shoulder_l/r [rad/s]`
  - `joint_vel_wheel_l/r [rad/s]`
- action:
  - `a0..a3` (policy raw after clamp)
  - `wheel_ref_l/r [rad/s]` (action*40)
- motor feedback:
  - `motor_torque_l/r [N*m]` (가능 시)
  - `motor_current_l/r [A]`
  - `motor_temp [degC]`
- contact/safety:
  - `wheel_contact_l/r`
  - `emergency_stop_flag`
  - `fault_code`

## 11) Jetson Orin Nano 구동 체크리스트
- 모델 추론 주기 50 Hz 확보 (end-to-end latency 측정)
- 정책 입력 정규화/스케일 학습과 동일 적용
- 액션 clamp `[-1,1]` 유지
- 휠 참조속도 제한: `|w_ref| <= 40 rad/s` (초기에는 더 낮게 제한 권장)
- 토크/전류 소프트 리미트 적용
- watchdog/estop 하드웨어 연동
- 로그 저장(Section 10) 활성화

## 12) 파일 출처
- `run_train_light_2wl_rough_random_mix.sh`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/velocity_env_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_flat_reward_random_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_flat_reward_stage_mix_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/mdp/events.py`
- `lab/flamingo/assets/flamingo/flamingo_light_v1_2wl.py`
- `terrain_playground/custom_terrains/wave_slope_wall_config.py`

## 13) 코드 예시
- Jetson 런타임 템플릿: `examples/jetson_orin_nano_bno08x_gim6010_runtime_example.py`
- 하드웨어: BNO08X IMU + GIM6010-8 듀얼 인코더
- 포함 내용: 50Hz 루프, ONNX 추론, 액션->모터 레퍼런스 매핑, CSV 로깅, 비상종료 처리
