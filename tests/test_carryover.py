import test_support
"""Frozen complete meals reduce the new week's shopping and cooking."""
import os
from datetime import date,timedelta
os.environ['KITCHEN_DB']=':memory:'
import bot
import features as f
from planner import load_plan,make_plan,week_start,activate_due_draft

conn=bot.DB
conn.execute('INSERT INTO member VALUES(1,?)',('Test',))
conn.execute('INSERT INTO member VALUES(2,?)',('Second',))
active=load_plan(conn)
f.finish_batch(conn,{'seed':active['seed'],'session':0})
source=f.ready_portions(conn,active)[0]
target=week_start(date.today()+timedelta(days=7))
f.update_ready(conn,{'seed':source['seed'],'day':source['day'],'meal':source['meal'],'storage':'freezer','date':target})
plan=f.generate(conn,4,target)
assert len(plan['carryover'])==1
carry=plan['carryover'][0]
assert carry['source_seed']==source['seed'] and carry['name']==source['name']
assert sum(d[m]==source['name'] for d in plan['days'] for m in ('lunch','dinner'))==1
assert sum(s['cook_portions'] for s in plan['sessions'])==26
catalog=[r for r in f.all_recipes(conn) if r[0] in {d[m] for d in plan['days'] for m in ('lunch','dinner')}]
full=make_plan(4,plan['seed'],catalog,f.config(conn),plan['days'])
assert sum(float(q.split()[0]) for _,q in full['shopping'])>sum(float(q.split()[0]) for _,q in plan['shopping'])
f.approve_week(conn,{'week_start':target,'seed':plan['seed']})
assert activate_due_draft(conn,date.fromisoformat(target))
assert not f.frozen_ready(conn,2,week_start(date.fromisoformat(target)+timedelta(days=7)))
# Cooking another batch must not fabricate a second copy of the frozen meal.
for index in range(2):f.finish_batch(conn,{'seed':plan['seed'],'session':index})
assert not any(r['seed']==plan['seed'] and r['day']==carry['day'] and r['meal']==carry['meal'] for r in f.ready_portions(conn,plan))
f.consume(conn,{'seed':source['seed'],'day':source['day'],'meal':source['meal']})
assert not f.carryover_available(conn,plan)
print('Carryover reserves one complete frozen meal, reduces fresh cooking, and prevents duplicate consumption')
