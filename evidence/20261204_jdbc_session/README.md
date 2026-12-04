# Spring Session JDBC 로컬 교차 인증 시험

2026-12-04 19:00:52~19:01:20 KST에 로컬 Docker에서 시험하였다. 동일한 linux/amd64 백엔드 컨테이너 A·B를 서로 다른 루프백 포트에 연결하고 MySQL 8.4.13 인스턴스 하나를 공유했다. A 기동 후 B를 기동했다. 이 시험은 세션 접근 경로를 직접 지정하기 위해 로드 밸런서를 거치지 않는다. 테스트 영상은 사용하지 않았다.

## 입력과 재현

- 팀 백엔드 커밋 `3be783658820bebdfb43fbd1e5908d8dbf22f96b`. 과제 저장소는 시험 시점에 첫 커밋 전이다.
- 패치 `app/patches/skydetect-backend/0001-session-jdbc.patch`의 SHA-256은 `fecbe6e45428afae4fe6205c020bf8a44fb1757abb4de3f21a408b019795e339`이다.
- [결과 JSON](result.json)에 확인 시각, 이미지 ID, DB 버전, 각 검사의 기대값과 실측값을 기록했다.
- 저장소 루트에서 실행한 명령은 다음과 같다.

```sh
scripts/build_images.sh
docker pull mysql:8.4
python3 tests/session_jdbc.py > evidence/20261204_jdbc_session/result.json
```

## 결과

시나리오 1회, 확인 항목 9/9 통과. A에서 로그인한 후 DB에 인증 컨텍스트 1건이 저장됐다. B에 A의 JSESSIONID만 보냈을 때 같은 시험 계정과 역할을 반환했다. B에서 로그아웃한 뒤 A에 기존 쿠키를 다시 보내자 401을 반환했다. 시크릿·쿠키 값은 기록하지 않았다. 일회용 컨테이너와 DB 볼륨은 시험 후 정리했다.

클라우드의 두 존 배치와 TLS·로드 밸런서를 거치는 세션 검증은 CP2에서 별도로 수행한다.
