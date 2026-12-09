import sys; sys.path.insert(0, sys.path[0]); from common import *
W,H=1600,1010
X={"b":150,"lb":420,"app":700,"sql":960,"ai":1220,"gcs":1470}
o=[HEAD.format(w=W,h=H)]
heads=[("b","운영자 브라우저",[]),("lb","외부 HTTPS LB",["CDN"]),("app","앱 VM",["nginx · Spring"]),("sql","Cloud SQL",["사용자 · 세션"]),("ai","AI VM",["내부 LB 경유"]),("gcs","GCS ai 버킷",["gcsfuse"])]
for k,t,l in heads:
    o.append(box(X[k]-105,25,210,70 if l else 55,t,l))
    o.append(f'<path d="M{X[k]},{95 if l else 80} L{X[k]},{H-20}" stroke="#b9c2d3" stroke-width="1.2" stroke-dasharray="4 4"/>')
def arr(a,b,y,label,cls="main",above=True):
    o.append(line(X[a]+(6 if X[b]>X[a] else -6),y,X[b]+(-6 if X[b]>X[a] else 6),y,cls))
    mx=(X[a]+X[b])/2; o.append(text(mx,y-8,label,"e" if cls!="ret" else "eg","middle"))
def step(n,y,title):
    o.append(f'<rect x="20" y="{y-22}" width="1560" height="1" fill="#dfe4ee"/>')
    o.append(badge(40,y,n)); o.append(text(62,y+5,title,"lbl"))
def note(k,y,s,w=200,h=30,fill="#fff7e0",stroke="#d4b25a"):
    o.append(f'<rect x="{X[k]-w/2}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}"/>'); o.append(text(X[k],y+20,s,"e","middle"))
# 1
step("1",130,"화면 열기")
arr("b","lb",165,"GET /")
arr("lb","b",195,"정적 파일 (CDN 캐시)","ret")
# 2
step("2",250,"로그인")
arr("b","lb",285,"POST /api/auth/login"); arr("lb","app",285,"")
arr("app","sql",310,"사용자 확인, 세션 저장")
arr("app","b",340,"세션 쿠키 (Secure, HttpOnly)","ret")
# 3
step("3",395,"영상 업로드")
arr("b","lb",430,"POST /ai-minirocket/api/videos/upload"); arr("lb","app",430,"")
arr("app","sql",455,"세션 확인")
arr("app","ai",482,"로그인한 요청만 전달")
arr("ai","gcs",507,"원본과 1080p 변환본 저장")
arr("ai","b",537,"영상 ID, 해상도","ret")
# 4
step("4",592,"ROI 지정과 분석")
arr("b","lb",627,"POST …/api/tracks/manual (ROI)"); arr("lb","app",627,"")
arr("app","sql",652,"세션 확인")
arr("app","ai",679,"")
arr("ai","gcs",704,"클립 읽기")
note("ai",716,"추적 · 판정 (동기, 수십 초)",230)
arr("ai","gcs",772,"결과 영상 쓰기")
arr("ai","b",802,"판정, 점수, 결과 경로","ret")
# 5
step("5",857,"결과 다운로드")
arr("b","lb",892,"GET …/api/files"); arr("lb","app",892,""); arr("app","ai",892,"세션 확인 후 전달")
arr("ai","gcs",917,"결과 읽기 (업로드와 다른 VM이어도 같다)")
arr("ai","b",947,"결과 영상 (no-store, CDN 미사용)","ret")
o.append("</svg>"); open(sys.argv[1],"w").write("\n".join(o))
