# Wheel-Legged Balancing Robot RL

**이륜 다리(wheel-legged) 밸런싱 로봇의 균형·주행 정책을 강화학습으로 만들고 실기 배포를 준비한 프로젝트** (SSAFY 자율 프로젝트 "VLA 및 강화학습 기반 경비 로봇", 2026-04–05, 본인 담당: RL)

Reinforcement-learning balance and driving policy for a two-wheel-legged robot (Flamingo Light type) in IsaacLab, checked in MuJoCo and specified for Jetson Orin Nano deployment.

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

## 개요

| 항목 | 내용 |
|---|---|
| 로봇 | 이륜 다리 로봇: 어깨 관절 2개(위치 제어) + 바퀴 2개(속도 제어) |
| 정책 | 관측 2프레임 스택 → 어깨 목표각 2 + 바퀴 속도 2 |
| 제어 주기 | 물리 200 Hz, 정책 50 Hz, 액추에이터 지연 0–20 ms 랜덤화 |
| 명령 | 전진 0–1 m/s, 회전 ±1 rad/s, 정지 |
| 학습 | IsaacLab, CO-RL(rsl_rl 기반) PPO, 평지 stand-drive → 험지(rough random mix) |
| 검증 | MuJoCo 환경(`sim_mujoco/`)에서 정책 확인 |
| 배포 | Jetson Orin Nano 정책 노드, 실기 관측·액션 스펙 문서화 |

## 진행 과정

1. 공개 Flamingo IsaacLab 코드를 기반으로, 팀 로봇(Flamingo Light) USD와 액추에이터 값을 맞췄습니다.
2. 평지에서 서기와 주행(stand-drive)을 학습했습니다. 속도 추종, 자세 유지, 토크·action 변화 벌점을 조정했습니다.
3. 험지 랜덤 맵과 depth 관측 유무를 비교했습니다(`docs/no_depth_vs_depth_observation_2026-04-09.md`).
4. 실기 배포를 위해 관측 순서, 스케일, 주기, 액션 변환을 문서화하고 Jetson용 정책 노드를 만들었습니다(`deploy/`).

## 구성

| 경로 | 내용 |
|---|---|
| `rl/` | 팀 프로젝트에 제출한 최종 RL 코드 (IsaacLab 태스크, CO-RL 학습·재생 스크립트) |
| `rl/terrain_playground/` | 험지 지형 미리보기 도구 |
| `sim_mujoco/` | MuJoCo 환경, MJCF, 지형 맵 |
| `deploy/` | Jetson Orin Nano 배포 스펙, 실기 관측 스펙, 정책 노드 |
| `docs/` | 보상 가중치 검토, 변경 기록, 문제 해결 기록, depth 관측 비교 |

- 로봇 USD(50 MB 이상)와 일부 큰 메시는 용량 때문에 제외했습니다.
- `rl/`은 [Isaac LAB for Flamingo](https://github.com/jaykorea/Isaac-RL-Two-wheel-Legged-Bot)(MIT)를 기반으로 합니다. 원본 라이선스는 `rl/LICENSE.upstream`에 있습니다.

## 팀 구성 (참고)

팀 프로젝트는 경비 로봇 시스템 전체(하드웨어, 펌웨어, VLA, 강화학습)를 다뤘고, 이 저장소에는 본인이 맡은 강화학습 부분만 담았습니다.

## 기술 스택

IsaacLab, Isaac Sim, PyTorch, CO-RL / RSL-RL (PPO), MuJoCo, Jetson Orin Nano, Python
