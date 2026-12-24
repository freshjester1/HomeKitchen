import test_support
import os
os.environ['KITCHEN_DB']=':memory:'
import bot
import features as f
from planner import load_plan, history, restore_plan

c=bot.DB
c.executemany('INSERT INTO member VALUES(?,?)',[(1,'Участник 1'),(2,'Участник 2')])
assert len(f.all_recipes(c))==100
from photo_assets import recipe_photo
photos=[recipe_photo(r[0]) for r in f.all_recipes(c)]
assert all(photo and photo['generated'] for photo in photos)
assert len({photo['file'] for photo in photos})==100
f.save_inventory(c,{'name':'Куриная грудка','quantity':2000,'unit':'г'})
f.save_inventory(c,{'name':'Стейки тунца','quantity':400,'unit':'г'})
assert any(r['name']=='Куриное филе' and r['quantity']==2000 for r in f.inventory_view(c))
assert any(r['name']=='Стейки тунца' and r['quantity']==400 for r in f.inventory_view(c))
assert not any(r['name']=='Тунец консервированный (без жидкости)' for r in f.inventory_view(c))
assert any(p['name']=='Стейки тунца' and p['unit']=='г' for p in f.ingredient_catalog(c))
f.save_inventory(c,{'name':'Куриное филе','quantity':0,'unit':'г'})
f.save_inventory(c,{'name':'Стейки тунца','quantity':0,'unit':'г'})
f.save_preferences(c,1,{'scale':1,'liked':'','disliked':'свёкла, чечевица, рыба','excluded':''})
allowed={r[0] for r in f.eligible(c)}
assert 'Стейк тунца с рисом и сладким перцем' not in allowed
assert 'Свекольно-картофельное рагу с фасолью' not in allowed
assert 'Чечевица с рисом и овощами' not in allowed
assert len(f.all_recipes(c))==100
f.save_preferences(c,1,{'scale':1,'liked':'','disliked':'','excluded':''})
for day in range(7):
    f.save_config(c,{'cook_days':[day,(day+3)%7],'time':'10:00','budget':8000})
    for count in range(2,7):
        plan=f.generate(c,count)
        assert len(plan['days'])==7 and sum(s['portions'] for s in plan['sessions'])==28
        assert len({d[m] for d in plan['days'] for m in ('lunch','dinner')})==count
f.save_preferences(c,1,{'scale':1.2,'disliked':'грибы','excluded':'тунец','liked':'курица'})
plan=f.generate(c,4)
assert all('тунец' not in d[m].lower() for d in plan['days'] for m in ('lunch','dinner'))
names={d[m] for d in plan['days'] for m in ('lunch','dinner')}
old=next(iter(names)); new=next(r[0] for r in f.eligible(c) if r[0] not in names)
changed=f.replace_dish(c,old,new)
assert old not in {d[m] for d in changed['days'] for m in ('lunch','dinner')}
row=f.purchase_view(c)[0]
f.save_inventory(c,{'name':row['name'],'quantity':min(25,row['need']),'unit':row['unit']})
f.save_package(c,{'name':row['name'],'size':500,'price':100})
for invalid in [{'name':row['name'],'size':-1,'price':100},{'name':row['name'],'size':500,'price':-1}]:
    try:
        f.save_package(c,invalid)
    except ValueError:
        pass
    else:
        raise AssertionError('Negative package value accepted')
current=next(r for r in f.purchase_view(c) if r['name']==row['name']); assert current['buy']>=max(0,current['need']-current['have'])
c.execute('UPDATE shopping SET bought=1 WHERE id=?',(row['id'],)); f.receive_purchases(c)
before=f.inventory_view(c); f.receive_purchases(c); assert f.inventory_view(c)==before
f.rate(c,2,{'name':new,'score':5,'comment':'Хорошо'})
f.progress(c,{'seed':changed['seed'],'task':'test','done':True,'assignee':'Участник 2'})
f.finish_batch(c,{'seed':changed['seed'],'session':0}); before=f.inventory_view(c); f.finish_batch(c,{'seed':changed['seed'],'session':0}); assert f.inventory_view(c)==before
f.save_recipe(c,{'name':'Тестовый рецепт','ingredients':[{'name':'Рис','qty':150,'unit':'г'}],'steps':[{'minutes':15,'text':'Отвари рис'}]})
assert any(r[0]=='Тестовый рецепт' for r in f.all_recipes(c))
old_seed=load_plan(c)['seed']
try:
    f.generate(c,4)
except ValueError:
    pass
else:
    raise AssertionError('Completed cooking was replaced')
prior=history(c)[0]['id']; restore_plan(c,prior); restore_plan(c,history(c)[0]['id']); assert load_plan(c)['seed']==old_seed
from datetime import date,timedelta
from planner import week_start
past={d[m] for d in load_plan(c)['days'] for m in ('lunch','dinner')}
next_week=week_start(date.today()+timedelta(days=7))
for _ in range(10):
    plan=f.generate(c,6,next_week)
    assert plan['week_start']==next_week
    assert not past & {d[m] for d in plan['days'] for m in ('lunch','dinner')}
    assert load_plan(c)['seed']==old_seed
from planner import activate_due_draft
f.approve_week(c,{'week_start':next_week,'seed':plan['seed']})
assert activate_due_draft(c,date.fromisoformat(next_week))
assert load_plan(c)['seed']==plan['seed']
c.commit()
print('Catalog, schedules, portions, preferences, replacement, packaging, inventory idempotence, ratings, cooking progress and history passed')
