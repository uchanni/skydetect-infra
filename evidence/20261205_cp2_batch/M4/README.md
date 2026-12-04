# M4 정적 CDN 캐시

20건 전송, 로그 20행, 고유 요청 20건, 적중 19건. P1과 동일한 외부 HTTPS에서 같은 버전의 JS 번들을 GET했다. 전용 User-Agent별 클라이언트 응답과 LB 로그를 대조하고 parentInsertId가 있는 CDN 내부 요청을 제외했다.

[클라이언트·기간](client.json) · [로그별 cacheHit](logs.json)
