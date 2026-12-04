# CP1 가동 비용 추정 · 2026-12-04

서울 리전, 앱과 AI 각각 1대, SQL 단일 존, 약정·크레딧 적용 전 기준이다. 예산 비교를 위한 가정 환율은 USD 1당 1,400원이며 실제 결제 환율은 달라질 수 있다.

| 항목 | 시간당 계산(USD) |
|---|---:|
| 앱 e2-medium + AI e2-standard-4 | 0.04298286 + 0.17193144 |
| VM 부팅 디스크 pd-balanced 30 GiB × 2 | 60 × 0.000178082 |
| SQL db-g1-small + SSD 10 GiB | 0.0455 + 10 × 0.00030274 |
| 글로벌 외부 및 리전 내부 전달 규칙 | 0.025 + 0.025 |
| Cloud NAT 2대, NAT 공인 IPv4 1개 가정 | 2 × 0.0014 + 0.005 |
| 합계 | **0.33192662** |

고정 항목 합계는 시간당 약 465원, 2시간 약 930원, 730시간 약 33.9만 원이다. 세금, 데이터 전송·처리, GCS와 레지스트리 저장량, SQL 백업, 로깅 및 기타 사용량 요금은 별도다. 측정이 끝나도 자원을 유지하면 계속 과금된다. 월 5만 원 예산 알림은 결제 중단 기능이 없다.

가격 출처는 [Compute Engine E2 서울 요금](https://cloud.google.com/products/compute/pricing/general-purpose), [디스크 요금](https://cloud.google.com/compute/disks-image-pricing), [Cloud SQL 요금](https://cloud.google.com/sql/pricing), [로드 밸런서 요금](https://cloud.google.com/load-balancing/pricing), [Cloud NAT 요금](https://cloud.google.com/nat/pricing)이다.
