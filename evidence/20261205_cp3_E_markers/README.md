# CP3 E · 주문형 백업과 마커 모의 사고

2026-12-05, 기준 커밋 `4d74e52`. 원본 `skyd-db` (MySQL 8.4, asia-northeast3, db-g1-small, ZONAL, 10 GiB, 사설 VPC skyd-vpc, 공개 IPv4 꺼짐). 입력 영상 없음. 승인한 백업 1건과 단일 run `9fbd46ce13704202bebac1c878be47f8`만 사용했다. 아래 표는 KST, JSON 장부는 UTC다.

### 백업

원본 생성 시각과 리전, 동일 설명의 선행 백업 부재, 바이너리 로그 활성 여부를 확인한 뒤 요청 1회. 작업 ID `44040e6b-5dac-4247-ab57-047a00000042` DONE, 주문형 백업 ID `1796463230668` SUCCESSFUL. Cloud SQL 시작 18:33:50.674000, 종료 18:35:21.839000, 91.165초. 백업 성공 확인 뒤에만 시험 스키마를 만들었다. [작업 요청](operation.json) · [백업 완료](backup.json)

### 원본 마커 장부

| 연번 | INSERT의 DB UTC를 KST로 표시 | COMMIT 전송 직전 | COMMIT 성공 ACK |
|---:|---|---|---|
| 1 | 18:36:42.991241 | 18:36:43.125417 | 18:36:43.201141 |
| 2 | 18:36:53.015098 | 18:36:53.102676 | 18:36:53.182604 |
| 3 | 18:37:02.979287 | 18:37:03.073989 | 18:37:03.153427 |
| 4 | 18:37:12.955803 | 18:37:13.051014 | 18:37:13.136801 |
| 5 | 18:37:16.763558 | 18:37:16.851683 | 18:37:17.006620 |

1–4번은 사고 전, 5번은 사고 후 대조 행이다. 커밋 전송·ACK는 클라이언트 UTC 시계를 썼고 INSERT 및 삭제 직전 시각은 DB의 UTC_TIMESTAMP(6)로 측정했다. ACK는 클라이언트에서 성공이 관측된 시각이다. 실행 중 재시도한 쓰기는 없다.

- 원본에 시험 전용 rehearsal.markers 1개와 writer·reader 계정 각 1개를 생성했다. 두 계정의 활성 역할 NONE 및 테이블별 권한을 확인했다. 기존 a존 앱 VM의 IAP/SSH 터널을 통해 원본의 사설 주소로 연결했고 Cloud SQL CA 검증·TLS를 사용했다. 처음 PyMySQL 클라이언트는 인증서의 Authority Key Identifier가 없다는 오류로 SQL 실행 전에 종료됐다. 전용 CA 검증을 유지하는 TLS 컨텍스트로 연결한 뒤 시험을 시작했다.
- 같은 트랜잭션에서 현재 run의 1–4번을 SELECT FOR UPDATE로 확인했다. DB 삭제 직전 18:37:16.341938. run_id 및 1–4번 조건으로 DELETE 영향 **4행**, 커밋 전송 18:37:16.480411, 성공 ACK 18:37:16.557404. 별도 SELECT 전용 세션에서 삭제 직후 0행, 5번 커밋 후 정확히 1행(연번 5)을 확인했다.
- [생성·권한 확인 및 각 쓰기 원본 장부](ledger.jsonl). 시험 테이블 정의는 BINARY(16) run_id, INT seq, DATETIME(6) written, 복합 기본 키 (run_id, seq), InnoDB다.

### PITR 대상 확인과 승인 대기

복원 목표는 삭제 직전 DB 시각 −1초인 **2026-12-05T09:37:15.341938Z**, KST 18:37:15.341938. 마지막 사고 전 ACK보다 뒤이며 DELETE 이전이다. 18:39:57.537647 조회에서 최초로 목표가 API 구간 [2026-12-05T07:25:35.077Z, 2026-12-05T09:39:43.534609109Z]에 들어왔다. 도중 API 응답 한 건에서 최신 시각 필드가 없어 첫 조회기가 중단됐다. 이 응답은 원본 장부에 저장되지 않았다. 목표는 그대로 유지하고 누락 응답을 구분해 재조회했다. 실제 clone과 복원 결과 검증은 별도다. [시각별 PITR 조회](windows.jsonl)

원본 `skyd-db` → 신규 `skyd-db-pitr-20261205-e1` 1대, 같은 프로젝트와 원본 설정을 사용한다. 조회 시 동명 인스턴스 0대. 원본 앱 연결을 유지한다. 별도 승인 후 복원본에서 연번 1–4와 각 written 값 일치, 5번 부재, 원본과 다른 UUID, HTTP 최초 정상 응답을 검증할 예정이다. clone 요청부터 삭제 착수까지 45분 상한. 이번 실행에서 clone 호출 0회, RPO·RTO 미측정. [승인할 사양](clone-proposal.json)

### 실행 명령 요약

```sh
gcloud sql backups create --instance=skyd-db --description=cp3-e-before-markers-20261205 --async
gcloud sql operations describe <operation-id>
gcloud sql backups list --instance=skyd-db
gcloud sql instances get-latest-recovery-time skyd-db
gcloud sql instances list
```

INSERT와 DELETE는 PyMySQL 트랜잭션으로 실행했다. 마커별 INSERT 후 COMMIT, 성공 ACK 직후 외부 장부를 디스크에 동기화했다. DELETE 전 연번 불일치 또는 영향 행 수가 4가 아니면 ROLLBACK하도록 했다. 시험 조건과 쓰기 상한은 [승인 범위](../20261205_cp3_E_preflight/scope.json)에 있다.
