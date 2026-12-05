# CP3 E · PITR 복원본 삭제 검증

2026-12-05, 실행 기준 커밋 `45c5218` (main). 서울 asia-northeast3-c의 MySQL 8.4 복원본 `skyd-db-pitr-20261205-e1` 1대(db-g1-small, 10 GiB)를 삭제했다. 대상 생성 시각 18:42:00.390 KST와 이름·존을 [이전 승인 후보](../20261205_cp3_E_clone/deletion-candidate.json)에 대조했다. 입력 클립 없음.

| 확인 항목 | 결과 |
|---|---|
| 삭제 요청 | 19:32:47.975 KST, 수동 요청 1회, 응답 targetId skyd-db-pitr-20261205-e1 |
| 삭제 완료 | Cloud SQL 작업 ID `7e1e3f72-f0fc-4824-9de6-dd9800000042`, 19:34:37.660 KST에 DONE, 오류 0건. 요청부터 작업 종료까지 109.685초 |
| 대상 부재 | 19:34:44.120 KST, 대상 GET HTTP 404 및 활성 인스턴스 목록 동일 이름 0건 |
| 원본 | 19:34:45.163 KST 확인 완료. `skyd-db` RUNNABLE, 생성 시각 16:21:13.561 KST로 삭제 전과 일치 |
| 원본 주문형 백업 | 원본 인스턴스에서 ID `1796463230668` 단건 조회. ON_DEMAND, SUCCESSFUL, 삭제 전후 동일 ID·종료 시각 |

복원본 삭제 착수 상한 19:26:59.586 KST를 348.389초 초과했다. 삭제 전 원본 및 백업은 조회로만 확인했다. E 단계 판정은 복원본 활성 자원 부재와 지정 원본·백업의 보존 상태까지다.

### 실행 명령

```sh
gcloud sql instances describe skyd-db-pitr-20261205-e1
gcloud sql instances delete skyd-db-pitr-20261205-e1 --async --quiet
gcloud sql operations describe 7e1e3f72-f0fc-4824-9de6-dd9800000042
# SQL Admin API GET /sql/v1beta4/projects/<project>/instances/skyd-db-pitr-20261205-e1
gcloud sql instances list
gcloud sql instances describe skyd-db
gcloud sql backups describe 1796463230668 --instance=skyd-db
```

[삭제 전 식별](before.json) · [요청 시각](request.json) · [접수](receipt.json) · [작업 상태 표본](operation-timeline.jsonl) · [작업 완료](operation.json) · [삭제 후 원본·백업·복원본 조회](after.json)
