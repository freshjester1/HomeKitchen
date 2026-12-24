import test_support
import os
from datetime import date,timedelta
os.environ['KITCHEN_DB']=':memory:'
import bot,features as f
conn=bot.DB
today=date.today()
for qty,offset,location in [(50,-1,'fridge'),(100,2,'fridge'),(200,20,'freezer')]:
    f.save_lot(conn,{'name':'Рис','quantity':qty,'location':location,'expires':(today+timedelta(days=offset)).isoformat()})
row=f.inventory_view(conn)[0];assert row['quantity']==350 and row['available']==300 and len(row['lots'])==3
f.reduce_lots(conn,'Рис','г',150,'cooking',only_available=True)
row=f.inventory_view(conn)[0];assert row['quantity']==200 and row['available']==150 and len(row['lots'])==2
expired=next(lot for lot in row['lots'] if lot['expired']);f.save_lot(conn,{'id':expired['id'],'name':'Рис','quantity':0})
assert f.inventory_view(conn)[0]['quantity']==150
conn.execute("INSERT INTO inventory VALUES('Гречка',500,'г')")
conn.execute("INSERT INTO inventory_details VALUES('Гречка','pantry','')")
f.initialize_features(conn);f.initialize_features(conn)
row=next(row for row in f.inventory_view(conn) if row['name']=='Гречка');assert row['quantity']==500 and len(row['lots'])==1 and row['lots'][0]['location']=='pantry'
print('Separate lots, expired stock exclusion, first-expiring consumption, disposal and legacy migration passed')
