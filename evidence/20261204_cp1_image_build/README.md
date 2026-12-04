# CP1 로컬 이미지 빌드 검증

과제 저장소의 첫 커밋 전 실행했다. 빌드 입력 커밋과 스크립트 해시, Docker 출력에서 읽은 이미지 ID는 [images.json](images.json)에 기록했다.

- 실행 환경은 Mac의 Docker Desktop이며 두 이미지의 대상은 `linux/amd64`다. GCP VM과 입력 영상은 사용하지 않았다.
- 로컬 빌드 명령은 `scripts/build_images.sh`다. 세션 JDBC 패치 적용 전의 팀 소스를 사용했다.
- 결과 확인 시각은 2026-12-04T18:57:24+09:00부터 2026-12-04T18:57:29+09:00까지다. 분모는 이미지 2종이며 빌드와 플랫폼·리비전 확인 모두 2/2 성공했다.
- 백엔드 컨테이너의 실행 JAR을 읽었고 AI 컨테이너의 모델 SHA-256을 고정 커밋의 파일과 대조했다.
- 레지스트리 업로드와 외부 LB를 거치는 서비스 시험은 후속 단계다.

## 확인 명령

```sh
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' skydetect-local/backend:3be7836
docker run --rm --pull=never --network=none --platform linux/amd64 --entrypoint sha256sum skydetect-local/backend:3be7836 /app/app.jar
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' skydetect-local/ai-multirocket:11eb0e7
docker run --rm --pull=never --network=none --platform linux/amd64 --entrypoint sha256sum skydetect-local/ai-multirocket:11eb0e7 /app/models/multirocket_stack_classifier.joblib
```
