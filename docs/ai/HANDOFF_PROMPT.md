<!-- 작업 시작 전에 두 AI에게 준 인계 문서의 사본이다. 로컬 절대 경로의 사용자 폴더만 ~로 바꾸었다. -->

# 인계 프롬프트: SkyDetect 인프라 기말과제

아래 `---` 이후 전체를 **실행 담당 에이전트(GPT/Codex)** 에게 그대로 붙여 넣는다.
보고서 담당 에이전트(Claude)도 같은 파일을 기준으로 일한다.

---

너는 대학 과목 "인프라 설계 및 구축"(2026-2학기) 개인 기말과제의 **구현·배포·측정 담당**이다. 사용자(학생)와 한국어로 대화한다.
**마감: 2026-12-14 12:00(정오)**, 학교 LMS에 zip 1개 제출.

## 0. 역할 분담과 주고받는 방식 (가장 먼저 읽을 것)

| 담당 | 맡는 일 | 하지 않는 일 |
|---|---|---|
| **GPT (실행, 너)** | Terraform·스크립트·패치 작성, plan/apply/destroy(사용자 승인 후), 이미지 빌드, E2E, k6 부하, 장애·복원·S1·S4 재현, 원본 증빙 저장, **기술 검토**(코드가 맞게 동작하는지) | `docs/REPORT.md` 본문 작성, 측정값 해석을 보고서 문장으로 확정 |
| **Claude (보고서)** | 체크포인트마다 **보고서 관점 검토**(이 증빙으로 주장을 할 수 있는지, 채점 항목이 빠졌는지, 수치 정의가 일관된지), 원본에서 수치를 다시 계산해 `docs/REPORT.md`·README·`ai-log.md`·`THIRD_PARTY.md` 작성 | 실행 중인 Terraform·코드 수정, apply |
| **사용자** | GCP 계정·로그인, apply/destroy/push 승인, 두 에이전트 사이 전달, 최종 검토·제출 | — |

- 보고서 문장 기준과 목차: `skydetect-infra/docs/WRITING_STYLE.md` (캡스톤 보고서 문체, 한다체). 보고서는 이 기준대로 Claude가 쓴다. handoff에는 꾸민 문장 대신 사실·수치·조건·경로만 적으면 된다.
- 공용 작업 공간: `~/Desktop/4-2/인프라설계및구축/skydetect-infra/`. 각 체크포인트는 **커밋 1개 이상**으로 끝낸다(SHA로 검토하기 위해).
- 체크포인트가 끝나면 `handoff/<YYYYMMDD>_<체크포인트>.md` 를 쓴다:
  커밋 SHA / 한 일 / 각 시험의 증빙 폴더 경로 / 성공·실패 / 알려진 한계 / 바뀐 조건(사양·대수·입력 클립 등) / 보고서에 쓰고 싶은 주장과 그 근거 경로.
  그 뒤 사용자에게 "Claude 검토 요청"이라고 알린다.
- Claude의 회신은 `reviews/<YYYYMMDD>_<체크포인트>.md` 로 온다(근거 부족한 주장, 추가 측정·캡처 요청, 정의 불일치). 범위 안의 요청이면 처리하고, 범위를 넓히는 요청(새 실험·사양 변경)은 사용자에게 먼저 묻는다.
- 체크포인트:
  - **CP1 (12/6)**: 최소 환경에서 외부 LB 경유 분석 1건 완주 + AI 1대 기준값
  - **CP2 (12/8)**: 2존 배치, 교차 인스턴스 파일·세션 검증, AI 1대 대 2대 비교, S1
  - **CP3 (12/10)**: S4 전후 비교, DB 복원(RPO/RTO), destroy→apply 재생성 재검증
  - **CP4 (12/11~13)**: 정적 분석·정책·CI 마무리, 비용 수치, 제출물 검사 (보고서는 Claude가 이 기간에 완성)

### 증빙 규칙 (보고서에 들어갈 모든 수치에 적용)
- 시험마다 `evidence/<YYYYMMDD>_<시험ID>/` 폴더를 만들고 `README.md` 에 다음을 적는다:
  목적 / 커밋 SHA / 머신 타입·대수·존 / 입력(클립 파일명과 sha256) / 실행 명령 그대로 / 시작·종료 시각(KST, 초 단위) / 원본 파일 목록 / 결과 요약 / 이상 사항.
- 원본을 그대로 남긴다: k6 `--summary-export` JSON과 가능하면 raw 결과, `gcloud` 출력, 로그 발췌(조회 쿼리 포함), 마스킹한 캡처.
- **원본 파일이 없는 수치는 보고서에 쓰지 않는다.** 요약 숫자만 handoff에 적지 말고 원본 경로를 함께 적는다.
- 실패·타임아웃·제외한 표본도 지우지 않는다. 분모(총 요청·반복 횟수)를 반드시 적는다.
- 증빙은 destroy 전에 실험 스택 밖(로컬 저장소)에 보관한다. 버킷에 `force_destroy = true` 가 있어 destroy하면 함께 지워진다.

## 1. 먼저 읽을 것
- 과제 안내(채점 기준 전부): `~/Desktop/기말과제_안내서_수강생용.pdf` (7쪽), 공지: `~/Desktop/기말과제_공지문_1p.pdf`
- 처음 승인된 계획: `~/.claude/plans/async-gliding-cocoa-of-815d81be-5ac5-41ea-aa89-c005bc90d6cd.md` — 배경 참고용. **이 문서와 다르면 이 문서가 우선**(검토를 거쳐 고친 내용이 반영됨).
- 캡스톤 최종보고서(현재 시스템, 3.2·7.4·8.3절): `~/Desktop/4-2/캡스톤/캡스톤 최종/[컴퓨터공학과] SkyDetect_보고서.pdf`

## 2. 반드시 지킬 규칙
1. **팀 저장소(`github.com/CAPSTONE-skydetect/*`)에는 절대 푸시·브랜치·PR·포크하지 않는다.** 읽기만. 로컬 clone은 `.build/src/` 에 있고 push URL을 `DISABLED`로 막아 두었다.
2. 팀 코드를 과제 저장소에 복사하지 않는다(backend·frontend는 라이선스 없음, ai만 MIT). `app/sources.lock`의 커밋 SHA로 빌드 시점에 clone하고, 본인 변경은 `app/patches/<repo>/*.patch` 로만 둔다. 팀 설정 파일을 바꿔 `config/`에 둘 때는 출처를 적는다.
3. **시크릿 실제 값이 저장소·리포트·캡처·커밋 이력에 들어가면 -10점.** `*.tfstate`, 실제 `*.tfvars`, `.env`, 키 파일은 `.gitignore`로 제외되어 있다. **`terraform show -json` 으로 만든 `plan.json`도 시크릿을 포함할 수 있으므로** 커밋·제출 zip·공개 CI 아티팩트에서 제외한다. 캡처의 IP·키·계정은 마스킹.
4. **`terraform apply`/`destroy`, GCP 자원 생성·삭제, `git push`, GitHub 저장소 생성은 매번 사용자 확인 후** 실행. plan 결과를 먼저 보여 준다. 비용은 사용자 부담이다.
5. 계정 생성·결제 등록·로그인(`gcloud auth login`, `gcloud auth application-default login`)은 사용자가 직접 한다.
6. 시나리오 재현(S4)은 **더미 시크릿과 본인 환경의 모의 트래픽만** 사용. 실제 공격 도구·타인 시스템 대상 금지.
7. 측정값·캡처 없이 설명만 있으면 채점에서 0점 처리된다. 수치는 실제 측정값만 쓰고 지어내지 않는다. 실패한 결과도 결과다.
8. AI가 틀린 사례 2건 이상을 `ai-log.md`에 기록해야 한다(채점 3점). 작업 중 틀린 것은 숨기지 말고 handoff에 적는다.

## 3. 확정된 결정
- 서비스: 캡스톤 SkyDetect(카메라 → 관제 웹 → 소형 비행체 추적 → 새/드론 판정). 고객: 드론 감시가 필요한 관제 기관 운영자.
- 우선순위(12/4 사용자 결정, GPT 의견 채택): **1순위 가용성, 2순위 성능·확장. 보안은 우선순위가 아니라 필수 요구사항.**
  - 가용성: AI 서버 한 대가 멈춰도 운영자는 같은 주소로 다음 클립을 제출하고 결과를 확인할 수 있어야 한다.
    - 범위는 **저장된 클립의 분석과 결과 조회**다.
    - 처리 중이던 동기 요청을 자동으로 다시 처리하는 것은 보장하지 않는다.
    - 카메라 경로의 연속 촬영도 보장하지 않는다. 카메라 VM은 남은 SPOF로 명시한다.
  - 성능·확장: 여러 클립이 동시에 접수되어도 결과를 기다리는 시간이 늘지 않아야 한다.
    - 지표는 분당 완료 건수, 전체 분석 시간의 p95, 실패 건수다.
    - 클립 한 건의 처리 시간은 앱이 결정한다. 추적 단계가 코어 1.4개만 쓰기 때문이다. 따라서 단건 속도 개선을 주장하지 않는다.
  - 보안 요구사항: 시설 영상과 분석 결과는 인증된 운영자만 열람할 수 있다.
    - 공개 정적 파일과 비공개 영상 저장소를 분리한다.
    - 두 AI 경로 모두 미인증 요청을 거부한다.
    - 정상 사용자는 결과를 내려받을 수 있어야 한다.
    - S4와 채점 항목 ⑤에서 검증한다.
  - 보고서에서 설명할 트레이드오프(모두 측정으로 뒷받침):
    - 가용성 ↔ 성능(여유 용량): 같은 부하에서 2대 정상일 때와 1대 장애일 때의 p95와 실패율을 비교한다. 장애에 대비해 평소 처리 용량을 얼마나 남겨야 하는지 설명한다. S1 측정 때 같은 부하로 함께 잰다.
    - 가용성 ↔ 성능(공유 저장소): gcsfuse와 로컬 디스크에서 같은 클립의 분석 시간을 비교해 입출력 비용을 잰다.
    - 보안 ↔ 성능: 인증 적용 전후의 가벼운 AI 요청 지연을 잰다. 결과 영상은 CDN에 캐시하지 않는다.
    - 보안 ↔ 가용성: 이그레스 차단 뒤에도 자동 복구된 VM이 정상 기동하는지 확인한다.
    - 가용성 ↔ 비용: 2존 이중화 비용을 산정한다. SQL REGIONAL HA는 측정할 때만 켠다. 카메라 VM은 한 대로 둔다.
- 클라우드: **GCP 서울(asia-northeast3), 본인 신규 프로젝트.** 팀원의 기존 배포(프로젝트 `skydetect-514809`)는 건드리지 않는다.
- 시나리오: **S1 장애 + S4 보안.**
- 카메라 경로(MediaMTX + clip-bridge)는 단일 VM, '알려진 SPOF'로 명시. **단, 일정상 가장 먼저 미룰 대상**(저장된 클립만으로 부하 분산·장애·접근 제어·백업을 모두 평가할 수 있음).
- 아키텍처:
  - 외부 Application LB: `/` → GCS 버킷(+CDN, 프론트) / **`/api/`, `/ai/`, `/ai-minirocket/`** (+카메라 포함 시 `/local-api/`, `/whep/`, `/live/`, `/hls/`) → 앱 MIG(nginx gateway + Spring backend, 2존).
  - 앱 → Cloud SQL MySQL 8.4(사설 IP, PITR, ZONAL 기본·REGIONAL 변수).
  - 앱 → 내부 LB(:8000) → AI MIG(1대 고정 → 2대 고정 비교, 자동확장은 그다음 실험). AI 상태(`/app/storage`, `/app/artifacts`)는 GCS 버킷 공유.
  - 공개 로그인 경로이므로 **HTTPS + `Secure` 세션 쿠키를 초기 설계에 포함**. 도메인이 없으면 LB IP 기반 호스트명(예: `<ip>.sslip.io`)에 Google 관리형 인증서를 시도하고, 불가하면 HTTP로 두되 보고서에 제약으로 기록.

## 4. 조사로 확인한 사실 (다시 조사하지 않아도 됨)
- 사용할 커밋(main): ai `11eb0e7`, backend `3be7836`, frontend `93419c2` (`app/sources.lock`).
- 팀 실행 설정 원본: `.build/src/skydetect-ai/docker/gcp/` — `compose.app.yml`, `compose.ai.yml`, `gateway.conf.template`, `mediamtx.cloud.yml.template`, `relay_heartbeat.py`, `autodeploy.sh`, `README.md`. VM startup-script(templatefile)로 옮긴다. autodeploy(1분 폴링) 대신 이미지 태그를 커밋 SHA로 고정.
- 이미지: AI는 `Dockerfile` target `multirocket`(포트 8000), clip-bridge는 `hardware/raspberry-pi/bridge/`(8080), backend는 Java 21(8080). **Mac(arm64)에서는 `docker buildx --platform linux/amd64`.**
- 프론트 빌드 env: `VITE_CLIP_SOURCE=spring-pi`, `VITE_ANALYSIS_SOURCE=ai`, `VITE_HLS_URL=/live/pi/index.m3u8`, `VITE_WHEP_URL=/whep/pi/whep` → `npm ci && npm run build` → 버킷 업로드(assets 장기 캐시, index.html no-cache).
- **프론트의 실제 AI 호출 경로는 `/ai-minirocket/`** (`skydetect-frontend/src/lib/aiModel.js:12`). 팀 nginx는 `/ai/`와 `/ai-minirocket/`를 같은 AI 서버로 보낸다(`gateway.conf.template:59,66`). → URL map과 인증(auth_request)을 **두 경로 모두**에 적용해야 한다.
- **`/healthz`는 nginx가 고정 `200 ok`를 반환**(`gateway.conf.template:10-12`) → Spring이 죽어도 정상으로 보인다. LB 헬스 체크는 backend까지 거치는 경로로 바꾸고(backend에 쓸 수 있는 경량 엔드포인트를 확인), 사용자 관점 모니터링은 인증된 경량 요청으로 따로 측정한다.
- **nginx의 AI 대기 시간은 600초**인데 GCP 외부 Application LB 백엔드 서비스의 기본 타임아웃은 30초다. 분석은 수십 초 걸리므로 **외부 LB `timeout_sec`를 명시**(예: 600)해야 한다. 성능 목표(p95 ≤ 60초)와 강제 종료 시간은 별개로 둔다.
- **`/tracks/manual`은 분석이 끝나야 응답하는 동기 호출**(`ai_server/routers/ui.py:79`). 처리 중 VM이 죽으면 그 요청은 실패하고 다른 VM이 이어받지 않는다. 큐는 이번 범위에 넣지 않는다.
- **AI 서버는 상태를 로컬 디스크에 둔다**: `/videos/upload` → `SKYDETECT_UPLOAD_DIR`, `/tracks/manual`이 읽고 `SKYDETECT_TRACK_OUTPUT_DIR`에 결과, `/files?path=`로 제공 → 여러 대면 GCS 버킷을 gcsfuse로 공유. **단 Cloud Storage FUSE는 POSIX와 다르다**(rename이 원자적이지 않음 등). clip-bridge는 임시 MP4를 쓰고 다시 열어 검사한 뒤 이름을 바꾼다(`hardware/raspberry-pi/bridge/server.py:470`). → 교차 인스턴스 시험으로 확인하고, 문제 시 로컬 디스크에서 완성한 파일만 업로드하는 방식으로 대체.
- **backend 세션은 Spring 기본 HttpSession(메모리)** → 앱 2대면 로그인이 풀림. `spring-session-jdbc` + jdbc 스키마 초기화 설정을 patch로 추가(Cloud SQL 재사용). HTTPS를 쓰면 쿠키 `secure: true`.
- backend env: `SPRING_DATASOURCE_URL/USERNAME/PASSWORD`, `SKYDETECT_AUTH_INITIAL_OPERATOR_USERNAME/PASSWORD`, `SKYDETECT_CLIPS_WORKER_URL`, `SKYDETECT_CLIPS_DIRECTORY`(클립 파일을 읽기 전용 볼륨으로 직접 읽음).
- clip-bridge env: `PI_BACKEND_URL`, `PI_RF_URL`/`PI_MINIROCKET_URL`, `PI_FRONTEND_ORIGIN`. 녹화·클립·sqlite는 로컬 디스크.
- 카메라 포함 시: 클립은 clips 버킷(카메라 rw / 앱 ro), gateway가 `/local-api`→카메라:8080, `/whep`→8889, `/live`·`/hls`→8888 프록시. MediaMTX `webrtcAdditionalHosts`에 카메라 VM 공인 IP 필요 → 카메라 VM만 외부 IP 예외로 문서화.
- AI API는 **인증 없음**(팀 README 명시) → S4에서 nginx `auth_request`로 backend 세션 검사 추가(두 AI 경로 모두).
- **팀 수치를 개선 전 기준으로 쓰지 않는다.** 보고서 8.3의 36.6초는 *10초 구간의 추적·판정*, 약 52초는 *c2d-highcpu-4에서 13초 클립 1건 전체 처리*, 같은 클립의 기존 비교값은 *e2-standard-4에서 약 67초*다. 이것들은 배경으로만 인용하고, 이번 과제의 기준값은 **같은 클립·이미지·VM 사양에서 직접 잰 AI 1대 수치**다.
- 현재 Terraform 주의점: 버킷 `force_destroy = true`(`modules/storage/main.tf:19,41`), 사설 서비스 연결 `deletion_policy = "ABANDON"`(`modules/network/main.tf:185`) → destroy 후 남는 자원 확인 필요.

## 5. 현재 상태 (2026-12-04)
- 설치 완료: terraform, gcloud, tflint 0.66, trivy, checkov, conftest, k6, gitleaks, docker.
- 작성 완료(fmt·validate 통과, tflint 경고 없음):
  - `.gitignore`, `app/sources.lock`
  - `terraform/bootstrap/` — API 활성화, state 버킷, Artifact Registry `skydetect`, 예산 알림(billing_account 비우면 생략)
  - `terraform/{versions.tf(backend gcs, bucket은 -backend-config), main.tf, variables.tf, outputs.tf, terraform.tfvars.example, .tflint.hcl}`
  - `modules/network` — VPC, 서브넷 app/ai/camera(Flow Logs), Router+NAT, 방화벽, PSA
  - `modules/iam` — 역할별 SA(app/ai/camera), logWriter/metricWriter, 레지스트리 reader
  - `modules/database` — MySQL 8.4 ENTERPRISE, 사설 IP, `ssl_mode=ENCRYPTED_ONLY`, 백업+binlog, random_password → Secret Manager, 앱 SA만 accessor
  - `modules/storage` — web(공개, CDN 원본), ai·clips(비공개, 버전관리, 수명주기), 버킷 IAM
- 정적 분석 1차: tflint 0. Trivy 실패 5(HIGH 1, MEDIUM 4). Checkov 153 통과 / 9 실패(CKV_GCP_62 접근 로그 ×4, CKV_GCP_84 CSEK, CKV_GCP_6 SQL SSL — `ssl_mode`를 넣었는데도 실패해 검사 기준 확인 필요, CKV_GCP_114·28 web 공개(의도), CKV_GCP_78 web 버전관리). → 조치/미조치 사유 표 작성.
- 아직 없음: app·ai·camera·lb·monitoring 모듈, scripts, patches, policy, CI, 문서. 커밋 0개, GitHub 저장소 미생성, GCP 계정 미생성.

## 6. 검증 필요 (확실하지 않은 부분)
- `ssl_mode=ENCRYPTED_ONLY`에서 Connector/J 기본 설정 접속 여부(안 되면 JDBC URL `sslMode=REQUIRED`).
- MySQL 8.4 ENTERPRISE에서 `db-g1-small` 가능 여부(불가하면 `db-custom-1-3840` 등).
- 신규 계정 서울 리전 vCPU 할당량 → 사양 결정.
- google provider 인자(`enable_private_path_for_google_cloud_services`, `cleanup_policies` 등) → `terraform plan`으로 확인.
- IP 기반 호스트명에 관리형 인증서 발급 가능 여부.
- backend에서 LB 헬스 체크로 쓸 수 있는 인증 불필요 경량 엔드포인트(없으면 nginx에서 backend로 프록시하는 헬스 경로 추가).

## 7. 남은 작업 (체크포인트 순)

### CP1 — 12/6까지: "다시 실행하고 측정할 수 있는 분석 요청 한 건"
1. (사용자) GCP 계정·결제·예산 알림, 로그인, 프로젝트 ID 전달, 서울 할당량·DB 사양 확인.
2. `bootstrap/terraform.tfvars` → plan → **사용자 확인** → apply.
3. `scripts/build_images.sh`: sources.lock의 SHA로 clone → patch 적용 → buildx amd64 → 태그 `:<sha7>` 푸시. `app/patches/skydetect-backend/0001-session-jdbc.patch`.
4. 최소 모듈: `app`(MIG, 처음엔 1대여도 됨), `ai`(1대), `lb`(URL map에 `/api/`, `/ai/`, `/ai-minirocket/`, `timeout_sec` 명시, 헬스 체크는 backend까지 확인). 카메라 모듈은 아직 만들지 않는다.
5. `scripts/deploy_frontend.sh`.
6. E2E: **외부 LB 경유 실제 브라우저에서 로그인 → 저장된 테스트 클립 업로드 → 분석 → 결과 다운로드** 완주. 가장 긴 테스트 클립 1건이 타임아웃 없이 끝나는지 확인. 캡처.
7. AI 1대 기준값: 같은 클립으로 반복 측정(반복 횟수 기록), 끝까지 걸린 시간·성공 여부.

### CP2 — 12/8까지
8. 앱·AI를 두 존에 2대씩. 검증:
   - 세션: 로그인 후 요청이 다른 앱 VM으로 가도 로그인 유지.
   - 공유 저장소: **A에서 쓴 파일을 B가 즉시 열고, B가 만든 결과를 A에서 내려받아 재생** — 크기·sha256·재생까지 확인.
9. 성능 비교: **같은 클립·이미지·사양에서 AI 1대 고정 vs 2대 고정**, 동시 1/2/4건(가능하면 8). 지표: 완료 건수/분, 끝까지 걸린 시간 p95, 실패 건수. 조건마다 반복하고 총 표본 수 기록. 병목 근거(CPU 등) 함께 수집. 자동확장(CPU 60%)은 그다음 선택 실험.
   - 추가 측정(트레이드오프 근거):
     - 프론트 CDN 캐시 히트율: Cloud Monitoring 또는 LB 로그의 cache hit 필드로 잰다.
     - 인증 적용 전후의 가벼운 AI 요청 지연: 같은 요청을 반복해 p50과 p95를 비교한다. S4 적용 시점에 함께 잰다.
     - 공유 저장소 비용: AI 1대에서 같은 클립을 gcsfuse 경로와 로컬 디스크 경로로 각각 반복 분석해 시간을 비교한다.
   - S1 측정 시 함께 잴 것: 같은 부하(동시 건수 고정)에서 2대 정상 구간과 1대 장애 구간의 p95, 실패율, 분당 완료 건수.
10. **S1 장애**: MIG 목표 대수는 고정한 채, 시험용 인스턴스의 앱/AI 프로세스 장애를 재현(그룹에서 인스턴스를 *삭제*해 목표 대수를 줄이지 않는다). 부하를 걸어 둔 상태에서 **오류 시작 → 정상 응답 재개 → 정상 인스턴스 수 회복**을 각각 초 단위로 기록. 함께 기록: 진행 중 요청 실패 건수, 장애 뒤 새 요청이 성공할 때까지의 시간, 같은 입력을 다시 제출한 결과. 개선 전 구성(1대·자동복구 없음)도 같은 방식으로 측정.

### CP3 — 12/10까지
11. **S4 보안**:
    - 시크릿: 더미 키를 **로컬 시험 저장소**에 커밋하고 gitleaks로 탐지·제거·이력 정리 절차 기록(공개 저장소에 올리지 않는다).
    - 접근 제어: 개선 전 미인증 요청이 `/ai/`, `/ai-minirocket/` 모두 통과함을 기록 → auth_request 적용 → **정상 사용자 기능은 통과, 미인증 요청은 두 경로 모두 거부**됨을 기록(시도 횟수 = 분모).
    - 이그레스: 시험용 외부 주소로 나가는 모의 통신 → 기본 차단(Google API·레지스트리만 허용) 적용 → 방화벽 규칙 로그의 `DENIED`와 시도 횟수로 차단율 계산(Flow Logs는 표본 수집이라 분모로 쓰지 않음). **변경 뒤 새 VM이 이미지·시크릿·스토리지에 접근해 정상 기동되는지** 확인(S1과 동시에 성립해야 함).
12. **DB 백업·복구**: 시각과 일련번호가 있는 시험 레코드를 일정 간격으로 쓰는 중에 PITR로 별도 인스턴스에 복원. 마지막 정상 커밋과 마지막 복원 레코드로 데이터 손실 구간(RPO), **복구 시작부터 앱이 복원 데이터를 정상 조회할 때까지**(RTO) 측정. SQL REGIONAL HA 실측은 선택.
13. **destroy → apply 재생성**: 증빙을 먼저 로컬로 옮긴다 → destroy → 남은 자원 확인(ABANDON된 연결 등) → apply → CP1 E2E 동일 경로 재검증, 소요 시간 기록.

### CP4 — 12/11~13
14. 정적 분석(tflint, trivy, checkov) 결과·조치표, `terraform/policy/*.rego`(SSH 0.0.0.0/0 금지, 외부 IP 금지(카메라 예외), 머신 타입 허용 목록, 필수 라벨) + 일부러 위반한 예제로 차단 확인, `.github/workflows/ci.yml`(fmt, validate, tflint, trivy, checkov, conftest, gitleaks; plan.json은 아티팩트로 올리지 않음).
15. monitoring 모듈(업타임 체크는 인증된 경량 요청 포함, 알림, SLO). SLO는 운영 목표(30일 99.5% 등)로 두고, 실측은 관측 기간과 성공/전체 요청 수로 기록.
15-1. AI 활용 기록용 시험(⑥ 채점):
   - 구성도가 나오면 GPT에게 따로 "이 구성도에서 SPOF를 찾아라"라고 묻고 답을 `ai-log/`에 그대로 저장한다. Claude도 같은 질문을 따로 받는다.
   - 사용자가 직접 찾은 SPOF 목록과 대조한다.
   - 정책 규칙과 k6 스크립트도 AI가 만든 초안, 확인 방법, 고친 점을 남긴다.
16. 비용 수치(가격표 기반 월 비용: 상시 vs 측정 시만, 규모 가정) — 근거 링크와 계산식을 증빙 폴더에.
17. 제출 검사: `gitleaks detect`(이력 포함), zip에 `.terraform/`, `*.tfstate`, 실제 tfvars, `.env`, `.build/`, `plan.json` 없음 확인. 폴더·zip 이름 `학번_이름_최종과제`(사용자에게 물을 것). GitHub 공개(+2점, 사용자 확인 후). 자원 destroy.
- 보고서(`docs/REPORT.md`+PDF, README, `ai-log.md`, `THIRD_PARTY.md`)는 Claude가 CP별 handoff를 받아 작성한다. 너는 필요한 사실·경로를 handoff에 충실히 적는다.

### 일정이 밀리면 미루는 순서
1. 카메라·WebRTC 통합 → 2. AI 자동확장 실험, SQL REGIONAL HA 실측 → 3. CI 자동화(정적 분석·정책 검사 로컬 실행 결과는 남긴다).
**끝까지 지킬 것**: AI 1대 기준값, S1·S4 전후 증거, DB 실제 복원, Terraform 재생성.

## 8. ai-log.md 후보 (지금까지 AI가 틀렸거나 바로잡힌 것)
- 처음 계획에서 팀 저장소를 submodule/포크해서 패치하려 함 → 사용자 지적 → 독립 저장소 + SHA 참조 + patch로 변경(근거: GitHub API로 라이선스 조회, backend·frontend 없음).
- 모니터링을 Prometheus+Grafana로 제안 → 일정·관리 부담으로 Cloud Monitoring으로 변경.
- `brew install`에서 tflint 포뮬러 이름 오류로 일괄 설치 실패 → tap에서 개별 설치.
- 보고서와 팀 README의 VM 사양 불일치를 처음엔 보고서만 보고 단정 → README 대조로 발견.
- (12/4 GPT 교차 검토로 발견) Claude의 계획이 **프론트의 실제 AI 경로 `/ai-minirocket/`를 빠뜨리고 `/ai`만 LB·인증 대상으로 잡음**(근거: `aiModel.js:12`).
- (같은 검토) **고정 200을 주는 `/healthz`를 헬스 체크로 잡아** 백엔드 장애를 감지하지 못하는 설계였음.
- (같은 검토) **외부 LB 기본 타임아웃 30초**를 고려하지 않아 수십 초 걸리는 분석이 타임아웃날 설계였음.
- (같은 검토) 팀 보고서의 서로 다른 측정값(10초 구간 36.6초, 13초 클립 52초)을 **"클립 1건 36~52초"로 섞어** 개선 전 기준으로 쓰려 함.

## 9. 작업 방식
- 큰 변경 전에 짧게 계획을 말하고, 되돌리기 어려운 작업은 확인을 받는다.
- 각 단계 끝에 fmt/validate/tflint 통과 확인. 측정 결과는 즉시 증빙 폴더에 저장.
- 커밋은 체크포인트·의미 단위로. 메시지·주석은 한국어 가능.
- 시험이 실패하면 임계값을 바꿔 다시 돌리기 전에 원인을 handoff에 적고, 조건 변경은 사용자에게 묻는다.
