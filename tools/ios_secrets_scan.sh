#!/usr/bin/env bash
#
# ios_secrets_scan.sh
# MSTG-STORAGE-1 / MSTG-CODE-4 style check for an extracted IPA (.app bundle)
#
# Recursively walks an extracted IPA folder (Payload/YourApp.app) and looks for
# hardcoded secrets, API keys, tokens, passwords, and other sensitive strings —
# both in text config files (plist/json/js/xml/...) and inside compiled
# binaries/frameworks (via `strings`).
#
# Usage:
#   ./ios_secrets_scan.sh /path/to/Payload/YourApp.app [output_report.txt]
#
# Requires: bash, find, grep, file, strings (binutils or macOS built-in)

set -uo pipefail

TARGET_DIR="${1:-}"
REPORT="${2:-ios_secrets_scan_report.txt}"

if [[ -z "$TARGET_DIR" || ! -d "$TARGET_DIR" ]]; then
    echo "Usage: $0 <extracted_ipa_or_app_dir> [output_report.txt]"
    echo "Example: $0 ./Payload/MyApp.app findings.txt"
    exit 1
fi

# ---------------------------------------------------------------------------
# Colors (auto-disabled when not a terminal, e.g. when redirected to a file)
# ---------------------------------------------------------------------------
if [[ -t 1 ]]; then
    RED=$'\033[0;31m'; YELLOW=$'\033[0;33m'; GREEN=$'\033[0;32m'
    CYAN=$'\033[0;36m'; BOLD=$'\033[1m'; RESET=$'\033[0m'
else
    RED=""; YELLOW=""; GREEN=""; CYAN=""; BOLD=""; RESET=""
fi

# ---------------------------------------------------------------------------
# Pattern sets
# ---------------------------------------------------------------------------
# 1) Generic secret-shaped patterns (key/value style — "NAME = / : / = value")
GENERIC_PATTERNS=(
    'api[_-]?key'
    'apikey'
    'secret[_-]?key'
    'client[_-]?secret'
    'client[_-]?id'
    'access[_-]?token'
    'auth[_-]?token'
    'refresh[_-]?token'
    'bearer[[:space:]]+[A-Za-z0-9._-]{10,}'
    'password'
    'passwd'
    'private[_-]?key'
    'encryption[_-]?key'
    'session[_-]?token'
    'aws_access_key_id'
    'aws_secret_access_key'
    '-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'
    'AIza[0-9A-Za-z_-]{35}'                # Google API key
    'sk_live_[0-9a-zA-Z]{24,}'             # Stripe live secret key
    'xox[baprs]-[0-9A-Za-z-]{10,}'         # Slack token
    'eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}' # JWT
    'ghp_[0-9A-Za-z]{36}'                  # GitHub token
)

# 2) App-specific naming convention (adapt to what you see in the app —
#    these came from the BAU_/CARD_VALIDATION_ style seen in this app's
#    react-native-config framework)
APP_SPECIFIC_PATTERNS=(
    'BAU_[A-Z_]*KEY'
    'BAU_[A-Z_]*SECRET'
    'BAU_[A-Z_]*AUTH'
    'BAU_[A-Z_]*ID'
    'BAU_[A-Z_]*URL'
    'CARD_VALIDATION_[A-Z_]*'
    'MIGS_[A-Z_]*'
    '[A-Z_]{3,}_API_KEY'
    '[A-Z_]{3,}_SECRET_KEY'
    '[A-Z_]{3,}_CLIENT_(ID|KEY|SECRET)'
    '[A-Z_]{3,}_ACCESS_CODE'
)

ALL_PATTERNS=("${GENERIC_PATTERNS[@]}" "${APP_SPECIFIC_PATTERNS[@]}")

# Build one combined extended-regex (case-insensitive) for speed, and keep
# the JWT/AWS/etc. ones case-sensitive-safe (grep -i still fine for these).
COMBINED_REGEX=$(IFS='|'; echo "${ALL_PATTERNS[*]}")

# File extensions treated as TEXT — grepped directly.
TEXT_EXTS_REGEX='\.(plist|json|js|jsx|ts|tsx|xml|html|htm|txt|cfg|conf|config|yml|yaml|env|strings|entitlements|pbxproj|properties|ini|sh|py)$'

# Paths to skip (noise-heavy, rarely useful — comment out if you want everything)
SKIP_REGEX='/(CodeSignature|_CodeSignature)/|\.lproj/|\.nib$|\.storyboardc/'

# ---------------------------------------------------------------------------
# Output setup
# ---------------------------------------------------------------------------
: > "$REPORT"
TOTAL_FILES=0
FILES_WITH_HITS=0
TOTAL_HITS=0

log_header() {
    {
        echo "======================================================================"
        echo " iOS IPA Hardcoded Secrets Scan"
        echo " Target : $TARGET_DIR"
        echo " Date   : $(date)"
        echo "======================================================================"
        echo
    } | tee -a "$REPORT"
}

log_header

# ---------------------------------------------------------------------------
# Main walk
# ---------------------------------------------------------------------------
while IFS= read -r -d '' f; do

    # Skip noisy/irrelevant paths
    if [[ "$f" =~ $SKIP_REGEX ]]; then
        continue
    fi

    TOTAL_FILES=$((TOTAL_FILES + 1))
    rel_path="${f#$TARGET_DIR/}"

    matches=""

    if [[ "$f" =~ $TEXT_EXTS_REGEX ]]; then
        # --- TEXT FILE (known extension): grep directly, with line numbers ---
        matches=$(grep -nEi "$COMBINED_REGEX" "$f" 2>/dev/null)
    else
        # --- Everything else: could be a Mach-O binary, framework executable,
        # dylib, .a archive, binary plist, or a text file with no/odd
        # extension. `strings` is safe and correct on all of these — for
        # genuine text files it just returns the readable lines back.
        #
        # Config keys and their values are usually adjacent strings in the
        # binary's string table (as in the react_native_config example), so
        # keep 2 lines of trailing context — that's usually the value.
        # Offsets (-t x) let you jump to the spot with a hex editor if needed.
        matches=$(strings -a -n 6 -t x "$f" 2>/dev/null \
                    | grep -A2 --no-group-separator -Ei "$COMBINED_REGEX" \
                    | sed 's/^/[binary\/no-ext] /')
    fi

    if [[ -n "$matches" ]]; then
        FILES_WITH_HITS=$((FILES_WITH_HITS + 1))
        hit_count=$(echo "$matches" | grep -c .)
        TOTAL_HITS=$((TOTAL_HITS + hit_count))

        {
            echo "----------------------------------------------------------------------"
            echo "FILE: $rel_path"
            echo "----------------------------------------------------------------------"
            echo "$matches"
            echo
        } >> "$REPORT"

        echo "${RED}${BOLD}[HIT]${RESET} ${CYAN}$rel_path${RESET}  (${YELLOW}${hit_count} match(es)${RESET})"
    fi

done < <(find "$TARGET_DIR" -type f -print0)

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
{
    echo "======================================================================"
    echo " SUMMARY"
    echo "======================================================================"
    echo " Files scanned      : $TOTAL_FILES"
    echo " Files with hits    : $FILES_WITH_HITS"
    echo " Total matches      : $TOTAL_HITS"
    echo
    echo " NOTE: This is a pattern-based scan — review every hit manually."
    echo " Grep/strings matches on key NAMES (e.g. 'BAU_SECRET_KEY') do not"
    echo " always mean the VALUE next to them is real; likewise, a missed"
    echo " pattern does not guarantee there is no secret. Use this as a"
    echo " starting point for manual verification, not a final verdict."
    echo "======================================================================"
} | tee -a "$REPORT"

echo
echo "${GREEN}Full report written to:${RESET} $REPORT"
