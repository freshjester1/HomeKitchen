#!/bin/bash
set -Eeuo pipefail
umask 077
ROOT=/opt/cookingpup
DATA=/var/lib/cookingpup/data
BACKUP=/var/lib/cookingpup/backups
CURRENT=$ROOT/current.env
COMPOSE=(docker compose --project-name cookingpup --file "$ROOT/compose.yaml" --env-file "$CURRENT")
command=${1:?stage or activate or update or status}
tag=${2:-}
if [[ "$command" != status ]]; then
  [[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo 'Invalid release tag'; exit 2; }
fi
version=${tag#v}
mkdir -p "$ROOT/releases" "$BACKUP"
chmod 700 "$BACKUP"
exec 9>/run/lock/cookingpup-deploy.lock
flock -n 9 || { echo 'Deployment already in progress'; exit 1; }

stage() {
  local archive=${1:?release archive} expected=${2:?SHA256}
  if (( $(df -Pk "$ROOT" | awk 'NR==2 {print $4}') < 2097152 )); then echo "Less than 2 GB free; deployment cancelled" >&2; return 1; fi
  [[ "$expected" =~ ^[0-9a-fA-F]{64}$ ]] || { echo 'Invalid SHA256'; return 1; }
  printf '%s  %s\n' "$expected" "$archive" | sha256sum --check --status
  local dest="$ROOT/releases/$tag"
  if [[ -e "$dest" ]]; then
    [[ -f "$dest/.archive.sha256" ]] && [[ "$(cat "$dest/.archive.sha256")" == "$expected" ]] || { echo 'Release tag already staged with different content'; return 1; }
  else
    local staging
    staging=$(mktemp -d "$ROOT/releases/.stage.XXXXXX")
    python3 - "$archive" "$staging" "$version" <<'PY'
import sys, tarfile
from pathlib import Path
archive, dest, version = sys.argv[1:]
with tarfile.open(archive, 'r:gz') as tar:
    tar.extractall(dest, filter='data')
if (Path(dest)/'VERSION').read_text().strip() != version:
    raise SystemExit('Release archive VERSION does not match tag')
PY
    printf '%s\n' "$expected" > "$staging/.archive.sha256"
    mv "$staging" "$dest"
  fi
  echo "Building release $tag while current service is running"
  docker build --network=host --label "org.opencontainers.image.version=$version" -t "cookingpup:$version" "$dest"
}

stage_image() {
  local archive=${1:?Docker image archive} expected=${2:?SHA256} revision=${3:?Git commit}
  [[ "$expected" =~ ^[0-9a-fA-F]{64}$ && "$revision" =~ ^[0-9a-fA-F]{40}$ ]] || { echo 'Invalid image checksum or commit'; return 1; }
  (( $(df -Pk "$ROOT" | awk 'NR==2 {print $4}') >= 2097152 )) || { echo 'Less than 2 GB free'; return 1; }
  printf '%s  %s\n' "$expected" "$archive" | sha256sum --check --status
  local dest="$ROOT/releases/$tag"
  mkdir -p "$dest"
  if [[ -f "$dest/.image.sha256" ]] && [[ "$(cat "$dest/.image.sha256")" != "$expected" ]]; then
    echo 'Release tag already staged with a different image'; return 1
  fi
  echo "Loading prebuilt Docker image for $tag (no server-side build)"
  docker load --input "$archive"
  [[ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "cookingpup:$version")" == linux/amd64 ]]
  [[ "$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.version"}}' "cookingpup:$version")" == "$version" ]]
  [[ "$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "cookingpup:$version")" == "$revision" ]]
  printf '%s\n' "$expected" > "$dest/.image.sha256"
}

healthy() {
  local status
  for _ in $(seq 1 30); do
    status=$(docker inspect --format '{{.State.Health.Status}}' cookingpup 2>/dev/null || true)
    if [[ "$status" == healthy ]] && curl -fsS --max-time 3 http://127.0.0.1:8765/health >/dev/null; then
      return 0
    fi
    sleep 2
  done
  return 1
}

backup_db() {
  local target=$1
  python3 - "$DATA/kitchen.sqlite3" "$target" <<'PY'
import sqlite3,sys,os
with sqlite3.connect(sys.argv[1]) as src,sqlite3.connect(sys.argv[2]) as dst:
    src.backup(dst)
    assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
os.chmod(sys.argv[2],0o600)
PY
}


retain_releases() {
  python3 - "$ROOT" "$BACKUP" "$version" "${1:-}" <<'PYRET'
import re,sys,subprocess,shutil
from pathlib import Path
root,backups=map(Path,sys.argv[1:3]); current,previous=sys.argv[3:5]
valid=lambda v: bool(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v))
ledger=root/'successful-releases.txt'
prior=ledger.read_text().splitlines() if ledger.exists() else []
keep=list(dict.fromkeys(v for v in [current,previous,*prior] if valid(v)))[:3]
assert current in keep
pending=ledger.with_suffix('.tmp');pending.write_text('\n'.join(keep)+'\n');pending.replace(ledger)
for path in (root/'releases').iterdir():
    if path.is_symlink() or not path.is_dir() or not path.name.startswith('v') or not valid(path.name[1:]) or path.name[1:] in keep:continue
    image='cookingpup:'+path.name[1:]
    exists=subprocess.run(['docker','image','inspect',image],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    if exists and subprocess.run(['docker','image','rm',image]).returncode:continue
    shutil.rmtree(path)
for path in sorted(backups.glob('before-v*-*.sqlite3'),key=lambda f:f.name.rsplit('-',1)[-1],reverse=True)[5:]:
    if path.is_file() and not path.is_symlink() and re.fullmatch(r'before-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]{8}T[0-9]{6}Z\.sqlite3',path.name):path.unlink()
print('Release retention: current + up to two previous; five pre-update backups')
PYRET
}

switch_release() {
  [[ -f /etc/cookingpup.env && -f "$DATA/kitchen.sqlite3" ]] || { echo 'Missing migrated configuration/database'; return 1; }
  docker image inspect "cookingpup:$version" >/dev/null
  docker run --rm --network none --read-only --tmpfs /tmp:size=32m --cap-drop ALL --security-opt no-new-privileges --memory 200m --cpus .3 "cookingpup:$version" python -c 'from pathlib import Path; import subprocess; p=Path("tests/test_polling.py"); p=p if p.is_file() else Path("test_polling.py"); subprocess.run(["python",str(p)],check=True) if p.is_file() else None'
  # Run an isolated config/database smoke test without Telegram polling.
  docker run --rm --network host --read-only --tmpfs /tmp:size=32m --cap-drop ALL --security-opt no-new-privileges --memory 200m --cpus .3 --env-file /etc/cookingpup.env -e KITCHEN_DB=/tmp/preflight.sqlite3 "cookingpup:$version" python -c 'from config import validate; validate(); import bot; assert bot.DB.execute("PRAGMA quick_check").fetchone()[0]=="ok"'
  local previous='' backup=''
  if [[ -f "$CURRENT" ]]; then
    previous=$(cut -d= -f2- "$CURRENT")
    if [[ "$previous" == "$version" ]] && healthy; then
      echo "Already running $tag"; return 0
    fi
    "${COMPOSE[@]}" stop app
    backup="$BACKUP/before-$tag-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"
    if ! backup_db "$backup"; then
      "${COMPOSE[@]}" up -d --no-build
      echo "Backup failed; previous release restarted" >&2
      return 1
    fi
  fi
  printf 'COOKINGPUP_VERSION=%s\n' "$version" > "$CURRENT.tmp"
  mv "$CURRENT.tmp" "$CURRENT"
  if "${COMPOSE[@]}" up -d --no-build && healthy; then
    echo "Healthy: $tag"
    retain_releases "$previous" || echo "Retention warning: check manually" >&2
    return 0
  fi
  echo "Release failed health check" >&2
  "${COMPOSE[@]}" stop app || true
  if [[ -n "$previous" ]]; then
    # Restore pre-upgrade snapshot only after the failed container has stopped.
    python3 - "$backup" "$DATA/kitchen.sqlite3" <<'PY'
import sqlite3,sys,os
with sqlite3.connect(sys.argv[1]) as src,sqlite3.connect(sys.argv[2]) as dst:
    src.backup(dst)
    assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
os.chown(sys.argv[2],10001,10001)
PY
    printf 'COOKINGPUP_VERSION=%s\n' "$previous" > "$CURRENT"
    "${COMPOSE[@]}" up -d --no-build
    healthy && echo "Rolled back to v$previous"
  fi
  return 1
}

case "$command" in
  stage) stage "${3:?}" "${4:?}" ;;
  update-image) stage_image "${3:?}" "${4:?}" "${5:?}"; switch_release; archive=$(realpath "$3"); if [[ "$archive" == "/root/cookingpup-migration/image-$tag.tar.gz" ]]; then rm -f -- "$archive"; fi ;;
  activate) switch_release ;;
  update) stage "${3:?}" "${4:?}"; switch_release; archive=$(realpath "$3"); if [[ "$archive" == "/root/cookingpup-migration/release-$tag.tar.gz" ]]; then rm -f -- "$archive"; fi ;;
  status) if [[ -f "$CURRENT" ]]; then cat "$CURRENT"; "${COMPOSE[@]}" ps; else echo 'No activated release'; fi ;;
  *) echo 'Usage: cookingpup-deploy {stage|activate|update|update-image|status} [tag] [archive] [SHA256] [commit]'; exit 2 ;;
esac
