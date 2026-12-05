#!/usr/bin/env bash
set -euo pipefail

image=$1
[[ "$image" =~ @sha256:[a-f0-9]{64}$ ]]
scanner=$(mktemp -d)
trap 'rm -rf "$scanner"' EXIT
bash "$(dirname "$0")/install-trivy.sh" "$scanner"

report="$RUNNER_TEMP/runner-scan"
mkdir -p "$report"
docker buildx imagetools inspect --raw "$image" > "$report/index.json"
printf "### Runner scan for \`%s\`\n\n" "$image" >> "$GITHUB_STEP_SUMMARY"
for arch in amd64 arm64; do
  digest=$(jq -er --arg arch "$arch" '
    [.manifests[] | select(.platform.os == "linux" and .platform.architecture == $arch) | .digest]
    | if length == 1 then .[0] else error("expected one linux/" + $arch + " manifest") end
  ' "$report/index.json")
  [[ "$digest" =~ ^sha256:[a-f0-9]{64}$ ]]
  target="${image%@*}@$digest"
  "$scanner/trivy" image --image-src remote --scanners vuln --format json \
    --output "$report/$arch-vulnerabilities.json" "$target"
  "$scanner/trivy" image --image-src remote --format cyclonedx \
    --output "$report/$arch-sbom.cdx.json" "$target"
  findings=$(jq '[.Results[]?.Vulnerabilities[]?] | group_by(.Severity)
    | map("\(.[0].Severity): \(length)") | if length == 0 then "none" else join(", ") end' \
    -r "$report/$arch-vulnerabilities.json")
  printf -- "- linux/%s \`%s\` findings: %s\n" "$arch" "$digest" "$findings" >> "$GITHUB_STEP_SUMMARY"
done
