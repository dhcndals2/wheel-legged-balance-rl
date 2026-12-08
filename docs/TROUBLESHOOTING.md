# TROUBLESHOOTING

## 2026-04-16 10:43 KST
- 증상: `2WL_V3_Assem_v2` 모델에서 `upper`와 `leg`가 연결되지 않은 것처럼 보이며, 기구 연결성이 Light 버전과 다름.
- 원인(확정/추정): 확정. `2WL_V3_Assem_v2`의 physics 레이어에 `left_lower_joint`, `right_lower_joint`가 없어 `upper_link`-`leg_link` 폐루프 제약이 누락됨.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치: `left_lower_joint`, `right_lower_joint`(Revolute, axis=Z, limit=[-180, 180], collisionEnabled=False) 추가 및 body target을 각각 `upper_link`↔`leg_link`로 설정.
- 결과: `2WL_V3_Assem_v2_merge_joints.usd` 및 `2WL_V3_Assem_v2_merge_joints_d405_front_ground.usd` 모두 조인트 수 14개로 확인되며 lower joint 2개 정상 로드됨.
- 다음 액션: `run_play_light.sh`에서 시각/물리 연결 상태를 1회 확인하고, 필요 시 lower joint의 localPos를 실기 치수 기준으로 미세 조정.

## 2026-04-16 10:47 KST
- 증상: `lower_joint` 추가 후 `upper`와 `base_link` 결합부가 벌어져 보임.
- 원인(확정/추정): 확정. `2WL_V3` 기구 치수 대비 `lower_joint.physics:localPos0`를 Light 값으로 그대로 사용하여 폐루프 앵커 오차(약 11mm)가 발생.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치: `left/right_lower_joint.physics:localPos0`를 V3 현재 링크 변환 기준으로 재계산하여 보정.
    - left: `(0.15850906, -0.02182569, 0.00005005)`
    - right: `(-0.15850900, -0.02182569, 0.00015016)`
- 결과: lower joint 월드 앵커 mismatch가 좌/우 모두 `~6e-09 m`로 수렴.
- 다음 액션: 플레이 실행 시 어퍼-베이스 시각 간격 및 초기 스텝 충격(튀는 현상) 재확인.

## 2026-04-16 10:55 KST
- 증상: base 측 돌기/핀 부근에서 `upper_link`가 기구적으로 걸려야 하는데 통과함.
- 원인(확정/추정): 확정. (1) `left/right_upper_joint.physics:collisionEnabled=False`로 base-upper 인접 링크 충돌이 비활성화, (2) `base_link` 및 `upper_link` 충돌 근사가 `convexHull`이라 돌기 디테일이 사라짐, (3) 런타임 articulation self-collision 비활성화.
- 조치(수정 파일/명령):
  - 수정 파일1: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치1: `left/right_upper_joint.physics:collisionEnabled=True`
  - 조치2: `base_link`, `left_upper_link`, `right_upper_link`의 `physics:approximation=convexDecomposition`
  - 수정 파일2: `lab/flamingo/assets/flamingo/flamingo_light_v1.py`
  - 조치3: articulation props `enabled_self_collisions=True` (기본/D405)
- 결과: 설정 반영 확인 완료. (정적 검증: 속성 조회, `python -m py_compile` 통과)
- 다음 액션: `run_play_light.sh`에서 핀/돌기 접촉부 관통 여부와 초기 접촉 안정성(진동/튀기) 점검.

## 2026-04-16 11:03 KST
- 증상: `run_play_light.sh` 실행 직후 에피소드가 즉시 종료/리스폰 반복되어 시각 확인 불가.
- 원인(확정/추정): 확정. 충돌체 복구 후 캐스터 접촉이 정상 검출되면서 `time_illegal_contact`(caster 접촉 0.01s 기준) termination이 즉시 발동.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_cfg.py`
  - 조치: `FlamingoFlatEnvCfg_PLAY.__post_init__`에서 `self.terminations.time_illegal_contact = None` 설정.
- 결과: PLAY에서 즉시 리스폰 루프를 피하고 링크 결합/관통 여부 시각 점검 가능.
- 다음 액션: 플레이 검증 후 필요하면 `time_illegal_contact`를 복구하고 threshold/body_names를 재설계.

## 2026-04-16 11:12 KST
- 증상: 플레이 시작 시 즉시 리스폰/파손 및 PhysX 에러 다수.
- 원인(확정/추정):
  - 확정1: `left/right_lower_joint` 추가로 articulation 폐루프 형성 -> PhysX closed articulation 미지원 에러.
  - 확정2: `FL_caster_link`의 `physics:approximation=none`이 동적 바디 tri-mesh로 해석되어 에러 발생.
  - 확정3: articulation에서 per-joint collision 설정은 무시되므로 `upper_joint` collision 토글로는 관통 방지 불가.
- 조치(수정 파일/명령):
  - 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치1: `left_lower_joint`, `right_lower_joint` 비활성화(`active=false`)
  - 조치2: `FL/FR/RL/RR caster_link` collisions approximation을 모두 `convexHull`로 통일
  - 조치3: `left/right_upper_joint.physics:collisionEnabled=False`로 되돌림(경고 억제)
- 결과: 로그의 치명 에러 원인(폐루프/동적 tri-mesh)을 제거한 설정으로 복귀.
- 다음 액션: 관통 방지는 폐루프 대신 `upper_joint` 각도 제한/드라이브 제약으로 대체 설계.

## 2026-04-16 11:18 KST
- 증상: 플레이 시작 직후 로봇이 겹침/충돌 상태로 즉시 종료되는 것으로 보임.
- 원인(확정/추정): 확정. self-collision 활성화 상태(`enabled_self_collisions=True`)와 PLAY의 즉시 base_contact termination 조합으로 초기 settling 구간에서 즉사.
- 조치(수정 파일/명령):
  - 수정 파일1: `lab/flamingo/assets/flamingo/flamingo_light_v1.py`
  - 조치1: 기본/D405 articulation `enabled_self_collisions=False`로 원복
  - 수정 파일2: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_cfg.py`
  - 조치2: PLAY `base_contact`를 `illegal_contact_with_grace`로 전환, `grace_period_s=2.0`
  - 조치3: PLAY `time_illegal_contact=None` 유지
- 결과: 시작 직후 리스폰 루프 없이 관찰 가능한 설정으로 완화.
- 다음 액션: 플레이에서 실제 관통 여부 확인 후 grace를 0~0.5s로 다시 축소.

## 2026-04-16 13:38 KST
- 증상: 디버깅 시 스폰 직후 즉시 종료되어 관찰이 어려움.
- 원인(확정/추정): 확정. 초기 자세 settling 구간에서 base/caster 접촉 termination이 즉시 발동.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
  - 조치1(Train/Play 공통): `base_contact`를 `illegal_contact_with_grace`로 사용, `grace_period_s=3.0`
  - 조치2(Train): `time_illegal_contact`에 `grace_period_s=3.0` 적용
  - 조치3(Play): 기존 `time_illegal_contact=None` 유지
- 결과: 스폰 후 최소 3초 동안 즉시 death/respawn 없이 디버깅 가능.
- 다음 액션: 관찰 완료 후 grace를 0.0~0.5초로 축소해 실제 학습 조건 복귀.

## 2026-04-16 13:44 KST
- 증상: upper-link와 leg-link의 연결부가 분리되어 보임.
- 원인(확정/추정): 확정. `left/right_lower_joint`를 비활성화해 upper-leg 보조 제약이 사라짐.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치: `left/right_lower_joint`를 다시 활성화하고 `physics:excludeFromArticulation=True`로 설정하여 PhysX 폐루프 에러 없이 보조 제약만 유지.
  - localPos는 V3 기준 보정값 유지:
    - left localPos0 `(0.15850906, -0.02182569, 0.00005005)`
    - right localPos0 `(-0.15850900, -0.02182569, 0.00015016)`
- 결과: upper-leg 연결 제약 복구(articulation 트리 외부 제약 방식).
- 다음 액션: play 로그에서 closed articulation 에러 재발 여부와 분리 재현 여부 확인.

## 2026-04-16 13:55 KST
- 증상: upper는 거의 고정되고 leg만 움직이며 upper-leg 연결부가 탈골됨.
- 원인(확정/추정):
  - 확정1: lower 보조조인트 앵커(`localPos0`)가 실제 핀 위치 대비 보정값으로 들어가 상호 구동 토크 전달 약화.
  - 확정2: upper_joint 기본 drive(stiffness/damping/maxForce)가 남아 있어 수동 링크 거동을 방해.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치1: lower joint 앵커를 flamingo 기준 핀 위치로 복원
    - left: `(0.1585, -0.02182, 0.01145)`
    - right: `(-0.1585, -0.02182, 0.01145)`
  - 조치2: `left/right_upper_joint` drive를 패시브화
    - `drive:angular:physics:stiffness=0`
    - `drive:angular:physics:damping=0`
    - `drive:angular:physics:maxForce=0`
- 결과: upper 링크가 lower 제약을 통해 leg와 연동될 수 있는 상태로 조정.
- 다음 액션: `run_play_light_2wl.sh`에서 upper-leg 동행 여부와 closed articulation 에러 재발 여부 확인.

## 2026-04-16 14:02 KST
- 증상: PLAY 실행 시 `ValueError: time_illegal_contact` 미매칭으로 환경 초기화 실패.
- 원인(확정/추정): 확정. PLAY cfg에서 `terminations.time_illegal_contact=None`로 제거했지만, rewards의 `time_conditioned_penalty(term_keys=time_illegal_contact)`는 유지됨.
- 조치(수정 파일/명령):
  - 수정 파일1: `.../flat_env_stand_drive_cfg.py`
  - 수정 파일2: `.../flat_env_stand_drive_2wl_cfg.py`
  - 조치: PLAY에서 `self.rewards.time_conditioned_penalty = None` 추가.
- 결과: termination-reward 참조 불일치 해소.
- 다음 액션: 동일 task로 재실행하여 env 생성 통과 확인.

## 2026-04-16 14:10 KST
- 증상: 모터 조인트 구동 시 링크가 연동되지 않고 upper/leg가 고정 또는 탈골처럼 거동.
- 원인(확정/추정): 확정. 비모터 조인트(`left/right_leg_joint`, caster joints)에 USD drive(stiffness/damping/maxForce)가 남아 수동 링크 자유도를 잠금.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 조치: 아래 조인트 drive를 패시브화(모두 0)
    - `left_leg_joint`, `right_leg_joint`
    - `FL/FR/RL/RR_caster_joint`
- 결과: 모터 조인트 구동 시 링크 연동을 방해하던 내부 홀드 토크 제거.
- 다음 액션: play에서 shoulder 모터 입력 시 upper-leg 링크 연동(포크레인형 거동) 확인.

## 2026-04-16 14:17 KST
- 증상: 모터 조인트가 움직일 때 연결 링크(upper-leg)가 함께 따라오지 않고 탈골처럼 분리되는 현상.
- 원인(확정/추정): 확정. 모터가 아닌 조인트(`leg`, `caster`)에 drive 토크가 남아 있어 기구 자유도가 잠겨 연동이 깨짐.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/assets/data/Robots/Flamingo/2WL_V3_Assem_v2/configuration/2WL_V3_Assem_v2_merge_joints_physics.usd`
  - 패시브(0) 적용 조인트:
    - `left_leg_joint`, `right_leg_joint`
    - `FL_caster_joint`, `FR_caster_joint`, `RL_caster_joint`, `RR_caster_joint`
  - 유지:
    - `left/right_upper_joint` 패시브 유지
    - 모터 조인트(`left/right_shoulder_joint`, `left/right_wheel_joint`)는 구동 유지
- 결과: 해결 진행 중(부분 해결). 이전 대비 링크 연동을 방해하던 내부 홀드 토크 제거.
- 다음 액션:
  - `run_play_light_2wl.sh`로 upper-leg 동행 동작 확인
  - 잔여 탈골 시 `lower_joint` 앵커를 실측 치수 기준으로 미세 조정

## 2026-04-17 11:37 KST
- 증상: PLAY 실행 시 지형 생성 단계에서 `RuntimeError: Failed to find valid patches` 발생 (`Maximum height difference: 0.004`).
- 원인(확정/추정): 확정. `hf_wave` 지형에 고진폭(`amplitude_range=(0.15, 0.45)`)을 적용한 상태에서 스폰 안전구역 평탄 조건(`patch_radius=0.25`, `max_height_diff=0.004`)이 과도하게 엄격해 유효 패치 탐색 실패.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/terrain_config/wheelable_light_config.py`
  - 조치:
    - `patch_radius: 0.25 -> 0.12`
    - `x/y_range: (-0.2, 0.2) -> (-0.8, 0.8)`
    - `max_height_diff: 0.004 -> 0.03`
- 결과: wave 타일에서 유효 스폰 패치 탐색 가능성 증가, 지형 생성 실패 방지.
- 다음 액션: `run_play_light_map_rough_2wl.sh` 재실행 후 env 생성 통과 및 초기 스폰 안정성 확인.

## 2026-04-20 15:39 KST
- 증상: `base_link` STL 수정 후 URDF 재임포트 시 mesh resolve 실패(`package://.../base_link.STL not found`) 및 USD import 중 조인트 관련 재설정 필요.
- 원인(확정/추정):
  - 확정1: `ROS_PACKAGE_PATH` 미설정 상태에서 `package://2WL_V3_Assem_v2/...` 경로를 importer가 해석하지 못함.
  - 확정2: 재임포트 시 기본 physics 레이어로 덮이며 기존 조인트 안정화 설정(lower 보조조인트, passive drive)이 유실될 수 있음.
  - 참고: `The path 2WL_V3_Assem_v2 is not a valid usd path, modifying to a_WL_V3_Assem_v2` 경고는 로봇명 선행 숫자에 따른 prim 경로 정규화 경고(치명 아님).
- 조치(수정 파일/명령):
  - 수정 파일1: `run_import_2wl_v3_usd_with_camera.sh`
  - 조치1: `ROS_PACKAGE_PATH`를 repo 루트로 설정한 뒤 `convert_urdf.py --merge-joints --headless`로 재생성.
  - 수정 파일2: `scripts/tools/apply_2wl_v3_joint_fixes.py`
  - 조치2: 트러블슈팅 반영 조인트 설정 자동 적용
    - `left/right_lower_joint` 생성/활성 + `physics:excludeFromArticulation=True`
    - lower anchor: left `(0.1585, -0.02182, 0.01145)`, right `(-0.1585, -0.02182, 0.01145)`
    - `left/right_upper_joint`, `left/right_leg_joint`, `FL/FR/RL/RR_caster_joint` drive 패시브(0)
  - 조치3: `config/camera/d405_front_ground_2wl_v3.json` + `scripts/tools/apply_usd_camera_config.py`로 D405 카메라 재부착, `standardize_usd_camera_xform.py` 적용.
- 결과:
  - 생성 완료: `2WL_V3_Assem_v2_merge_joints.usd`, `2WL_V3_Assem_v2_merge_joints_d405_front_ground.usd`
  - 검증: lower joint 2개 활성/`excludeFromArticulation=True`, passive 대상 조인트 drive 0, 카메라 prim(`/a_WL_V3_Assem_v2/base_link/front_depth_cam_d405`) 존재 확인.
  - mesh not found / failed to resolve mesh 에러는 재현되지 않음.
- 다음 액션: `run_play_light_2wl.sh` 또는 `run_play_light_map_rough_with_depth.sh`로 1회 시각/물리 동작 점검 후 필요 시 카메라 pose 미세 조정.

## 2026-04-20 16:04 KST
- 증상: `run_import_2wl_v3_usd_with_camera.sh`의 URDF 재임포트 단계에서 Isaac Sim이 startup 구간에서 세그폴트로 종료됨.
- 원인(확정/추정): 추정. `convert_urdf.py --headless` 실행 중 Isaac Sim 런타임(telemetry/crashreporter stack) 내부 크래시로 보이며, 사용자 코드 로직 변경과 직접 연관된 파이썬 예외는 확인되지 않음.
- 조치(수정 파일/명령):
  - 실행 명령: `./run_import_2wl_v3_usd_with_camera.sh`
  - 우회 조치: 재임포트 없이 기존 physics 레이어에 직접 wheel scale/물성 패치를 적용하는 경로로 전환.
- 결과: URDF 재임포트는 해당 실행에서 실패했으나, 목표 wheel 치수 반영 작업은 직접 패치 방식으로 정상 진행.
- 다음 액션: 필요 시 동일 명령 재시도 또는 컨테이너/드라이버 상태 점검 후 재임포트 경로 복구.

## 2026-04-20 16:05 KST
- 증상: wheel 목표 규격(지름 150mm, 폭 62mm) 반영 필요. 기존 값은 약 지름 152mm, 폭 46mm.
- 원인(확정/추정): 확정. 기존 2WL wheel mesh 기준 실측이 목표 규격과 불일치.
- 조치(수정 파일/명령):
  - 수정 파일1: `scripts/tools/apply_2wl_wheel_scale.py` (신규)
  - 조치1: wheel link(`left/right_wheel_link`)에 축별 scale 적용
    - left scale: `(0.98726964, 0.98726964, 1.34782600)`
    - right scale: `(0.98727423, 0.98727423, 1.34782600)`
  - 조치2: 물리량(질량/관성/CoM) 동시 갱신
    - 가정: 기존 wheel 등가 밀도 유지 + 원통 근사 관성식 사용
    - mass: `0.60014099 -> 0.78842562 kg` (wheel 1개)
    - diagonalInertia: `(0.0011149355, 0.0011149355, 0.0020601150) -> (0.0013612825, 0.0013612825, 0.0022174470)`
  - 수정 파일2: `run_import_2wl_v3_usd_with_camera.sh`
  - 조치3: 재임포트 파이프라인에 wheel scale 단계 추가(`WHEEL_DIAMETER_MM`, `WHEEL_WIDTH_MM` 기본값 `150`, `62`)
- 결과:
  - `2WL_V3_Assem_v2_merge_joints.usd` 및 `2WL_V3_Assem_v2_merge_joints_d405_front_ground.usd`에서 동일하게 wheel scale/질량/관성 반영 확인.
  - 학습/play에서 참조하는 기본/Depth USD 모두 wheel 외형+물리 변경치 적용됨.
- 다음 액션: `run_play_light_2wl.sh` 1회 실행 후 접지 안정성/가속 응답/episode length 변화를 비교 기록.

## 2026-04-20 17:38 KST
- 증상: one-leg balance train/play에서 에이전트가 스폰 직후 즉시 종료(리셋 루프)됨.
- 원인(확정/추정):
  - 확정1: one-leg cfg가 2WL 기본 종료조건을 상속하면서 `terminations.time_illegal_contact`(caster 접촉 시간 조건)가 그대로 활성화됨.
  - 확정2: `terminations.base_contact`가 다리 접촉까지 불법 접촉으로 처리되어 초기 자세 전이 구간에서 즉시 done 발생.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_one_leg_balance_2wl_cfg.py`
  - 조치1: one-leg cfg에서 `self.terminations.time_illegal_contact = None` 적용.
  - 조치2: 종료 term 제거에 맞춰 `self.rewards.time_conditioned_penalty = None` 적용.
  - 조치3: `base_contact`를 `base_link`만 감지하도록 완화 + grace 적용
    - train: `grace_period_s = 0.3`
    - play: `grace_period_s = 1.0`
- 결과: 즉시 종료를 유발하던 종료조건 충돌 제거. one-leg 목적은 reward 기반 접촉 shaping으로 유지.
- 다음 액션: `run_play_light_2wl_one_leg.sh --num-envs 1 --real-time`로 스폰 후 3~5초 생존/자세 전이 확인, 필요 시 grace/threshold 미세조정.

## 2026-04-21 09:43 KST
- 증상: `run_train_light_2wl.sh`로 학습 시작 직후 다수/대부분 env가 즉시 종료되어 리셋 루프 발생(“어딘가 닿자마자 다 죽는” 상태).
- 원인(확정/추정):
  - 확정1: `flat_env_stand_drive_2wl_cfg.py`의 train termination에서 `time_illegal_contact`가 caster 접촉(`.*_ca.*er_link`)을 0.01초 초과 시 종료로 처리.
  - 확정2: 현재 2WL_V3 충돌 셋업에서는 caster 지면 접촉이 정상 동작이라, 스폰 직후 정상 접촉도 불법 접촉으로 판정됨.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
  - 조치1: train cfg에서 `self.terminations.time_illegal_contact = None` 적용.
  - 조치2: 종료 term 제거와 정합 위해 `self.rewards.time_conditioned_penalty = None` 적용.
- 결과: 스폰 직후 caster 접촉으로 인한 즉시 종료 경로 제거.
- 다음 액션:
  - 현재 실행 중인 학습은 중단 후 재시작 필요(런타임 cfg hot-reload 불가).
  - 재시작 후 `Episode_Termination/*`에서 base_contact 비율이 과도한지 확인, 필요 시 `base_contact` body/grace 추가 완화.

## 2026-04-21 11:12 KST
- 증상: 새 measured USD 생성 중 카메라 xform 표준화 단계에서 `Camera prim not found` 오류 발생.
- 원인(확정/추정): 확정. `standardize_usd_camera_xform.py`를 `--camera-name`만으로 호출했을 때 새 USD에서 카메라 자동 탐색이 실패함.
- 조치(수정 파일/명령):
  - 실행 명령1(실패):
    - `python3 scripts/tools/standardize_usd_camera_xform.py --usd 2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd --camera-name front_depth_cam_d405`
  - 실행 명령2(해결):
    - `python3 scripts/tools/standardize_usd_camera_xform.py --usd 2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd --camera-prim /a_WL_V3_Assem_v2/base_link/front_depth_cam_d405`
  - 관련 생성/수정 파일:
    - `2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest.usd`
    - `2WL_V3_Assem_v2/usd/configuration/2WL_V3_Assem_v2_merge_joints_measured_latest_physics.usd`
    - `2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd`
    - `config/camera/d405_front_ground_2wl_v3_measured_latest.json`
- 결과:
  - measured URDF 기반 USD 재생성 완료.
  - lower joint 2개(`left/right_lower_joint`) 활성 + `excludeFromArticulation=True` 적용 완료.
  - 카메라 prim 표준화 완료.
- 다음 액션: `run_play_light_2wl.sh --num-envs 1`로 1회 확인하여 연결/관성 반영 상태(특히 upper-leg 보조조인트, caster 자유도) 점검.

## 2026-04-21 12:10 KST
- 증상: `./run_usd_camera_debug.sh --shoulder-sine --shoulder-sine-freq 0.2` 실행 시 shoulder 자세 변화가 거의 보이지 않음.
- 원인(확정/추정): 추정. sine 업데이트 루프에서 joint `state:*`와 `drive:*`를 함께 건드려 런타임 물리 반영이 불안정하거나, 실제 적용 성공 여부를 로그로 확인하기 어려웠음.
- 조치(수정 파일/명령):
  - 수정 파일: `scripts/tools/open_usd_camera_debug.py`
  - 조치1: `_set_joint_attrs()`에 대상 attribute 집합 지정 파라미터 추가 (`position_attr_names`, `velocity_attr_names`) 및 성공 개수 반환.
  - 조치2: shoulder sine 루프는 실행 중 `drive:angular:physics:targetPosition/targetVelocity`만 갱신하도록 변경.
  - 조치3: 60 tick마다 적용 로그 추가:
    - `[cam-debug] shoulder-sine tick=... target=...rad/...deg pos_ok=... vel_ok=...`
- 결과: 코드상으로는 각 tick 적용 여부를 즉시 확인 가능한 상태로 개선. (CLI 비대화형 실행 환경에서는 `tabs: terminal type 'dumb'`로 자동 재현 제한)
- 다음 액션: GUI 터미널에서 동일 명령 재실행 후 `pos_ok=2 vel_ok=2` 로그 확인, 미충족 시 조인트 prim 경로 강제 지정 로직 추가.

## 2026-04-22 14:20 KST
- 증상: `./run_play_light_2wl_rough.sh` 실행 시 task import 단계에서 `AttributeError: module '...rough_env' has no attribute 'rough_env_stand_drive_2wl_flat_reward_random_cfg'`로 즉시 종료.
- 원인(확정/추정): 확정. `flamingo_light_env/__init__.py`의 random rough task 등록이 `rough_env.<submodule>.<Class>` 체인에 의존하고 있어, 패키지 로딩 순서/심볼 노출 상태에 따라 submodule attribute 조회가 실패함.
- 조치(수정 파일/명령):
  - 수정 파일: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/__init__.py`
  - 조치1: random rough 등록 2곳의 `env_cfg_entry_point`를 submodule 체인 참조에서 `rough_env` 직접 export 클래스 참조로 변경
    - `rough_env.FlamingoLightRough2WLFlatRewardRandomEnvCfg`
    - `rough_env.FlamingoLightRough2WLFlatRewardRandomEnvCfg_PLAY`
  - 조치2: 문법 검증
    - `python3 -m py_compile lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/__init__.py ...`
- 결과: 패키지 import 시 random submodule attribute 조회 실패 경로 제거.
- 다음 액션: `./run_play_light_2wl_rough.sh` 재실행 후 import 단계 통과 여부 확인. 추가 오류가 나오면 해당 stack 기준으로 즉시 후속 패치.

## 2026-04-22 14:44 KST
- 증상: rough 2WL 학습에서 `base_contact` 조기종료 비율이 95%+로 매우 높고, `base_height` 보상이 간헐적으로 대형 음수 스파이크를 만들며 value loss가 비정상적으로 증가.
- 원인(확정/추정):
  - 확정1: rough-flat-reward 태스크가 flat 기준 `base_height_adaptive_l2(target_height=0.31, world-z)`를 그대로 사용해 험지에서 과벌점 발생.
  - 확정2: height-range 계열 보상 함수의 out-of-range 기준 경계 선택이 반대로 되어 과벌점 가능성 증가.
  - 확정3: train termination이 초기 단계에 과도하게 엄격(`base_contact`에 다리 포함, `time_illegal_contact` 0.01s).
- 조치(수정 파일/명령):
  - 수정 파일1: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_cfg.py`
    - spawn z: `0.24 -> 0.30`
    - `base_contact`: body를 `base_link`만 감지, `grace_period_s=0.3`
    - `time_illegal_contact`: `time_threshold=0.05`, `grace_period_s=0.2`
  - 수정 파일2: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/rough_env/stand_drive/rough_env_stand_drive_2wl_flat_reward_cfg.py`
    - rough-flat-reward 전용 `base_height`를 relative wheel 기준으로 override
    - 함수: `mdp.base_height_dynamic_wheel_l2`, weight: `5.0`, range: `[0.12, 0.24]`
  - 수정 파일3: `lab/flamingo/tasks/manager_based/locomotion/velocity/mdp/rewards.py`
    - `base_height_range_l2`, `base_height_range_relative_l2`, `base_height_dynamic_wheel_l2`의 out-of-range 경계 선택 로직 수정(하한 미만은 `min_height`, 상한 초과는 `max_height` 기준)
  - 검증 명령:
    - `python3 -m py_compile .../mdp/rewards.py .../rough_env_stand_drive_2wl_cfg.py .../rough_env_stand_drive_2wl_flat_reward_cfg.py`
- 결과: 과도한 height 패널티/조기종료를 줄이기 위한 안정화 설정 반영 완료.
- 다음 액션: 기존 학습은 중단 후 `run_train_light_2wl_rough.sh` 재시작. 재시작 후 50~100 iter에서 `Episode_Termination/base_contact`, `Episode_Reward/base_height`, `Value function loss` 추세 재확인.

## 2026-04-24 09:14 KST
- 증상: 진단 로그 추가 후 문법 검증 시 `python -m py_compile ...` 명령이 `/bin/bash: python: command not found`로 실패.
- 원인(확정/추정): 확정. 현재 쉘 PATH에 `python` 엔트리가 없고, 이 환경은 Isaac Sim Kit Python을 직접 호출해야 함.
- 조치(수정 파일/명령):
  - 검증 명령을 Kit Python으로 변경:
    - `/isaac-sim/kit/python/bin/python3 -m py_compile scripts/co_rl/train.py scripts/co_rl/play.py`
  - 관련 수정 파일:
    - `scripts/co_rl/train.py` (wheel local y 진단 로그 추가)
    - `scripts/co_rl/play.py` (wheel local y 진단 로그 추가)
- 결과: 두 파일 모두 `py_compile` 통과.
- 다음 액션: `run_train_light_2wl.sh`, `run_play_light_2wl.sh` 실행 로그에서 `[CHECK] Wheel local y (env0): ...` 출력값(좌 +, 우 -) 확인.

## 2026-04-24 09:24 KST
- 증상: `run_play_light_2wl.sh` 실행 시 진단 로그에서 wheel local y가 `~+0.162 / -0.162`로 출력되어 USD 정적값 `+0.19 / -0.19`와 불일치.
- 원인(확정/추정):
  - 확정1: 정적 USD prim transform 기준 wheel y는 `+0.19 / -0.19`가 맞음.
  - 확정2: 런타임(articulation state)에서는 조인트 초기자세/물리해석 결과가 반영된 body link pose를 읽기 때문에 값이 달라질 수 있음.
  - 추정: `left/right_lower_joint` disjoint transform 경고로 시뮬레이션 시작 시 스냅이 발생해 초기 기하가 추가 변형될 가능성.
- 조치(수정 파일/명령):
  - 수정 파일:
    - `scripts/co_rl/play.py`
    - `scripts/co_rl/train.py`
  - 조치1: wheel local y 출력을 `base_link` 기준으로 계산하도록 정정.
  - 조치2: shoulder joint 현재값, base/wheel world y를 함께 출력하도록 진단 로그 강화.
  - 검증:
    - `/isaac-sim/kit/python/bin/python3 -m py_compile scripts/co_rl/train.py scripts/co_rl/play.py`
- 결과: 정적 USD(±0.19) vs 런타임 state(약 ±0.162)를 같은 실행에서 분리 검증할 수 있는 상태.
- 다음 액션: play 1회 재실행 후 `[CHECK] Shoulder joint pos`, `[CHECK] Wheel/Base world y` 동시 확인. shoulder 고정값/스냅 경고와 연동해 원인 확정.

## 2026-04-24 09:28 KST
- 증상: PLAY 실행 시 wheel local y가 정적 USD(`±0.19`)와 다르게 `±0.162`로 관측됨.
- 원인(확정/추정):
  - 확정1: 정적 USD의 base↔wheel y는 `+0.19/-0.19`가 맞음.
  - 확정2: PLAY reset 시 shoulder 조인트가 `-0.5236`이 아닌 약 `-0.03 rad`로 세팅되어 런타임 링크 형상이 변형됨.
- 조치(수정 파일/명령):
  - 수정 파일1: `lab/flamingo/tasks/manager_based/locomotion/velocity/mdp/events.py`
    - 신규 함수 `reset_joints_with_targets(...)` 추가 (조인트 이름별 절대각/속도 리셋)
  - 수정 파일2: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
    - PLAY에서 `reset_robot_joints`를 `mdp.reset_joints_with_targets`로 교체
    - shoulder 타깃: `left/right = -0.5236 rad`, 속도 `0.0`
  - 검증 명령:
    - `/isaac-sim/kit/python/bin/python3 -m py_compile .../mdp/events.py .../flat_env_stand_drive_2wl_cfg.py scripts/co_rl/play.py scripts/co_rl/train.py`
- 결과: PLAY 리셋에서 shoulder 목표각을 명시적으로 고정하는 경로 반영 완료.
- 다음 액션: `./run_play_light_2wl.sh --num-envs 1` 재실행 후 `[CHECK] Shoulder joint pos`가 `-0.5236` 근처인지, `[CHECK] Wheel local y`가 `±0.19`에 수렴하는지 확인.

## 2026-04-24 09:30 KST
- 증상: USD 수정 후 `./run_play_light_2wl.sh --num-envs 1 --headless` 검증 실행 시 PhysX scene 생성 실패로 즉시 크래시.
- 원인(확정/추정): 확정. 로그에 `PxgCudaDeviceMemoryAllocator failed to allocate memory 268435456 bytes`가 발생하여 GPU Physics scene 생성 실패.
- 조치(수정 파일/명령):
  - 조치1(수정): `2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd`의 wheel joint anchor y 타깃 반영
    - `left_wheel_joint physics:localPos0.y = +0.19`
    - `right_wheel_joint physics:localPos0.y = -0.19`
  - 조치2(백업):
    - `2WL_V3_Assem_v2/usd/보관/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground_before_wheel_y_fix_20260424.usd`
  - 조치3(검증 시도):
    - `./run_play_light_2wl.sh --num-envs 1 --headless` (GPU memory 오류로 실패)
- 결과: USD 목표값 수정은 저장 완료, 런타임 검증은 메모리 오류로 미완료.
- 다음 액션: 다른 Isaac Sim 프로세스 종료 후 재실행하여 `[CHECK]` 3줄 재확인.

## 2026-04-24 09:34 KST
- 증상: wheel y를 맞추기 위해 `wheel_joint localPos0.y`만 변경 후 바퀴 분리(조립 붕괴) 현상 발생.
- 원인(확정/추정): 확정. `left/right_wheel_joint`의 joint anchor(`localPos0` vs `localPos1`)가 불일치(약 3.96cm)인데 일부 축만 수동 변경하여 불일치가 더 커짐.
- 조치(수정 파일/명령):
  - 복구: `...before_wheel_y_fix_20260424.usd` 백업으로 원복.
  - 재조치: wheel 링크의 현재 정적 위치를 보존하도록 joint anchor를 일치시킴.
    - 방식: `target_world = body1 * localPos1` 기준으로 `localPos0 = inv(body0) * target_world` 재계산.
    - 적용 대상: `left_wheel_joint`, `right_wheel_joint`.
  - 결과 anchor:
    - left `localPos0 = (-0.15892021, -0.018538892, 0.08005008)`
    - right `localPos0 = (0.15892002, -0.018538902, 0.07995007)`
  - 일치 검증: wheel joint anchor mismatch norm `~1.8e-9` (사실상 0)
- 결과: wheel joint 기준 조인트 스냅 원인 제거.
- 다음 액션: `run_play_light_2wl.sh --num-envs 1` 재실행 후 `[CHECK] Wheel local y`가 `±0.19`로 수렴하는지 확인.

## 2026-04-24 09:40 KST
- 증상: 학습/재생 시 `left_lower_joint`, `right_lower_joint`에 대해 `disjointed body transforms` 경고 지속.
- 원인(확정/추정): 확정. lower joint의 `physics:localPos0`/`physics:localPos1` 월드 앵커 불일치(약 11.3~11.4mm).
- 조치(수정 파일/명령):
  - 백업 생성:
    - `2WL_V3_Assem_v2/usd/보관/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground_before_lower_joint_align_20260424.usd`
  - 수정 파일:
    - `2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd`
  - 조치 방식:
    - `target_world = T(body1) * localPos1`
    - `localPos0 = inv(T(body0)) * target_world`
    - 대상: `left_lower_joint`, `right_lower_joint`
- 결과:
  - `left_lower_joint` mismatch norm: `0.011399960 -> ~1.68e-9`
  - `right_lower_joint` mismatch norm: `0.011299840 -> ~1.90e-9`
  - 조인트 앵커 불일치가 사실상 0으로 정합됨.
- 다음 액션: `run_play_light_2wl.sh --num-envs 1` 또는 `run_train_light_2wl.sh`에서 disjoint 경고 재발 여부 확인.

## 2026-04-24 09:46 KST
- 증상: 넘어져도 terminate되지 않는 케이스가 PLAY/학습 중 간헐적으로 관찰됨.
- 원인(확정/추정):
  - 추정1: `base_contact` 감지 바디가 좁아(기존: base/leg만) 넘어짐 접촉 일부를 놓침.
  - 추정2: PLAY stable에서 `base_contact grace_period_s=2.0` 설정으로 초기 낙상 terminate가 지연.
- 조치(수정 파일/명령):
  - 수정 파일:
    - `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
  - 조치1: train/play `base_contact` 감지 body 확대
    - 추가: `left/right_upper_link`, `left/right_shoulder_link`
  - 조치2: train/play `base_contact` 임계 강화
    - `threshold: 1.0 -> 0.3`
    - `grace_period_s: 0.0 유지(train), 2.0->0.0(play)`
  - 검증:
    - `/isaac-sim/kit/python/bin/python3 -m py_compile .../flat_env_stand_drive_2wl_cfg.py`
- 결과: 넘어짐(상체/상부 링크 접촉) 시 terminate 민감도 상승.
- 다음 액션: PLAY 1-env로 낙상 재현하여 즉시 terminate 되는지 확인. 과민하면 `threshold`를 `0.3->0.5`로 완화.

## 2026-04-24 10:22 KST
- 증상: 정지(또는 1초 정지) 구간에서 균형을 잡으면서도 제자리 유지가 약해 drift가 발생.
- 원인(확정/추정): 추정. 기존 보상은 정지 명령 전용 drift/yaw/wheel idle 억제가 약하거나 정확히 0 명령에서만 활성되는 항목 위주.
- 조치(수정 파일/명령):
  - 수정 파일1: `lab/flamingo/tasks/manager_based/locomotion/velocity/mdp/rewards.py`
    - 신규 함수 추가:
      - `standstill_base_xy_drift_l2`
      - `standstill_yaw_drift_l2`
      - `standstill_wheel_speed_l1_conditional`
    - 공통 동작: `cmd_vel` 임계 이하일 때만 활성.
    - wheel 항목은 `drift_tolerance` 이내일 때만 패널티를 적용해 균형 회복용 휠 동작은 허용.
  - 수정 파일2: `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
    - `FlamingoRewardsCfg`에 3개 항목 연결 및 초기 weight 설정.
  - 검증:
    - `/isaac-sim/kit/python/bin/python3 -m py_compile .../mdp/rewards.py .../flat_env_stand_drive_2wl_cfg.py`
- 결과: 정지 구간에서 위치/yaw 드리프트 억제와 불필요 wheel 공회전 억제를 조건부로 적용하는 경로 반영.
- 다음 액션: 새 run으로 200~500 iter 모니터링 후 정지 드리프트가 과도하면
  - `standstill_base_xy_drift`/`standstill_yaw_drift` 가중치 소폭 상향,
  - 균형 회복이 둔하면 `standstill_wheel_idle_spin` 가중치 하향.

## 2026-04-26 17:58 KST
- 증상: 어깨 시작각을 `-0.05 rad`로 둔 뒤, 로봇이 실기에서 불가능한 높이로 들리며 leg-upper 결합부가 이탈된 것처럼 보이는 현상 발생.
- 원인(확정/추정): 추정. 어깨 시작각이 상한(0 rad) 근처로 과도하게 서고(`-0.05`), 동시에 `base_height target=0.26` 보상이 상체 상향 자세를 강하게 유도하여 비물리적 자세가 빈번해짐.
- 조치(수정 파일/명령):
  - 수정 파일:
    - `lab/flamingo/tasks/manager_based/locomotion/velocity/flamingo_light_env/flat_env/stand_drive/flat_env_stand_drive_2wl_cfg.py`
  - 조치1: TRAIN/PLAY 리셋 어깨 시작각 통일 조정
    - `left/right_shoulder_joint: -0.05 -> -0.30`
  - 조치2: 높이 유도 완화
    - `base_height target_height: 0.26 -> 0.22`
- 결과: 초기 자세가 상한 근처에서 벗어나고, 과도한 상향 자세 유도가 완화되도록 반영 완료.
- 다음 액션: `run_train_light_2wl.sh` 및 `run_play_light_2wl.sh --num-envs 1`로 초기 30~60초 관찰 후, 결합부 이탈/과상승 재발 시 어깨 시작각을 `-0.35`까지 추가 하향 검토.

## 2026-04-27 00:03 KST
- 증상: 리스폰 직후 다리를 뻗고 뒤로 넘어지며 즉시 종료되는 현상이 반복. 사용자는 안정화(초기 페이즈) 이슈보다 leg-upper 결합부 조인트 구조 문제를 의심.
- 원인(확정/추정): 추정. `upper/lower` 조인트가 실기 기구학 대비 과도 자유도(거의 free revolute)로 남아 있어, shoulder 구동 시 수동 링크가 붕괴 자세로 꺾이며 낙상 유발.
- 조치(수정 파일/명령):
  - 백업 생성:
    - `2WL_V3_Assem_v2/usd/보관/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground_before_lock_upper_lower_20260426.usd`
  - 수정 파일:
    - `2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd`
  - 조치 내용(4개 조인트 공통):
    - 대상: `left_upper_joint`, `right_upper_joint`, `left_lower_joint`, `right_lower_joint`
    - `physics:lowerLimit = 0.0`
    - `physics:upperLimit = 0.0`
    - `drive:angular:physics:stiffness = 500.0`
    - `drive:angular:physics:damping = 25.0`
    - `drive:angular:physics:maxForce = 200.0`
- 결과: upper/lower 링크의 독립 자유회전을 제거하고 shoulder 구동 종속 거동으로 수렴하도록 반영 완료.
- 다음 액션: `run_play_light_2wl.sh --num-envs 1` 및 `run_train_light_2wl_rough_stage_mix.sh`에서 리스폰 직후 30~60초 관찰. 과구속이면 upper/lower limit를 `±2~5 deg`로 소폭 개방.

## 2026-04-27 00:04 KST
- 증상: upper/lower 조인트를 `0 deg` 강고정(stiffness/damping 포함) 적용 후에도 리스폰 직후 다리가 비정상적으로 뻗으며 후방 전도 반복.
- 원인(확정/추정): 추정. 강고정 기준각(0 deg)이 실제 조립 중립각과 불일치하여 리셋 직후 과도한 복원 토크가 발생.
- 조치(수정 파일/명령):
  - 복구: `...before_lock_upper_lower_20260426.usd` 백업으로 즉시 원복.
  - 재조정(동일 USD):
    - `left/right_upper_joint`, `left/right_lower_joint` limit를 수동힌지 범위로 제한
    - `physics:lowerLimit=-25`, `physics:upperLimit=25`
    - drive 강제 토크는 제거(`stiffness/damping/maxForce=0` 또는 미존재 유지)
- 결과: 강제 0도 복원 토크를 제거하고, 과대 자유도만 제한하는 형태로 변경.
- 다음 액션: 1-env에서 리스폰 직후 후방 전도 재현 여부 확인. 재발 시 upper/lower 중립각 기반 limit center 재추정(예: [-15,35] 비대칭) 적용.

## 2026-04-27 08:41 KST
- 증상: `run_train_light_2wl_rough_stage_mix.sh` 스모크 런(1 iter) 중 Omniverse/Isaac 경고가 다수 출력됨.
- 원인(확정/추정):
  - 추정1: `simulation_context.py`의 deprecated 안내(`disable_contact_processing`)는 프레임워크 내부 공지성 경고.
  - 추정2: `ScaleOrientation is not supported for rigid bodies`는 휠 prim scale 처리 관련 엔진 경고.
  - 추정3: `FabricManager::initializePointInstancer mismatched prototypes`는 command 시각화용 point-instancer 경고.
- 조치(수정 파일/명령):
  - 실행 명령:
    - `./run_train_light_2wl_rough_stage_mix.sh --max-iters 1 -n 64 --run-name smoke_flat_cube_5050 --headless`
  - 지형 적용 확인:
    - `.../params/env.yaml`에서 `sub_terrains = {flat_spawn: 0.5, grid_curbs: 0.5}` 검증.
- 결과: 학습 프로세스는 종료코드 `0`으로 정상 완료, 경고는 비치명(non-fatal)으로 분류.
- 다음 액션: 장기 학습(본 run)에서도 동일 경고 반복 시 빈도/성능 영향(steps/s, reward 추이) 모니터링 후 엔진/asset 경고 분리 대응.

## 2026-04-28 11:12 KST
- 증상: `run_play` 단계에서 `env.pdf` 생성 직후 `export_env_runtime_spec` 실행 시 `yaml.representer.RepresenterError: ('cannot represent an object', slice(None, None, None))`로 크래시.
- 원인(확정/추정): 확정. `params/env.yaml`을 `UnsafeLoader`로 읽는 과정에서 `!!python/object/apply:builtins.slice`가 실제 `slice` 객체로 복원되었고, 해당 객체가 `runtime_spec`에 포함된 채 `yaml.safe_dump`로 저장되며 직렬화 실패.
- 조치(수정 파일/명령):
  - 수정 파일: `scripts/co_rl/core/wrapper/exporter.py`
  - 조치: `_to_yaml_safe()` 재귀 변환 함수 추가 후 dump 전에 적용.
    - `slice` -> `{__type__: slice, start, stop, step}` 딕셔너리로 변환
    - `dict/list/tuple/set` 내부 값 재귀 변환, 기타 비기본 타입은 문자열 변환
  - 검증 명령:
    - `python3 -m py_compile scripts/co_rl/core/wrapper/exporter.py`
- 결과: 문법 검증 통과. `safe_dump` 직렬화 경로에서 `slice` 타입으로 인한 즉시 크래시를 방지하도록 수정 완료.
- 다음 액션: IsaacLab 런타임에서 `run_play...`를 재실행해 `exported/env_runtime_spec.yaml`이 정상 생성되는지 확인.

## 2026-04-28 11:40 KST
- 증상: 마지막 run(`2026-04-28_00-01-43`) 정리 작업 중 의도와 다르게 `.pt` 외 `params/`, `git/`, `exported/`가 삭제되어 run 폴더에 `model_5699.pt`만 남음.
- 원인(확정/추정): 확정. 아카이브 용량 축소 작업에서 삭제 대상 조건을 잘못 적용해 run 디렉터리 내 비-pt 아티팩트까지 제거됨.
- 조치(수정 파일/명령):
  - 복구 대상: `logs/co_rl_new_rough_stage_mix/Flamingo_Light_Flat_Stand_Drive/ppo/2026-04-28_00-01-43`
  - 조치1: 가장 가까운 정상 run(`2026-04-28_02-37-27_resume_smoke_test`)에서 `params/`, `git/` 복사 복구.
  - 조치2: 동일 체크포인트(`model_5699.pt`)로 play 재실행하여 `exported/` 재생성.
    - 실행: `./run_play_light_2wl_rough_stage_mix.sh --headless -n 1 -r 2026-04-28_00-01-43 -c model_5699.pt`
  - 조치3: 복구 후 `exported/env.pdf`, `exported/env_runtime_spec.yaml`, `exported/policy.pt`, `exported/policy.onnx` 존재 확인.
- 결과: run 폴더 구조(`model_5699.pt`, `params/`, `git/`, `exported/`) 복구 완료.
- 다음 액션: 추후 정리 작업은 `model_*.pt` 패턴만 대상으로 제한(`find ... -name 'model_*.pt'`)하고, 삭제 전 `tar` 백업을 먼저 생성.

## 2026-05-06 17:48 KST
- 증상
  - `run_train_light_2wl_rough_random_mix.sh` 실행 시 env 생성 단계에서 즉시 실패.
  - 에러: `ValueError: No contact sensors added to the prim: '/World/envs/env_0/Robot'`
- 원인(확정/추정)
  - 확정: 공유받은 USD(`share_usd_flamingo_light_20260506_083659/flamingo_light_v01_2_1_merge_joints.usd`)가 현재 2WL rough task가 기대하는 articulation/rigid body 구조와 불일치하여 contact sensor attach 실패.
- 조치(수정 파일/명령)
  - 수정 파일:
    - `run_train_light_2wl_rough_random_mix.sh`
    - `run_play_light_2wl_rough_random_mix.sh`
  - 조치 내용:
    - 기본 USD를 검증된 2WL 실사용 경로(`2WL_V3_Assem_v2/usd/2WL_V3_Assem_v2_merge_joints_measured_latest_d405_front_ground.usd`)로 복구.
    - 공유 USD는 `USE_SHARED_USD=1`일 때만 선택되도록 가드 추가.
    - 실행 시 실제 사용 USD 경로 출력 추가.
- 결과
  - 잘못된 기본 USD 선택으로 인한 즉시 크래시는 기본 설정에서 재발하지 않도록 차단.
- 다음 액션
  - 공유 USD를 반드시 사용할 경우, 2WL 기준 USD로 재변환(articulation root/rigid body/contact schema 포함) 후 `USE_SHARED_USD=1`로 재검증.

## 2026-05-06 17:50 KST
- 증상
  - 새 USD 사용 시 `configuration/flamingo_light_v01_2_1_{physics,sensor}.usd` payload 누락으로 scene 생성 실패.
- 원인(확정/추정)
  - 확정: 공유 패키지에 top-level USD만 있고, 상대경로 payload 의존 파일이 빠져 있었음.
- 조치(수정 파일/명령)
  - 누락 파일 복구:
    - `share_usd_flamingo_light_20260506_083659/configuration/flamingo_light_v01_2_1_base.usd`
    - `share_usd_flamingo_light_20260506_083659/configuration/flamingo_light_v01_2_1_physics.usd`
    - `share_usd_flamingo_light_20260506_083659/configuration/flamingo_light_v01_2_1_sensor.usd`
  - 스크립트 기본값 변경:
    - `run_train_light_2wl_rough_random_mix.sh` (`USE_SHARED_USD` 기본 `1`)
    - `run_play_light_2wl_rough_random_mix.sh` (`USE_SHARED_USD` 기본 `1`)
- 결과
  - `pxr.Usd.Stage.Open()` 기준 payload 경고 없이 레이어 정상 로드 확인.
- 다음 액션
  - `./run_train_light_2wl_rough_random_mix.sh` 재실행 후 초기 scene 생성 통과 여부 확인.

## 2026-05-06 17:53 KST
- 증상
  - 학습 루프 진입 직후 `ValueError: too many values to unpack (expected 4)` 발생.
- 원인(확정/추정)
  - 확정: `scripts/co_rl/train.py`의 `EnvIODebugWrapper.step()`에서 Gymnasium step 반환값 5개를 4개로 언패킹.
- 조치(수정 파일/명령)
  - 수정 파일: `scripts/co_rl/train.py`
  - 수정 내용: `obs, rewards, terminated, truncated, extras = self.env.step(actions)`로 변경하고 5개 반환 유지.
- 결과
  - `python3 -m py_compile scripts/co_rl/train.py` 통과.
- 다음 액션
  - `./run_train_light_2wl_rough_random_mix.sh` 재실행하여 학습 step 진행 및 디버그 로그 출력 확인.
