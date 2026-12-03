#!/usr/bin/env bash
set -euo pipefail
umask 077
install_dir=${1:?Supply the private Java installation directory}
mkdir -p "$install_dir"
case "$(uname -m)" in x86_64) arch=x64;; aarch64|arm64) arch=aarch64;; *) echo 'Unsupported Java architecture' >&2; exit 1;; esac
curl --fail --location --retry 3 --silent --show-error   "https://api.adoptium.net/v3/assets/latest/21/hotspot?architecture=${arch}&image_type=jdk&os=linux&vendor=eclipse"   -o "$install_dir/release.json"
read -r download_url checksum < <(python3 - "$install_dir/release.json" <<'PYTHON'
import json,sys
with open(sys.argv[1]) as source:
    package=json.load(source)[0]['binary']['package']
print(package['link'],package['checksum'])
PYTHON
)
curl --fail --location --retry 3 --silent --show-error "$download_url" -o "$install_dir/jdk.tar.gz"
printf '%s  %s\n' "$checksum" "$install_dir/jdk.tar.gz" | sha256sum -c -
tar xzf "$install_dir/jdk.tar.gz" --strip-components=1 -C "$install_dir"
"$install_dir/bin/java" -version
