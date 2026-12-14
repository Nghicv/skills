#!/usr/bin/env bash
# Create a new Play upload keystore outside the repo, with a random password that is never printed.
# usage: create_upload_keystore.sh <application-id> [--dir DIR] [--alias NAME] [--env-file PATH] [--dname DN]
set -euo pipefail
umask 077

die() { echo "create_upload_keystore: $*" >&2; exit 1; }
usage() { sed -n 3p "$0" | sed 's/^# //' >&2; exit 64; }

VARS="ANDROID_KEYSTORE_PATH ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_ALIAS ANDROID_KEY_PASSWORD"
app="" dir="" alias_name="upload" env_file="" dname=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dir) dir="${2:?}"; shift 2 ;;
    --alias) alias_name="${2:?}"; shift 2 ;;
    --env-file) env_file="${2:?}"; shift 2 ;;
    --dname) dname="${2:?}"; shift 2 ;;
    -h|--help) usage ;;
    -*) usage ;;
    *) [ -z "$app" ] || usage; app="$1"; shift ;;
  esac
done
[ -n "$app" ] || usage
[[ "$app" =~ ^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$ ]] || die "invalid application id: $app"
[[ "$alias_name" =~ ^[A-Za-z0-9_.-]+$ ]] || die "invalid alias: $alias_name"
command -v keytool >/dev/null || die "keytool not found (install a JDK)"
command -v openssl >/dev/null || die "openssl not found"

absolute() { case "$1" in /*) printf '%s' "$1" ;; *) printf '%s/%s' "$PWD" "$1" ;; esac; }
dir="$(absolute "${dir:-$HOME/.keystores/$app}")"
[ -z "$env_file" ] || env_file="$(absolute "$env_file")"
keystore="$dir/upload.jks"
[ ! -e "$keystore" ] || die "$keystore already exists; refusing to overwrite a keystore"

check_env_file() {
  local file="$1" probe
  probe="$(dirname "$file")"
  while [ ! -d "$probe" ]; do probe="$(dirname "$probe")"; done
  if git -C "$probe" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if git -C "$probe" ls-files --error-unmatch "$file" >/dev/null 2>&1 \
      || ! git -C "$probe" check-ignore -q --no-index "$file"; then
      die "$file is not git-ignored; add it to .gitignore first"
    fi
  fi
  [ -f "$file" ] || return 0
  local var
  for var in $VARS; do
    if grep -Eq "^[[:space:]]*(export[[:space:]]+)?${var}=[\"']?[^\"'[:space:]#]" "$file"; then
      die "$file already sets $var; use the keystore it points to, or clear it first"
    fi
  done
}

upsert_env() {
  local file="$1" tmp var
  mkdir -p "$(dirname "$file")"
  tmp="$(mktemp "$file.XXXXXX")"
  if [ -f "$file" ]; then
    grep -Ev "^[[:space:]]*(export[[:space:]]+)?(ANDROID_KEYSTORE_PATH|ANDROID_KEYSTORE_PASSWORD|ANDROID_KEY_ALIAS|ANDROID_KEY_PASSWORD)=" "$file" >"$tmp" || true
  fi
  for var in $VARS; do printf '%s=%s\n' "$var" "${!var}" >>"$tmp"; done
  chmod 600 "$tmp"
  mv "$tmp" "$file"
}

[ -z "$env_file" ] || check_env_file "$env_file"

mkdir -p "$dir"
chmod 700 "$dir"
dir="$(cd "$dir" && pwd -P)"
keystore="$dir/upload.jks"
KS_PASS="$(openssl rand -base64 48 | LC_ALL=C tr -dc 'A-Za-z0-9' | cut -c1-32)"
[ "${#KS_PASS}" -ge 24 ] || die "could not generate a password"
export KS_PASS

keytool -genkeypair -noprompt -keystore "$keystore" -storetype PKCS12 -alias "$alias_name" \
  -keyalg RSA -keysize 4096 -validity 10000 -dname "${dname:-CN=$app}" \
  -storepass:env KS_PASS -keypass:env KS_PASS >/dev/null 2>"$dir/.keytool.log" \
  || { cat "$dir/.keytool.log" >&2; rm -f "$dir/.keytool.log" "$keystore"; die "keytool failed"; }
rm -f "$dir/.keytool.log"
chmod 600 "$keystore"
keytool -exportcert -rfc -keystore "$keystore" -alias "$alias_name" -storepass:env KS_PASS \
  -file "$dir/upload_certificate.pem" >/dev/null 2>&1
chmod 644 "$dir/upload_certificate.pem"

# shellcheck disable=SC2034  # read through ${!var} in upsert_env
{
  ANDROID_KEYSTORE_PATH="$keystore"
  ANDROID_KEYSTORE_PASSWORD="$KS_PASS"
  ANDROID_KEY_ALIAS="$alias_name"
  ANDROID_KEY_PASSWORD="$KS_PASS"
}
upsert_env "$dir/credentials.env"
[ -z "$env_file" ] || upsert_env "$env_file"

fingerprints="$(keytool -list -v -keystore "$keystore" -alias "$alias_name" -storepass:env KS_PASS 2>/dev/null \
  | grep -E '^[[:space:]]*SHA(1|256):' | sed 's/^[[:space:]]*//')"

echo "keystore:    $keystore (PKCS12, RSA 4096, alias $alias_name, valid 10000 days)"
echo "certificate: $dir/upload_certificate.pem"
echo "credentials: $dir/credentials.env (mode 600)"
[ -z "$env_file" ] || echo "env file:    $env_file (ANDROID_KEYSTORE_PATH, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS, ANDROID_KEY_PASSWORD)"
echo "${fingerprints//SHA256:/SHA-256:}"
echo "Back up upload.jks and credentials.env together (password manager or encrypted backup); the password is not shown anywhere else."
