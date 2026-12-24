import test_support
import os
os.environ['KITCHEN_DB']=':memory:'
import bot
import features as f
from planner import load_plan, SKIP

conn=bot.DB
conn.execute('INSERT INTO member VALUES(1,?)',('Tester',))
f.save_config(conn,{'cook_days':[0,3],'time':'10:00','budget':12000,'people':3})
plan=f.generate(conn,4)
f.finish_batch(conn,{'seed':plan['seed'],'session':0})
ready=f.ready_portions(conn,plan); assert sum(r['portions'] for r in ready)==18
old=plan['days'][3]['lunch']
new=next(r[0] for r in f.eligible(conn) if r[0] not in {d[m] for d in plan['days'] for m in ('lunch','dinner')})
p=f.edit_meals(conn,{'seed':plan['seed'],'revision':0,'day':3,'meal':'lunch','action':'replace','name':new})
assert p['days'][3]['lunch']==new and p['days'][:3]==plan['days'][:3]
assert p['sessions'][0]==plan['sessions'][0] and f.ready_portions(conn,p)==ready
p=f.edit_meals(conn,{'seed':p['seed'],'revision':1,'day':3,'meal':'lunch','action':'swap','other':{'day':4,'meal':'dinner'}})
assert p['days'][4]['dinner']==new
p=f.edit_meals(conn,{'seed':p['seed'],'revision':2,'day':4,'meal':'dinner','action':'skip'})
assert p['days'][4]['dinner']==SKIP and sum(s['portions'] for s in p['sessions'])==39
for data in ({'seed':p['seed'],'revision':0,'day':4,'meal':'lunch','action':'skip'},{'seed':p['seed'],'revision':3,'day':0,'meal':'lunch','action':'skip'}):
    try:f.edit_meals(conn,data)
    except ValueError:pass
    else:raise AssertionError('stale or finished meal edited')
assert load_plan(conn)['revision']==3
print('Single meal replacement, swap, skip, stale revision, 3-person portions and completed meals passed')
