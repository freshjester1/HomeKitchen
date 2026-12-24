import test_support
"""Budget limits must count reference prices, packages and available food."""
import os
from datetime import date,timedelta
os.environ['KITCHEN_DB']=':memory:'
import bot
import features as f
from planner import load_plan,RECIPES,week_start
from pricing import REFERENCE,estimate

conn=bot.DB
conn.execute('INSERT INTO member VALUES(1,?)',('Test',))
conn.execute('INSERT INTO member VALUES(2,?)',('Second',))
assert all(name in REFERENCE for _,ingredients,_ in RECIPES for name in ingredients)
assert estimate('Рис',901,[(900,150)])['cost']==300
assert estimate('Рис',901)['cost']>0 and estimate('Рис',901)['estimated']
assert estimate('Новый продукт',10)['unknown']
assert estimate('Новый продукт',0)['cost']==0
seed=load_plan(conn)['seed']
for budget in (0,600,15001,-1):
    try:f.generate(conn,4,budget=budget)
    except f.BudgetError:pass
    else:raise AssertionError(f'Budget {budget} was accepted with no stock')
    assert load_plan(conn)['seed']==seed
plan=f.generate(conn,4,budget=5000)
assert plan['estimated_cost']<=5000 and plan['budget_enforced']
assert abs(sum(row['cost'] for row in f.purchase_view(conn))-plan['estimated_cost'])<0.02
for row in f.ingredient_catalog(conn):f.save_inventory(conn,{'name':row['name'],'quantity':100000,'unit':row['unit']})
plan=f.generate(conn,4,budget=0)
assert plan['estimated_cost']==0 and all(row['buy']==0 for row in f.purchase_view(conn))
# A future week cannot also spend ingredients reserved by the unfinished current week.
row=f.purchase_view(conn)[0]
f.save_inventory(conn,{'name':row['name'],'quantity':row['need'],'unit':row['unit']})
assert f.pantry_for_week(conn,week_start(date.today()+timedelta(days=7)))[f.normalize(row['name'])][0]==0
print('Budget: prices, impossible 600 RUB, feasible menu, zero with stock and future-week reservations passed')
