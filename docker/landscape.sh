#!/bin/sh
# Entrypoint of the landscape2 Docker image (docker/Dockerfile).
#
# Runs the full landscape pipeline on the repository mounted at /landscape:
#   1. python3 scripts/build_data.py   (pre-processing: data.yml, guide.yml,
#                                       settings.yml groups)
#   2. landscape2 build                 (into build/, deleted first)
#   3. python3 scripts/patch_build.py   (post-processing of build/)
#
# Usage: landscape.sh [build|serve|build-serve|<any command>]
#   build        run the pipeline (default)
#   serve        serve build/ on 0.0.0.0:${PORT:-8000}
#   build-serve  run the pipeline, then serve
#   anything else is executed as is (e.g. `landscape2 --version`, `sh`)
#
# Environment:
#   SETTINGS_FILE  settings file passed to landscape2 build (default settings.yml)
#   PORT           port for serve (default 8000)
set -eu

SETTINGS_FILE="${SETTINGS_FILE:-settings.yml}"
PORT="${PORT:-8000}"

require_repo() {
    if [ ! -f scripts/build_data.py ] || [ ! -f structure.yml ]; then
        echo "error: $(pwd) is not the landscape repository;" \
             "mount it with -v \"<repo>:/landscape\"" >&2
        exit 1
    fi
}

WORKFLOW=.github/workflows/deploy-pages.yml

# Warn when the image's landscape2 differs from the version CI uses: the
# post-processing in scripts/patch_build.py only matches that version's output.
check_version() {
    [ -f "$WORKFLOW" ] || return 0
    expected=$(sed -n 's/^ *LANDSCAPE2_VERSION: *v\{0,1\}\([0-9.]*\).*/\1/p' "$WORKFLOW" | head -n 1)
    actual=$(landscape2 --version | sed -n 's/^landscape2 \([0-9.]*\).*/\1/p')
    if [ -n "$expected" ] && [ "$expected" != "$actual" ]; then
        echo "WARNING: this image has landscape2 $actual, but $WORKFLOW uses $expected." >&2
        echo "WARNING: rebuild the image: docker build -t ddi-landscape --build-arg LANDSCAPE2_VERSION=v$expected docker" >&2
    fi
}

build() {
    require_repo
    check_version
    echo "==> Pre-processing (scripts/build_data.py)"
    python3 scripts/build_data.py

    echo "==> Building landscape (landscape2 build, settings: $SETTINGS_FILE)"
    # patch_build.py refuses to patch an already patched build, so always
    # start from an empty output directory.
    rm -rf build
    landscape2 build \
        --data-file data.yml \
        --settings-file "$SETTINGS_FILE" \
        --guide-file guide.yml \
        --games-file games.yml \
        --logos-path logos \
        --output-dir build

    echo "==> Post-processing (scripts/patch_build.py)"
    python3 scripts/patch_build.py
    echo "==> Done: build/ is ready"
}

serve() {
    if [ ! -f build/index.html ]; then
        echo "error: build/ not found; run the build command first" >&2
        exit 1
    fi
    echo "==> Serving build/ on http://localhost:$PORT"
    exec landscape2 serve --landscape-dir build --addr "0.0.0.0:$PORT"
}

case "${1:-build}" in
    build) build ;;
    serve) serve ;;
    build-serve) build; serve ;;
    *) exec "$@" ;;
esac
