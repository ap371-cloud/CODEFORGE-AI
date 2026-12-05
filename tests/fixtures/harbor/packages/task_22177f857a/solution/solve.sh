#!/bin/sh
set -eu
cd /workspace/repo
git apply --whitespace=nowarn /solution/solution.patch
if grep -q '^diff --git ' /solution/tests.patch; then
  git apply --whitespace=nowarn /solution/tests.patch
fi
