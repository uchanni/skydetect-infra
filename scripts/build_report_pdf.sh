#!/usr/bin/env bash
# docs/REPORT.md를 표지와 목차가 있는 docs/REPORT.pdf로 만든다.
# 필요한 것: pandoc, Google Chrome, 나눔고딕 글꼴.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
docs="$root/docs"
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
work=$(mktemp -d "${TMPDIR:-/tmp}/skydetect-report.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT

# 제목과 작성자 줄(1~3행)은 표지로 옮기므로 본문에서 뺀다.
tail -n +4 "$docs/REPORT.md" > "$work/body.md"

cat > "$work/template.html" <<'TEMPLATE'
<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<base href="DOCS_URL/">
<style>
@page { size: A4; margin: 20mm 19mm 18mm 19mm;
  @bottom-center { content: counter(page); font-family: "NanumGothic"; font-size: 9pt; } }
@page cover { @bottom-center { content: none; } }
html { font-family: "NanumGothic", "Nanum Gothic", sans-serif; font-size: 9.4pt; color: #111; }
body { margin: 0; line-height: 1.58; word-break: keep-all; overflow-wrap: break-word; }
.cover { page: cover; height: 250mm; display: flex; flex-direction: column; justify-content: center; text-align: center; break-after: page; }
.cover h1 { font-size: 22pt; line-height: 1.45; margin: 0 0 22mm; font-weight: 800; }
.cover p { margin: 0 0 4.2mm; font-size: 11pt; text-indent: 0; text-align: center; }
.cover b { font-weight: 700; }
nav#TOC { break-after: page; }
nav#TOC::before { content: "목차"; display: block; font-size: 16pt; font-weight: 800; margin: 0 0 4mm; }
nav#TOC ul { list-style: none; padding-left: 0; margin: 0; }
nav#TOC > ul > li { margin: 0 0 1.6mm; font-size: 10pt; font-weight: 700; }
nav#TOC ul ul { padding-left: 6mm; margin-top: 0.8mm; }
nav#TOC ul ul li { margin: 0; font-size: 9.2pt; font-weight: 400; line-height: 1.42; }
nav#TOC a { color: inherit; text-decoration: none; }
h1 { font-size: 15pt; font-weight: 800; margin: 7mm 0 3mm; break-after: avoid; }
h2 { font-size: 12.5pt; font-weight: 800; margin: 5.5mm 0 2.2mm; break-after: avoid; }
h3 { font-size: 10.6pt; font-weight: 800; margin: 4mm 0 1.6mm; break-after: avoid; }
p { margin: 0 0 2.2mm; text-indent: 0.8em; text-align: left; }
li > p, td p { text-indent: 0; }
ul, ol { margin: 0 0 2.4mm; padding-left: 5.5mm; }
li { margin: 0 0 0.8mm; }
code { font-family: "D2Coding", Menlo, monospace; font-size: 8.6pt; background: #f2f4f7; padding: 0 2px; border-radius: 2px; }
img { display: block; max-width: 100%; max-height: 105mm; margin: 3mm auto 1.5mm; }
p.fig { text-indent: 0; text-align: center; font-weight: 700; font-size: 9pt; margin: 0 0 4mm; }
p.tab { text-indent: 0; text-align: center; font-weight: 700; font-size: 9pt; margin: 3.5mm 0 1.5mm; break-after: avoid; }
p.ref { text-indent: -1.6em; padding-left: 1.6em; margin-bottom: 1mm; }
p.note { text-indent: 0; font-size: 8.6pt; color: #333; }
table { width: calc(100% - 1pt); table-layout: auto; border-collapse: collapse; margin: 0 0 3.5mm; font-size: 8.4pt; line-height: 1.45; break-inside: auto; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
div.keep { break-inside: avoid; }
tr.last { break-before: avoid; }
th, td { border: 0.6pt solid #b9c0ca; padding: 1.2mm 1.6mm; vertical-align: top; }
th { background: #eef1f5; font-weight: 700; }
h1.appendix { break-before: page; margin-top: 0; }
h1.appendix ~ table { font-size: 7.1pt; line-height: 1.22; }
h1.appendix ~ table td, h1.appendix ~ table th { padding: 0.5mm 1.2mm; }
h1.appendix ~ table code { font-size: 6.6pt; padding: 0; background: none; }
blockquote { margin: 0 0 2.4mm; padding-left: 3mm; border-left: 2pt solid #c5ccd6; }
</style></head>
<body>
<section class="cover">
<h1>SkyDetect 분석 서비스의<br>가용성 중심 인프라 구축</h1>
<p><b>과목:</b> 인프라설계</p>
<p><b>과제:</b> 최종 과제 개인 보고서</p>
<p><b>학과:</b> 컴퓨터공학과</p>
<p><b>성명:</b> 정유찬</p>
<p><b>학번:</b> 32204149</p>
<p><b>저장소:</b> github.com/uchanni/skydetect-infra</p>
</section>
<nav id="TOC">$toc$</nav>
$body$
</body></html>
TEMPLATE
sed -i '' "s#DOCS_URL#file://$docs#" "$work/template.html"

pandoc "$work/body.md" \
    -f markdown-implicit_figures+pipe_tables \
    -t html5 --toc --toc-depth=2 --shift-heading-level-by=-1 \
    --template="$work/template.html" -o "$work/report.html"

# 캡션 문단에 class를 붙인다: "그림 N."은 그림 아래, "표 N."은 표 위.
python3 -I - "$work/report.html" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
s = re.sub(r'<p>(그림 (?:[A-Z]-)?\d+\.)', r'<p class="fig">\1', s)
s = re.sub(r'<p>(표 \d+\.)', r'<p class="tab">\1', s)
s = re.sub(r'<p>(\* |\\\* )', r'<p class="note">\1', s)
s = re.sub(r'<p>(\[\d+\] )', r'<p class="ref">\1', s)
s = re.sub(r'<h1 id="([^"]*)">(부록)', r'<h1 class="appendix" id="\1">\2', s)
s = re.sub(r'<colgroup>.*?</colgroup>', '', s, flags=re.S)
# 짧은 표는 캡션과 함께 한 쪽에 두고, 긴 표는 마지막 행이 혼자 넘어가지 않게 한다.
def keep(m):
    body = m.group(0)
    rows = body.count('<tr')
    if rows <= 14:
        return '<div class="keep">' + body + '</div>'
    i = body.rfind('<tr')
    return body[:i] + '<tr class="last"' + body[i + 3:]
s = re.sub(r'<p class="tab">.*?</p>\s*<table.*?</table>', keep, s, flags=re.S)
open(p, "w", encoding="utf-8").write(s)
PY

"$chrome" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="$docs/REPORT.pdf" "file://$work/report.html" 2>/dev/null
echo "$docs/REPORT.pdf"
