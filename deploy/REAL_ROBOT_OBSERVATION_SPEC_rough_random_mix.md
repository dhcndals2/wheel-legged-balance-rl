# Real Robot Observation Spec (Rough Random Mix)

기준 학습 스크립트: `run_train_light_2wl_rough_random_mix.sh`  
기준 태스크: `Isaac-Velocity-Rough-Flamingo-Light-2WL-FlatReward-Random-v1-ppo`

## 1) 이 정책이 실제로 쓰는 관측치 (Policy 입력)

현재 2WL rough random mix 설정에서는 `height_scan`, `lift_mask`, `base_pos_z` 등 지면 스캐너 계열을 policy에서 제거했습니다.
따라서 실기에서 필수 관측은 아래 항목입니다.

### A. Stack Policy (시계열 스택됨)
- `num_policy_stacks=2` 이므로 `총 3프레임(현재+과거2)` 스택

| 항목 | 차원 | 단위 | 코드 스케일/노이즈 | 실기 권장 범위(클리핑 전) |
|---|---:|---|---|---|
| shoulder joint position (`left/right_shoulder_joint`) | 2 | rad | noise ±0.05 | 대략 `[-0.80, 0.10]` |
| joint velocity (`shoulder x2 + wheel x2`) | 4 | rad/s | scale `0.15`, noise ±1.0 | shoulder: `[-20, 20]`, wheel: `[-45, 45]` |
| base angular velocity (IMU gyro xyz) | 3 | rad/s | scale `0.25`, noise ±0.15 | `[-8, 8]` |
| projected gravity (base frame xyz) | 3 | normalized (무차원) | noise ±0.05 | `[-1.0, 1.0]` |
| last action (이전 step action) | 4 | 무차원 | 없음 | `[-1.0, 1.0]` |

### B. None-Stack Policy (현재 프레임 1회)

| 항목 | 차원 | 단위 | 코드 스케일 | 실기 권장 범위 |
|---|---:|---|---|---|
| velocity command (`lin_x`, `lin_y`, `yaw_rate`, `pos_z_cmd`) | 4 | m/s, m/s, rad/s, m | 앞 3개만 scale `(2.0, 0.0, 0.25)` 적용 | `lin_x: [0.0, 1.0]`, `lin_y: 0.0`, `yaw_rate: [-0.2, 0.2]`, `pos_z_cmd: 0.0` |

## 2) 최종 Policy 입력 차원

- stack 1프레임 차원: `2 + 4 + 3 + 3 + 4 = 16`
- 3프레임 스택: `16 * 3 = 48`
- none-stack 차원: `4`
- 최종 입력 차원: **`52`**

## 3) 실기 센서 매핑

| Policy 항목 | 실기 데이터 소스 권장 |
|---|---|
| shoulder joint position/velocity | 모터 인코더 (관절축 환산 rad, rad/s) |
| wheel joint velocity | 휠 모터 인코더 (rad/s) |
| base angular velocity | IMU gyro (body/base frame 정렬 필수) |
| projected gravity | IMU quaternion/rotation으로 중력벡터를 base frame으로 변환 |
| last action | 정책 출력 action을 한 step 지연 버퍼로 유지 |
| velocity command | 상위 제어기(cmd_vel 등)에서 정책 형식으로 공급 |

## 4) 단위/프레임 정합 필수 체크

- 각속도는 반드시 `rad/s` 사용 (`deg/s` 금지)
- 관절각은 반드시 `rad` 사용
- IMU 축 정의가 시뮬레이터 base frame과 동일해야 함 (축 swap/sign 반전 주의)
- `projected_gravity`는 단위벡터 범위(`[-1,1]`)를 유지
- `last_action`은 실제 추론 주기와 동일한 한 step 지연값

## 5) 현재 정책에서 불필요한 센서

- 깊이카메라/레이캐스터 기반 `height_scan`, `lift_mask`, `base_height_scan` 계열
- wheel contact binary (`is_contact`) 및 reward/current_reward 입력

즉, 현재 random mix rough 2WL 정책은 **IMU + 모터 인코더 + 명령값 + last_action 버퍼**만으로 재현 가능합니다.

## 6) 배포 전 간단 검증 권장

1. 실기 관측 벡터 길이가 항상 `52`인지 확인
2. 각 항목 단위(rad, rad/s, m/s) 로그 샘플링으로 확인
3. IMU 기반 `projected_gravity` 노름이 대략 `1.0`인지 확인
4. 휠/숄더 속도 이상치 발생 시 입력 클리핑 후 추론

---
참조 코드:
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/velocity_env_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_flat_reward_random_cfg.py`
- `scripts/co_rl/core/wrapper/state_handler.py`
