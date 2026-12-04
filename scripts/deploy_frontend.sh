#!/usr/bin/env bash
# 고정한 프론트 커밋과 과제용 패치로 빌드한다. --publish만 GCS에 쓴다.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
case "$#:${1:-}" in
    0:) publish=false ;;
    1:--publish) publish=true ;;
    *) echo "Usage: $0 [--publish]" >&2; exit 2 ;;
esac
mkdir -p "$root/.build"
scratch=$(mktemp -d "$root/.build/frontend.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
read -r url revision < <(awk '$1=="skydetect-frontend"{print $2,$3}' "$root/app/sources.lock")
[[ "$revision" =~ ^[0-9a-f]{40}$ ]]
cache="$root/.build/src/skydetect-frontend"
if ! git -C "$cache" cat-file -e "$revision^{commit}" 2>/dev/null; then
    cache="$scratch/cache.git"
    git init --quiet --bare "$cache"
    git -C "$cache" fetch --quiet --depth=1 "$url" "$revision"
fi
mkdir "$scratch/source"
cd "$scratch/source"
git -C "$cache" archive "$revision" | tar -x
git init --quiet
git apply "$root/app/patches/skydetect-frontend/0001-upload-only.patch"
# 공개 버킷에는 번들, 설치 아이콘과 진입 문서만 허용한다.
rm -r public/demo public/guide
npm ci --no-audit --no-fund
VITE_ANALYSIS_SOURCE=ai VITE_CLIP_SOURCE=spring-pi npm run build

cd dist
python3 - <<'PY'
from pathlib import Path
import re
patterns = (r'index\.html', r'favicon\.svg', r'manifest\.webmanifest', r'sw\.js',
            r'icons/[\w-]+\.png', r'assets/[\w.-]+-[\w-]+\.(js|css)')
for path in Path('.').rglob('*'):
    if path.is_file() and not any(re.fullmatch(pattern,str(path)) for pattern in patterns):
        raise SystemExit(f'Unexpected public asset: {path}')
index = Path('index.html').read_text()
for reference in re.findall(r'(?:src|href)="(/[^"]+)"',index):
    if not Path(reference[1:]).is_file():
        raise SystemExit(f'Missing public asset: {reference}')
print(f"Verified public bundle: {sum(p.is_file() for p in Path('.').rglob('*'))} files")
PY
if "$publish"; then
    bucket=$(terraform -chdir="$root/terraform" output -json buckets | python3 -c 'import sys,json; print(json.load(sys.stdin)["web"])')
    project=$(gcloud config get-value project 2>/dev/null)
    [[ -n "$project" && "$bucket" == "$project"-*-web ]] || { echo "Check active project and web bucket" >&2; exit 1; }
    gcloud storage cp --cache-control='public,max-age=31536000,immutable' assets/* "gs://$bucket/assets/"
    gcloud storage cp --cache-control='no-cache' icons/* "gs://$bucket/icons/"
    gcloud storage cp --cache-control='no-cache' favicon.svg manifest.webmanifest sw.js "gs://$bucket/"
    gcloud storage cp --cache-control='no-cache' index.html "gs://$bucket/index.html"
fi
