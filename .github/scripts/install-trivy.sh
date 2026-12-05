#!/usr/bin/env bash
set -euo pipefail

destination=$1
archive=trivy_0.76.2_Linux-64bit.tar.gz
mkdir -p "$destination"
curl -fsSL --retry 3 -o "$destination/$archive" \
  "https://github.com/aquasecurity/trivy/releases/download/v0.76.2/$archive"
echo "bc0fc726e017b8927a62b2d3531d7a84ee01769daf5c99ed866dced54089fdbf  $destination/$archive" | sha256sum --check
tar -xzf "$destination/$archive" -C "$destination" trivy
