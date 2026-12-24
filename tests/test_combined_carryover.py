import test_support
import os
from datetime import date,timedelta
os.environ['KITCHEN_DB']=':memory:'
import bot,features as f
from planner import load_plan,week_start,activate_due_draft
conn=bot.DB
old=load_plan(conn);f.finish_batch(conn,{'seed':old['seed'],'session':0})
ready=f.ready_portions(conn,old); first=ready[0]; second=next(r for r in ready[1:] if r['name']==first['name'])
next_week=week_start(date.today()+timedelta(days=7))
for row in (first,second):
 f.consume(conn,{'seed':row['seed'],'day':row['day'],'meal':row['meal'],'quantity':1})
 f.update_ready(conn,{'seed':row['seed'],'day':row['day'],'meal':row['meal'],'storage':'freezer','date':next_week})
plan=f.generate(conn,4,next_week,mode='variety');carried=next(r for r in plan['carryover'] if r['name']==first['name']);assert len(carried['sources'])==2 and sum(p['quantity'] for p in carried['sources'])==2
f.approve_week(conn,{'week_start':next_week,'seed':plan['seed']});assert activate_due_draft(conn,date.fromisoformat(next_week))
data={'seed':plan['seed'],'day':carried['day'],'meal':carried['meal']};f.consume_carried(conn,data);f.consume_carried(conn,data)
assert not any(r['seed']==old['seed'] and (r['day'],r['meal']) in [(first['day'],first['meal']),(second['day'],second['meal'])] for r in f.ready_portions(conn,load_plan(conn)))
assert conn.execute('SELECT COUNT(*) FROM carried_consumed').fetchone()[0]==1
print('Combined frozen partial portions and idempotent consumption passed')
