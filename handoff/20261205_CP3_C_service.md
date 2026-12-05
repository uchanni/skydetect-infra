# CP3 C 복귀 후 서비스 검증 및 D 승인 인계

기준 커밋 `3d185cc`. 12월 5일 18:18:36–18:19:04 KST, C 복귀 후 DB·LB·인증 클립 분석 확인 완료. 사설 Cloud SQL RUNNABLE, 로그인 후 JDBC 목록 조회 1/1회 성공(빈 배열), 앱·AI LB 각각 2/2대 HEALTHY 및 양쪽 MIG stable. 클립 A 1/1건은 22.837초, 결과 170/170프레임이었다. 목록 응답의 VM 식별 헤더가 없어 특정 앱으로 귀속하지 않았다. [원본·명령·측정 조건](../evidence/20261205_cp3_C_service/README.md)

D 저장 plan은 AI 태그에 적용하는 송신 거부 규칙 1개 생성, 변경·삭제 0개다. 규칙 우선순위 1000, 전체 IPv4 및 모든 프로토콜, 로그 메타데이터 포함. 기존 우선순위 800의 AI 대상 Google 서비스 허용 경로가 우선한다. VM 재생성은 이 plan에 포함되지 않는다. SHA-256 `71f761f7e87bca70dbd892a02cf13a3bee705aab3e28a816a14dcdd31c04ffa8`. 승인 대기. [plan 요약](../evidence/20261205_cp3_C_service/D-summary.json)

C 검토의 수치 정정 사항. 이전 재생성 구간에서 성공한 인증 조회는 120/120건, 응답 VM 귀속은 a존 119건·b존 1건이었다. b존이 외부 LB의 정상 대상에서 빠진 뒤에는 a존이 81/81건을 처리했다. 앱 LB의 연결 종료 대기는 300초로 확인했고, 재생성 지연 기여도는 미측정이다. [요청 원본](../evidence/20261205_cp3_C_recreate/observed-requests.jsonl) · [LB 설정](../evidence/20261205_cp3_C_service/draining.json)
