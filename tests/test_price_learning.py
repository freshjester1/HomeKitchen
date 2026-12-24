import test_support
import os
os.environ['KITCHEN_DB']=':memory:'
import bot,features as f
from planner import load_plan
from pricing import estimate
conn=bot.DB
plan=load_plan(conn); row=f.purchase_view(conn)[0]
data={'seed':plan['seed'],'id':row['id'],'quantity':100,'cost':55,'request_id':'real-price','learn_price':True}
f.receive_partial(conn,data);f.receive_partial(conn,data)
observed=f.price_history(conn)[row['name']];assert observed['last_price']==.55 and observed['count']==1 and observed['last_purchase']
assert f.package_catalog(conn)[row['name']]
assert estimate(row['name'],100,f.package_catalog(conn)[row['name']])['cost']>0
f.save_package(conn,{'name':row['name'],'size':100,'price':40})
assert estimate(row['name'],100,f.package_catalog(conn)[row['name']])['cost']==40
assert f.price_history(conn)[row['name']]['average']==.55
print('Actual purchase price, idempotent learning, average and manual override passed')
