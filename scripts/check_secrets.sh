#!/usr/bin/env bash
set -euo pipefail
files=$(git diff --cached --name-only --diff-filter=ACM)
for file in $files; do
  if [[ "$file" == ".env" ]]; then
    echo "Refusing to commit .env" >&2
    exit 1
  fi
  if grep -Eqi '(^|[^[:alnum:]])sk-[[:alnum:]_-]{8,}|(^|[^[:alnum:]])AKIA[0-9A-Z]{16}|(_KEY|_TOKEN)["]?[[:space:]]*[:=][[:space:]]*["]?[A-Za-z0-9+/=_-]{32,}' "$file" 2>/dev/null; then
    echo "Possible secret in staged file: $file" >&2
    exit 1
  fi
done
