# CP3 E · Cloud SQL PITR 복원 실측

2026-12-05 KST, 실행 기준 `0af5e94`. 원본 `skyd-db`에서 별도 복원본 `skyd-db-pitr-20261205-e1` 1대를 승인된 UTC `2026-12-05T09:37:15.341938Z`로 생성했다. 입력은 합성 마커 run `9fbd46ce13704202bebac1c878be47f8`이다. 영상 입력 없음. 서울 리전 asia-northeast3-c, MySQL 8.4 Enterprise db-g1-small, 10 GiB, 사설 VPC skyd-vpc, 공개 IPv4 꺼짐. 원본 1대·복원본 1대이며 기존 앱 VM을 경유했다.

| 측정 사건 | KST | 근거 |
|---|---|---|
| 사고 DELETE 커밋 ACK | 18:37:16.557404 | 원본 시험 장부 |
| clone HTTP 요청 시작 | 18:41:59.586338 | 호출 직전 UTC 및 단조 시계 |
| Cloud SQL 작업 접수 | 18:42:03.259497 | clone API 응답 1건 |
| 복원본 최초 RUNNABLE | 18:49:35.232377 | 5초 간격 instances.get |
| 최초 검증 성공 HTTP 200 | 18:49:37.017295 | 응답 본문 수신 및 원본 장부 대조 |

**RTO**. 요청→최초 RUNNABLE 455.641초, RUNNABLE→최초 정상 HTTP 응답 1.785초, 합계 457.426초. 측정 종점은 SELECT 전용 앱의 최초 올바른 응답이다. HTTP 시도는 1회였다. 사고 ACK부터 clone 요청까지의 승인·준비 대기 283.029초는 별도로 기록했다. 사고 ACK부터 최초 정상 응답까지는 740.460초다. 마커 SELECT를 실행한 mysql 클라이언트가 4행을 반환한 시각은 18:49:36.999525 KST다. [SQL 실행 시각](sql-reads.jsonl) 서비스 트래픽 전환은 이 시험 범위 밖이다.

**RPO**. 사고 전 마지막 성공 마커와 복원된 마지막 연속 마커는 모두 4번이다. 각각의 원본 커밋 ACK를 빼면 0.000초(마커 간격 10초)이며 A5 기준 300초 이하다. 사고 ACK와 원본 4번 ACK 차이는 3.420603초다. 원본에서 삭제한 4행은 4/4 일치, 사고 후 5번은 복원본에 0행이다.

| 마커 | 원본 작성 시각 KST | 복원본 작성 시각 KST |
|---:|---|---|
| 1 | 18:36:42.991241 | 18:36:42.991241 |
| 2 | 18:36:53.015098 | 18:36:53.015098 |
| 3 | 18:37:02.979287 | 18:37:02.979287 |
| 4 | 18:37:12.955803 | 18:37:12.955803 |

원본 UUID `c711d4ac-f07c-11f1-8b8f-42010aadc002`, 복원본 UUID `7e7440c9-f090-11f1-89d0-42010aadc004`. 원본 장부와 응답의 run ID, 행 순서·개수·마이크로초 시각, 5번 부재를 검사했다. 원본 DB와 다른 사설 주소·UUID를 확인했다. 복원본에 보관된 probe 계정은 해당 테이블 SELECT만 갖고 활성 역할은 NONE이었다. IAP/SSH를 경유해 복원본 CA 및 TLS 암호화를 검증했다.

### 재현과 한계

1. 원본 생성 시각·PITR 구간·복원본 이름 부재 확인 뒤 Cloud SQL Admin `POST /sql/v1beta4/projects/<project>/instances/skyd-db/clone` 1회. 바디는 [시각과 대상](guard.json)에 보관했다. 첫 사전 GET에서 API 버전 경로가 잘못돼 404를 받았고, clone 호출 전에 경로를 고쳤다.
2. `instances.get`을 5초마다 호출해 새 인스턴스를 읽었다. 최초 RUNNABLE은 API 응답을 수신한 시각이며 실제 상태 전이 시점에는 폴링 오차가 있다.
3. `gcloud compute ssh skyd-app-2ct8 --zone=asia-northeast3-a --tunnel-through-iap -- -N -L 127.0.0.1:<port>:<복원본 사설 주소>:3306`으로 복원본 전용 경로를 열었다. `python3 tests/pitr_probe.py`의 루프백 GET /markers 응답으로 조회했다. 로컬 mysql 실행 래퍼에서 probe 자격과 VERIFY_CA를 지정했다. 반환한 모든 행이 일치할 때만 정상 판정했다.
4. clone 작업 DONE 및 원본·복원본 RUNNABLE을 재조회했다. 삭제 후보는 `skyd-db-pitr-20261205-e1` 1대이며 생성 시각 18:42:00.390000 KST, 삭제 착수 상한 시각 19:26:59.586338 KST. 원본 `skyd-db`와 주문형 백업 `1796463230668`은 유지 대상이다. 삭제는 승인 대기다.

[원본 커밋 장부](../20261205_cp3_E_markers/ledger.jsonl) · [접수](operation.json) · [작업 완료](operation-complete.json) · [상태 표본](states.jsonl) · [HTTP 응답](probe.jsonl) · [TLS·UUID](connection.json) · [시간·행 비교](summary.json) · [삭제 후보 인벤토리](deletion-candidate.json)
