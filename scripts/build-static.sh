#!/bin/sh
set -eu

spearlink_script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
spearlink_site_root=$(CDPATH= cd -- "${spearlink_script_dir}/.." && pwd)
spearlink_deploy_dir="${spearlink_site_root}/_deploy"
spearlink_base_path="${SPEARLINK_BASE_PATH:-}"
spearlink_asset_mode="${SPEARLINK_ASSET_MODE:-fingerprinted}"

case "${spearlink_asset_mode}" in
  fingerprinted|stable)
    ;;
  *)
    echo "SPEARLINK_ASSET_MODE must be fingerprinted or stable." >&2
    exit 1
    ;;
esac

if [ "$(basename -- "${spearlink_deploy_dir}")" != "_deploy" ]; then
  echo "Refusing to replace an unexpected output directory." >&2
  exit 1
fi

if [ -d "${spearlink_deploy_dir}" ]; then
  rm -rf -- "${spearlink_deploy_dir}"
fi

mkdir "${spearlink_deploy_dir}"
cp -R \
  "${spearlink_site_root}/index.html" \
  "${spearlink_site_root}/404.html" \
  "${spearlink_site_root}/favicon.ico" \
  "${spearlink_site_root}/assets" \
  "${spearlink_site_root}/articles" \
  "${spearlink_site_root}/about" \
  "${spearlink_site_root}/services" \
  "${spearlink_site_root}/contact" \
  "${spearlink_site_root}/hello-operator" \
  "${spearlink_site_root}/research" \
  "${spearlink_site_root}/research-insights" \
  "${spearlink_site_root}/coming-soon" \
  "${spearlink_site_root}/CNAME" \
  "${spearlink_site_root}/google7c29251e92896b47.html" \
  "${spearlink_site_root}/.nojekyll" \
  "${spearlink_site_root}/robots.txt" \
  "${spearlink_site_root}/sitemap.xml" \
  "${spearlink_deploy_dir}/"

python3 "${spearlink_script_dir}/build_cases.py" \
  "${spearlink_deploy_dir}"

if [ "${spearlink_asset_mode}" = "fingerprinted" ]; then
  python3 "${spearlink_script_dir}/fingerprint_assets.py" \
    "${spearlink_deploy_dir}"
else
  echo "Prepared artifact with stable asset names"
fi

python3 "${spearlink_script_dir}/apply_base_path.py" \
  "${spearlink_deploy_dir}" \
  "${spearlink_base_path}"

echo "Prepared ${spearlink_deploy_dir}"
