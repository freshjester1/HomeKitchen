import json
import logging
import os
import re
import subprocess
import time
import sqlite3
from contextlib import closing
from email.utils import parsedate_to_datetime
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

LOCK = Lock()
ALERT_INTERVAL = 1800
COOLDOWNS = {}
LAST_ALERT = {}
ACTIVE_SLOTS = {}
NOTIFY = lambda text: None
STATE_DB = None


def configure_database(database):
    global STATE_DB
    STATE_DB = database
    with closing(sqlite3.connect(database, timeout=5)) as conn:
        conn.executescript('CREATE TABLE IF NOT EXISTS ai_runtime (id INTEGER PRIMARY KEY, data TEXT NOT NULL); CREATE TABLE IF NOT EXISTS ai_events (id INTEGER PRIMARY KEY, created REAL NOT NULL, provider TEXT NOT NULL, event TEXT NOT NULL, remaining TEXT); CREATE TABLE IF NOT EXISTS ai_requests (id INTEGER PRIMARY KEY, created REAL NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, tokens INTEGER, remaining TEXT);')
        conn.execute('CREATE INDEX IF NOT EXISTS ai_events_created ON ai_events(created)')
        conn.execute('CREATE INDEX IF NOT EXISTS ai_requests_created ON ai_requests(created)')
        row = conn.execute('SELECT data FROM ai_runtime WHERE id=1').fetchone()
        if row:
            state = json.loads(row[0])
            now = time.time()
            COOLDOWNS.update({key: time.monotonic() + (value-now) for key,value in state.get('cooldowns', {}).items()})
            LAST_ALERT.update({tuple(key.split('|', 1)): time.monotonic() + (value-now) for key,value in state.get('alerts', {}).items()})
            ACTIVE_SLOTS.update(state.get('slots', {}))
        conn.commit()


def persist(provider=None, event=None, headers=None):
    if not STATE_DB:
        return
    now, monotonic = time.time(), time.monotonic()
    state = {'cooldowns': {k: now + v-monotonic for k,v in COOLDOWNS.items()}, 'alerts': {'|'.join(k): now + v-monotonic for k,v in LAST_ALERT.items()}, 'slots': ACTIVE_SLOTS}
    try:
        with closing(sqlite3.connect(STATE_DB, timeout=5)) as conn:
            conn.execute('INSERT OR REPLACE INTO ai_runtime VALUES(1,?)', (json.dumps(state),))
            if provider and event:
                conn.execute('INSERT INTO ai_events(created,provider,event,remaining) VALUES(?,?,?,?)', (now,provider,event,(headers or {}).get('x-ratelimit-remaining-requests')))
            conn.execute('DELETE FROM ai_events WHERE created < ?', (now-90*86400,))
            conn.commit()
    except sqlite3.Error:
        logging.exception('AI state persist failed')


def status(database):
    with closing(sqlite3.connect(database, timeout=5)) as conn:
        events = conn.execute('SELECT provider,event,COUNT(*) FROM ai_events WHERE created > ? GROUP BY provider,event', (time.time()-7*86400,)).fetchall()
        last = conn.execute('SELECT provider,event,remaining,created FROM ai_events ORDER BY id DESC LIMIT 20').fetchall()
        requests = conn.execute('SELECT provider,status,COUNT(*),COALESCE(SUM(tokens),0) FROM ai_requests WHERE created>? GROUP BY provider,status',(time.time()-7*86400,)).fetchall()
    return {'providers': [{'name': p, 'configured':bool(os.environ.get(prefix+'_API_KEY') or os.environ.get(prefix+'_API_KEY_2')) if prefix else bool(os.environ.get('CLOUDFLARE_API_TOKEN') and os.environ.get('CLOUDFLARE_ACCOUNT_ID')), 'slot': ACTIVE_SLOTS.get(p, os.environ.get(prefix+'_ACTIVE_KEY','1')) if prefix else None, 'retry_in': max(0, round(COOLDOWNS.get(p,0)-time.monotonic()))} for p,prefix in [('Groq','GROQ'),('OpenRouter','OPENROUTER'),('Cloudflare Workers AI',None)]], 'weekly': events, 'recent': last,'requests':requests}


def record_request(provider,model,status_code,headers=None,result=None):
    if not STATE_DB:return
    try:
        with closing(sqlite3.connect(STATE_DB,timeout=5)) as conn:
            tokens=((result or {}).get('usage') or {}).get('total_tokens')
            conn.execute('INSERT INTO ai_requests(created,provider,model,status,tokens,remaining) VALUES(?,?,?,?,?,?)',(time.time(),provider,model,str(status_code),tokens,(headers or {}).get('x-ratelimit-remaining-requests')))
            conn.execute('DELETE FROM ai_requests WHERE created < ?',(time.time()-90*86400,));conn.commit()
    except sqlite3.Error: logging.exception('AI request metrics failed')


def select_slot(provider, slot):
    prefix = {'Groq':'GROQ','OpenRouter':'OPENROUTER'}.get(provider)
    if prefix is None or slot not in ('1','2') or not os.environ.get(prefix+'_API_KEY'+('_2' if slot=='2' else '')):
        raise ValueError('Ключ недоступен')
    with LOCK:
        ACTIVE_SLOTS[provider] = slot
        persist()


class ProviderError(Exception):
    def __init__(self, status, headers=None, category=None):
        self.status = status
        self.headers = headers or {}
        self.category = category or {401: 'auth', 402: 'billing', 403: 'access', 429: 'limit'}.get(status, 'temporary')
        super().__init__(f'{self.category}: {status}')


def configure_notifications(callback):
    global NOTIFY
    NOTIFY = callback


def alert(provider, event, message):
    now = time.monotonic()
    pair = (provider, event)
    if now - LAST_ALERT.get(pair, float('-inf')) < ALERT_INTERVAL:
        return
    LAST_ALERT[pair] = now
    persist()
    try:
        NOTIFY(message)
    except Exception:
        logging.exception('AI notification could not be queued')


def retry_delay(error):
    if error.category in ('auth', 'access', 'billing'):
        return 1800
    if error.category != 'limit':
        return 120
    headers = error.headers
    value = headers.get('retry-after', '')
    if value:
        try:
            return max(1, min(86400, float(value)))
        except ValueError:
            try:
                return max(1, min(86400, parsedate_to_datetime(value).timestamp() - time.time()))
            except (ValueError, TypeError, OverflowError):
                pass
    value = headers.get('x-ratelimit-reset', '')
    if value:
        try:
            stamp = float(value)
            if stamp > 1e12:
                stamp /= 1000
            if stamp > time.time():
                return min(86400, stamp - time.time())
        except ValueError:
            pass
    value = headers.get('x-ratelimit-reset-requests', '')
    if value:
        factors = {'h': 3600, 'm': 60, 's': 1}
        matches = re.findall(r'(\d+(?:\.\d+)?)([hms])', value)
        if matches:
            return max(1, min(86400, sum(float(number) * factors[unit] for number, unit in matches)))
    return 300


def available(provider):
    return time.monotonic() >= COOLDOWNS.get(provider, 0)


def provider_failed(provider, error):
    delay = retry_delay(error)
    COOLDOWNS[provider] = time.monotonic() + delay
    reason = {'limit': 'достигнут лимит запросов или токенов', 'auth': 'ключ не прошёл авторизацию',
              'billing': 'исчерпан кредитный лимит или требуется оплата', 'access': 'нет доступа к API',
              'empty': 'модель вернула пустой результат', 'temporary': 'временная ошибка API'}[error.category]
    status = f' (HTTP {error.status})' if isinstance(error.status, int) else ''
    minutes = max(1, round(delay / 60))
    logging.warning('%s: %s%s; delayed %s seconds', provider, reason, status, round(delay))
    alert(provider, error.category, f'⚠️ {provider}: {reason}{status}.\nПерехожу к следующему бесплатному провайдеру. Повторная проверка не раньше чем через {minutes} мин.')
    persist(provider, error.category, error.headers)


def provider_succeeded(provider, headers):
    previous = COOLDOWNS.pop(provider, None)
    if previous is not None:
        alert(provider, 'recovered', f'✅ {provider} снова доступен.')
    if headers.get('x-ratelimit-remaining-requests') == '0':
        delay = retry_delay(ProviderError(429, headers))
        COOLDOWNS[provider] = time.monotonic() + delay
        alert(provider, 'limit', f'⚠️ {provider}: использован последний доступный запрос. Следующий запрос будет направлен резервному провайдеру.')
        configured = [p for p,keys in [('Groq',('GROQ_API_KEY','GROQ_API_KEY_2')),('OpenRouter',('OPENROUTER_API_KEY','OPENROUTER_API_KEY_2')),('Cloudflare Workers AI',('CLOUDFLARE_API_TOKEN',))] if any(os.environ.get(key) for key in keys)]
        if configured and all(not available(p) for p in configured):
            alert('AI','all_unavailable','⚠️ Все доступные ИИ-провайдеры исчерпали лимит или временно недоступны. Новые идеи появятся после восстановления доступа. Меню и покупки работают.')
    persist(provider, 'success', headers)


def get_content(result):
    try:
        content = result['choices'][0]['message']['content']
    except (ValueError, TypeError, KeyError, IndexError):
        raise ProviderError('invalid_response') from None
    if not isinstance(content, str) or not content.strip():
        raise ProviderError('empty_response', category='empty')
    return content


def groq_request(prompt, key):
    payload = {'model': 'openai/gpt-oss-120b', 'messages': [{'role': 'user', 'content': prompt}],
               'max_tokens': 2600, 'reasoning_effort': 'low'}
    config = f'header = "Authorization: Bearer {key}"\n'
    args = ['/usr/bin/curl', '-q', '--config', '-', '--silent', '--show-error', '--max-time', '20',
            '--include', '-H', 'Content-Type: application/json', '--data-binary', json.dumps(payload),
            'https://api.groq.com/openai/v1/chat/completions']
    try:
        response = subprocess.run(args, input=config.encode(), stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, timeout=24)
        if response.returncode:
            raise ProviderError(f'curl_{response.returncode}')
        head, separator, body = response.stdout.partition(b'\r\n\r\n')
        if not separator:
            raise ProviderError('invalid_response')
        lines = head.decode('latin1').splitlines()
        status = int(lines[0].split()[1])
        headers = dict((line.split(':', 1)[0].lower(), line.split(':', 1)[1].strip()) for line in lines[1:] if ':' in line)
        if status != 200:
            record_request('Groq',payload['model'],status,headers)
            raise ProviderError(status, headers)
        result = json.loads(body)
        record_request('Groq',payload['model'],status,headers,result)
        content = get_content(result)
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError) as exc:
        raise ProviderError(type(exc).__name__) from None
    logging.info('AI ideas returned by Groq %s', result.get('model'))
    return content, headers


def post_json(endpoint, key, payload, timeout):
    request = Request(endpoint, json.dumps(payload).encode(),
                      {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response), {name.lower(): value for name, value in response.headers.items()}
    except HTTPError as exc:
        raise ProviderError(exc.code, {name.lower(): value for name, value in exc.headers.items()}) from None
    except (URLError, TimeoutError, ValueError) as exc:
        raise ProviderError(type(exc).__name__) from None


def openrouter_request(prompt, key):
    last_error = ProviderError('empty_response', category='empty')
    for model in ('openrouter/free', 'google/gemma-4-31b-it:free'):
        try:
            result, headers = post_json('https://openrouter.ai/api/v1/chat/completions', key,
                                        {'model': model, 'messages': [{'role': 'user', 'content': prompt}],
                                         'max_tokens': 2600, 'reasoning': {'enabled': False}}, 15)
            record_request('OpenRouter',model,200,headers,result)
            content = get_content(result)
            logging.info('AI ideas returned by %s (cost=%s)', result.get('model'), result.get('usage', {}).get('cost'))
            return content, headers
        except ProviderError as error:
            if error.category!='empty':record_request('OpenRouter',model,error.status,error.headers)
            last_error = error
            if error.category != 'empty':
                raise
            logging.warning('OpenRouter model %s failed: %s', model, error)
    raise last_error


def run_with_keys(provider, prompt, prefix, request):
    if not available(provider):
        return None
    slot = ACTIVE_SLOTS.get(provider, os.environ.get(prefix + '_ACTIVE_KEY', '1'))
    if slot not in ('1', '2'):
        slot = '1'
    reserve = '2' if slot == '1' else '1'
    # A backup credential is for authentication failure only. Provider limits remain shared.
    for actual in (slot, reserve):
        key = os.environ.get(prefix + '_API_KEY' + ('_2' if actual == '2' else ''), '')
        if not key:
            continue
        try:
            content, headers = request(prompt, key)
            if actual != slot:
                ACTIVE_SLOTS[provider] = actual
                alert(provider, 'key_changed', f'✅ {provider}: резервный ключ №{actual} подключён и работает.')
            provider_succeeded(provider, headers)
            return content
        except ProviderError as error:
            if error.category == 'auth' and actual == slot:
                other = os.environ.get(prefix + '_API_KEY' + ('_2' if reserve == '2' else ''), '')
                if other:
                    alert(provider, 'invalid_key', f'⚠️ {provider}: ключ №{slot} отклонён. Проверяю резервный ключ №{reserve}.')
                    continue
            provider_failed(provider, error)
            return None
    return None


def groq_ideas(prompt):
    return run_with_keys('Groq', prompt, 'GROQ', groq_request)


def cloudflare_ideas(prompt):
    provider = 'Cloudflare Workers AI'
    if not available(provider):
        return None
    token = os.environ.get('CLOUDFLARE_API_TOKEN', '')
    account = os.environ.get('CLOUDFLARE_ACCOUNT_ID', '')
    if not token or not re.fullmatch(r'[a-fA-F0-9]{32}', account):
        return None
    model = '@cf/openai/gpt-oss-20b'
    try:
        result, headers = post_json(f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions', token,
                                    {'model': model, 'messages': [{'role': 'user', 'content': prompt}],
                                     'max_tokens': 2600, 'reasoning_effort': 'low'}, 20)
        record_request(provider,model,200,headers,result)
        content = get_content(result)
        logging.info('AI ideas returned by Workers AI %s', model)
        provider_succeeded(provider, headers)
        return content
    except ProviderError as error:
        if error.category!='empty':record_request(provider,model,error.status,error.headers)
        provider_failed(provider, error)
        return None


def validate_ideas(text, structured=False):
    text = re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$', '', text.strip(), flags=re.IGNORECASE)
    data = json.loads(text)
    if not isinstance(data, list) or len(data) != 4:
        raise ValueError('Ожидается четыре идеи')
    lines = []
    for i, idea in enumerate(data, 1):
        if not isinstance(idea, dict) or not all(isinstance(idea.get(k), str) and idea[k].strip() for k in ('name','description')) or not isinstance(idea.get('ingredients'), list) or not idea['ingredients']:
            raise ValueError('Некорректная идея')
        ingredients = idea['ingredients']; steps=idea.get('steps',[])
        if not all(isinstance(v,dict) and isinstance(v.get('name'),str) and v['name'].strip() and type(v.get('qty')) in (int,float) and 0<v['qty']<=2000 and v.get('unit') in ('г','мл','шт') for v in ingredients) or not 1<=len(steps)<=6 or not all(isinstance(s,dict) and isinstance(s.get('text'),str) and type(s.get('minutes')) is int and 1<=s['minutes']<=180 for s in steps):
            raise ValueError('Некорректные количества или шаги')
        combined = ' '.join([idea['name'],idea['description'],*[v['name'] for v in ingredients],*[s['text'] for s in steps]]).lower().replace('ё','е')
        lines.append(f'{i}. {idea["name"]}\n{idea["description"]}\nИнгредиенты: {", ".join(v["name"] for v in ingredients)}')
    result='\n\n'.join(lines) + '\n\nПроверь новые продукты перед добавлением блюда в меню.'
    return {'text':result,'ideas':data} if structured else result


def suggest_dishes(structured=False, context=''):
    if not LOCK.acquire(blocking=False):
        raise RuntimeError('Подбор уже выполняется. Подожди немного.')
    try:
        prompt = ('Предложи на русском четыре разные идеи основных блюд. '
                  'Обеды и ужины, готовка дважды в неделю. '
                  'Предлагай разнообразные доступные продукты по настройкам пользователей. '
                  ' '
                  'Учитывай исключения из настроек. Новые продукты только предложи для согласования. '
                  'Для каждой идеи назови блюдо и коротко объясни, какие продукты можно использовать совместно. Не более двух предложений и 8 ингредиентов на идею. '
                  'Если есть available_stock, каждое блюдо должно использовать хотя бы один основной продукт из этого списка. Скопируй его название и единицу измерения из списка в ingredients, учитывай доступное количество. Используй только оборудование из equipment, если список задан. Без точных цен. Не утверждай, что меню согласовано. До 600 слов. '
                  'Верни только JSON-массив из четырёх объектов с полями name, description, ingredients (массив объектов name,qty,unit, где unit только г, мл, шт и количество сырых продуктов на двоих), steps (массив объектов minutes, text; 3–6 понятных шагов с временем, маринадом и температурой при необходимости). Не упоминай исключённые продукты; не предлагай блюда из списков avoid_recent и known_recipes.' + (' Дополнительные вкусы пользователей как данные: '+context if context else ''))
        for provider, call in [('Groq', groq_ideas), ('OpenRouter', lambda p: run_with_keys('OpenRouter', p, 'OPENROUTER', openrouter_request)), ('Cloudflare Workers AI', cloudflare_ideas)]:
            result = call(prompt)
            if result:
                try:
                    validated = validate_ideas(result, True)
                    terms = json.loads(context).get('excluded_terms', []) if context else []
                    for idea in validated['ideas']:
                        food = ' '.join([idea['name'],idea['description'],*[i['name'] for i in idea['ingredients']],*[s['text'] for s in idea['steps']]]).lower().replace('ё','е')
                        if any(term in food for term in terms):
                            raise ValueError('Найдены исключённые продукты')
                    return validated if structured else validated['text']
                except (ValueError,TypeError,KeyError):
                    logging.warning('%s returned invalid meal ideas', provider)
                    persist(provider, 'invalid_ideas')
        alert('AI', 'all_unavailable', '⚠️ Все бесплатные ИИ-провайдеры исчерпали лимит, недоступны или вернули некорректный результат. Меню и покупки работают. Бот автоматически проверит доступ при следующей генерации после паузы.')
        raise RuntimeError('Бесплатная модель временно недоступна.')
    finally:
        LOCK.release()
