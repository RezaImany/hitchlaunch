#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Reza Imany
# SPDX-License-Identifier: AGPL-3.0-only
set -euo pipefail

source="${HITCHLAUNCH_SOURCE:-https://github.com/rezaimany/hitchlaunch}"
install_root="${HITCHLAUNCH_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/hitchlaunch}"
ref="${1:-}"

die() { echo "hitchlaunch install: $*" >&2; exit 1; }
command -v git >/dev/null || die "git is needed, to download HitchLaunch"

if [[ -z "$ref" ]]; then
  ref="$(git ls-remote --tags --refs "$source" 'v*' | sed 's#.*refs/tags/##' \
    | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -1 || true)"
fi
if [[ -z "$ref" || "$ref" == "main" ]]; then
  ref="$(git ls-remote "$source" refs/heads/main | cut -f1)"
  [[ -n "$ref" ]] || die "can't reach $source"
fi

if [[ ! -f "$install_root/$ref/.version" ]]; then
  mkdir -p "$install_root"
  tmp="$(mktemp -d "$install_root/.download.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT
  echo "==> downloading HitchLaunch $ref from $source" >&2
  git -C "$tmp" init -q
  git -C "$tmp" fetch -q --depth 1 "$source" "$ref" || die "can't download $ref from $source"
  git -C "$tmp" -c advice.detachedHead=false checkout -q FETCH_HEAD
  rm -rf "$tmp/.git"
  echo "$ref" > "$tmp/.version"
  rm -rf "${install_root:?}/$ref"
  mv "$tmp" "$install_root/$ref"
fi

# Install outside a project so no pin is written.
cd /
cli="$install_root/$ref/bin/hitchlaunch"
env -u HITCHLAUNCH_PROJECT HITCHLAUNCH_HOME="$install_root" HITCHLAUNCH_SOURCE="$source" "$cli" upgrade "$ref"
echo "==> next: in your project, hitchlaunch init" >&2
