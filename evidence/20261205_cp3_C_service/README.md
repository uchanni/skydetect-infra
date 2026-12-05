# CP3 C 복귀 후 서비스 검증

2026-12-05 18:18:36–18:19:04 KST, 실행 커밋 `3d185cc`. C 앱 송신 거부를 해제한 B 구성에서 확인했다. 서울 a·b존 각각 앱 e2-medium 1대와 AI e2-standard-4 1대, 사설 Cloud SQL MySQL 8.4. 클립 A 입력 SHA-256 `300887c96863fe2f1da418fbdf010f3db66ce47a63e7827bfc489a05d83d1780`. 앞선 [복귀 시간 측정](../20261205_cp3_C_rollback/README.md)과 이번 검증의 요청 분모는 별도다.

| 확인 | 결과 | 증빙 |
|---|---|---|
| Cloud SQL 및 앱의 JDBC 읽기 | Terraform 사설 주소와 일치하는 인스턴스 RUNNABLE, 공개 IPv4 비활성. 기존 앱으로 로그인한 후 외부 HTTPS GET /api/clips가 1/1회 HTTP 200, clips 배열 길이 0을 반환했다. | [DB 조회](db.json) |
| 외부 앱 LB 및 내부 AI LB | 각 2/2대 HEALTHY. 역할별 두 존에 1대씩, 두 MIG 모두 목표 2, stable, 멤버 4/4대 RUNNING·작업 NONE. | [LB·MIG](health.json) |
| 인증 후 클립 A 분석 | 외부 LB의 /ai-minirocket 경로를 사용했다. 업로드·분석·결과 다운로드 각 1/1회 HTTP 200. 소요 시간 7.125초·14.964초·0.748초, 전체 22.837초. 다운로드 파일 2,330,009바이트, ffprobe 170/170프레임. | [작업별 시각·단계·ROI·출력 해시](clip.jsonl) |

최초 DB 검사에서는 클립 목록 응답에도 VM 식별 헤더가 있다고 가정해 검사가 실패했다. 재조회는 HTTP 상태와 배열 형식을 판정에 사용했고 VM을 특정할 수 없는 결과는 null로 기록했다. 목록 0건은 빈 목록을 읽었다는 의미다. AI 결과물은 다운로드 파일의 프레임 수와 해시로 검증했다. 이번 시험은 로그인부터 분석 결과를 받는 API 경로에 한정했다.

### 재현 명령

```sh
gcloud sql instances list --format='json(state,databaseVersion,region,ipAddresses,settings.ipConfiguration.ipv4Enabled)'
gcloud compute backend-services get-health skyd-app --global
gcloud compute backend-services get-health skyd-ai --region=asia-northeast3
# 각 MIG에 describe 및 list-instances 실행. 외부 HTTPS 로그인 후 GET /api/clips 응답 검사.
python3 tests/cp2_http.py load <새_JSONL_경로> --clip A --concurrency 1 --runs 1
```

### D 저장 plan

`.build/cp3/cp3-d-ai-deny.tfplan`. 기본 변수 파일에 `cp3_prepare_egress=true`, `cp3_deny_roles=["ai"]`를 지정해 plan을 생성했다. terraform show -json에서 모든 managed 변경을 대조했다. 생성 1·변경 0·삭제 0, 주소 `google_compute_firewall.cp3_deny["ai"]`, SHA-256 `71f761f7e87bca70dbd892a02cf13a3bee705aab3e28a816a14dcdd31c04ffa8`. 적용 승인 대기. [주소·동작·규칙 상세](D-summary.json)

검토 회신에서 제안한 `gcloud compute backend-services describe skyd-app --global` 조회 결과, 앱 LB 연결 종료 대기는 300초였다. 이 설정만으로 C 재생성 때 대기의 원인을 단정할 수 없다. [설정값](draining.json)
