from xml.sax.saxutils import escape as E
HEAD='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Apple SD Gothic Neo, Noto Sans KR, sans-serif">
<defs>
<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#1f2a44"/></marker>
<marker id="g" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7a8599"/></marker>
<marker id="r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#b3392f"/></marker>
<style>
.t{{font-size:17px;fill:#1f2a44;font-weight:700}} .s{{font-size:14px;fill:#3b4560}} .e{{font-size:13.5px;fill:#1f2a44}}
.eg{{font-size:13px;fill:#5d6779}} .lbl{{font-size:15px;fill:#3b4f7a;font-weight:700}} .num{{font-size:16px;fill:#ffffff;font-weight:700}}
.er{{font-size:13.5px;fill:#b3392f}}
.main{{stroke:#1f2a44;stroke-width:1.8;fill:none;marker-end:url(#a)}}
.ret{{stroke:#7a8599;stroke-width:1.4;fill:none;stroke-dasharray:6 4;marker-end:url(#g)}}
.bad{{stroke:#b3392f;stroke-width:1.8;fill:none;marker-end:url(#r)}}
</style></defs>
<rect width="{w}" height="{h}" fill="#ffffff"/>
'''
def box(x,y,w,h,title,lines=(),fill="#eef2fa",stroke="#3b4f7a",dash=False,tcls="t"):
    d=' stroke-dasharray="6 4"' if dash else ''
    out=[f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{d}/>']
    cx=x+w/2; ty=y+28
    if title: out.append(f'<text class="{tcls}" x="{cx}" y="{ty}" text-anchor="middle">{E(title)}</text>'); ty+=24
    for l in lines: out.append(f'<text class="s" x="{cx}" y="{ty}" text-anchor="middle">{E(l)}</text>'); ty+=21
    return "\n".join(out)
def text(x,y,s,cls="e",anchor="start"): return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{E(s)}</text>'
def line(x1,y1,x2,y2,cls="main"): return f'<path class="{cls}" d="M{x1},{y1} L{x2},{y2}"/>'
def path(d,cls="main"): return f'<path class="{cls}" d="{d}"/>'
def badge(x,y,n,fill="#1f2a44"): return f'<circle cx="{x}" cy="{y}" r="13" fill="{fill}"/><text class="num" x="{x}" y="{y+5.5}" text-anchor="middle">{n}</text>'
