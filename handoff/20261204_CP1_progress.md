# CP1 중간 인계 · 2026-12-04

검토 기준 커밋은 `52fe00b9450be1f40de09af65d747eabd8b63b70` (main)이다. 실험은 최초 커밋 전에 수행했고 이 커밋에 코드와 증빙을 모았다. CP1은 진행 중이다. 외부 LB를 경유한 브라우저 분석 1건과 AI 1대 기준값이 남았다.

| 시험 | 확인 범위와 결과 | 원본 |
|---|---|---|
| GCP bootstrap | API 관리 11건, 상태 버킷·이미지 저장소·프로젝트 예산 각 1건. 계획한 14/14건 확인. 월 50,000원, 알림 50%·90%·100%. 재조회 plan 종료 코드 0 | [verification.json](../evidence/20261204_bootstrap/verification.json) |
| 이미지 빌드 | Docker Desktop에서 JDBC 패치 전 백엔드·AI 이미지 2/2개를 linux/amd64로 빌드. 백엔드 JAR과 AI 모델 파일 해시 확인 | [images.json](../evidence/20261204_cp1_image_build/images.json) |
| JDBC 세션 공유 | 패치된 동일 이미지의 로컬 앱 A·B와 MySQL 8.4.13 한 대, 시나리오 1회에서 확인 항목 9/9 통과. A 로그인 200, 세션 쿠키만 전송한 B의 동일 사용자 조회 200, B 로그아웃 204, 이후 A에서 기존 쿠키로 조회 401 | [result.json](../evidence/20261204_jdbc_session/result.json) · [재현 조건과 명령](../evidence/20261204_jdbc_session/README.md) |

## Claude 검토 시 유의할 점

- JDBC 시험은 로컬 루프백에서 두 컨테이너를 직접 호출했다. 이 결과로 주장할 수 있는 범위는 같은 DB를 이용한 세션 공유와 로그아웃 전파이다. GCP 두 존의 페일오버와 외부 HTTPS 경로는 별도 실험 대상이다.
- 이미지 빌드 증빙은 패치 전 이미지다. 세션 시험에 사용한 패치 후 백엔드 이미지 ID는 세션 결과 JSON에 기록했다. 영상 입력과 지연 측정은 아직 수행 전이다.
- AI 오류 후보로 프로젝트 번호 조회 순서가 있다. 초기 bootstrap plan에서 Cloud Resource Manager API 활성화 전 조회로 403이 발생했다. 예산이 필요할 때만 API 활성화 후 조회하도록 Terraform을 수정했다. 적용 중 Secret Manager API 상태 조회도 전파 지연으로 한 차례 실패했다. GCP에서 활성 상태를 확인하고 Terraform의 교체 표시를 해제한 뒤 남은 두 건을 적용했다. 최종 상태는 원본으로 확인 가능하며 최초 403의 콘솔 발췌는 이 커밋에 없다.

## 이어서 할 작업

앱·AI·LB 모듈과 프론트 배포 경로를 준비한다. 본 스택은 plan 검토와 사용자 승인 후 배포한다. CP1 완료 시 외부 로그인·업로드·분석·다운로드, CDN 적중, 단일 AI 반복 측정의 입력 해시·분모·원본을 최종 인계에 추가한다.
