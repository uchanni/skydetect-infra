# CP3 E · PITR 사전 조회와 승인 범위

실행 기준 `ba56058`. 2026-12-05 18:21:27–18:21:28 KST. 사용자가 D 생략을 선택해 C 복귀 상태에서 조회했다. 대상은 서울 리전의 원본 `skyd-db` 1대(MySQL 8.4 Enterprise, db-g1-small, RUNNABLE, 공개 IPv4 꺼짐). 영상 입력 없음. 아래 조회 5종만 실행했다.

| 조회 | 관측 |
|---|---|
| 백업 | STANDARD, 자동 백업 활성, 매일 03:00 KST 시작 창, 보존 개수 7 |
| MySQL PITR | 바이너리 로그 활성, Cloud Storage 보관, 트랜잭션 로그 보존 7일 |
| 현재 백업 | 자동 백업 1건 SUCCESSFUL, 주문형 0건. 자동 백업 종료 16:25:35.077 KST |
| 복원 가능 구간 | 당일 16:25:35.077–18:18:13.480894590 KST. 양 끝은 get-latest-recovery-time 응답값. 보존 설정과 현재 인스턴스의 실제 창은 별도로 확인했다. |
| 이름 충돌 | 기존 서비스 스키마 skydetect 1개. rehearsal 스키마, probe 및 cp3_marker_writer 계정은 각 0개 |

### 승인 요청

1. 원본 확인 후 인스턴스 전체 주문형 백업 1개를 생성한다. 설명은 `cp3-e-before-markers-20261205`. 기존 자동 백업이 성공했고 현재도 복원 가능 구간이 있으므로 주문형 백업의 목적은 재현 가능한 시험 전 기준점 확보다. 생성 작업 ID·백업 ID·시각·SUCCESSFUL을 확인한다. 완료 전에는 마커를 쓰지 않는다.
2. 원본에서 새 스키마 `rehearsal`과 테이블 `rehearsal.markers` 하나를 만든다. SQL 계정 `cp3_marker_writer`에는 해당 테이블 SELECT·INSERT·DELETE, `probe`에는 SELECT만 부여한다. 실행 직전에 이름 충돌을 재확인한다. 시험용 자격증명은 제출물에서 제외한다.
3. run ID `9fbd46ce13704202bebac1c878be47f8`에서 10초 간격으로 연번 1–4를 각 1회 커밋한다. DB UTC와 각 커밋의 성공 ACK를 DB 밖 장부에 남긴다. 마지막 ACK와 복원 목표 사이에 여유를 두고, 삭제 직전 DB UTC에서 1초를 뺀 시점을 복원 목표로 고정한다. 한 트랜잭션에서 이 run의 행을 잠그고 1–4번이 정확히 있는지 확인해 해당 4행만 삭제한다. 영향 행 수가 4일 때만 커밋하고, 불일치 시 롤백한다. 0행 확인 후 대조 마커 5번 1행을 커밋한다.
4. 이 단계의 쓰기 상한은 백업 1개, 시험용 스키마·테이블 각 1개, 제한 계정 2개, 합성 행 INSERT 5건·DELETE 4행이다. 서비스 스키마는 시험 쓰기 범위 밖이다. 별도 사설 인스턴스 생성과 삭제는 후속 승인 대상이다. 실제 목표 시각이 최신 복원 가능 구간에 들어오면 원본·복원본·시각을 담은 clone 요청안을 먼저 제시한다.

### 조회 재현

아래 명령은 동일한 과제 프로젝트를 명시해 실행했다. 원본 JSON은 설정과 건수 등 필요한 필드만 보관했다.

```sh
gcloud sql instances describe skyd-db
gcloud sql backups list --instance=skyd-db
gcloud sql instances get-latest-recovery-time skyd-db
gcloud sql databases list --instance=skyd-db
gcloud sql users list --instance=skyd-db
```

[설정·백업 목록·복원 구간·이름 확인 결과](read.json) · [정확한 쓰기 범위](scope.json) · [Google Cloud PITR 구간 조회](https://docs.cloud.google.com/sql/docs/mysql/backup-recovery/pitr)
