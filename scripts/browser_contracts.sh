#!/usr/bin/env bash
#
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements. See the NOTICE file distributed with
# this work for additional information regarding copyright ownership.
# The ASF licenses this file to You under the Apache License, Version 2.0.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Both jobs run from the checkout root against the exact site artifact.
set -euo pipefail
tools="$(dirname "$0")"
(cd tests/e2e && npx playwright install --with-deps chromium firefox webkit)

build_fixture() {
  local variant="$1" port="$2" destination="$3"
  local config="$RUNNER_TEMP/ai-$variant-version-config.json"
  python3 scripts/versioning.py config \
    --select latest --site-origin "http://127.0.0.1:$port/" \
    --historical-origin "$PRODUCTION_ORIGIN" --output "$config"
  python3 "$tools/hugo_build.py" hugo \
    --config "hugo.yaml,$config,tests/e2e/ai-$variant.yaml" \
    --destination "$destination" --cleanDestinationDir --gc --minify --environment production \
    --printPathWarnings --printI18nWarnings --logLevel info
}

export AI_SITE_ROOT="$RUNNER_TEMP/ai-site"
export AI_DISABLED_SITE_ROOT="$RUNNER_TEMP/ai-disabled-site"
build_fixture enabled 4174 "$AI_SITE_ROOT"
build_fixture disabled 4175 "$AI_DISABLED_SITE_ROOT"

cd tests/e2e
npm run test:browsers
npm run "$1"
