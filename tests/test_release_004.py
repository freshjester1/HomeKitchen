import test_support
"""Regression checks for the v0.0.4 kitchen workflows."""
import os
from datetime import date, datetime, timedelta
os.environ['KITCHEN_DB'] = ':memory:'
import bot
import features as f
from planner import activate_due_draft, cooking_schedule, load_plan, week_start

conn = bot.DB
conn.execute('INSERT INTO member VALUES(1,?)', ('Test',))
conn.execute('INSERT INTO member VALUES(2,?)', ('Second',))
active = load_plan(conn)
locked = active['days'][0]['lunch']
for mode in ('ordinary', 'stock', 'economy', 'quick', 'favorites', 'variety'):
    active = f.generate(conn, 4, mode=mode, locked=[locked])
    assert locked in {day[m] for day in active['days'] for m in ('lunch','dinner')}
    for session in active['sessions']:
        tasks = cooking_schedule(session['dishes'], cooks=2, burners=2)
        assert len(tasks) == sum(len(dish['steps']) for dish in session['dishes'])
        for i, first in enumerate(tasks):
            for second in tasks[i+1:]:
                if first['end'] > second['start'] and second['end'] > first['start']:
                    assert first['worker'] != second['worker']
                    assert not set(first['equipment']) & set(second['equipment'])
                    assert first['dish'] != second['dish']

for row in f.purchase_view(conn):
    f.save_inventory(conn, {'name':row['name'],'quantity':row['need'],'unit':row['unit']})
assert all(row['buy'] == 0 for row in f.purchase_view(conn))
f.finish_batch(conn, {'seed':active['seed'],'session':0})
assert all(row['buy'] == 0 for row in f.purchase_view(conn))
ready = f.snapshot(conn,1)['ready'][0]
f.consume(conn, {'seed':active['seed'],'day':ready['day'],'meal':ready['meal'],'quantity':1})
remaining = next(row for row in f.snapshot(conn,1)['ready'] if row['day']==ready['day'] and row['meal']==ready['meal'])
assert remaining['portions'] == ready['portions']-1
f.update_ready(conn, {'seed':active['seed'],'day':ready['day'],'meal':ready['meal'],'storage':'freezer','date':week_start(date.today()+timedelta(days=7))})
row=f.purchase_view(conn)[0]
receipt={'seed':active['seed'],'id':row['id'],'quantity':10,'cost':42,'request_id':'test-purchase'}
f.receive_partial(conn,receipt); f.receive_partial(conn,receipt)
assert next(item for item in f.purchase_view(conn) if item['id']==row['id'])['have']==row['have']+10
assert conn.execute('SELECT amount FROM actual_cost WHERE seed=?',(active['seed'],)).fetchone()[0]==42
f.save_extra_purchase(conn,{'name':row['name'],'quantity':15,'bought':True}); f.receive_purchases(conn)
assert not f.extra_purchases(conn)
assert next(item for item in f.purchase_view(conn) if item['id']==row['id'])['have']==row['have']+25
f.save_package(conn,{'name':row['name'],'size':500,'price':100})
f.save_package(conn,{'name':row['name'],'size':250,'price':40,'alternative':True})
assert f.choose_package(f.package_catalog(conn)[row['name']],250)==(250,40)
assert conn.execute('SELECT COUNT(*) FROM inventory_movements').fetchone()[0]>0
next_week=week_start(date.today()+timedelta(days=7))
draft=f.generate(conn,4,next_week)
assert load_plan(conn)['seed']==active['seed']
assert not activate_due_draft(conn,date.fromisoformat(next_week))
f.approve_week(conn,{'week_start':next_week,'seed':draft['seed']})
assert activate_due_draft(conn,date.fromisoformat(next_week))
assert load_plan(conn)['seed']==draft['seed']
assert any(r['seed']==active['seed'] and r['storage']=='freezer' for r in f.snapshot(conn,1)['ready'])
assert f.statistics(conn)['weekly_costs'][0][1]==42
f.save_reminders(conn,1,{key:False for key in f.REMINDERS})
now=datetime.combine(date.today(),datetime.strptime('12:00','%H:%M').time())
assert all(uid!=1 for uid,*_ in f.pending_reminders(conn,now,'0.0.5','0.0.4'))
f.initialize_features(conn)
assert load_plan(conn)['seed']==draft['seed'] and f.statistics(conn)['weekly_costs'][0][1]==42
print('v0.0.4: pantry, receipts, partial meals, schedules, drafts, saved portions, statistics, reminders and migration passed')
