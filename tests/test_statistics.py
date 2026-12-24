import test_support
import os
os.environ['KITCHEN_DB']=':memory:'
import bot,features as f
from planner import load_plan
conn=bot.DB
plan=f.generate(conn,4,budget=15000)
f.start_batch(conn,{'seed':plan['seed'],'session':0});f.start_batch(conn,{'seed':plan['seed'],'session':0})
conn.execute("UPDATE batch_timing SET started=datetime('now','-45 minutes')")
f.finish_batch(conn,{'seed':plan['seed'],'session':0});f.actual_cost(conn,{'amount':4000})
stats=f.statistics(conn);assert stats['timed_batches']==1 and stats['cooking_minutes']==45
assert stats['monthly_costs'][0][1]==4000 and stats['weekly_comparison'][0]['planned_known']
assert stats['total_portions']==plan['sessions'][0]['cook_portions'] and stats['weekly_comparison'][0]['cost_per_portion']>0
print('Monthly costs, planned/actual comparison, per-portion cost and measured cooking time passed')
