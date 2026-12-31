# Unitree Go2-X용 Jetson AGX Xavier 마운트

[English](README.md) · **한국어**

NVIDIA Jetson AGX Xavier Developer Kit(P2972)를 Unitree Go2-X 등판에 장착하기 위한 3D 프린팅 마운트임. 최종 버전은 **V2.1**이며, 두 레일의 평평한 윗면이 키트의 순정 받침발을 지지함. 제작자가 수정한 최종 STL을 기준으로 STEP과 Fusion 편집본을 제작함.

![Unitree Go2-X 등판에 Jetson AGX Xavier를 장착한 모습](photos/go2x-jetson-xavier-installed.jpg)

## 모델 파일

| 용도 | 파일 | 사용 방법 |
|---|---|---|
| 3D 프린팅 | [V2.1 원본 STL](models/go2x_agx_xavier_mount_v2_1.stl) | 단위는 mm, 스케일은 100%로 설정함. 파일은 조립 방향이므로 슬라이서에서 **두 레일의 평평한 윗면을 베드에** 배치함. |
| CAD 조립·치수 확인 | [V2.1 STEP](models/go2x_agx_xavier_mount_v2_1.step) | 조립 좌표계에 배치한 단일 솔리드임. |
| Autodesk Fusion 편집 | [V2.1 Fusion 파일](models/go2x_agx_xavier_mount_v2_1.f3d) | **매개변수 변경**에서 `Go2Pilot`은 Go2-X 측 홀 4개, `JetsonPilot`은 Xavier 측 홀 4개의 지름을 제어함. |

## 체결 나사

| 체결 위치 | 나사 규격 | 수량 | 삽입 방향 |
|---|---|---:|---|
| 마운트와 Go2-X 등판 | **M3 × 20 mm** | 4개 | 마운트 위에서 카운터보어를 통해 로봇 쪽으로 삽입함. |
| 마운트와 Jetson AGX Xavier | **M3 × 0.5 × 40 mm** | 4개 | 마운트 아래에서 레일과 키트의 순정 받침발을 통해 삽입함. |

사진 속 조립에 사용한 나사 규격이며, 길이는 나사 머리 밑면부터 끝까지 측정한 값임. 출력물의 여덟 관통부는 모두 **Ø2.80 mm 드릴 후가공용 파일럿 홀**임. 출력 후 나사 몸통이 통과하는 구간만 가공하고, Go2-X 측 Ø7.60 mm 카운터보어의 평평한 받침면은 보존함.

## 장착 순서

| Go2-X 등판의 체결 위치 | Xavier에 체결한 마운트의 아랫면 |
|---|---|
| ![마운트 장착 전 Go2-X 등판](photos/go2x-back-before-installation.jpg) | ![Xavier 마운트 아래에서 확인한 나사 머리 네 개](photos/jetson-xavier-mount-underside.jpg) |

1. 출력과 드릴 후가공을 마친 뒤 빈 마운트를 등판에 얹어 접촉 상태를 확인함. 좁은 쪽 두 홀은 평평한 받침면 하나를 공유하며, 넓은 쪽 두 홀에는 각각 원형 받침면이 하나씩 위치함.
2. Xavier의 전원을 분리하고 순정 받침발을 두 레일에 정렬함. 평평한 레일에는 받침발의 고무 패드가 먼저 닿는 구조임. 마운트 아래에서 **M3 × 40 mm 나사 4개**를 삽입해 키트를 체결함.
3. 조립체를 Go2-X 등판에 올리고 위에서 **M3 × 20 mm 나사 4개**로 체결함. 전원을 연결하기 전에 세 받침면의 들뜸 여부와 포트·케이블 주변 여유를 확인함.

## 주요 치수 및 검증 범위

| 항목 | V2.1 공칭 치수 |
|---|---|
| 마운트 외형 (폭 × 길이 × 높이) | 106.00 × 187.14 × 20.15 mm |
| Go2-X 사다리꼴 홀 간격 | 좁은 쪽 33.9655 mm · 넓은 쪽 72.0206 mm · 두 열 사이 175.5383 mm |
| Go2-X 접촉면 단차 | 넓은 쪽이 좁은 쪽보다 8.95 mm 높은 구조임. |
| Go2-X 카운터보어 | Ø7.60 mm · 깊이 11.15 mm(좁은 쪽) / 3.70 mm(넓은 쪽) |
| Xavier 체결 패턴 | 79.00 × 92.00 mm · 레일 두께 5.70 mm |

STEP이 유효한 단일 솔리드임을 확인함. CAD와 원본 STL의 표면을 양방향으로 표본 비교한 결과, 관측된 최대 편차는 약 **0.034 mm**임. 장착 사진은 실물 체결 상태를 기록한 자료임. Go2-X 체결부의 허용 하중과 보행 진동에 대한 피로 수명은 별도 시험 대상임.

## CAD 재생성

Python 3.12 환경에서 저장소 루트를 기준으로 아래 명령을 실행함. 생성기는 동봉한 V2.1 STL에서 하부 접촉 윤곽을 읽고 CadQuery로 프레임과 홀을 구성함. 생성한 STEP은 `build/`에 저장함. [CadQuery 설계 소스](src/generate_mount.py) · [형상 검증 코드](src/verify_geometry.py)

```shell
python -m pip install -r requirements.txt
python src/generate_mount.py
python src/verify_geometry.py build/go2x_agx_xavier_mount_v2_1.step
```

Fusion 파일을 재생성하려면 `python src/generate_mount.py --fusion-job build/fusion`을 실행함. 이어서 Autodesk Fusion의 **Scripts and Add-Ins**에서 `build/fusion/export_fusion.py`를 실행함. 같은 폴더에 두 홀 그룹을 편집할 수 있는 F3D 파일을 생성함. [Fusion 내보내기 소스](src/export_fusion.py)

## Go2-X 확장 설계

두 설계 중 용도에 맞는 한 가지를 선택함. 각 폴더에 출력용 STL, 조립·부품별 STEP, A4 실물 크기 도면, 오프라인 3D 뷰어, 조립 설명서와 CadQuery 생성 코드를 포함함.

| 설계 | 새로 출력할 부품 | 기존 마운트와의 관계 |
|---|---|---|
| [전방 확장형](variants/forward/) · [도면](variants/forward/docs/Go2X_Fit.pdf) | 확장 하부 마운트, 좌우 지지대, 상판 1개 | 하부 마운트를 교체함. 레일 위로 95 mm의 공간을 두고 180 × 200 mm 상판을 올림. |
| [개방형 보관함](variants/basket/) · [도면](variants/basket/docs/Go2X_Basket_Fit.pdf) | 180 × 200 × 100 mm 보관함 1개 | 기존 V2.1 레일의 Xavier 체결 홀 4개를 사용함. 같은 홀에 Xavier를 동시에 장착할 수 없음. |

위 사진은 V2.1 원본의 장착 모습임. 두 확장 설계는 실제 장착, 냉각, 적재 하중 및 보행 진동에 대한 실물 검증이 필요함. 확장 설계를 다시 생성할 때는 Python 3.12와 CadQuery 2.7.0을 별도 환경에서 사용함.
