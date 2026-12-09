import sys; sys.path.insert(0, sys.path[0]); from common import *
W,H=1600,480
o=[HEAD.format(w=W,h=H)]
bw,gap,x0,y0,bh=232,22,30,100,235
steps=[("1","bootstrap (처음 1회)",["terraform apply","API 활성화","상태 버킷","Artifact Registry","월 예산 알림"],"pc"),
("2","이미지 빌드",["sources.lock의 커밋 고정","원본 저장소 받기, 패치 적용","linux/amd64로 빌드","레지스트리에 올리기","로컬과 원격 digest 대조"],"pc"),
("3","인프라 배포",["terraform plan","변경 내용 검토와 승인","digest를 변수로 apply","LB · MIG · SQL · 버킷 생성"],"pc"),
("4","VM 기동",["Docker 설치","digest로 이미지 받기","앱: 비밀번호 읽기","AI: 버킷 gcsfuse 마운트","컨테이너 실행"],"gcp"),
("5","프론트 배포",["커밋 고정, 패치 적용","npm 빌드","허용 목록과 파일 대조","web 버킷에 올리기","assets 1년, index 매번 확인"],"pc"),
("6","확인",["인증서 ACTIVE","LB 백엔드 정상 대수","브라우저 E2E","증빙 기록"],"pc")]
o.append(f'<rect x="{x0}" y="37" width="18" height="18" rx="3" fill="#eef2fa" stroke="#3b4f7a"/>'); o.append(text(x0+26,51,"본인 PC에서 실행","lbl"))
o.append(f'<rect x="{x0+180}" y="37" width="18" height="18" rx="3" fill="#e6f3ea" stroke="#3f7a52"/>'); o.append(text(x0+206,51,"GCP에서 자동 실행","lbl"))
for i,(n,t,ls,who) in enumerate(steps):
    x=x0+i*(bw+gap)
    fill,stroke=("#eef2fa","#3b4f7a") if who=="pc" else ("#e6f3ea","#3f7a52")
    o.append(f'<rect x="{x}" y="{y0}" width="{bw}" height="{bh}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
    o.append(badge(x+26,y0+30,n)); o.append(text(x+46,y0+36,t,"t"))
    for j,l in enumerate(ls): o.append(text(x+18,y0+78+j*32,"· "+l,"s"))
    if i<5: o.append(line(x+bw+2,y0+bh/2,x+bw+gap-2,y0+bh/2))
# inputs
iy=385
ins=[(1,"terraform/bootstrap"),(2,"app/sources.lock, app/patches"),(3,"terraform.tfvars (저장소 밖), 이미지 digest"),(5,"프론트 커밋 SHA, 허용 목록")]
for idx,s in ins:
    x=x0+(idx-1)*(bw+gap)+bw/2
    o.append(line(x,iy-6,x,y0+bh+4))
    o.append(f'<rect x="{x-bw/2}" y="{iy}" width="{bw}" height="34" rx="6" fill="#ffffff" stroke="#9aa6bd" stroke-dasharray="5 3"/>')
    o.append(text(x,iy+22,s,"eg","middle"))
o.append(text(x0,460,"정리: terraform destroy로 본 스택만 지운다. bootstrap(상태 버킷, 레지스트리, 예산)은 남긴다.","e"))
o.append("</svg>"); open(sys.argv[1],"w").write("\n".join(o))
