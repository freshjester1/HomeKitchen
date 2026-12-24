import test_support
import os,sqlite3,tempfile
os.environ['KITCHEN_DB']=':memory:'
import bot,features as f
from planner import make_plan,load_plan,MEALS,SKIP,cooking_schedule
from database import SCHEMA_VERSION
conn=bot.DB
assert conn.execute('SELECT version FROM schema_migrations').fetchone()==(SCHEMA_VERSION,)
conn.execute('INSERT INTO member VALUES(1,?)',('Tester',))
for days in ([0],[0,2,4],[0,1,2,3,4,5,6]):
    for meals in (['breakfast'],['lunch','dinner'],list(MEALS)):
        f.save_config(conn,{'cook_days':days,'meal_types':meals,'time':'10:00','budget':15000,'people':2})
        plan=make_plan(4,42,settings=f.config(conn))
        assert len(plan['sessions'])==len(days)
        assert sum(s['portions'] for s in plan['sessions'])==7*len(meals)*2
        assert len({d[m] for d in plan['days'] for m in meals})==4
        assert all(d[m]==SKIP for d in plan['days'] for m in MEALS if m not in meals)
f.save_config(conn,{'cook_days':[0,3],'meal_types':['lunch','dinner'],'time':'10:00','budget':15000,'people':2})
options=f.menu_options(conn,{'count':3,'budget':15000})
assert len(options)==3 and {p['mode'] for p in options}=={'economy','stock','ordinary'}
f.choose_menu_option(conn,{'seed':options[0]['seed']});assert load_plan(conn)['seed']==options[0]['seed']
recipe={'name':'Тестовый рис 009','ingredients':[{'name':'Рис','qty':100,'unit':'г'}],'steps':[{'minutes':15,'text':'Отварить рис'}]}
f.save_recipe(conn,recipe)
reserve=f.remaining_requirements(load_plan(conn)).get(('Рис','г'),0)
f.save_lot(conn,{'name':'Рис','quantity':reserve+200})
assert f.free_pantry(conn)['рис'][0]==200
f.save_lot(conn,{'name':'Рис','quantity':50});assert 'Рис' in f.available_undos(conn)
f.undo_inventory(conn,{'name':'Рис'});assert f.free_pantry(conn)['рис'][0]==200
assert any(row['name']==recipe['name'] for row in f.stock_ideas(conn,10,2,0,20,True))
data={'names':[recipe['name']],'action':'cook','people':2,'request_id':'stock-test'}
f.stock_action(conn,data);f.stock_action(conn,data)
assert f.free_pantry(conn)['рис'][0]==100 and conn.execute('SELECT SUM(portions) FROM spontaneous_batch').fetchone()[0]==2
f.minimum_stock(conn,{'name':'Рис','quantity':300,'store':'Магазин'});rows=f.stock_topups(conn,True);assert rows[0]['missing']==200
assert any(r['name']=='Рис' for r in f.extra_purchases(conn))
passive=[{'name':'A','steps':[{'duration':'20 мин','text':'Оставь мариноваться','passive':True}]},{'name':'B','steps':[{'duration':'10 мин','text':'Нарезать овощи'}]}]
schedule=cooking_schedule(passive,1,1);assert max(row['end'] for row in schedule)==20
plan=load_plan(conn);dish=plan['sessions'][0]['dishes'][0];task='0:'+dish['name']+':0'
f.cooking_timer(conn,1,{'seed':plan['seed'],'task':task,'minutes':2});assert conn.execute('SELECT COUNT(*) FROM cooking_timers').fetchone()[0]==1
f.start_batch(conn,{'seed':plan['seed'],'session':0,'revision':plan.get('revision',0)})
try:f.generate(conn,3)
except ValueError:pass
else:raise AssertionError('Started batch replaced')
with tempfile.TemporaryDirectory() as temp:
    copy=sqlite3.connect(os.path.join(temp,'copy.sqlite3'));conn.commit();conn.backup(copy);assert copy.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert copy.execute('SELECT COUNT(*) FROM spontaneous_batch').fetchone()[0]==1;copy.close()
print('v0.0.9: migrations, flexible meals/sessions, menu choice, reservations, spontaneous meals, minimum stock, passive schedule, timers, backup and started batch protection passed')
