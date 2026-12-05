# CP3 C · 앱 VM 송신 검증

코드 기준 `5792075`. 2026-12-05 17:02:31–17:02:46 KST. `terraform -chdir=terraform apply -input=false -no-color -lock-timeout=60s ../.build/cp3/cp3-c-app-deny.tfplan`으로 승인된 생성 1건을 적용했다. [plan과 해시](../20261205_cp3_B/C-summary.json) · [apply 완료](apply.json)

서울 a·b존의 e2-medium 앱 VM 각 1대에서 IAP로 실행했다. B와 동일한 외부 LB의 고정 IPv4·TLS 호스트·443 포트·익명 /api/auth/me에 새 TCP 연결을 각각 5회 시도했다. 영상 입력 없음. 시도 시각 17:03:20–17:04:16 KST. 재시도 없이 총 10회다. 사용한 명령은 아래 형식이며 IP·호스트는 마스킹했다.

```sh
curl --silent --noproxy '*' --connect-timeout 5 --max-time 10 --local-port <지정한_출발_포트> --resolve <호스트>:443:<외부_LB_IP> --output /dev/null --write-out '%{http_code} %{local_port}' https://<호스트>/api/auth/me
```

| 앱 VM | B 도달(HTTP 401) | C 시간 초과 | 같은 연결 DENIED | 이벤트에 C 규칙명·우선순위 확인 |
|---|---:|---:|---:|---:|
| skyd-app-2ct8 (a) | 5/5 | 5/5 | 5/5 | 0/5 |
| skyd-app-drkt (b) | 5/5 | 5/5 | 5/5 | 5/5 |

요청별 지정한 출발 포트(45000–45009), VM과 존, NIC의 사설 출발 주소, 실제 외부 LB 목적 주소, TCP·443, 시각을 원본 로그와 대조했다. 실패한 curl에서 출력한 local_port는 0이므로 실제 송신 포트는 로그에서 대조했다. 10개 이벤트 모두 해당 요청 시작과 종료 사이에 들어왔고 각 insertId가 다르다. b존 5건은 skyd-cp3-deny-app, EGRESS, 우선순위 1000까지 일치했다. a존 5건은 rule_details가 빈 객체여서 해당 이벤트만으로 개별 규칙을 특정할 수 없다. 로그 조회를 반복했으며 요청을 추가하지 않았다. [B 장부](../20261205_cp3_B/README.md) · [VM별 클라이언트 기록](guest.json) · [마스킹한 Cloud Logging 쿼리와 연결별 이벤트](denied.json)

- 앱 2/2대에서 Cloud SQL 사설 TCP 핸드셰이크와 로그인 후 JDBC 기반 클립 목록 조회 성공, 내부 AI LB /health HTTP 200.
- 앱 2/2대에서 역할별 4개 Google 호스트 DNS가 사설 VIP로 해석되고 TLS 성공. 메타데이터 토큰, Secret Manager 접근, Artifact Registry 인증과 고정 manifest 내용 해시가 모두 일치했다. Logging·Monitoring은 DNS·TLS까지 확인했다.
- 적용 후 앱·AI 각 2/2대 HEALTHY, 두 MIG 모두 stable. 외부 클라이언트의 별도 익명 조회 1회도 401이었고 앱 송신 10회 분모에서 제외했다. [LB·MIG 상태](health.json) · [재생성 후보와 잔존 VM](candidate.json)
