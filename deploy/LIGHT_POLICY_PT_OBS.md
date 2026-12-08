# Light Flamingo `.pt` 추론용 관측 데이터 정리

이 문서는 **Flamingo Light 버전**에서 `exported/policy.pt` 추론 시 필요한 policy 관측을 정리한다.

## 1) 기준 태스크/설정
- 태스크: `Isaac-Velocity-Flat-Flamingo-Light-v1-ppo`
- 기본 스택 설정: `num_policy_stacks=2`
  - 총 프레임 수 = 현재 포함 `3`프레임 (`t, t-1, t-2`)

참고 파일:
- `run_train_light.sh`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/velocity_env_cfg.py`
- `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_cfg.py`
- `scripts/co_rl/core/utils/state_handler.py`

## 2) `.pt` 입력/출력 형식
- 입력 타입: `torch.float32`
- 입력 shape: `[batch, num_obs]`
- 기본 `num_obs = 52`
- 출력: action mean, shape `[batch, 4]`

### 2-1) 입력 데이터 형식 (실사용 체크리스트)
- 텐서 타입: `torch.Tensor`
- dtype: `torch.float32` (필수)
- device: `cpu` 또는 `cuda` (모델과 동일)
- shape: `[B, 52]` (`B=1`이면 단일 추론)
- 값 정렬:
  - 앞 `48`차원: `stack_policy` 16차원 x 3프레임
  - 뒤 `4`차원: `none_stack_policy` 현재 프레임
- 프레임 순서: `t, t-1, t-2` (최신 -> 과거)
- 결측값: `NaN/Inf` 금지

예시:
```python
obs = torch.zeros((1, 52), dtype=torch.float32, device=device)
action = policy(obs)   # -> shape [1, 4]
```

## 3) 관측 구성(총 52차원)
- `stack_policy (16차원) x 3프레임 = 48`
- `none_stack_policy (4차원) = 4`
- 최종: `48 + 4 = 52`

### 3-1) stack_policy 16차원 (프레임당)
1. `joint_pos` (2) = shoulder 2개
2. `joint_vel` (4) = shoulder 2 + wheel 2
3. `base_ang_vel` (3)
4. `base_projected_gravity` (3)
5. `last_action` (4)

### 3-2) none_stack_policy 4차원 (현재 프레임)
1. `velocity_commands` (4) = `(vx, vy, wz, z_cmd)`

## 4) 입력 벡터 순서
`StateHandler` 기준 최신 프레임부터 스택된다.

- `stack_policy(t)`
- `stack_policy(t-1)`
- `stack_policy(t-2)`
- `none_stack_policy(t)`

## 5) Light에서 non-light와 다른 핵심 포인트
- non-light(기본 Flamingo) 기본 policy obs: `93차원`
- Light policy obs: `52차원`
- Light flat stand-drive에서는 아래 policy 항목이 비활성화되어 입력에서 제거됨:
  - `base_lin_vel`
  - `base_pos_z`
  - `current_reward`
  - `is_contact`
  - `height_scan`
  - `lift_mask`
  - `roll_pitch_commands`
  - `event_commands`

## 6) 항목별 기본 단위(권장)
- 관절각 (`joint_pos`): rad
- 관절속도 (`joint_vel`): rad/s
- 베이스 각속도 (`base_ang_vel`): rad/s
- projected gravity: 무차원 벡터(보통 -1~1)
- 속도 명령 (`velocity_commands`): m/s, rad/s, m
- `last_action`: 이전 스텝 policy 출력값(보통 -1~1)

## 7) 주의사항
- `policy.pt`에는 **policy obs만** 넣는다. (`critic obs` 불필요)
- `num_policy_stacks`를 바꿔 학습한 모델은 입력 차원이 달라진다.
- Light와 non-light의 관측 차원/항목이 다르므로 모델 혼용 금지.
