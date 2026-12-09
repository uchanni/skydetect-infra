import sys; sys.path.insert(0, sys.path[0]); from common import *
W,H=1600,670
o=[HEAD.format(w=W,h=H)]
RED=dict(fill="#fbe9e7",stroke="#b3392f"); OK=dict(fill="#e8f3ec",stroke="#2f7a4b")
def chain(cx,y0,items,w=420):
    y=y0; prev=None
    for t,ls,st in items:
        h=60 if not ls else 82
        o.append(box(cx-w/2,y,w,h,t,ls,**st))
        if prev is not None: o.append(line(cx,prev+2,cx,y-2))
        prev=y+h; y+=h+36
    return prev
def split(cx,top,left,right,w=200,gap=20):
    lx=cx-gap/2-w; rx=cx+gap/2
    hl=60 if not left[1] else 82; hr=60 if not right[1] else 82
    y=top+50
    o.append(path(f"M{cx},{top+2} L{cx},{top+22} L{lx+w/2},{top+22} L{lx+w/2},{y-2}"))
    o.append(path(f"M{cx},{top+2} L{cx},{top+22} L{rx+w/2},{top+22} L{rx+w/2},{y-2}","bad"))
    o.append(box(lx,y,w,hl,left[0],left[1],tcls="e",**OK)); o.append(box(rx,y,w,hr,right[0],right[1],tcls="e",**RED))
    return y+max(hl,hr)
cols=[(280,"① 익명 분석 요청 (SEC2)"),(800,"② 비밀값 커밋 (SEC4)"),(1320,"③ 허용하지 않은 외부 통신")]
for cx,t in cols: o.append(text(cx,48,t,"lbl","middle"))
b=chain(280,70,[("브라우저가 /ai 경로로 요청",[],{}),("앱 VM의 nginx가 세션 확인",["auth_request → Spring 세션 조회"],{})])
split(280,b,("로그인 세션 있음",["AI 서버로 전달"]),("세션 없음",["401로 거부"]))
b=chain(800,70,[("커밋 직전 훅이 gitleaks 검사",["스테이징된 변경만 검사"],{}),("푸시할 때 CI가 전체 이력 검사",["훅을 건너뛴 커밋도 잡는다"],{})])
b2=split(800,b,("탐지 0건",["커밋·푸시 진행"]),("탐지됨",["커밋 거절, CI 실패"]))
o.append(box(800-210,b2+36,420,82,"이미 푸시된 값이면",["발급처에서 폐기·재발급 → 이력 정리"],**RED))
o.append(line(800+110,b2+2,800+110,b2+34,"bad"))
b=chain(1320,70,[("VM에서 외부로 나가는 연결",[],{}),("허용 규칙 (우선순위 800)",["Google API, 레지스트리, DB, 내부 AI LB"],{})])
b3=split(1320,b,("허용 목록에 있음",["통과"]),("그 밖의 주소",["거부 규칙(1000)이 차단"]))
o.append(box(1320-210,b3+36,420,82,"거부 로그로 시도 확인",["VM, 시각, 출발 포트를 요청과 대조"]))
o.append(line(1320+110,b3+2,1320+110,b3+34,"bad"))
y=b3+36+82+36
o.append(box(1320-210,y,420,104,"부작용: 새 VM의 패키지 설치도 막힌다",["자동 복구로 만든 VM이 서비스를 못 띄움","그래서 차단 규칙은 기본값에서 끔 (6.2절)"],**RED))
o.append(line(1320,b3+36+84,1320,y-2,"bad"))
o.append("</svg>"); open(sys.argv[1],"w").write("\n".join(o))
