import test_support
import os
import hashlib
import hmac
import json
import sqlite3
import tempfile
import time
from threading import Thread, Event
from urllib.parse import urlencode
from urllib.request import Request, urlopen

os.environ['KITCHEN_DB'] = ':memory:'
import bot
from planner import make_plan, load_plan, save_plan

for count in range(2, 7):
    for seed in range(20):
        plan = make_plan(count, seed)
        assert len(plan['days']) == 7
        assert len({day[meal] for day in plan['days'] for meal in ('lunch', 'dinner')}) == count
        assert all(day['lunch'] and day['dinner'] for day in plan['days'])
        assert sum(s['portions'] for s in plan['sessions']) == 28
        assert sum(d['portions'] for s in plan['sessions'] for d in s['dishes']) == 28
        assert sum(len(d['uses']) for s in plan['sessions'] for d in s['dishes']) == 14
        assert plan['shopping']

save_plan(bot.DB, 5, 222)
bot.DB.commit()
assert load_plan(bot.DB)['count'] == 5
assert bot.DB.execute('SELECT COUNT(*) FROM shopping').fetchone()[0] == len(load_plan(bot.DB)['shopping'])
print('100 combinations passed: 7 days, correct dish count, 14 meals, 28 portions, matching shopping list')

from webapp import serve
with tempfile.TemporaryDirectory() as temp:
    db_path = os.path.join(temp, 'test.sqlite3')
    from pathlib import Path
    Path(temp,'latest-release.txt').write_text('999.0.0')
    with sqlite3.connect(db_path) as connection:
        connection.execute('PRAGMA journal_mode=WAL')
        connection.executescript('CREATE TABLE member (id INTEGER PRIMARY KEY,name TEXT); INSERT INTO member VALUES(123,"Test"); CREATE TABLE shopping (id INTEGER PRIMARY KEY,name TEXT,amount TEXT,bought INTEGER DEFAULT 0);')
        from planner import initialize
        initialize(connection)
        from features import initialize_features
        initialize_features(connection)
    connection.close()
    servers=[]; started=Event()
    def ready(server):
        servers.append(server);started.set()
    os.environ['KITCHEN_PORT']='0'
    thread=Thread(target=serve,args=('test-token',db_path,ready),daemon=True);thread.start()
    assert started.wait(10), 'HTTP server did not start'
    origin='http://127.0.0.1:'+str(servers[0].server_port)
    values = {'auth_date': str(int(time.time())), 'user': '{"id":123}'}
    check = '\n'.join(f'{name}={value}' for name, value in sorted(values.items()))
    secret = hmac.new(b'WebAppData', b'test-token', hashlib.sha256).digest()
    values['hash'] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    headers = {'Authorization': 'Telegram ' + urlencode(values), 'Content-Type': 'application/json'}
    request = Request(origin+'/api/plan', b'{"count":6}', headers)
    with urlopen(request, timeout=5) as response:
        state = json.load(response)
        assert state['plan']['count'] == 6 and len(state['plan']['days']) == 7
        assert state['version']['installed']==(test_support.ROOT / 'VERSION').read_text().strip() and state['version']['available']=='999.0.0'
        assert sum(day['portions'] for day in state['plan']['sessions']) == 28
    def post(path,data):
        req=Request(origin+path,json.dumps(data).encode(),headers)
        with urlopen(req,timeout=5) as response:return json.load(response)
    state=post('/api/inventory',{'name':'Рис','quantity':200,'unit':'г'})
    assert any(p['name']=='Рис' for p in state['features']['inventory'])
    state=post('/api/preferences',{'liked':'рис','disliked':'грибы','excluded':'тунец','scale':1.2})
    assert state['features']['preferences'][0]['scale']==1.2
    with urlopen(Request(origin+'/api/catalog',headers=headers),timeout=5) as response: assert len(json.load(response))==100
    historic=state['history'][0]['id']
    with urlopen(Request(origin+'/api/history/preview?id='+str(historic),headers=headers),timeout=5) as response: historic_plan=json.load(response)
    assert historic_plan['count']==4
    from urllib.error import HTTPError
    try: urlopen(origin+'/api/history/preview?id='+str(historic),timeout=5)
    except HTTPError as exc: assert exc.code==403
    else: raise AssertionError('History preview was publicly accessible')
    if historic_plan['blocked']:
        from urllib.error import HTTPError
        try: post('/api/history/restore',{'id':historic})
        except HTTPError as exc: assert exc.code==400
        else: raise AssertionError('Excluded menu was restored')
        post('/api/preferences',{'liked':'рис','disliked':'','excluded':'','scale':1.2})
    assert post('/api/history/restore',{'id':historic})['plan']['count']==4
    post('/api/preferences',{'liked':'рис','disliked':'грибы','excluded':'тунец','scale':1.2})
    state=post('/api/plan',{'count':3}); current=state['plan']['days'][0]['lunch']
    delete_id=state['history'][0]['id']; result=post('/api/history/delete',{'ids':[delete_id]}); assert all(h['id']!=delete_id for h in result['history']); assert result['plan']['seed']==state['plan']['seed']
    with urlopen(Request(origin+'/api/catalog',headers=headers),timeout=5) as response: catalog=json.load(response)
    names={day[key] for day in state['plan']['days'] for key in ('lunch','dinner')}; replacement=next(r['name'] for r in catalog if r['allowed'] and r['name'] not in names)
    assert current not in {day[key] for day in post('/api/replace',{'old':current,'new':replacement})['plan']['days'] for key in ('lunch','dinner')}
    from urllib.error import HTTPError
    with urlopen(Request(origin+'/api/state',headers=headers),timeout=5) as response:
        tag=response.headers['ETag']
    try:
        urlopen(Request(origin+'/api/state',headers=dict(headers,**{'If-None-Match':tag})),timeout=5)
    except HTTPError as exc:
        assert exc.code==304 and exc.read()==b''
    else: raise AssertionError('Expected 304')
    post('/api/inventory',{'name':'Рис','quantity':500,'unit':'г'})
    stale=Request(origin+'/api/inventory',json.dumps({'name':'Рис','quantity':999,'unit':'г'}).encode(),dict(headers,**{'If-Match':tag}))
    try:urlopen(stale,timeout=5)
    except HTTPError as exc:assert exc.code==409
    else:raise AssertionError('Stale concurrent write was accepted')
    with urlopen(Request(origin+'/api/state',headers=dict(headers,**{'If-None-Match':tag})),timeout=5) as response:
        assert response.status==200 and response.headers['ETag']!=tag
        assert 'price_history' not in json.load(response)['features']
    with urlopen(Request(origin+'/api/shopping/prices',headers=headers),timeout=5) as response:
        assert isinstance(json.load(response),dict)
    from unittest.mock import patch
    from concurrent.futures import ThreadPoolExecutor
    from features import calculate_menu_options
    calculating=Event()
    resume=Event()
    def held_preview(conn,data):
        conn.execute('SELECT id FROM weekly_plan').fetchone()
        calculating.set()
        assert resume.wait(5)
        return calculate_menu_options(conn,data)
    with patch('features.calculate_menu_options',side_effect=held_preview), ThreadPoolExecutor() as requests:
        preview=requests.submit(post,'/api/menu/options',{'count':3})
        try:
            assert calculating.wait(5)
            saved=requests.submit(post,'/api/inventory',{'name':'Рис','quantity':20000,'unit':'г'}).result(timeout=3)
            assert any(row['name']=='Рис' and row['quantity']==20000 for row in saved['features']['inventory'])
        finally:
            resume.set()
        try:
            preview.result(timeout=5)
        except HTTPError as exc:
            assert exc.code==409
        else:
            raise AssertionError('Preview from a stale snapshot was stored')
    assert len(post('/api/menu/options',{'count':3}))==3
    mock_result={'text':'ideas','ideas':[{'name':'Тест','description':'Тест','ingredients':[{'name':'Картофель','qty':100,'unit':'г'}]}]}
    with patch('webapp.suggest_dishes',return_value=mock_result) as model:
        post('/api/ideas',{});cached=post('/api/ideas',{});assert cached['cached'] and model.call_count==1
        post('/api/ideas',{'force':True});assert model.call_count==2
    stock_result={'text':'ideas','ideas':[
        {'name':'Идея с рисом','description':'Крупа','ingredients':[{'name':'рис','qty':100,'unit':'г'},{'name':'Морковь','qty':80,'unit':'г'}]},
        {'name':'Идея без запаса','description':'Овощи','ingredients':[{'name':'Картофель','qty':100,'unit':'г'}]},
        {'name':'Несовместимая единица','description':'Крупа','ingredients':[{'name':'рис','qty':100,'unit':'мл'}]},
    ]}
    with patch('webapp.suggest_dishes',return_value=stock_result) as model:
        result=post('/api/ideas',{'stock':True})
        assert [row['name'] for row in result['ideas']]==['Идея с рисом']
        assert [(row['have'],row['missing']) for row in result['ideas'][0]['stock']]==[(100,0),(0,80)]
        assert post('/api/ideas',{'stock':True})['cached'] and model.call_count==1
        regular=post('/api/ideas',{'force':True})
        assert len(regular['ideas'])==3 and all('stock' not in row for row in regular['ideas'])
        post('/api/inventory',{'name':'Рис','quantity':0,'unit':'г'})
        assert post('/api/ideas',{'stock':True})['ideas']==[] and model.call_count==2
    post('/api/inventory',{'name':'Рис','quantity':20000,'unit':'г'})
    existing_recipe=next(row['name'] for row in catalog if row['allowed'])
    already_known={'text':'ideas','ideas':[{**stock_result['ideas'][0],'name':existing_recipe}]}
    with patch('webapp.suggest_dishes',return_value=already_known) as model:
        result=post('/api/ideas',{'stock':True,'force':True})
        assert result['ideas']==[] and 'не подошло' in result['text']
        assert post('/api/ideas',{'stock':True})['cached'] and model.call_count==1
    servers[0].shutdown();thread.join(5)
    print('Authenticated HTTP POST /api/plan: count 6, 28 portions, regenerated shopping')
