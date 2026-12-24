import json
import os
import shutil
import sqlite3
import ssl
import subprocess
import time
from contextlib import closing
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

os.umask(0o077)
base = Path('/var/lib/kitchen-maintenance')
base.mkdir(mode=0o700, exist_ok=True)
db = '/var/lib/cookingpup/data/kitchen.sqlite3'
env = dict(line.split('=',1) for line in Path('/etc/cookingpup.env').read_text().splitlines() if '=' in line)
state_file = base / 'state.json'
state = json.loads(state_file.read_text()) if state_file.exists() else {}


def notify(message, all_members=False):
    owners = [(int(uid),) for uid in json.loads(env['KITCHEN_MEMBERS'])] if all_members else [(int(env['KITCHEN_OWNER_ID']),)]
    for owner in owners:
        request = Request('https://api.telegram.org/bot'+env['TELEGRAM_BOT_TOKEN']+'/sendMessage',
                          json.dumps({'chat_id':owner[0],'text':message},ensure_ascii=False).encode(),{'Content-Type':'application/json'})
        with urlopen(request,timeout=15) as response:
            if not json.load(response).get('ok'):
                raise RuntimeError('Telegram notification failed')


def backup():
    day = datetime.now(timezone.utc).date().isoformat()
    target = base / f'kitchen-{day}.sqlite3'
    if not target.exists():
        temp = target.with_suffix('.tmp')
        with closing(sqlite3.connect(db,timeout=30)) as source, closing(sqlite3.connect(temp)) as dest:
            source.backup(dest)
            if dest.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise RuntimeError('Backup integrity check failed')
        os.chmod(temp,0o600)
        temp.replace(target)
    for old in sorted(base.glob('kitchen-????-??-??.sqlite3'))[:-14]:
        old.unlink()


def check():
    failures = []
    container = subprocess.run(['docker','inspect','--format','{{.State.Health.Status}}','cookingpup'], capture_output=True, text=True)
    if container.returncode or container.stdout.strip() != 'healthy':
        failures.append('контейнер HomeKitchen не прошёл healthcheck')
    for service in os.environ.get('KITCHEN_MONITOR_SERVICES','docker,nginx').split(','):
        if subprocess.run(['systemctl','is-active','--quiet',service]).returncode:
            failures.append(service+' остановлен')
    try:
        with urlopen(env['MINI_APP_URL']+'/health',timeout=10) as response:
            if not json.load(response).get('ok'):
                raise RuntimeError()
    except Exception:
        failures.append('HTTPS приложения не отвечает')
    cert = Path('/etc/letsencrypt/live') / urlparse(env['MINI_APP_URL']).hostname / 'fullchain.pem'
    if not cert.exists() or subprocess.run(['openssl','x509','-checkend','604800','-noout','-in',str(cert)],stdout=subprocess.DEVNULL).returncode:
        failures.append('сертификат отсутствует или истекает менее чем через 7 дней')
    free = shutil.disk_usage('/').free
    if free < 2*1024**3:
        failures.append('критически мало места: менее 2 ГБ')
    elif free < 5*1024**3:
        failures.append('на диске осталось менее 5 ГБ')
    memory = {line.split(':',1)[0]: int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if ':' in line and len(line.split()) >= 2}
    counters = state.setdefault('resource_samples', {})
    conditions = {'мало доступной RAM (менее 300 МБ)':memory['MemAvailable']<300*1024,
                  'использовано более 128 МБ swap':memory['SwapTotal']-memory['SwapFree']>128*1024,
                  'длительная нагрузка CPU выше числа ядер':os.getloadavg()[0]>os.cpu_count()}
    for message, active in conditions.items():
        counters[message] = counters.get(message, 0)+1 if active else 0
        if counters[message]>=3: failures.append(message)
    restarts = subprocess.run(['docker','inspect','--format','{{.RestartCount}}','cookingpup'],capture_output=True,text=True)
    if restarts.returncode==0 and restarts.stdout.strip().isdigit() and int(restarts.stdout)>=3:
        failures.append('контейнер перезапускался 3 или более раз')
    try:
        with closing(sqlite3.connect(f'file:{db}?mode=ro',uri=True,timeout=5)) as connection:
            if connection.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise RuntimeError()
    except Exception:
        failures.append('SQLite не прошла проверку целостности')
    wal=Path(db+'-wal')
    if wal.exists() and wal.stat().st_size>32*1024**2: failures.append('журнал SQLite WAL превысил 32 МБ')
    try:
        backup()
    except Exception:
        failures.append('не удалось создать резервную копию')
    return failures


failures = check()
signature = '; '.join(failures)
if signature != state.get('previous',''):
    if signature:
        notify('⚠️ Наша кухня: '+signature)
    elif state.get('previous'):
        notify('✅ Наша кухня: технические проверки снова проходят.')
    state['previous'] = signature
state['checked'] = datetime.now(timezone.utc).isoformat()
now = datetime.now(ZoneInfo('Europe/Moscow'))
week = now.strftime('%G-%V')
if now.weekday()==5 and now.hour==10 and state.get('weekly_reminder') != week:
    notify('🍽️ Пора выбрать меню на следующую неделю. Открой «Кухня», проверь запасы и согласуйте блюда.',all_members=True)
    state['weekly_reminder']=week
temporary=state_file.with_suffix('.tmp')
temporary.write_text(json.dumps(state,ensure_ascii=False))
temporary.replace(state_file)
