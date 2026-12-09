# 구성도 작성을 위한 자원 대조 · 2026-12-04

보고서 2장 구성도는 실제 구현과 일치해야 한다(채점 ② "도식과 구현의 일치"). 22:30 KST 기준으로 코드(`801e603`)와 `terraform state list`(본 스택 65건)를 대조하였다.

## 1. 구성도에 그릴 것 (코드와 실환경에 모두 있음)

| 영역 | 자원 | 구성도 표기 |
|---|---|---|
| 외부 입구 | 전역 IP, 관리형 인증서, HTTPS 프록시, URL 맵 | 외부 HTTPS LB (`/`는 버킷, `/api`·`/ai`·`/ai-minirocket`은 앱) |
| 정적 화면 | web 버킷(공개 읽기) + 백엔드 버킷 CDN | GCS + Cloud CDN |
| 앱 계층 | 지역 MIG(a·b존 분산), 인스턴스 템플릿, 헬스 체크 `/healthz`, 백엔드 서비스(timeout 600초, CDN 끔, 요청 로그) | 앱 MIG 2대: nginx(auth_request) + Spring |
| AI 계층 | 지역 MIG, 내부 TCP LB(고정 내부 IP, 8000), 트래픽용 헬스 체크 `/health` | 내부 LB → AI MIG: FastAPI |
| 자동 복구 | 역할별 복구용 헬스 체크(10초·6회), 새 VM 유예 600초 | MIG 자동 복구 |
| 공유 저장소 | 비공개 ai 버킷(버전 관리, 수명 주기), AI VM의 gcsfuse 마운트 | AI MIG ↔ GCS(비공개) |
| 데이터베이스 | Cloud SQL MySQL 8.4, 사설 IP만, ENCRYPTED_ONLY, 자동 백업 7개·바이너리 로그 7일(PITR), 현재 ZONAL | Cloud SQL(사설) |
| 비밀값 | Secret Manager 2건(DB, 운영자 비밀번호), 역할별 접근 권한 | Secret Manager |
| 네트워크 | VPC, 서브넷(VPC Flow Logs 5초), Cloud Router + NAT(오류 로그), 비공개 서비스 연결 | 사설망, NAT 이그레스 |
| 접근 | 방화벽: LB 헬스 체크 대역→앱·AI, 앱→AI 8000, IAP 대역→22 | 관리자 SSH는 IAP만 |
| 권한 | 역할별 서비스 계정, 레지스트리 읽기, 로그·지표 쓰기 | (그림 생략, 2장 표로) |
| bootstrap | API 활성화, 상태 버킷, Artifact Registry, 월 예산 알림 | Artifact Registry(이미지 공급) |

## 2. 코드와 실환경에 남은 카메라 경로 흔적

카메라 경로는 범위에서 뺐지만 다음 자원이 아직 만들어진다. 그림에 없는 자원이 실환경에 있으면 "도식과 구현의 일치"에서 설명이 필요하다.

- camera 서브넷(10.10.3.0/24), camera 서비스 계정과 그 IAM 3건
- 방화벽 `app_to_camera`, `hc_to_camera`. `internal_to_ai`의 출발 태그에 camera, `iap_ssh`의 대상 태그에 camera
- 비공개 clips 버킷과 IAM 2건. 어떤 VM도 마운트하거나 쓰지 않는다
- `rtsp_publish`, `webrtc_media`는 변수가 비어 있어 생성되지 않는다

요청: 카메라 관련 자원을 변수 하나(예: `enable_camera = false`)로 끄거나 삭제한다. 측정 중 구성을 바꾸지 않도록, CP2 측정과 S1이 끝난 뒤 CP3 재생성(destroy→apply) 전에 반영한다.

## 3. 계획에 있었지만 아직 없는 것

| 항목 | 상태 | 보고서 영향 |
|---|---|---|
| AI 자동 확장(autoscaler) | 없음. 대수는 변수로 고정 | 구성도에 그리지 않는다. 2장에서 "고정 2대, 확장은 변수로"로 쓴다 |
| monitoring(업타임 체크, 알림 정책, SLO, 대시보드) | 없음 | 요구사항 O2와 5장 SLO 절의 근거. CP3에서 필요 |
| 이그레스 기본 차단 방화벽 | 없음 | S4 개선 단계에서 추가 예정 |
| conftest 정책 | `policy/` 비어 있음 | 4장 정책 검사와 채점 ⑤ |
| SQL REGIONAL HA | 변수만 있음, 현재 ZONAL | 구성도에는 "ZONAL(측정 시 REGIONAL)"로 표기 |

## 4. AI 1대 전환 실패 (ai-log 후보)

22:17에 승인된 plan(`f0289db…`)을 적용하자 Terraform이 AI 복구용 헬스 체크 삭제를 먼저 시도하였다. AI 그룹이 아직 그 체크를 참조하고 있어 GCP가 HTTP 400(`resourceInUseByAnotherResource`)으로 거절하였다. 설정에서 참조가 사라지면 두 자원 사이의 순서가 없어지기 때문이다.

Claude는 이 plan을 검토하며 변경 두 건만 확인하고 적용 순서는 보지 않았다. GPT의 plan 작성과 Claude의 검토가 모두 놓친 사례이다. GPT는 정책 분리와 체크 삭제를 두 번의 apply로 나누어 복구하였다(`801e603`). 22:30 기준으로 AI는 아직 2대이다.
