# CP2 배포 전 검증 · 2026-12-04

실행 코드 `28e2bc2`. 팀 캡스톤 촬영 원본의 경로·해시·프레임·ROI는 [clips.json](clips.json)에 기록했다. 측정 시각은 한국 표준시다.

| 목적 | 시작–종료 | 조건과 분모 | 결과와 증빙 |
|---|---|---|---|
| 실제 업로드 후 ROI 좌표계 확인 | 21:12:21–21:12:47 | Docker Desktop, linux/amd64 MultiRocket 1개, A·B 각 1건 | 2/2 업로드 완료. 3840×2160 → 1920×1080, 프레임 수 170·351 유지. [업로드 메타데이터](local-upload.json) |
| 양방향 결과 검증 스크립트 시험 | 21:19:13–21:19:29 | 같은 호스트의 AI 컨테이너 2개, 임시 Docker 볼륨 2개 공유, A 각 방향 1건 | 2/2. 각 방향에서 생성한 파일과 반대 컨테이너에서 받은 파일이 2,330,057바이트, 170프레임, 동일 SHA-256. [요청별 원본](local-cross-read.jsonl) |
| 게이트웨이 변경 회귀 검사 | 21:20:02–21:20:26 | 로컬 nginx, MySQL, Spring, AI 각 1개 | 18/18. 로그인 세션 조회 응답에 VM 식별 헤더가 있고 익명 401에는 없다. 두 응답 모두 no-store. [검사별 결과](local-gateway.json) |
| 최초 실환경 plan | 21:13:25–21:13:28 | 서울 a·b에 앱·AI 각 2대 목표, SQL 단일 존, GCS FUSE | 생성 63, 변경 0, 삭제 0. [자원·변수·digest·plan 해시](plan-summary.json) |

로컬 교차 읽기에서 사용한 저장소는 Docker 볼륨이다. 존 간 공유와 GCS FUSE의 일관성은 배포 뒤 F2에서 확인한다. 로컬 시간은 GCP 부하 시험 표본에 넣지 않는다. 원본 영상, 다운로드 영상, 브라우저 캡처, 비공개 경로가 담긴 전체 plan은 Git에 포함하지 않는다.

## 재현 명령

- 원본 확인은 `shasum -a 256 <MOV>`와 `ffprobe -v error -select_streams v:0 -show_entries stream=width,height,codec_name,avg_frame_rate,nb_frames,duration -of json <MOV>`를 쓴다.
- 로컬 업로드는 고정 AI 이미지의 `POST /api/videos/upload`에 각 MOV를 multipart의 `file`로 한 번씩 보낸다. 응답 metadata의 해상도로 원본 ROI를 환산한다.
- 교차 읽기는 고정 AI 이미지 두 개를 서로 다른 루프백 포트로 실행하고, 각 컨테이너의 `/app/storage`와 `/app/artifacts`를 동일한 두 임시 볼륨에 연결한다. `python tests/cp2_http.py cross-read <새 JSONL> --ports <첫 포트> <둘째 포트>`를 실행한 뒤 컨테이너와 임시 볼륨을 정리한다.
- 게이트웨이는 `python tests/gateway.py`. Terraform은 `terraform -chdir=terraform fmt -check -recursive`, `terraform -chdir=terraform validate`, `tflint --chdir=terraform --recursive` 통과. AI 기동 템플릿은 shared=true/false로 각각 렌더링하여 `bash -n` 통과. 브라우저와 HTTP 시험 코드의 Ruff 검사 통과.
- 최초 plan은 기존 bootstrap과 CP1 digest를 사용해 `terraform -chdir=terraform plan -input=false -lock=false '-var=group_sizes={app=2,ai=2}' '-var=autoheal={app=true,ai=true}' -out=cp2-functional.tfplan`으로 저장했다. project_id와 image_digests는 해당 프로젝트와 고정 digest를 환경 변수로 제공한다.

## GCP 실행 순서

1. 승인된 plan과 해시 대조 → apply → 과제용 정적 프론트 배포 → 외부 HTTPS, MIG 멤버 및 존, 양쪽 LB의 정상 백엔드 확인. AI·SQL·영상 버킷은 비공개 경로를 쓴다.
2. F1은 `python tests/cp2_http.py session <새 JSONL>`. 동일 로그인으로 10건 이상 전부 성공하고, 응답의 두 앱 이름을 MIG 멤버 목록과 대조한다. 한 VM에만 도달하면 미통과다.
3. F2는 서로 다른 존의 정상 AI 멤버 이름을 먼저 기록한다. 각 멤버에 `gcloud compute ssh <멤버> --zone=<존> --tunnel-through-iap -- -N -o ExitOnForwardFailure=yes -L 127.0.0.1:<포트>:127.0.0.1:8000`으로 접속하고 교차 읽기 명령을 실행한다. 어느 방향이든 실패하면 부하 시험을 중단한다.
4. F3은 `python tests/cp1_browser.py "$HOME/Desktop/테스트 영상/드론1.MOV" .build/cp2/f3 --cp2-clip A --runs 1`. HTTP 1건과 요청 설정, overlay 해시·크기·프레임을 비교한다. 원본 캡처 대신 비식별 수치를 인계한다.
5. 별도 plan으로 앱 2대·AI 1대, AI 자동 복구 꺼짐을 확인하고 승인 후 전환한다. F4는 `python tests/cp2_http.py load <새 JSONL> --clip B --runs 3`. 3/3 모두 351프레임인지 확인한다.
6. M1/M2는 위 HTTP 명령에 `--clip A --runs 20 --concurrency 1`을 사용하고 동시성 2·4와 AI 대수별로 반복한다. 완료 20건 기준에 못 미치면 실패와 모든 시도를 보존한다. M1과 동일 조건인 M2 셀은 표본을 재사용한다. 동시성 8은 요청서 2.5절을 따른다. 각 구간의 시각·VM 식별자로 Monitoring의 `compute.googleapis.com/instance/cpu/utilization`을 함께 수집한다.
7. M3는 AI 1대에서 GCS FUSE와 로컬 디스크 각각 순차 10건 이상. 저장 방식 전환도 별도 plan을 승인받고 MIG 교체 완료 후 시작한다. M4는 정적 객체의 HTTPS 요청에 고유 User-Agent를 붙이고 같은 시간대 LB 로그에서 적중 건수 / 전체 요청 수 및 실제 수집된 로그 수를 기록한다.
8. S1은 요청서 2.4절의 부하와 장애 주입 시각, 진행 중 요청, 헬스 판정 및 정상 대수 복귀를 기록한다. 각 구성에서 충분히 안정화한 뒤 주입한다. 실험 도중 4시간 초과가 예상되면 남은 항목을 먼저 알린다. 정리 plan은 별도 승인 후 적용한다.
