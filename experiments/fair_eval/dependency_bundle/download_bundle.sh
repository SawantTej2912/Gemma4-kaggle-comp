#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3.13}"
WHEEL_DIR="${SCRIPT_DIR}/wheels"
INVENTORY="${SCRIPT_DIR}/verified_inventory.json"

"${PYTHON_BIN}" -c 'import sys; assert sys.version_info[:2] == (3, 13), sys.version'

if [[ -e "${WHEEL_DIR}" ]]; then
  if [[ ! -d "${WHEEL_DIR}" ]] || [[ -n "$(find "${WHEEL_DIR}" -mindepth 1 -print -quit)" ]]; then
    echo "Refusing to mix a new download with existing files in ${WHEEL_DIR}" >&2
    echo "Move or remove that path, then run this script again." >&2
    exit 1
  fi
  rmdir "${WHEEL_DIR}"
fi
if [[ -e "${INVENTORY}" ]]; then
  echo "Refusing to overwrite existing inventory ${INVENTORY}" >&2
  echo "Move that file together with any previous wheels/ bundle, then rerun." >&2
  exit 1
fi

STAGING_DIR="$(mktemp -d "${SCRIPT_DIR}/.wheel-download.XXXXXX")"
INVENTORY_TMP=""
cleanup() {
  if [[ -n "${STAGING_DIR:-}" ]] && [[ -d "${STAGING_DIR}" ]]; then
    rm -rf -- "${STAGING_DIR}"
  fi
  if [[ -n "${INVENTORY_TMP:-}" ]] && [[ -f "${INVENTORY_TMP}" ]]; then
    rm -f -- "${INVENTORY_TMP}"
  fi
}
trap cleanup EXIT

echo "Downloading for target: CPython 3.13, cp313/abi3/none, Linux x86-64 (manylinux2014)"

"${PYTHON_BIN}" -m pip download \
  --disable-pip-version-check \
  --only-binary=:all: \
  --no-deps \
  --implementation cp \
  --python-version 3.13 \
  --abi cp313 \
  --abi abi3 \
  --abi none \
  --platform manylinux_2_17_x86_64 \
  --platform manylinux2014_x86_64 \
  --dest "${STAGING_DIR}" \
  --requirement "${SCRIPT_DIR}/requirements.lock"

"${PYTHON_BIN}" -S "${SCRIPT_DIR}/verify_bundle.py" \
  --manifest "${SCRIPT_DIR}/manifest.json" \
  --wheel-dir "${STAGING_DIR}" \
  --output "${STAGING_DIR}/verified_inventory.json"

# Publish the already-verified directory in one same-filesystem rename. A failed
# download or verification never exposes a partial wheels/ directory.
mv -- "${STAGING_DIR}" "${WHEEL_DIR}"
STAGING_DIR=""
INVENTORY_TMP="$(mktemp "${SCRIPT_DIR}/.verified-inventory.XXXXXX")"
cp -- "${WHEEL_DIR}/verified_inventory.json" "${INVENTORY_TMP}"
mv -- "${INVENTORY_TMP}" "${INVENTORY}"
INVENTORY_TMP=""

echo "Verified offline bundle: ${WHEEL_DIR}"
echo "Verified inventory: ${INVENTORY}"
