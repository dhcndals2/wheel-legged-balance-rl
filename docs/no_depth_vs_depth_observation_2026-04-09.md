# Flamingo Light Rough: No-Depth vs Depth 관측 데이터 정리 (2WL 최신화, 2026-04-21)

## 1) 목적
이 문서는 `2WL_V3_Assem_v2` 기준으로, 험지 주행에서 No-Depth와 Depth 관측 구성을 비교한다.

- No-Depth: IMU/관절/접촉 기반 저차원 관측
- Depth: 위 관측 + 전방 D405 depth 이미지 특징

## 2) 실행 엔트리 (현재 사용 스크립트)

### No-Depth (2WL 전용 task)
- 학습: `run_train_light_map_rough_2wl.sh`
- 재생: `run_play_light_map_rough_2wl.sh`
- task:
  - `Isaac-Velocity-Rough-Flamingo-Light-2WL-v1-ppo`
  - `Isaac-Velocity-Rough-Flamingo-Light-2WL-Play-v1-ppo`

### Depth (카메라 관측)
- 학습: `run_train_light_map_rough_with_depth.sh` 또는 `run_train_light_map_rough_depth.sh`
- 재생: `run_play_light_map_rough_with_depth.sh`
- task:
  - `Isaac-Velocity-Rough-Flamingo-Light-Depth-v1-ppo`
  - `Isaac-Velocity-Rough-Flamingo-Light-Depth-Play-v1-ppo`

참고:
- Depth 스크립트는 `--enable_cameras`를 포함한다.
- Depth 스크립트 기본 USD는 `2WL_V3_Assem_v2_merge_joints_d405_front_ground.usd`이며,
  `FLAMINGO_LIGHT_D405_USD_PATH`로 오버라이드 가능하다.

## 3) 공통 관측 결합 구조 (CO-RL wrapper)
- Policy: `concat( stack_policy[t..t-k], none_stack_policy[t] )`
- Critic: `concat( stack_critic[t..t-k], none_stack_critic[t] )`

차원 계산:
- `num_obs_policy = stack_policy_dim * total_frames + none_stack_policy_dim`
- `num_obs_critic = stack_critic_dim * total_frames + none_stack_critic_dim`

기본 스택:
- `num_policy_stacks=2`, `num_critic_stacks=2`
- `total_frames = 3`

## 4) No-Depth 관측 항목 (2WL rough)

### stack_policy (16)
- joint_pos (2)
- joint_vel (4)
- base_ang_vel (3)
- base_projected_gravity (3)
- actions (4)

### none_stack_policy (4)
- velocity_commands (4)

### stack_critic (16)
- stack_policy와 동일

### none_stack_critic (15)
- velocity_commands (4)
- base_lin_vel_x (1)
- base_lin_vel_y (1)
- base_lin_vel_z (1)
- base_pos_z (1)
- current_reward (1)
- is_contact (2)
- is_contact_time (4)

### 최종 차원 (기본 stack=2)
- Actor 입력: `16*3 + 4 = 52`
- Critic 입력: `16*3 + 15 = 63`

## 5) Depth 관측 항목 (2WL D405 USD 사용)
Depth는 No-Depth 관측에 `depth_image`를 추가한다.

### 추가 센서
- sensor: `front_depth_camera`
- prim_path: `{ENV_REGEX_NS}/Robot/base_link/front_depth_cam_d405`
- data_type: `distance_to_image_plane`
- 기본 해상도: `96 x 72` (환경변수로 변경 가능)
- depth clip: `0.05m ~ 4.0m`

### depth 전처리 (`mdp.depth_image_observation`)
- NaN/Inf 치환
- min/max clip (`0.05~4.0`)
- bilinear 다운샘플 (`96x72 -> 24x18` 기본)
- `0~1` 정규화
- flatten

결과 depth feature 차원:
- `24 * 18 = 432`

### none_stack_policy (Depth)
- 기존 4 + depth 432 = `436`

### none_stack_critic (Depth)
- 기존 15 + depth 432 = `447`

### 최종 차원 (기본 stack=2)
- Actor 입력: `16*3 + 436 = 484`
- Critic 입력: `16*3 + 447 = 495`

## 6) 2WL 모델 기준 USD 정리
- 기본(무카메라) USD:
  - `2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints.usd`
- D405 포함 USD:
  - `2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_d405_front_ground.usd`

현재 코드에서 `FLAMINGO_LIGHT_CFG`/`FLAMINGO_LIGHT_D405_CFG` 기본 경로는 위 2WL USD를 가리킨다.

## 7) 학습 로그 확인 포인트
- No-Depth:
  - `Actor MLP: Linear(in_features=52, ...)`
  - `Critic MLP: Linear(in_features=63, ...)`
- Depth:
  - `Actor MLP: Linear(in_features=484, ...)`
  - `Critic MLP: Linear(in_features=495, ...)`

## 8) 관련 코드 위치 (현재)
- Task 등록:
  - `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/__init__.py`
- No-Depth 2WL rough env:
  - `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_cfg.py`
- Depth env:
  - `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_depth_cfg.py`
- Asset cfg:
  - `lab/flamingo/assets/flamingo/flamingo_light_v1.py`
  - `lab/flamingo/assets/flamingo/flamingo_light_v1_2wl.py`
- Depth 관측 함수:
  - `lab/flamingo/tasks/manager_based/locomotion/velocity/mdp/observations.py`
- 관측 stacking wrapper:
  - `scripts/co_rl/core/wrapper/vecenv_wrapper.py`
  - `scripts/co_rl/core/utils/state_handler.py`
