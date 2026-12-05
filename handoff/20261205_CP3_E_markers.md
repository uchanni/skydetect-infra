# CP3 E · 복원 요청 전 인계

기준 `4d74e52`. 서울 skyd-db 주문형 백업 1/1 SUCCESSFUL, ID `1796463230668`, 91.165초. 사고 전 4/4개와 사고 후 대조 1/1개를 각각 커밋했다. 승인한 run의 4행 정확히 삭제했고 DELETE 커밋 성공 ACK는 18:37:16.557404 KST다. 삭제 직후 원본 0행, 대조 행 커밋 후 원본은 5번 한 행이었다. [각 연번의 DB 시각·커밋 전송·ACK와 증빙](../evidence/20261205_cp3_E_markers/README.md)

복원 목표 `2026-12-05T09:37:15.341938Z`가 API 구간 안에 들어왔다. 원본 `skyd-db`, 제안한 별도 복원본 `skyd-db-pitr-20261205-e1`, asia-northeast3, db-g1-small, ZONAL, 10 GiB, 사설 VPC skyd-vpc, 공개 IPv4 꺼짐. 조회 시 동명 대상 0대. clone 신청 전이며 승인 후 원본 장부와 복원본 HTTP 응답을 대조한다. 1–4번과 작성 시각 일치, 5번 부재 및 UUID 분리까지 확인해야 A5·RPO/RTO를 판정할 수 있다. [시각 범위](../evidence/20261205_cp3_E_markers/windows.jsonl) · [요청 사양](../evidence/20261205_cp3_E_markers/clone-proposal.json)
