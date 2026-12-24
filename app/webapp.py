import hashlib
import os
from config import owner_id, VERSION_FILE, WEB_DIR
import hmac
import json
import sqlite3
import time
import secrets
import shutil
from threading import Lock
from collections import defaultdict, deque
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import date,timedelta
from urllib.parse import parse_qsl, urlparse, parse_qs
from planner import load_plan, save_plan, history, restore_plan, week_start, preview_history, drafts, activate_due_draft, delete_history, SKIP, MEALS
from ai import suggest_dishes, status
import features
from photo_assets import PHOTO_DIR, manifest, recipe_photo


def authenticate(init_data, token):
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    signature = values.pop('hash', '')
    check = '\n'.join(f'{key}={value}' for key, value in sorted(values.items()))
    secret = hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not signature or not hmac.compare_digest(signature, expected):
        return None
    try:
        age = time.time() - int(values['auth_date'])
        return int(json.loads(values['user'])['id']) if -60 <= age < 86400 else None
    except (ValueError, KeyError, TypeError):
        return None


def serve(token, database, ready=None, health_probe=None):
    installed = VERSION_FILE.read_text(encoding='utf-8').strip()
    latest_file = Path(database).parent / 'latest-release.txt'
    def version_info():
        try: latest=latest_file.read_text(encoding='utf-8').strip().removeprefix('v')
        except OSError: latest=installed
        def parts(value):
            try: return tuple(int(item) for item in value.split('.'))
            except ValueError: return (0,)
        return {'installed':installed,'available':latest if parts(latest)>parts(installed) else None}
    page = (WEB_DIR / 'miniapp.html').read_bytes().replace(b'__APP_VERSION__',installed.encode()).replace(b'/features.js?v=VERSION',('/features.js?v='+installed).encode())
    script = (WEB_DIR / 'features_ui.js').read_bytes()
    # Ship the first-party client code with the page to eliminate an additional round-trip.
    page=page.replace(('<script src="/features.js?v='+installed+'"></script>').encode(),b'<script>'+script+b'</script>')
    photo = (WEB_DIR / 'dishes.jpg').read_bytes()
    observer = sqlite3.connect(database, timeout=5, check_same_thread=False)
    observer_lock = Lock()
    idea_lock = Lock()
    metrics_lock = Lock()
    metrics = {'requests':0,'milliseconds':0.0}
    timings=defaultdict(lambda:deque(maxlen=128))
    request_windows={}
    instance = secrets.token_hex(8)

    def etag(user):
        with observer_lock:
            version = observer.execute('PRAGMA data_version').fetchone()[0]
        try: photo_version=(PHOTO_DIR/'generated-manifest.json').stat().st_mtime_ns
        except OSError:photo_version=0
        return f'"{instance}-{version}-{user}-{week_start()}-{photo_version}-{version_info()["available"]}"'

    class Handler(BaseHTTPRequestHandler):
        def handle_one_request(self):
            started=time.monotonic()
            try:super().handle_one_request()
            finally:
                with metrics_lock:
                    metrics['requests']+=1
                    elapsed=(time.monotonic()-started)*1000
                    metrics['milliseconds']+=elapsed
                    path=urlparse(getattr(self,'path','')).path
                    if path.startswith('/api/') and len(path)<80:
                        if path in timings or len(timings)<40:timings[path].append(elapsed)

        def log_message(self, *_):
            pass

        def reply(self, status, value, mime='application/json', tag=None, cache='no-store'):
            body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type', mime + '; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', cache)
            self.send_header('X-Content-Type-Options', 'nosniff')
            if tag:
                self.send_header('ETag', tag)
            self.end_headers()
            self.wfile.write(body)

        def authorized(self, conn):
            auth = self.headers.get('Authorization', '')
            if not auth.startswith('Telegram '):
                return None
            user = authenticate(auth[9:], token)
            self.user_id = user
            row = conn.execute('SELECT name FROM member WHERE id=?', (user,)).fetchone() if user else None
            if not row:return None
            now=time.monotonic()
            with metrics_lock:
                start,count=request_windows.get(user,(now,0))
                if now-start>=60:start,count=now,0
                if count>=120:
                    self.rate_limited=True
                    return None
                request_windows[user]=(start,count+1)
            return row[0]

        def data(self, conn):
            conn.execute('BEGIN')
            try:
                shop = conn.execute('SELECT id,name,amount,bought FROM shopping ORDER BY id').fetchall()
                plan = load_plan(conn)
                return {'version':version_info(),'shop':shop,'plan':plan,'history':history(conn),'drafts':drafts(conn),'features':features.snapshot(conn,self.user_id,plan,shop),'weeks':[week_start(),week_start(date.today()+timedelta(days=7))]}
            finally:
                conn.rollback()

        def edit_conflict(self):
            self.reply(409,{'error':'Данные изменились на другом устройстве. Обновите экран перед сохранением.'})
            return False

        def begin_write(self,conn,expected=None):
            conn.execute('BEGIN IMMEDIATE')
            expected=expected or self.headers.get('If-Match')
            if expected and expected!=etag(self.user_id):
                conn.rollback()
                return self.edit_conflict()
            return True

        def mutation_reply(self,conn):
            tag=etag(self.user_id)
            return self.reply(200,dict(self.data(conn),owner=self.user_id==owner_id()),tag=tag)

        def idea_reply(self,conn,result,stock_only):
            pantry=features.free_pantry(conn) if stock_only else None
            ideas=[]
            for idea in result['ideas']:
                if pantry is not None:
                    details=features.idea_stock_details(idea['ingredients'],pantry)
                    if details is None:
                        continue
                    idea={**idea,'stock':details}
                ideas.append({**idea,'photo':recipe_photo(idea['name'],[item['name'] for item in idea['ingredients']])})
            text=(result['text'] if ideas or not result['ideas']
                  else 'ИИ не предложил блюд, которые используют свободные запасы.')
            return self.reply(200,{**result,'ideas':ideas,'text':text})

        def do_GET(self):
            if self.path == '/':
                return self.reply(200, page, 'text/html')
            if urlparse(self.path).path == '/features.js':
                cache='public, max-age=86400' if parse_qs(urlparse(self.path).query).get('v')==[installed] else 'no-store'
                return self.reply(200, script, 'application/javascript',cache=cache)
            if self.path == '/dishes.jpg':
                self.send_response(200)
                self.send_header('Content-Type','image/jpeg')
                self.send_header('Content-Length',str(len(photo)))
                self.send_header('Cache-Control','public, max-age=86400')
                self.end_headers();self.wfile.write(photo)
                return
            if self.path.startswith('/photos/'):
                name=self.path.removeprefix('/photos/')
                if not any(item['file']==name for item in manifest().values()):
                    return self.reply(404,{})
                try: content=(PHOTO_DIR/name).read_bytes()
                except OSError:return self.reply(404,{})
                self.send_response(200)
                self.send_header('Content-Type','image/png' if name.endswith('.png') else 'image/jpeg')
                self.send_header('Content-Length',str(len(content)))
                self.send_header('Cache-Control','public, max-age=86400')
                self.send_header('X-Content-Type-Options','nosniff')
                self.end_headers();self.wfile.write(content)
                return
            if self.path == '/health':
                if health_probe is not None and not health_probe():return self.reply(503,{'ok':False})
                try:
                    with closing(sqlite3.connect(database,timeout=2)) as health_db:
                        if not health_db.execute('SELECT id FROM weekly_plan WHERE id=1').fetchone():raise sqlite3.Error('Missing active plan')
                except sqlite3.Error:return self.reply(503,{'ok':False})
                return self.reply(200, {'ok': True})
            if urlparse(self.path).path not in ('/api/state','/api/settings','/api/catalog','/api/history/preview','/api/statistics','/api/stock-ideas','/api/recipe/photo','/api/shopping/prices'):
                return self.reply(404, {})
            with closing(sqlite3.connect(database, timeout=5)) as conn:
                role = self.authorized(conn)
                if not role:
                    return self.reply(429,{'error':'Слишком много запросов. Попробуйте через минуту.'}) if getattr(self,'rate_limited',False) else self.reply(403, {})
                if self.path == '/api/settings':
                    if self.user_id!=owner_id():return self.reply(403,{})
                    result=status(database)
                    with metrics_lock: result['system']={'database_bytes':Path(database).stat().st_size,'free_bytes':shutil.disk_usage(Path(database).parent).free,'request_count':metrics['requests'],'average_ms':round(metrics['milliseconds']/max(1,metrics['requests']),2),'endpoints':{path:{'samples':len(values),'p95_ms':round(sorted(values)[int(.95*(len(values)-1))],1)} for path,values in timings.items() if values}}
                    return self.reply(200,result)
                if urlparse(self.path).path == '/api/history/preview':
                    try:
                        plan=preview_history(conn,int(parse_qs(urlparse(self.path).query)['id'][0]))
                        allowed={r[0] for r in features.eligible(conn)}
                        plan['blocked']=sorted({d.get(m,SKIP) for d in plan['days'] for m in MEALS if d.get(m,SKIP)!=SKIP and d.get(m,SKIP) not in allowed})
                        return self.reply(200,plan)
                    except (ValueError,KeyError,IndexError):return self.reply(404,{'error':'История не найдена'})
                if urlparse(self.path).path=='/api/stock-ideas':
                    try:
                        params=parse_qs(urlparse(self.path).query)
                        optional=lambda key: int(params[key][0]) if key in params else None
                        return self.reply(200,features.stock_ideas(conn,optional('count') or 5,optional('people'),optional('budget'),optional('minutes'),free=True))
                    except ValueError:return self.reply(400,{'error':'Количество вариантов'})
                if urlparse(self.path).path=='/api/recipe/photo':
                    name=parse_qs(urlparse(self.path).query).get('name',[''])[0]
                    row=conn.execute('SELECT mime,content FROM recipe_photos WHERE recipe=?',(name,)).fetchone()
                    return self.reply(200,row[1],row[0],cache='private, max-age=3600') if row else self.reply(404,{})
                if self.path == '/api/statistics':return self.reply(200,features.statistics(conn))
                if self.path == '/api/shopping/prices':return self.reply(200,features.price_history(conn))
                if self.path == '/api/catalog':
                    return self.reply(200,features.catalog_view(conn,self.user_id))
                tag = etag(self.user_id)
                if self.headers.get('If-None-Match') == tag:
                    return self.reply(304,b'',tag=tag)
                self.reply(200, dict(self.data(conn), owner=self.user_id==owner_id()),tag=tag)

        def do_POST(self):
            actions = {'/api/inventory/undo':features.undo_inventory, '/api/inventory/minimum':features.minimum_stock, '/api/inventory/topups':lambda c,d:features.stock_topups(c,True), '/api/cook/timer':lambda c,d:features.cooking_timer(c,self.user_id,d), '/api/stock/action':features.stock_action, '/api/stock/consume':features.consume_spontaneous, '/api/menu/choose':features.choose_menu_option, '/api/history/delete':lambda c,d:delete_history(c,d['ids']), '/api/preferences':lambda c,d: features.save_preferences(c,self.user_id,d), '/api/kitchen':features.save_config, '/api/inventory':features.save_inventory, '/api/inventory/lot':features.save_lot, '/api/packaging':features.save_package, '/api/replace':lambda c,d:features.replace_dish(c,d['old'],d['new']), '/api/meal/edit':features.edit_meals, '/api/rating':lambda c,d:features.rate(c,self.user_id,d), '/api/progress':features.progress, '/api/receive':lambda c,d:features.receive_purchases(c), '/api/receive/partial':features.receive_partial, '/api/shop/extra':features.save_extra_purchase, '/api/week/confirm':features.approve_week, '/api/finish':features.finish_batch, '/api/cook/start':features.start_batch, '/api/cost':features.actual_cost, '/api/recipes':features.save_recipe, '/api/recipe/favorite':lambda c,d:features.favorite_recipe(c,self.user_id,d), '/api/recipe/photo':features.save_recipe_photo, '/api/ideas/reject':features.reject_idea, '/api/reminders':lambda c,d:features.save_reminders(c,self.user_id,d), '/api/consume':features.consume, '/api/consume/carried':features.consume_carried, '/api/ready':features.update_ready}
            if self.path not in ('/api/shop', '/api/plan', '/api/ideas', '/api/history/restore', '/api/menu/options', *actions):
                return self.reply(404, {})
            with closing(sqlite3.connect(database, timeout=5)) as conn:
                role = self.authorized(conn)
                if not role:
                    return self.reply(429,{'error':'Слишком много запросов. Попробуйте через минуту.'}) if getattr(self,'rate_limited',False) else self.reply(403, {})
                if self.path == '/api/ideas':
                    try:
                        length=int(self.headers.get('Content-Length','0'))
                        if not 0<length<1024: raise ValueError('Некорректный запрос')
                        options=json.loads(self.rfile.read(length))
                        force=options.get('force') is True
                        stock_only=options.get('stock') is True
                        if stock_only:
                            stock=[{'name':name,'quantity':qty,'unit':unit}
                                   for name,(qty,unit) in sorted(features.free_pantry(conn).items()) if qty>0]
                            if not stock:
                                return self.reply(200,{'ideas':[],'text':'Свободных запасов для подбора пока нет.'})
                        prefs = features.preferences(conn)
                        plan=load_plan(conn)
                        previous=features.previous_week_names(conn,plan.get('week_start',week_start()))
                        known={features.normalize(r[0]) for r in features.all_recipes(conn)}; rejected={r[0] for r in conn.execute('SELECT name FROM rejected_ideas')}; blocked_names=known|rejected
                        context_data={'known_recipes':sorted(blocked_names),'profiles':[{'liked':p['liked'],'disliked':p['disliked'],'excluded':p['excluded']} for p in prefs], 'excluded_terms':features.excluded(conn),'avoid_recent':sorted(previous|{d.get(m,SKIP) for d in plan['days'] for m in MEALS}),'equipment':features.config(conn)['equipment']}
                        if stock_only:context_data['available_stock']=stock
                        context=json.dumps(context_data,ensure_ascii=False,separators=(',',':'))
                        key=hashlib.sha256(context.encode()).hexdigest()
                        if not idea_lock.acquire(timeout=70):
                            return self.reply(503,{'error':'Подбор уже выполняется. Попробуй немного позже.'})
                        try:
                            cached=conn.execute('SELECT result FROM idea_cache WHERE key=? AND created>?',(key,time.time()-900)).fetchone()
                            if cached and not force:
                                result=json.loads(cached[0]);result['cached']=True
                                return self.idea_reply(conn,result,stock_only)
                            result=suggest_dishes(structured=True,context=context)
                            terms=features.excluded(conn)
                            result['ideas']=[idea for idea in result['ideas'] if features.normalize(idea['name']) not in blocked_names and features.recipe_fits_equipment((idea['name'],{},[(None,step['text']) for step in idea.get('steps',[])]),context_data['equipment']) and not any(term in features.normalize(' '.join([idea['name'],idea['description'],*[i['name'] for i in idea['ingredients']]])) for term in terms)]
                            if not result['ideas'] and not stock_only:
                                raise ValueError('Все варианты исключены предпочтениями')
                            result['text']=('Выбери рецепт ниже. Проверены ваши исключения; новые продукты требуют согласования.'
                                            if result['ideas'] else
                                            'Из ответа ИИ не подошло ни одного нового блюда с учётом предпочтений и оборудования кухни.')
                            conn.execute('INSERT OR REPLACE INTO idea_cache VALUES(?,?,?)',(key,time.time(),json.dumps(result,ensure_ascii=False)))
                            conn.execute('DELETE FROM idea_cache WHERE created<?',(time.time()-86400,));conn.commit()
                        finally:
                            idea_lock.release()
                        return self.idea_reply(conn,result,stock_only)
                    except Exception:
                        return self.reply(503, {'error': 'Бесплатная модель сейчас недоступна. Попробуй чуть позже.'})
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 < length < (610000 if self.path=='/api/recipe/photo' else 16384):
                        raise ValueError()
                    data = json.loads(self.rfile.read(length))
                    if self.path=='/api/menu/options':
                        initial_tag=etag(self.user_id)
                        client_tag=self.headers.get('If-Match')
                        if client_tag and client_tag!=initial_tag:return self.edit_conflict()
                        conn.execute('BEGIN')
                        try:
                            options=features.calculate_menu_options(conn,data)
                        finally:
                            conn.rollback()
                        if not self.begin_write(conn,initial_tag):return
                        features.save_menu_options(conn,options)
                        conn.commit()
                        return self.reply(200,options,tag=etag(self.user_id))
                    if self.path in actions:
                        if not self.begin_write(conn):return
                        actions[self.path](conn,data)
                        conn.commit()
                        return self.mutation_reply(conn)
                    if self.path == '/api/history/restore':
                        if not self.begin_write(conn):return
                        historic=preview_history(conn,data['id'])
                        allowed={r[0] for r in features.eligible(conn)}
                        if historic.get('carryover') and not features.carryover_available(conn,historic):
                            return self.reply(400,{'error':'Готовые порции из этого меню уже изменились. Сформируйте меню заново.'})
                        if any(d.get(m,SKIP)!=SKIP and d.get(m,SKIP) not in allowed for d in historic['days'] for m in MEALS):
                            return self.reply(400,{'error':'В этом меню есть блюда, исключённые текущими предпочтениями.'})
                        restore_plan(conn, data['id'])
                        conn.commit()
                        return self.mutation_reply(conn)
                    if self.path == '/api/plan':
                        count = data['count']
                        if type(count) is not int or count < 2 or count > 6:
                            raise ValueError()
                        if not self.begin_write(conn):return
                        features.generate(conn,count,data.get('week_start'),data.get('mode','ordinary'),data.get('locked'),data.get('budget'))
                        conn.commit()
                        return self.mutation_reply(conn)
                    idx, bought = data['id'], data['bought']
                    if type(idx) is not int or type(bought) is not bool:
                        raise ValueError()
                    if not self.begin_write(conn):return
                    active=load_plan(conn)
                    if data.get('seed') != active['seed'] or data.get('revision',0)!=active.get('revision',0):
                        conn.rollback()
                        return self.reply(409, {'error':'Меню изменилось. Обнови список.'})
                    conn.execute('UPDATE shopping SET bought=? WHERE id=?', (int(bought), idx))
                    conn.commit()
                except features.BudgetError as exc:
                    return self.reply(400,{'error':str(exc)})
                except (ValueError, KeyError, TypeError):
                    error='Размер и цена упаковки должны быть неотрицательными.' if self.path=='/api/packaging' else 'Проверь введённые данные.'
                    return self.reply(400, {'error':error})
                self.mutation_reply(conn)

    try:
        with ThreadingHTTPServer((os.environ.get('KITCHEN_BIND','127.0.0.1'), int(os.environ.get('KITCHEN_PORT','8765'))), Handler) as server:
            if ready:
                ready(server)
            server.serve_forever()
    finally:
        observer.close()
