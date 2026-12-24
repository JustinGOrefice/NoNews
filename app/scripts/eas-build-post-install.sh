#!/usr/bin/env bash
# EAS runs this in its builds of the iOS and Android apps, after it installs the packages and
# before it bundles the JavaScript (package.json's "eas-build-post-install"; Expo's docs: Build
# lifecycle hooks).
set -euo pipefail
cd "$(dirname "$0")/.."

# The licences list the apps' Open-source licences screen shows (#429).
node scripts/write-licences.js

# The commit the build is made from, for About's Source code link (#429). EAS gives it as
# EAS_BUILD_GIT_COMMIT_HASH, but Expo builds only EXPO_PUBLIC_ variables into the JavaScript,
# reading them from the environment or from .env files when it bundles. This file is only on
# EAS's build machine: git ignores .env*.local. Without it, the link goes to the repository.
if [[ -n "${EAS_BUILD_GIT_COMMIT_HASH:-}" && -z "${EXPO_PUBLIC_SOURCE_COMMIT:-}" ]]; then
  echo "EXPO_PUBLIC_SOURCE_COMMIT=${EAS_BUILD_GIT_COMMIT_HASH}" >> .env.production.local
  echo "About's Source code link: commit ${EAS_BUILD_GIT_COMMIT_HASH}."
fi
