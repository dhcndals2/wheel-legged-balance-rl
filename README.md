# X-STRIX: Wheel-Legged Patrol Robot RL

**무인 공장 보안을 위한 AI 자율 순찰 로봇 X-STRIX의 이륜 다리(wheel-legged) 균형·주행 강화학습** (SSAFY 14기 자율 프로젝트, 2026-03–05, 본인 담당: RL · VLA · 전장 설계)

Reinforcement-learning balance and driving policy for the two-wheel-legged patrol robot X-STRIX, trained in IsaacLab, transferred to the real robot with system identification and domain randomization, and checked on 15° slopes and 8 cm steps.

<p align="center">
  <img src="media/final_run.gif" width="48%" alt="Final run: slopes and stairs">
  <img src="media/isaac_sim.gif" width="30%" alt="Isaac Sim">
  <img src="media/sim2real.gif" width="16%" alt="Sim2real">
</p>
<p align="center"><sub>최종 주행 (2배속) · Isaac Sim 학습 정책 · 실기 sim2real</sub></p>

## 🎬 영상

<table>
<tr>
<td align="center" width="50%"><a href="https://youtu.be/F-gNUBWQmbg"><img src="https://img.youtube.com/vi/F-gNUBWQmbg/hqdefault.jpg" width="100%" alt="최종 주행: 오르막·내리막 15°, 계단 8 cm"></a><br>최종 주행: 오르막·내리막 15°, 계단 8 cm</td>
<td align="center" width="50%"><a href="https://youtu.be/YPMFdc-f-O8"><img src="https://img.youtube.com/vi/YPMFdc-f-O8/hqdefault.jpg" width="100%" alt="sim2real 성공"></a><br>sim2real 성공</td>
</tr>
<tr>
<td align="center" width="50%"><a href="https://youtu.be/cAAqqZ0PcpY"><img src="https://img.youtube.com/vi/cAAqqZ0PcpY/hqdefault.jpg" width="100%" alt="Isaac Sim 시연"></a><br>Isaac Sim 시연</td>
<td align="center" width="50%"><a href="https://youtu.be/3beiquOvLaA"><img src="https://img.youtube.com/vi/3beiquOvLaA/hqdefault.jpg" width="100%" alt="sim2real gap 분석"></a><br>sim2real gap 분석</td>
</tr>
<tr>
<td align="center" width="50%"><a href="https://youtu.be/_z2f53ovfcE"><img src="https://img.youtube.com/vi/_z2f53ovfcE/hqdefault.jpg" width="100%" alt="VLA 연동 테스트"></a><br>VLA 연동 테스트</td>
</tr>
</table>

<sub>썸네일을 누르면 YouTube에서 재생됩니다.</sub>

## 프로젝트 정보

| 항목 | 내용 |
|---|---|
| 과정 | SSAFY 14기 자율 프로젝트, 6인 팀 (본선 발표 2026-05-26–27) |
| 주제 | 무인 공장 보안을 위한 AI 자율 순찰 로봇: 고령화된 보안 인력의 감시 부담을 줄이는 협업형 경비 로봇 |
| 본인 역할 | **강화학습(RL)**: Isaac Sim 학습 환경, 보상 설계, Sim-to-Real(System Identification, Domain Randomization), 실기 배포 스펙<br>**VLA**: 카메라 영상과 자연어 명령 기반 주행 연동<br>**하드웨어 전장 설계**: 모터·센서·배터리·Jetson 전원과 배선 구성 |
| 팀 구성 | 하드웨어·회로·PCB, 펌웨어(ESP-IDF, micro-ROS), 강화학습, VLA, 웹 대시보드 |

<p align="center"><img src="media/slide_title.jpg" width="49%" alt="X-STRIX"> <img src="media/slide_robot.jpg" width="49%" alt="X-STRIX robot"></p>

### 하드웨어 (전장 설계 담당)

| 구성 | 부품 |
|---|---|
| 구동 | 이륜 다리: 다리 관절 2개 + 바퀴 2개, 다리 모터 Steadywin GIM6010-8 (5 N·m) |
| 연산 | NVIDIA Jetson |
| 센서 | IMU BNO08X, 깊이 카메라 RealSense D405, 광각 카메라 IMX219, 마이크 |
| 전원 | 6셀 22.2 V 5200 mAh LiPo |
| 기구 | 3D 프린팅(PETG) 본체, 자체 설계 PCB |

<p align="center"><img src="media/slide_hardware.jpg" width="70%" alt="Hardware"></p>

## 정책 개요

| 항목 | 내용 |
|---|---|
| 로봇 | 이륜 다리 로봇: 어깨 관절 2개(위치 제어) + 바퀴 2개(속도 제어) |
| 정책 | 관측 2프레임 스택 → 어깨 목표각 2 + 바퀴 속도 2 |
| 제어 주기 | 물리 200 Hz, 정책 50 Hz, 액추에이터 지연 0–20 ms 랜덤화 |
| 명령 | 전진 0–1 m/s, 회전 ±1 rad/s, 정지 |
| 학습 | IsaacLab, CO-RL(rsl_rl 기반) PPO, 평지 stand-drive → 험지(rough random mix) |
| 검증 | MuJoCo 환경(`sim_mujoco/`)에서 정책 확인 |
| 배포 | Jetson Orin Nano 정책 노드, 실기 관측·액션 스펙 문서화 |

## 강화학습 (본인 담당)

단순한 모터 제어만으로는 다양한 주행 상황에 안정적으로 대응하기 어려워서, **균형과 주행을 함께 목표로 하는 정책**을 강화학습으로 만들었습니다. 총 **약 480시간** 학습하며 보상 함수를 조정했습니다.

<p align="center"><img src="media/slide_training.jpg" width="70%" alt="Parallel training in Isaac Sim"></p>

### 진행 과정

1. 공개 Flamingo IsaacLab 코드를 기반으로, 팀 로봇 USD와 액추에이터 값을 맞췄습니다.
2. 평지에서 서기와 주행(stand-drive)을 학습했습니다. 속도 추종, 자세 유지, 토크·action 변화 벌점을 조정했습니다.
3. 험지 랜덤 맵과 depth 관측 유무를 비교했습니다(`docs/no_depth_vs_depth_observation_2026-04-09.md`).
4. 실기 배포를 위해 관측 순서, 스케일, 주기, 액션 변환을 문서화하고 Jetson용 정책 노드를 만들었습니다(`deploy/`).

### Sim-to-Real

시뮬레이션에서 학습한 정책을 실기에 올리자 Sim-to-Real Gap이 생겼습니다. 원인을 두 가지로 나누어 해결했습니다.

| 원인 | 해결 |
|---|---|
| 실제 로봇의 하드웨어 특성이 가상 로봇에 그대로 반영되지 않음 | **System Identification:** 실제 로봇에 여러 입력(전압·토크 명령)을 주고 IMU와 엔코더 반응을 측정해 시뮬레이션 모델에 반영 |
| 실기 환경과 학습 환경이 다름 | **Domain Randomization:** 다양한 환경 변화를 학습에 반영 |

<p align="center"><img src="media/slide_sim2real.jpg" width="32%" alt="Sim to real"> <img src="media/slide_sysid.jpg" width="32%" alt="System identification"> <img src="media/slide_domain_rand.jpg" width="32%" alt="Domain randomization"></p>

결과적으로 실기에서 균형을 유지하며 주행했고, **오르막·내리막 15°와 계단 8 cm**를 통과했습니다.

## VLA (본인 참여)

디지털 기기에 익숙하지 않은 고령 경비 인력도 쓸 수 있도록 **언어 기반 인터페이스**를 넣었습니다. NaVILA 기반으로 로봇 카메라 영상과 자연어 명령(예: "복도 끝 흰색 의자 근처까지 이동한 뒤 멈춰")을 받아 다음 행동(예: "오른쪽으로 45° 회전")을 정하고, 이를 보정해 로봇 주행 명령으로 바꿉니다.

<p align="center"><img src="media/slide_vla_demo.jpg" width="70%" alt="VLA demo"></p>

## 팀 시스템 (참고)

- **웹 대시보드:** SIFT 특징점 매칭으로 로봇 위치를 판별하고(데이터 보강 후 정확도 51.4% → 78.1%), 화재·사람·무기 감지 모델 3개의 추론을 병합해 처리 시간을 약 3배 줄였습니다.

## 코드 구성

| 경로 | 내용 |
|---|---|
| `rl/` | 팀 프로젝트에 제출한 최종 RL 코드 (IsaacLab 태스크, CO-RL 학습·재생 스크립트) |
| `rl/terrain_playground/` | 험지 지형 미리보기 도구 |
| `sim_mujoco/` | MuJoCo 환경, MJCF, 지형 맵 |
| `deploy/` | Jetson Orin Nano 배포 스펙, 실기 관측 스펙, 정책 노드 |
| `docs/` | 보상 가중치 검토, 변경 기록, 문제 해결 기록, depth 관측 비교 |
| `media/` | 시연 GIF, 발표 자료 슬라이드 |

- 로봇 USD(50 MB 이상)와 일부 큰 메시는 용량 때문에 제외했습니다.
- `rl/`은 [Isaac LAB for Flamingo](https://github.com/jaykorea/Isaac-RL-Two-wheel-Legged-Bot)(MIT)를 기반으로 합니다. 원본 라이선스는 `rl/LICENSE.upstream`에 있습니다.

## 기술 스택

IsaacLab, Isaac Sim, PyTorch, CO-RL / RSL-RL (PPO), MuJoCo, Jetson, Python
