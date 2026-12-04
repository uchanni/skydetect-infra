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
    echo "--with-camera includes clip-bridge. --push publishes existing local images without rebuilding."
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
    destination=$(terraform -chdir="$root/terraform/bootstrap" output -raw image_repository)
    project=$(gcloud config get-value project 2>/dev/null)
    [[ -n "$project" && "$destination" == *-docker.pkg.dev/"$project"/skydetect ]] || {
        echo "Bootstrap registry and active gcloud project must match." >&2; exit 1;
    }
    publish_existing() {
        local name=$1 source_name=$2 revision tag local_digest remote_digest
        revision=$(awk -v name="$source_name" '$1 == name {print $3}' "$root/app/sources.lock")
        [[ "$revision" =~ ^[0-9a-f]{40}$ ]]
        tag="$name:${revision:0:7}"
        local_digest=$(docker image inspect --format '{{.Descriptor.digest}}' "$registry/$tag")
        [[ "$local_digest" =~ ^sha256:[a-f0-9]{64}$ ]]
        [[ "$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$registry/$tag")" == "$revision" ]]
        docker tag "$registry/$tag" "$destination/$tag"
        docker push "$destination/$tag"
        remote_digest=$(gcloud artifacts docker images describe "$destination/$tag" --format='value(image_summary.digest)')
        [[ "$local_digest" == "$remote_digest" ]] || { echo "Registry digest mismatch for $name" >&2; return 1; }
        echo "$name $remote_digest"
    }
    publish_existing backend skydetect-backend
    publish_existing ai-multirocket skydetect-ai
    if "$camera"; then publish_existing clip-bridge skydetect-ai; fi
    exit 0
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
    docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$tag"
done
