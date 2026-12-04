#!/usr/bin/env bash
# 팀 저장소에서 승인된 커밋만 꺼내 과제용 linux/amd64 이미지를 만든다.
set -euo pipefail
export LC_ALL=C

root=$(cd "$(dirname "$0")/.." && pwd)
push=false
camera=false

usage() {
    echo "Usage: $0 [--with-camera] [--push]"
    echo "Default: build and load backend and ai-multirocket locally."
    echo "--with-camera also builds clip-bridge. --push publishes to the bootstrap registry."
}

for option in "$@"; do
    case "$option" in
        --with-camera) camera=true ;;
        --push) push=true ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
done

registry=skydetect-local
if "$push"; then
    registry=$(terraform -chdir="$root/terraform/bootstrap" output -raw image_repository)
    if [[ "$registry" != "asia-northeast3-docker.pkg.dev/skydetect-516709/skydetect" ]]; then
        echo "Bootstrap registry does not match the assignment project." >&2
        exit 1
    fi
fi

docker buildx version >/dev/null
docker info >/dev/null
scratch=$(mktemp -d "${TMPDIR:-/tmp}/skydetect-images.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
tags=()

prepare_source() {
    local name=$1 url sha cache source patch record
    record=$(awk -v name="$name" '$1 == name { print $2, $3; count++ } END { if (count != 1) exit 1 }' "$root/app/sources.lock")
    read -r url sha <<< "$record"
    [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo "Invalid commit for $name" >&2; return 1; }
    cache="$root/.build/src/$name"
    if ! git -C "$cache" cat-file -e "$sha^{commit}" 2>/dev/null; then
        cache="$scratch/$name.git"
        git init --bare --quiet "$cache"
        git -C "$cache" fetch --quiet --depth=1 "$url" "$sha"
    fi
    source="$scratch/$name"
    mkdir "$source"
    git -C "$cache" archive "$sha" | tar -x -C "$source"
    for patch in "$root/app/patches/$name/"*.patch; do
        [[ -f "$patch" ]] || continue
        echo "Applying ${patch##*/}" >&2
        (cd "$source" && git apply "$patch")
    done
    prepared_sha="$sha"
}

build_image() {
    local name=$1 revision=$2 context=$3 tag
    shift 3
    tag="$registry/$name:${revision:0:7}"
    echo "Building $tag for linux/amd64"
    docker buildx build --load --platform linux/amd64 \
        --label "org.opencontainers.image.revision=$revision" \
        --tag "$tag" "$@" "$context"
    tags+=("$tag")
}

prepare_source skydetect-backend
backend_sha=$prepared_sha
prepare_source skydetect-ai
ai_sha=$prepared_sha
build_image backend "$backend_sha" "$scratch/skydetect-backend"
build_image ai-multirocket "$ai_sha" "$scratch/skydetect-ai" --target multirocket
if "$camera"; then
    build_image clip-bridge "$ai_sha" "$scratch/skydetect-ai/hardware/raspberry-pi/bridge"
fi

for tag in "${tags[@]}"; do
    if "$push"; then docker push "$tag"; fi
    docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$tag"
done
