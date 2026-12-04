# CP1 서울 실측 · 2026-12-04

합성 클립으로 외부 HTTPS 로그인부터 분석·다운로드까지의 인프라 경로와 결과 영상의 무결성을 확인했다. CP2 성능 비교의 기준값은 실촬영 클립 A를 AI 한 대에서 새로 측정한다. 시각은 KST다.

## 실행 조건

- 인프라와 게이트웨이 커밋은 `553a9f9`, 첫 브라우저 시험은 `392a23c`, 언어를 실제 UI에서 선택한 반복 시험은 `3e94b8c`다. GCP의 앱과 AI 이미지 digest는 각각 이전 로컬 게이트웨이 검증값과 일치했다.
- 앱 e2-medium 1대(asia-northeast3-b), AI e2-standard-4 1대(asia-northeast3-a), Cloud SQL db-g1-small ZONAL, GCS FUSE 공유 경로, 외부 HTTPS 및 내부 TCP LB. 두 VM 모두 외부 IP가 없다. [VM 확인](instances.json) · [배포 검증](deployment.json)
- 입력은 geometry-13s.mp4, 1280×720, 20 fps, 260프레임, 13초 합성 도형 영상이다. SHA-256은 `cc956040fbc928e4481a813c55e9d19a0c3c7f2d5695bcc8026a494294a8c00a`다. 시작 프레임 0, ROI [160, 320, 48, 48], 전체 길이, 처리 폭 1280, D0, 안정화 켜짐, 동시성 1. [생성 명령·코덱](fixture.json)
- Chrome 158.0.8127.108에서 일반 TLS 검증을 사용했다. 익명 세션 조회 및 두 AI 헬스 요청은 3/3건 401이었다. 운영자 로그인은 200이었고 세션 쿠키의 Secure·HttpOnly를 확인했다.
- UI 성공은 업로드 200, 분석 200, 결과 다운로드 완료, ffprobe로 260프레임 확인을 모두 만족한 경우다. E2E 시간은 파일 선택 직전부터 결과 영상의 로컬 저장 완료까지다. 자동화한 ROI 입력, UI 대기와 네트워크가 포함된다. 별도 분석 시간은 'ROI 추적' 클릭 직전부터 분석 HTTP 응답 헤더 수신까지다.

## 재현 명령

이미지 업로드 및 본 스택 적용에는 승인된 plan을 사용했다. 원본 state와 plan은 비공개다. 측정 스크립트의 의존성은 Python Playwright, Chrome, gcloud, Terraform, ffprobe다. 파일 생성 명령은 fixture.json에 있다.

```sh
scripts/build_images.sh --push
terraform -chdir=terraform apply -input=false -no-color cp1.tfplan
scripts/deploy_frontend.sh --publish
python tests/cp1_browser.py .build/cp1/geometry-13s.mp4 evidence/20261204_cp1_cloud/browser-02
terraform -chdir=terraform apply -input=false -no-color cp1-cleanup.tfplan
```

재실행 때는 새 증빙 디렉터리를 지정한다. 기존 디렉터리는 덮어쓰지 않는다.

## 실제 결과

| 시험 | 관측 구간 | 분모와 결과 | 원본 |
|---|---|---|---|
| Terraform apply | 19:27:18–19:36:16 | 61건 생성, 변경·삭제 0 | [배포](deployment.json) |
| 정적 웹 배포 | 본 스택 적용 직후 | 허용 파일 10/10, 공개 읽기는 web 버킷만 | [웹 파일](web-files.json) |
| DNS·TLS | 19:37:47–19:44:45 | 예약 IP 일치. 19:43:24 인증서 ACTIVE 첫 관측, 19:44:45 인증서 검증 후 앱 HTML 200 첫 관측 | [15초 간격 관측](readiness.jsonl) |
| 정적 JS 반복 GET | 19:44:49–19:44:56 | 동일 파일 4/4건 200. 3건에서 Age 2·4·7초 | [응답 헤더](cdn.json) |
| 첫 자동화 | 19:44:48–19:45:22 | 로그인 성공. 영어 기본 UI에서 한국어 전용 선택자를 찾다가 업로드 전에 중단 | [첫 실행](browser-01/result.json) |
| 한국어 UI 5회 | 19:46:01–19:47:02 | 5/5건 성공, 각 영상 260프레임. E2E 10.777초(중앙값), 12.714초(5회 중 최댓값, p95). 분석 8.519초(중앙값), 9.765초(5회 중 최댓값, p95) | [각 요청 조건·결과·해시](browser-02/result.json) · [통계](baseline.json) |

p95는 nearest rank로 5개 표본 중 최대값이다. 모델 정확도, 트래픽 증가 시 성능과 30일 SLO는 이 실험의 관측 범위를 벗어난다. 최초 자동화 실패까지 포함하면 UI 시도 6건 중 완주 5건, 실제 분석 요청은 5건 중 5건 성공이다. CDN Age는 이 파일에 대해 관찰한 값이다. 서비스 전체 캐시 적중률을 추정하려면 별도 집계가 필요하다.

[실제 화면 캡처](browser-02/browser-result.png)는 계정명이 있는 상단 50픽셀만 잘랐다. 원본 캡처와 입력 영상은 로컬 .build/cp1/에 유지했다. 결과 영상 5개는 browser-02/overlay-1.mp4부터 overlay-5.mp4까지 로컬에 저장하고 모두 해시를 재검증했다. 대용량 영상은 저장소의 Git 제외 규칙을 따른다. [승인받은 정리 범위](cleanup-plan.json)

## 정리와 비용 범위

19:47:19에 승인된 정리 계획을 적용했고 19:54:04에 61건 삭제가 끝났다. 19:54:34에 본 스택 state 0건, GCP의 시험 VM·VM 디스크·SQL·전달 규칙·LB 백엔드·예약 IP·라우터·VPC·활성 시험 버킷 각 0건을 확인했다. SQL 보존 백업 조회도 0건이었다. 기존 bootstrap 관리 자원 14건, 원격 state 버킷과 두 검증 이미지 digest를 확인했다. [실제 정리 결과](cleanup.json) · [SQL 백업 조회](sql-backups.json)

apply 시작부터 정리 완료까지는 26분 46초다. 개별 자원들의 실제 과금 구간은 서로 다르며 실청구액은 이번 실험에서 조회하지 않았다. 시험 버킷 3개는 소프트 삭제 상태이고 최종 삭제 예정 시각은 12월 11일 19:51경(KST)이다. 보존된 객체는 만료까지 저장 요금 대상이며 bootstrap 저장소도 유지된다. [버킷별 만료 시각](storage-retention.json) · [Google Cloud의 소프트 삭제 안내](https://docs.cloud.google.com/storage/docs/soft-delete)
