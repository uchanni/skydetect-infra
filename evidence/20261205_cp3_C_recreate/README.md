# CP3 C 앱 재생성 · 실행 전 상태

기준 커밋 `ee5e4a1`. 2026-12-05 17:41:41 KST, 서울 앱 e2-medium 2대. 리전 앱 MIG의 describe·list-instances와 외부 LB backend-services get-health를 대조했다. 목표 대수 2, stable 및 자동 복구 활성, 두 멤버 모두 HEALTHY·RUNNING·작업 NONE이었다. b존 skyd-app-drkt ID와 a존 skyd-app-2ct8 ID가 이전 후보 기록과 일치했다. [상태 조회](precheck.json)

외부 LB에서 정상 운영자 세션으로 GET /api/auth/me를 3회 실행했다. HTTP 200, 주체·역할 확인 3/3, 응답 호스트는 a존 1건·b존 2건이었다. 입력 영상 없음. 개별 요청의 UTC 시작·종료 시각을 기록했다. [재생성 전 요청](before-external.json)

C 시작 17:02:31 KST에 단계 상한 35분을 더한 시각은 17:37:31이다. 확인 시 이 시각이 지나 있어 C 단계 시간 연장 결정을 요청했다. 여기까지 수동 재생성 0회, 자동 복구 시험 관측 미개시다.

복귀 plan은 기존 기준 입력으로 cp3_prepare_egress=true와 빈 cp3_deny_roles를 사용해 17:41:37 KST에 생성했다. 로컬 저장 파일은 `.build/cp3/cp3-c-app-rollback.tfplan`이다. 앱 EGRESS 거부 규칙 한 개만 삭제하며 DNS와 명시적 허용 규칙은 유지한다. [복귀 plan 주소·동작·해시](rollback-plan-summary.json)

## 연장 승인 후 실제 재생성

목적은 C 송신 차단 상태의 새 부팅, 잔존 앱의 세션 처리, MIG 복구 시도를 구별해 관측하는 것이다. 실행 기준 커밋 `7dfe3df`, 2026-12-05 17:44:41–18:04:41 KST, 총 1200.0초. 사양은 서울 a·b존 e2-medium 앱 각 1대, MIG 목표 대수 2, 초기 복구 유예 설정 600초다. 입력은 운영자 세션 조회이며 영상·파일 해시는 해당 없음. 기존 앞 절의 실행 전 요청 3회와 직전 게이트 요청 1회는 아래 분모에서 제외했다.

| KST | b존 MIG 작업 | VM 전원 | MIG 헬스 | 외부 LB 헬스 |
|---|---|---|---|---|
| 17:44:47 | NONE | RUNNING | HEALTHY | HEALTHY |
| 17:45:06 | RECREATING | RUNNING | HEALTHY | HEALTHY |
| 17:51:05 | RECREATING | STOPPING | HEALTHY | 미표시 |
| 17:51:44 | RECREATING | STAGING | UNKNOWN | 미표시 |
| 17:52:06 | VERIFYING | RUNNING | UNKNOWN | UNHEALTHY |
| 17:52:28 | VERIFYING | RUNNING | TIMEOUT | UNHEALTHY |

- 게이트에서 a존 skyd-app-2ct8와 b존 skyd-app-drkt 모두 HEALTHY·RUNNING·작업 NONE이었다. 앱 송신 거부 정책을 확인하고 b존 한 대에 수동 요청 1회, 응답 SUCCESS 1건을 받았다. GCE ID는 유지됐으며 lastStartTimestamp와 부팅 저널에서 새 부팅을 확인했다. 디스크 ID 교체 여부는 측정하지 않았다.
- 새 부팅 시작 17:51:46 (요청 후 424.3초). 게스트 저널의 서비스 시작 시도 17:52:17, 저장소 오류 17:52:55, 패키지 설치 실패 17:53:35, systemd 재시도 17:53:56. 새 부팅에서 식별된 실패 저장소는 deb.debian.org, packages.cloud.google.com. 게스트 표본 19개에서 systemd 재시작 카운터는 최대 7회였다. 서비스 종료 코드 100을 확인했다. 모든 게스트 표본에서 docker와 nginx 실행 파일이 없었다.
- 인증 GET /api/auth/me 성공 120/120건. 처리 앱은 a존 119건, b존 1건. b존이 외부 LB에서 처음 HEALTHY가 아니었던 표본(17:51:05) 이후 a존의 인증 성공은 81/81건이었다. a존 LB HEALTHY 58/58표본. 10초 간격 표본이며 인증 주체·역할 일치와 응답 호스트를 확인했다.
- 18:04:35 GCE system_event가 b존 VM을 unhealthy 사유로 재생성한다고 기록했다. 같은 작업 ID를 Compute 이력에서 1건 확인했다. 마지막 표본 18:04:41의 b존 상태는 MIG VERIFYING / TIMEOUT, 외부 LB UNHEALTHY였다. MIG 마지막 작업 오류는 WAITING_FOR_HEALTHY_TIMEOUT_EXCEEDED였다. systemd 재시작 횟수는 MIG 복구 횟수와 따로 집계했다.
- 새 부팅부터 같은 VM의 TCP 80·443 거부 로그 340개 중 340개에서 C 규칙명을 확인했다. 로그 단위 집계이며 개별 패키지 요청과의 일대일 연결은 검증하지 않았다.
- SSH의 기존 호스트 키가 새 부팅 키와 달라 초기 저널 수집이 실패했다. 해당 부팅 시각 이후 게스트 에이전트의 ED25519 키 생성 시각을 확인하고 대상 VM 전용 IAP 터널로 새 키를 받아 별도 로컬 파일로 고정했다. 엄격한 키 검증을 적용해 읽은 현재 부팅 저널과 직렬 콘솔 요약을 보관했다. 연속 요청 성공 여부는 외부 LB 표본에서 독립적으로 측정했다.

### 측정 명령 및 원본

```sh
gcloud compute backend-services get-health skyd-app --global
gcloud compute instance-groups managed list-instances skyd-app --region=asia-northeast3
gcloud compute instance-groups managed recreate-instances skyd-app --instances=skyd-app-drkt --region=asia-northeast3
gcloud compute instances describe skyd-app-drkt --zone=asia-northeast3-b
gcloud compute instances get-serial-port-output skyd-app-drkt --port=1 --zone=asia-northeast3-b
# 지정 VM의 IAP 세션 안에서 현재 부팅에 대해 실행한 조회
journalctl -b -u skydetect.service --no-pager -o json -n 700
systemctl show skydetect.service -p LoadState -p ActiveState -p SubState -p NRestarts -p Result -p ExecMainStatus
gcloud compute operations list --filter=targetLink:skyd-app-drkt --sort-by=~insertTime --limit=100
```

`tests/cp2_http.py`의 로그인 클라이언트로 외부 LB 요청을 보냈다. Cloud Logging 쿼리와 종료 시각은 아래 로그 JSON에 담았다. 게스트 로그는 오류 유형·시각·횟수로 축약했다.

[게이트](injection-gate.json) · [요약 및 수동 요청 응답](observation-summary.json) · [MIG와 LB 표본](observed-members.jsonl) · [요청 장부](observed-requests.jsonl) · [부팅 저널 요약](observed-boot.jsonl) · [콘솔 표식](observed-serial.json) · [감사 로그](observed-audit.json) · [Compute 작업](observed-operations.json) · [방화벽 로그](boot-denied.json)

### 복귀 승인 대기

종료 후 갱신한 plan은 생성 0, 변경 0, 삭제 1이다. 삭제 대상은 `google_compute_firewall.cp3_deny["app"]` (`skyd-cp3-deny-app`). B단계 사설 DNS와 명시적 허용 규칙은 이 plan의 변경 목록에 없다. 저장 경로 `.build/cp3/cp3-c-app-rollback.tfplan`, SHA-256 `f98326b2320c4c766b3cb88d6f654e1df059ed35a246f003401bd5943dfd3db4`. [종료 후 plan](rollback-after-observation.json)
