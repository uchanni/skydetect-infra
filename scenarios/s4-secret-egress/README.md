# S4 보안 사고: 비정상 외부 통신과 비밀값 유출이 의심된다

보고서 6.2절의 기록이다. 측정 원본은 `evidence/`에 있고, 이 문서는 그 위치와 요약을 모았다. 모든 시험은 본인 환경에서 가짜(더미) 비밀값과 모의 트래픽으로만 하였다.

## 상황과 목표

세 경로를 다루었다.

1. 익명 요청: 로그인하지 않은 요청이 AI 분석 API를 쓸 수 있다. 목표는 익명 요청을 모두 401로 거부하는 것이다(SEC2).
2. 비밀값: 키가 저장소에 커밋될 수 있다. 목표는 커밋 전에 막고, 이미 들어간 값은 이력에서 지우는 것이다(SEC4).
3. 외부 통신: 서버가 허용하지 않은 외부 주소로 데이터를 보낼 수 있다. 목표는 필요한 경로만 열고 나머지는 막고 기록하는 것이다.

## 결과 요약

| 항목 | 대응 전 | 대응 후 |
|---|---|---|
| 익명 AI 요청 | 통과 (로컬 30/30) | 거부 (로컬 30/30, 클라우드 3/3) |
| 로그인한 AI 요청 | 성공 | 성공, p50 약 9ms 증가 |
| 가짜 비밀값 커밋 | 커밋됨 | 훅이 거절, 정상 커밋은 통과 |
| 값을 지운 뒤 이력 검사 | 1건 남음 | 이력 정리 후 0건 |
| 앱 VM의 외부 통신 | 10/10 도달 | 10/10 차단, 거부 로그 10/10 |
| 허용 경로 (DB, AI, 비밀값, 레지스트리) | 2/2대 성공 | 2/2대 성공 |

외부 통신을 막은 상태에서 자동 복구로 새로 만든 앱 VM은 부팅할 때 패키지를 받지 못해 20분 동안 정상이 되지 못하였다. 남은 a존 VM이 요청을 처리하였고, 차단을 해제한 뒤 91초 만에 b존 VM이 돌아왔다. 그래서 외부 통신 차단은 기본값을 꺼 둔 변수(`cp3_deny_roles`)로만 남겼다.

## 증빙

| 내용 | 경로 |
|---|---|
| 익명 요청 차단 (로컬 대조) | `evidence/20261205_cp3_local_auth/`, `tests/gateway.py`, `tests/gateway_comparison.py` |
| 게이트웨이 설정 | `terraform/startup/gateway.conf.tftpl` |
| 더미 비밀값 탐지와 이력 정리 | `evidence/20261205_cp3_local_secret/`, `tests/secret_rehearsal.py` |
| 커밋 전 검사 훅과 CI | `evidence/20261205_cp3_local_hook/`, `scripts/hooks/pre-commit`, `.github/workflows/gitleaks.yml`, `tests/secret_hook.py` |
| 부팅 중 패키지 실패 지점 (로컬) | `evidence/20261205_cp3_local_boot/`, `tests/boot_egress.py` |
| 허용 경로 준비 (사설 DNS, 허용 규칙) | `evidence/20261205_cp3_B/` |
| 외부 통신 차단과 거부 로그 | `evidence/20261205_cp3_C_egress/` |
| 차단 상태에서 VM 재생성 | `evidence/20261205_cp3_C_recreate/` |
| 재생성 중 요청 처리와 VM 상태 그래프 (보고서 그림 10) | `docs/figures/s4_recreate_timeline.png`, `scripts/plot_evidence.py` |
| 외부 통신 거부 로그 콘솔 캡처 (보고서 부록 그림 B-3) | `docs/figures/console_s4_denied.png`, `evidence/20261212_console/` |
| 재생성 감사 로그 콘솔 캡처 (보고서 부록 그림 B-4) | `docs/figures/console_s4_recreate.png`, `evidence/20261212_console/` |
| 차단 해제와 복귀 | `evidence/20261205_cp3_C_rollback/`, `evidence/20261205_cp3_C_service/` |
| Terraform 변수와 규칙 | `terraform/cp3_egress.tf` |

## 포스트모템 요약

- 근본 원인: 익명 요청은 AI API에 인증 확인이 없었기 때문이다. 외부 통신 차단이 가용성을 깬 것은 서버가 부팅할 때 외부에서 패키지를 설치하는 구조 때문이다.
- 재발 방지: nginx가 AI 요청마다 세션을 확인한다(적용함). 비밀값은 커밋 훅과 CI가 검사한다(적용함). 외부 통신 차단은 패키지를 미리 담은 VM 이미지를 만든 뒤에 켠다(후속 과제).
