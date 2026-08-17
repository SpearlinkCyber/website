#!/bin/sh
set -eu

spearlink_script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
spearlink_site_root=$(CDPATH= cd -- "${spearlink_script_dir}/.." && pwd)
spearlink_preview_port="${SPEARLINK_PREVIEW_PORT:-3000}"
spearlink_base_path="${SPEARLINK_BASE_PATH:-}"

case "${spearlink_preview_port}" in
  ''|*[!0-9]*)
    echo "SPEARLINK_PREVIEW_PORT must be a number." >&2
    exit 1
    ;;
esac

if [ "${spearlink_base_path}" = "/" ]; then
  spearlink_base_path=""
fi

case "${spearlink_base_path}" in
  "")
    ;;
  /*)
    spearlink_base_segment=${spearlink_base_path#/}
    case "${spearlink_base_segment}" in
      ""|.|..|*/*|*[!A-Za-z0-9._-]*)
        echo "SPEARLINK_BASE_PATH must be empty or a single safe path such as /website." >&2
        exit 1
        ;;
    esac
    ;;
  *)
    echo "SPEARLINK_BASE_PATH must be empty or begin with /." >&2
    exit 1
    ;;
esac

spearlink_listener_pids=$(lsof -nP -tiTCP:"${spearlink_preview_port}" -sTCP:LISTEN 2>/dev/null || true)

if [ -n "${spearlink_listener_pids}" ]; then
  for spearlink_listener_pid in ${spearlink_listener_pids}; do
    spearlink_listener_command=$(ps -p "${spearlink_listener_pid}" -o command= 2>/dev/null || true)

    case "${spearlink_listener_command}" in
      *http.server*"--directory ${spearlink_site_root}/_deploy"*|*http.server*"--directory ${spearlink_site_root}/.preview"*)
        ;;
      *)
        echo "Port ${spearlink_preview_port} is in use by another application." >&2
        echo "Refusing to stop it. Try: SPEARLINK_PREVIEW_PORT=3001 ./scripts/preview-local.sh" >&2
        exit 1
        ;;
    esac
  done

  for spearlink_listener_pid in ${spearlink_listener_pids}; do
    kill "${spearlink_listener_pid}"
  done

  spearlink_wait_count=0
  while [ "${spearlink_wait_count}" -lt 30 ]; do
    spearlink_port_still_busy=$(lsof -nP -tiTCP:"${spearlink_preview_port}" -sTCP:LISTEN 2>/dev/null || true)
    [ -z "${spearlink_port_still_busy}" ] && break
    sleep 0.1
    spearlink_wait_count=$((spearlink_wait_count + 1))
  done

  if [ -n "${spearlink_port_still_busy:-}" ]; then
    echo "Could not stop the previous Spearlink preview on port ${spearlink_preview_port}." >&2
    exit 1
  fi

  echo "Stopped previous Spearlink preview on port ${spearlink_preview_port}."
fi

"${spearlink_script_dir}/build-static.sh"
python3 "${spearlink_script_dir}/check-static.py" \
  "${spearlink_site_root}/_deploy" \
  --base-path "${spearlink_base_path}"

spearlink_preview_directory="${spearlink_site_root}/_deploy"
spearlink_preview_url_path="/"

if [ -n "${spearlink_base_path}" ]; then
  spearlink_preview_directory="${spearlink_site_root}/.preview"
  if [ "$(basename -- "${spearlink_preview_directory}")" != ".preview" ]; then
    echo "Refusing to replace an unexpected preview directory." >&2
    exit 1
  fi
  if [ -d "${spearlink_preview_directory}" ]; then
    rm -rf -- "${spearlink_preview_directory}"
  fi
  mkdir "${spearlink_preview_directory}"
  ln -s "${spearlink_site_root}/_deploy" \
    "${spearlink_preview_directory}/${spearlink_base_segment}"
  spearlink_preview_url_path="${spearlink_base_path}/"
fi

echo "Local GitHub Pages preview: http://127.0.0.1:${spearlink_preview_port}${spearlink_preview_url_path}"
exec python3 -m http.server "${spearlink_preview_port}" \
  --bind 127.0.0.1 \
  --directory "${spearlink_preview_directory}"
