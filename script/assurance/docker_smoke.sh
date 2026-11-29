#!/usr/bin/env bash
set -euo pipefail

image="petstore:assurance"
container="petstore-assurance-${GITHUB_RUN_ID:-local}-$$"

build_started=$SECONDS
cache_state=disabled
if [[ -n "${CSA_DOCKER_CACHE_DIR:-}" ]]; then
  cache="$CSA_DOCKER_CACHE_DIR"
  fresh="$cache.new"
  args=(--load --pull --progress=plain --tag "$image")
  cache_state=miss
  if [[ -f "$cache/index.json" ]]; then
    args+=(--cache-from "type=local,src=$cache")
    cache_state=restored
    if [[ "${CSA_DOCKER_CACHE_HIT:-}" == true ]]; then
      cache_state=exact
    fi
  fi
  # A new export replaces the old directory instead of accumulating layers.
  if [[ "$cache_state" != exact ]]; then
    rm -rf "$fresh"
    args+=(--cache-to "type=local,dest=$fresh,mode=max")
  fi
  docker buildx build "${args[@]}" . 2>&1 | tee tmp/assurance/docker-build.log
  if [[ "$cache_state" != exact ]]; then
    test -f "$fresh/index.json"
    rm -rf "$cache"
    mv "$fresh" "$cache"
  fi
else
  docker build --progress=plain --tag "$image" . 2>&1 | tee tmp/assurance/docker-build.log
fi
build_seconds=$((SECONDS - build_started))
smoke_started=$SECONDS
echo "Docker build: ${build_seconds}s; cache: $cache_state"
docker image inspect --format 'Image ID: {{.Id}}; bytes: {{.Size}}; user: {{.Config.User}}' "$image" | tee tmp/assurance/image.txt
test "$(docker image inspect --format '{{.Config.User}}' "$image")" = "1000:1000"

# Use an ephemeral key, never a production credential.
export SECRET_KEY_BASE="$(openssl rand -hex 64)"
cleanup() {
  docker logs "$container" > tmp/assurance/container.log 2>&1 || true
  docker rm -f "$container" >/dev/null 2>&1 || true
}
trap cleanup EXIT

docker run -d --name "$container" -e SECRET_KEY_BASE -p 127.0.0.1::3000 "$image" \
  sh -ec 'bin/rails db:prepare && exec bin/rails server -b 0.0.0.0'
port="$(docker port "$container" 3000/tcp | head -n1 | cut -d: -f2)"
url="http://127.0.0.1:$port"
ready=false
for attempt in $(seq 1 45); do
  if [[ "$(curl --max-time 2 -s -o /dev/null -w '%{http_code}' -H 'X-Forwarded-Proto: https' "$url/up" || true)" == 200 ]]; then
    ready=true
    break
  fi
  sleep 1
done
test "$ready" = true
status="$(curl -sS --max-time 10 -o tmp/assurance/home.html -w '%{http_code}' -H 'X-Forwarded-Proto: https' "$url/")"
test "$status" = 200
grep -q 'Explore listings' tmp/assurance/home.html
asset="$(grep -oE '/assets/application-[a-f0-9]+\.css' tmp/assurance/home.html | head -n1)"
test -n "$asset"
status="$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' -H 'X-Forwarded-Proto: https' "$url$asset")"
test "$status" = 200
rm tmp/assurance/home.html
echo "Production container health, marketplace page, and compiled CSS passed."
smoke_seconds=$((SECONDS - smoke_started))
cached_steps="$(grep -cE '^#[0-9]+ CACHED$' tmp/assurance/docker-build.log || true)"
printf '{"cache_state":"%s","cached_steps":%s,"build_seconds":%s,"smoke_seconds":%s}\n' \
  "$cache_state" "$cached_steps" "$build_seconds" "$smoke_seconds" > tmp/assurance/docker-timing.json
cat tmp/assurance/docker-timing.json
