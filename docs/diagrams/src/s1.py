import sys; sys.path.insert(0, sys.path[0]); from common import *
W,H=1600,760
o=[HEAD.format(w=W,h=H)]
o.append(box(600,30,400,70,"장애: AI VM 한 대의 컨테이너가 멈춘다",["다른 존의 AI VM은 정상"],fill="#fbe9e7",stroke="#b3392f"))
o.append(text(135,160,"요청 경로 (트래픽용 헬스 체크)","lbl"))
o.append(text(1465,160,"복구 경로 (복구용 헬스 체크)","lbl","end"))
L=[("5초 간격 검사가 연속 2회 실패",[]),("내부 LB가 해당 VM을 요청 대상에서 뺀다",[]),("새 분석 요청은 남은 AI VM이 처리한다",["운영자는 같은 주소로 계속 제출"])]
R=[("10초 간격 검사가 연속 6회 실패",[]),("MIG가 같은 VM을 다시 시작한다",["목표 대수 2는 그대로"]),("기동 스크립트 실행",["컨테이너 기동, gcsfuse 마운트"]),("헬스 체크 통과, 정상 2대로 회복",[])]
def col(items,cx,y0,fill="#eef2fa"):
    ys=[]
    y=y0
    for t,ls in items:
        h=60 if not ls else 82
        o.append(box(cx-200,y,400,h,t,ls,fill=fill)); ys.append((y,h)); y+=h+40
    for (a,ha),(b,hb) in zip(ys,ys[1:]): o.append(line(cx,a+ha+2,cx,b-2))
    return ys
ly=col(L,330,175); ry=col(R,1270,175)
o.append(path("M700,100 L700,120 L480,120 L480,173"))
o.append(path("M900,100 L900,120 L1120,120 L1120,173"))
# in-flight
fy=ly[0][0]
o.append(box(640,190,320,82,"처리 중이던 요청은 실패",["운영자가 같은 클립을 다시 제출"],fill="#fbe9e7",stroke="#b3392f"))
o.append(path("M800,100 L800,188","bad"))
# 1-down period note
# timeline
ty=690
o.append(f'<path d="M80,{ty} L1520,{ty}" stroke="#1f2a44" stroke-width="2" marker-end="url(#a)"/>')
marks=[(140,"장애 주입"),(420,"첫 오류 응답"),(700,"LB의 비정상 판정"),(980,"새 요청 다시 성공"),(1300,"정상 2대 회복")]
for x,s in marks:
    o.append(f'<circle cx="{x}" cy="{ty}" r="6" fill="#1f2a44"/>'); o.append(text(x,ty+30,s,"e","middle"))
o.append(text(80,ty-22,"S1에서 초 단위로 기록하는 시각","lbl"))
o.append("</svg>"); open(sys.argv[1],"w").write("\n".join(o))
