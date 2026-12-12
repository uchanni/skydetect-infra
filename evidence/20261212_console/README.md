# GCP 콘솔 캡처

GCP 콘솔에서 12월 4~5일 측정 기간의 로그와 측정항목, 12월 결제 기록을 조회해 캡처했다. 시각은 모두 KST이다.

화면 오른쪽 위의 계정 사진, 감사 로그의 계정 이메일, 서비스 계정 이름에 포함된 프로젝트 번호는 회색 상자로 가렸다. 프로젝트 ID와 결제 계정 ID는 화면에 나오지 않게 찍었다.

| 파일 | 콘솔 화면 | 조회 범위 | 보고서 |
|---|---|---|---|
| `docs/figures/console_m2_cpu.png` | 측정항목 탐색기, VM Instance - CPU utilization, `instance_name` 이 `skyd-ai` 로 시작, 1분 평균 | 12/5 02:26–02:46 | 부록 그림 B-1 |
| `docs/figures/console_s1_repair.png` | 로그 탐색기 | 12/5 02:40–03:45 | 부록 그림 B-2 |
| `docs/figures/console_s4_denied.png` | 로그 탐색기 | 12/5 17:02:30–17:05:30 | 부록 그림 B-3 |
| `docs/figures/console_s4_recreate.png` | 로그 탐색기 | 12/5 17:40–18:20 | 부록 그림 B-4 |
| `docs/figures/console_billing.png` | 결제 보고서, 서비스별, 이번 달 | 12/1–12/12 | 부록 그림 B-5 |

로그 탐색기에서 쓴 쿼리는 다음과 같다.

```text
# 그림 B-2: S1 자동 복구
protoPayload.methodName="compute.instances.repair.recreateInstance"

# 그림 B-3: S4 외부 통신 거부 (출발 포트 45000–45009는 시험에서 지정한 값)
log_id("compute.googleapis.com/firewall") AND jsonPayload.disposition="DENIED"
AND jsonPayload.connection.dest_port=443
AND jsonPayload.connection.src_port>=45000 AND jsonPayload.connection.src_port<=45009

# 그림 B-4: S4 재생성
(log_id("cloudaudit.googleapis.com/activity") OR log_id("cloudaudit.googleapis.com/system_event"))
AND protoPayload.serviceName="compute.googleapis.com"
AND (protoPayload.resourceName=~"/(instances/skyd-app-drkt|instanceGroupManagers/skyd-app)$"
     OR protoPayload.metadata.instance_group_manager_name="skyd-app")
```

조회 결과는 측정 당시 저장한 기록과 일치했다.

- 그림 B-2의 자동 복구 3건(02:50:19, 03:15:37, 03:37:15)은 S1 개선 후 1~3회의 장애 주입 시각(02:49:17, 03:14:30, 03:36:14, `20261205_cp2_batch/S1-after-*/timeline.json`)보다 각각 62초, 67초, 61초 뒤였다.
- 그림 B-3의 결과는 10건으로, `20261205_cp3_C_egress/denied.json` 의 확인 건수 10건과 같았다.
- 그림 B-4의 17:44 재생성 요청과 18:04:35 자동 재생성은 `20261205_cp3_C_recreate/observed-audit.json` 및 보고서 표 23과 같았다.
- 그림 B-5의 서비스별 사용 요금 합계는 8,075원이며, 전액 무료 체험 크레딧으로 상계되어 청구액은 0원이었다.
