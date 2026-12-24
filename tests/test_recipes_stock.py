import test_support
import os,base64
os.environ['KITCHEN_DB']=':memory:'
import bot,features as f
conn=bot.DB;conn.execute('INSERT INTO member VALUES(1,?)',('Tester',))
f.save_config(conn,{'cook_days':[0,3],'time':'10:00','budget':12000,'people':4})
recipe={'name':'Тестовый рис','ingredients':[{'name':'Рис','qty':150,'unit':'г'}],'steps':[{'minutes':15,'text':'Отварить рис'}]}
f.save_recipe(conn,recipe);f.favorite_recipe(conn,1,{'name':recipe['name'],'favorite':True})
f.save_lot(conn,{'name':'Рис','quantity':400})
ideas=f.stock_ideas(conn,5);target=next(r for r in ideas if r['name']==recipe['name']); assert target['cost']==0 and target['people']==4 and target['items'][0]['needed']==300
assert ideas[0]['cost']==0
f.save_recipe(conn,{**recipe,'editing':True,'steps':[{'minutes':20,'text':'Отварить до готовности'}]})
# A minimal PNG signature exercises storage/type validation; actual browser encodes full images.
photo=b'\x89PNG\r\n\x1a\n'+b'test';f.save_recipe_photo(conn,{'name':recipe['name'],'mime':'image/png','image':base64.b64encode(photo).decode()})
row=next(r for r in f.catalog_view(conn,1) if r['name']==recipe['name']);assert row['favorite'] and row['custom'] and row['minutes']==20 and row['photo']['private']
try:f.save_recipe_photo(conn,{'name':recipe['name'],'mime':'image/svg+xml','image':base64.b64encode(photo).decode()})
except ValueError:pass
else:raise AssertionError('SVG accepted')
f.save_preferences(conn,1,{'scale':1,'liked':[],'disliked':['Рис'],'excluded':[]});assert not any(r['name']==recipe['name'] for r in f.stock_ideas(conn))
print('Custom recipe editing, favorites, private photo, four-person stock-only recipe, preferences and minimum purchases passed')
