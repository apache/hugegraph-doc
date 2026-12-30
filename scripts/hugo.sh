#!/bin/sh
set -eu

usage() {
  printf '%s\n' \
    "Usage: scripts/hugo.sh server [--all-versions | --versions <csv>] [Hugo arguments...]" \
    "       scripts/hugo.sh build [--all-versions | --versions <csv>] [Hugo arguments...]" \
    "" \
    "Without a version option only latest is rendered, which keeps previews fast." \
    "Archived versions are staged from versions.json and rendered with latest in" \
    "one Hugo process. Reusable stages are cached under" \
    "\${HG_DOC_STAGE_DIR:-\${XDG_CACHE_HOME:-\$HOME/.cache}/hugegraph-doc}/cache;" \
    "each invocation mounts its own copy in a temporary directory removed on exit."
}

if [ "$#" -eq 0 ]; then
  usage >&2
  exit 2
fi

mode=$1
shift
case "$mode" in
  server|build) ;;
  -h|--help)
    usage
    exit 0
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo_dir=$(dirname "$script_dir")
cd "$repo_dir"

# Consume the version options; every other argument goes to Hugo unchanged.
versions=
versions_given=false
all_versions=false
expect_versions=false
for argument do
  shift
  if [ "$expect_versions" = true ]; then
    versions=$argument
    expect_versions=false
    continue
  fi
  case "$argument" in
    --all-versions) versions=all; versions_given=true; all_versions=true ;;
    --versions) expect_versions=true; versions_given=true; all_versions=false ;;
    --versions=*) versions=${argument#*=}; versions_given=true; all_versions=false ;;
    *) set -- "$@" "$argument" ;;
  esac
done
# A version list needs at least one non-comma character.
if [ "$expect_versions" = true ] || {
  [ "$versions_given" = true ] && [ -z "$(printf '%s' "$versions" | tr -d ',')" ]
}; then
  printf 'scripts/hugo.sh: --versions needs a comma-separated list\n' >&2
  exit 2
fi

# Sniff the documented origin/port spellings so the generated version config
# stays aligned with the origin Hugo itself will use. Every argument is still
# forwarded to Hugo unchanged; pflag's last-wins handling resolves overrides.
port=
base_url=
previous=
for argument in "$@"; do
  case "$previous" in
    --baseURL|-b) base_url=$argument ;;
    --port|-p) port=$argument ;;
  esac
  case "$argument" in
    --baseURL=*) base_url=${argument#*=} ;;
    -b=*) base_url=${argument#-b=} ;;
    -b?*) base_url=${argument#-b} ;;
    --port=*) port=${argument#*=} ;;
    -p=*) port=${argument#-p=} ;;
    -p?*) port=${argument#-p} ;;
  esac
  previous=$argument
done

if [ -n "$base_url" ]; then
  site_origin=$base_url
elif [ -n "${HG_DOC_SITE_ORIGIN:-}" ]; then
  site_origin=$HG_DOC_SITE_ORIGIN
elif [ "$mode" = "server" ]; then
  site_origin="http://localhost:${port:-1313}/"
else
  site_origin="https://hugegraph.apache.org/"
fi
case "$site_origin" in
  http://*|https://*) ;;
  *) printf 'scripts/hugo.sh: invalid site origin: %s\n' "$site_origin" >&2; exit 2 ;;
esac

python_bin=${PYTHON_BIN:-python3}
hugo_bin=${HUGO_BIN:-hugo}
temp_dir=$(mktemp -d "${TMPDIR:-/tmp}/hugegraph-hugo.XXXXXX")
config_file=$temp_dir/version-config.json
# Mounted stages belong to this invocation only, so a concurrent build cannot
# replace the stages a running server reads. The persistent cache is shared.
stages=$temp_dir/stages
cleanup() {
  # find does not follow symbolic links, so only this directory is removed.
  if [ -d "$temp_dir" ]; then
    find "$temp_dir" -depth -delete
  fi
}
trap cleanup 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

if [ -n "$versions" ]; then
  if [ "$versions" = all ]; then
    versions=$("$python_bin" -c 'import json; print(",".join(v["id"] for v in json.load(open("versions.json"))["versions"]))')
  else
    # Match selected_version_ids before inserting latest. Leave duplicate
    # entries intact so the manifest validator can reject them.
    versions=$("$python_bin" -c '
import sys
items = [part.strip() for part in sys.argv[1].split(",") if part.strip()]
if not items:
    sys.exit("scripts/hugo.sh: --versions needs a comma-separated list")
print(",".join(items))
' "$versions")
  fi
  case ",$versions," in
    *,latest,*) ;;
    *) versions="latest,$versions" ;;
  esac
  stage_root=${HG_DOC_STAGE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/hugegraph-doc}
  mkdir -p "$stage_root"
  "$python_bin" scripts/versioning.py prepare --local --select "$versions" \
    --output "$temp_dir/resolved.json" >/dev/null
  "$python_bin" scripts/version_cache.py plan \
    --resolved-manifest "$temp_dir/resolved.json" \
    --cache-dir "$stage_root/cache" \
    --output "$temp_dir/plan.json"
  "$python_bin" scripts/build_versions.py --stage-only \
    --resolved-manifest "$temp_dir/resolved.json" \
    --plan "$temp_dir/plan.json" \
    --cache-dir "$stage_root/cache" \
    --stages "$stages"
fi

(
  set -- scripts/versioning.py config \
    --site-origin "$site_origin" \
    --output "$config_file"
  if [ -n "$versions" ]; then
    set -- "$@" --select "$versions" --stages "$stages"
  fi
  # Archives this invocation does not mount link to the published site
  # (production's /versions/<id>/ form), never to a local /<id>/ that 404s.
  if [ -n "${HG_DOC_HISTORICAL_ORIGIN:-}" ]; then
    set -- "$@" --historical-origin "$HG_DOC_HISTORICAL_ORIGIN"
  elif [ "$all_versions" != true ]; then
    set -- "$@" --historical-origin "https://hugegraph.apache.org/"
  fi
  exec "$python_bin" "$@"
)

if [ "$mode" = "server" ]; then
  if [ -n "$base_url" ] || [ -n "${HG_DOC_SITE_ORIGIN:-}" ]; then
    "$hugo_bin" server \
      --renderToMemory \
      --config "hugo.yaml,$config_file" \
      --appendPort=false \
      "$@"
  else
    "$hugo_bin" server \
      --renderToMemory \
      --config "hugo.yaml,$config_file" \
      "$@"
  fi
else
  # Preserve complete diagnostics; every warning blocks the production build.
  "$python_bin" scripts/hugo_build.py "$hugo_bin" \
    --config "hugo.yaml,$config_file" \
    --cleanDestinationDir \
    --gc \
    --minify \
    --environment production \
    --printPathWarnings \
    --printI18nWarnings \
    --logLevel info \
    "$@"
fi
