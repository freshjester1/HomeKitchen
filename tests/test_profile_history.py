"""Catalog-only preferences and history deletion preserve kitchen records."""
import test_support
import os
from datetime import date,timedelta
os.environ['KITCHEN_DB']=':memory:'
import bot
import features as f
from planner import load_plan,history,preview_history,restore_plan,delete_history,replace_plan,make_plan,week_start

conn=bot.DB
conn.execute('INSERT INTO member VALUES(1,?)',('Member',))
conn.execute('INSERT INTO member VALUES(2,?)',('Second',))
f.save_preferences(conn,1,{'scale':1,'liked':['куриная грудка'],'disliked':['Свёкла','Рыба'],'excluded':[]})
profile=f.preferences(conn)[0]
assert profile['liked']=='Куриное филе' and 'Рыба' in profile['disliked']
assert any(row['name']=='Рыба' for row in f.preference_catalog(conn))
for value in (['несуществующий продукт'],'несуществующий продукт'):
    try:f.save_preferences(conn,1,{'scale':1,'liked':value,'disliked':[],'excluded':[]})
    except ValueError:pass
    else:raise AssertionError('Arbitrary product accepted')
conn.execute("UPDATE preferences SET excluded='Старая запись' WHERE user_id=1")
f.save_preferences(conn,1,{'scale':1,'liked':['Рис'],'disliked':['Свёкла'],'excluded':['Старая запись']})
assert f.preferences(conn)[0]['excluded']=='Старая запись'
f.save_preferences(conn,1,{'scale':1,'liked':['Рис'],'disliked':['Свёкла','Старая запись'],'merge_exclusions':True})
profile=f.preferences(conn)[0]
assert profile['excluded']=='' and profile['disliked']=='Свёкла, Старая запись'
assert 'старая запись' in f.excluded(conn)
settings=f.config(conn)
f.save_config(conn,{'cook_days':settings['cook_days'],'time':settings['time'],'equipment':['fridge','microwave']})
updated=f.config(conn)
assert updated['budget']==settings['budget'] and updated['equipment']==['fridge','microwave'] and not updated['oven']
assert f.recipe_fits_equipment(('test',{},[('1 мин','Разогреть в микроволновке')]),updated['equipment'])
assert not f.recipe_fits_equipment(('test',{},[('1 мин','Обжарить на сковороде')]),updated['equipment'])
assert all(name[0].isupper() for _,ingredients,_ in f.RECIPES for name in ingredients if name[0].isalpha())
f.save_recipe(conn,{'name':'Пробный рецепт','ingredients':[{'name':'тестовая крупа','qty':5,'unit':'г'}],'steps':[{'minutes':5,'text':'Смешать'}]})
assert any(r['name']=='Тестовая крупа' for r in f.ingredient_catalog(conn))
old=load_plan(conn);f.finish_batch(conn,{'seed':old['seed'],'session':0})
ready=f.ready_portions(conn,old);assert ready
new=make_plan(4,987654);replace_plan(conn,new)
first=history(conn)[0]['id'];replace_plan(conn,make_plan(4,987655));second=history(conn)[0]['id']
delete_history(conn,[first,second]);assert not any(row['id'] in (first,second) for row in history(conn))
for operation in (preview_history,restore_plan):
    try:operation(conn,first)
    except ValueError:pass
    else:raise AssertionError('Deleted history is still accessible')
assert any(row['seed']==old['seed'] for row in f.ready_portions(conn,load_plan(conn)))
assert load_plan(conn)['seed']==987655
assert conn.execute('SELECT COUNT(*) FROM plan_history WHERE deleted_at IS NOT NULL').fetchone()[0]==2
print('Catalog choices, legacy preference preservation, bulk history deletion, active plan and prepared portions passed')
