import json
import re
import secrets
import random
import hashlib
import base64
import time
from urllib.parse import quote
from math import ceil
from functools import lru_cache
from collections import defaultdict
from planner import MEALS, session_length, RECIPES, SKIP, make_plan, load_plan, replace_plan, week_start, save_draft, confirm_draft, cooking_schedule
from datetime import date, timedelta
from photo_assets import recipe_photo
from config import people_count, currency, maximum_budget, initial_budget
from pricing import estimate, REFERENCE
from catalog import product_label, normalize, ALIASES, ingredient_catalog, preference_catalog, canonical_product, all_recipes
from database import migrate_schema
from inventory import inventory_view, stock_details, update_stock_total, reduce_lots, save_lot, save_inventory, available_undos, undo_inventory

DEFAULT = {'cook_days':[0,3], 'time':'11:00', 'budget':7500}


def initialize_features(conn):
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS preferences (user_id INTEGER PRIMARY KEY, liked TEXT DEFAULT '', disliked TEXT DEFAULT '', excluded TEXT DEFAULT '', scale REAL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS kitchen_settings (id INTEGER PRIMARY KEY,data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS recipes (name TEXT PRIMARY KEY,data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS rating (user_id INTEGER, recipe TEXT, score INTEGER, comment TEXT, PRIMARY KEY(user_id,recipe));
    CREATE TABLE IF NOT EXISTS favorite_recipe (user_id INTEGER, recipe TEXT, PRIMARY KEY(user_id,recipe));
    CREATE TABLE IF NOT EXISTS recipe_photos (recipe TEXT PRIMARY KEY, mime TEXT NOT NULL, content BLOB NOT NULL, revision TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS inventory (name TEXT PRIMARY KEY, quantity REAL NOT NULL, unit TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS packaging (name TEXT PRIMARY KEY, size REAL NOT NULL, price REAL NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS package_options (name TEXT NOT NULL, size REAL NOT NULL, price REAL NOT NULL, PRIMARY KEY(name,size));
    CREATE TABLE IF NOT EXISTS cooking_progress (seed INTEGER, task TEXT, done INTEGER, assignee TEXT, PRIMARY KEY(seed,task));
    CREATE TABLE IF NOT EXISTS finished_batch (seed INTEGER, session INTEGER, PRIMARY KEY(seed,session));
    CREATE TABLE IF NOT EXISTS actual_cost (seed INTEGER PRIMARY KEY, amount REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS stock_receipts (seed INTEGER, name TEXT, quantity REAL, unit TEXT, PRIMARY KEY(seed,name));
    CREATE TABLE IF NOT EXISTS meal_consumed (seed INTEGER, day INTEGER, meal TEXT, PRIMARY KEY(seed,day,meal));
    CREATE TABLE IF NOT EXISTS meal_portions (seed INTEGER, day INTEGER, meal TEXT, consumed INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(seed,day,meal));
    CREATE TABLE IF NOT EXISTS carried_consumed (seed INTEGER, day INTEGER, meal TEXT, PRIMARY KEY(seed,day,meal));
    CREATE TABLE IF NOT EXISTS prepared_batch (seed INTEGER, session INTEGER, prepared TEXT NOT NULL, PRIMARY KEY(seed,session));
    CREATE TABLE IF NOT EXISTS batch_timing (seed INTEGER, session INTEGER, started TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, finished TEXT, PRIMARY KEY(seed,session));
    CREATE TABLE IF NOT EXISTS ready_details (seed INTEGER, day INTEGER, meal TEXT, storage TEXT NOT NULL DEFAULT '', target TEXT NOT NULL DEFAULT '', PRIMARY KEY(seed,day,meal));
    CREATE TABLE IF NOT EXISTS inventory_movements (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, name TEXT NOT NULL, quantity REAL NOT NULL, unit TEXT NOT NULL, reason TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS inventory_details (name TEXT PRIMARY KEY, location TEXT NOT NULL DEFAULT '', expires TEXT NOT NULL DEFAULT '');
    CREATE TABLE IF NOT EXISTS inventory_lots (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, quantity REAL NOT NULL, unit TEXT NOT NULL, location TEXT NOT NULL DEFAULT '', expires TEXT NOT NULL DEFAULT '', received TEXT NOT NULL DEFAULT CURRENT_DATE);
    CREATE INDEX IF NOT EXISTS inventory_lots_name ON inventory_lots(name,expires,id);
    CREATE TABLE IF NOT EXISTS purchase_events (request_id TEXT PRIMARY KEY, seed INTEGER NOT NULL, name TEXT NOT NULL, quantity REAL NOT NULL, unit TEXT NOT NULL, cost REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS learned_prices (name TEXT PRIMARY KEY, unit TEXT NOT NULL, unit_price REAL NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS extra_shopping (name TEXT PRIMARY KEY, quantity REAL NOT NULL, unit TEXT NOT NULL, bought INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS idea_cache (key TEXT PRIMARY KEY, created REAL NOT NULL, result TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS rejected_ideas (name TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS inventory_movements_created ON inventory_movements(created);
    CREATE TABLE IF NOT EXISTS reminder_settings (user_id INTEGER PRIMARY KEY, data TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS reminder_sent (user_id INTEGER, day TEXT, kind TEXT, PRIMARY KEY(user_id,day,kind));
    ''')
    conn.execute('INSERT OR IGNORE INTO kitchen_settings VALUES(1,?)',(json.dumps({**DEFAULT,'budget':initial_budget(),'setup_complete':False}),))
    if 'created' not in {row[1] for row in conn.execute('PRAGMA table_info(purchase_events)')}:
        conn.execute('ALTER TABLE purchase_events ADD COLUMN created TEXT')
    migrate_inventory(conn)
    conn.execute("INSERT INTO inventory_lots(name,quantity,unit,location,expires) SELECT i.name,i.quantity,i.unit,COALESCE(d.location,''),COALESCE(d.expires,'') FROM inventory i LEFT JOIN inventory_details d ON d.name=i.name WHERE i.quantity>0 AND NOT EXISTS(SELECT 1 FROM inventory_lots l WHERE l.name=i.name)")
    migrate_schema(conn)
    conn.commit()


def migrate_inventory(conn):
    rows=conn.execute('SELECT name,quantity,unit FROM inventory').fetchall()
    for name,quantity,unit in rows:
        target=canonical_product(conn,name)
        if not target or target['name']==name or target['unit']!=unit:continue
        existing=conn.execute('SELECT quantity,unit FROM inventory WHERE name=?',(target['name'],)).fetchone()
        if existing and existing[1]!=unit:continue
        conn.execute('DELETE FROM inventory WHERE name=?',(name,))
        conn.execute('INSERT OR REPLACE INTO inventory VALUES(?,?,?)',(target['name'],quantity+(existing[0] if existing else 0),unit))


def preferences(conn):
    return [{'id':row[0], 'name':row[1], 'liked':row[2] or '', 'disliked':row[3] or '', 'excluded':row[4] or '', 'scale':row[5] or 1} for row in conn.execute('SELECT member.id,member.name,p.liked,p.disliked,p.excluded,p.scale FROM member LEFT JOIN preferences p ON p.user_id=member.id ORDER BY member.id')]


EQUIPMENT = ('fridge','freezer','stove','oven','microwave','kettle','multicooker','air_fryer','blender','grill')


def recipe_fits_equipment(recipe, equipment):
    text=' '.join(step[1] for step in recipe[2]).lower()
    keywords={'oven':('запека','духовк','противен'), 'stove':('обжар','отвари','отварить','сковород','кастрюл','конфор'), 'microwave':('микроволнов',), 'multicooker':('мультиварк',), 'air_fryer':('аэрогрил',), 'blender':('блендер',)}
    return all(tool in equipment or not any(word in text for word in words) for tool,words in keywords.items())


def config(conn, profiles=None):
    data=json.loads(conn.execute('SELECT data FROM kitchen_settings WHERE id=1').fetchone()[0])
    profiles=preferences(conn) if profiles is None else profiles
    data['currency']=currency();data['max_budget']=maximum_budget();data['budget']=min(data.get('budget',initial_budget()),data['max_budget'])
    data.setdefault('meal_types',['lunch','dinner']);data.setdefault('setup_complete',True);data['people']=max(len(profiles),data.get('people',people_count()))
    data.setdefault('equipment',['fridge','stove']+(['oven'] if data.get('oven',True) else []))
    data['oven']='oven' in data['equipment']
    data['scales']=[row['scale'] for row in profiles]+[1]*(data['people']-len(profiles))
    return data


def save_preferences(conn,uid,data):
    scale=float(data['scale'])
    if not .6<=scale<=1.6: raise ValueError('Размер порции')
    fields=[]
    catalog=preference_catalog(conn)
    choices={normalize(name):product['name'] for product in catalog for name in [product['name'],*product['aliases']]}
    existing=conn.execute('SELECT liked,disliked,excluded FROM preferences WHERE user_id=?',(uid,)).fetchone() or ('','','')
    merge=data.get('merge_exclusions') is True
    for key in ('liked','disliked','excluded'):
        value=[] if merge and key=='excluded' else data.get(key,'')
        if isinstance(value,str):value=[item.strip() for item in re.split('[,;\n]+',value) if item.strip()]
        if not isinstance(value,list) or not all(isinstance(item,str) for item in value):raise ValueError('Предпочтения')
        former=(existing[len(fields)] or '')
        if merge and key=='disliked':former+=','+(existing[2] or '')
        old={normalize(item):item.strip() for item in re.split('[,;\n]+',former) if item.strip()}
        selected=[]
        for item in value:
            normalized=normalize(item)
            canonical=choices.get(normalized) or old.get(normalized)
            if canonical is None:raise ValueError('Выберите продукт из каталога')
            selected.append(canonical)
        value=', '.join(dict.fromkeys(selected))
        if len(value)>4000:raise ValueError('Слишком много предпочтений')
        fields.append(value)
    conn.execute('INSERT OR REPLACE INTO preferences VALUES(?,?,?,?,?)',(uid,*fields,scale))


def save_config(conn,data):
    existing=config(conn)
    days=data['cook_days']; budget=float(data.get('budget',existing['budget'])); stamp=str(data['time']); people=data.get('people',existing['people'])
    if type(people) is not int or not max(1,len(preferences(conn)))<=people<=12: raise ValueError('Количество людей')
    if not isinstance(days,list) or not 1<=len(days)<=7 or not all(type(d) is int and 0<=d<=6 for d in days) or len(set(days))!=len(days) or not 0<=budget<=maximum_budget() or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',stamp): raise ValueError('Интервал готовки или бюджет')
    days=sorted(days);meal_types=data.get('meal_types',existing['meal_types'])
    if not isinstance(meal_types,list) or not meal_types or any(m not in MEALS for m in meal_types) or len(set(meal_types))!=len(meal_types):raise ValueError('Приёмы пищи')
    meal_types=[m for m in MEALS if m in meal_types]
    cooks=data.get('cooks',min(existing.get('cooks',2),people)); burners=data.get('burners',existing.get('burners',4)); oven=data.get('oven',existing.get('oven',True))
    if type(cooks) is not int or not 1<=cooks<=min(4,people) or type(burners) is not int or not 1<=burners<=8 or type(oven) is not bool:raise ValueError('Оборудование кухни')
    equipment=data.get('equipment',existing['equipment'])
    if not isinstance(equipment,list) or any(tool not in EQUIPMENT for tool in equipment) or len(set(equipment))!=len(equipment):raise ValueError('Оборудование кухни')
    if 'equipment' not in data and 'oven' in data:
        equipment=[tool for tool in equipment if tool!='oven']+(['oven'] if oven else [])
    conn.execute('UPDATE kitchen_settings SET data=? WHERE id=1',(json.dumps({'cook_days':days,'meal_types':meal_types,'setup_complete':True,'time':stamp,'budget':budget,'people':people,'cooks':cooks,'burners':burners,'oven':'oven' in equipment,'equipment':equipment}),))


def excluded(conn):
    terms=[]
    for p in preferences(conn):
        terms.extend(normalize(x) for x in re.split('[,;\n]+',p['disliked']+','+p['excluded']) if x.strip())
    synonyms={'грибы':['шампиньон','гриб'], 'рыба':['рыб','тунец','тунц','лосос','треск','минта'],'тунец':['тунец','тунц'],'консервированный тунец':['тунец консервированный'], 'морепродукты':['морепродукт','кревет'], 'свинина':['свинин'], 'курица':['куриц','курин'], 'индейка':['индейк'], 'говядина':['говядин'], 'свекла':['свекл'], 'чечевица':['чечевиц'],'бобовые':['фасол','нут','чечевиц'],'молочное':['молоко','сметан','сливки','сыр','творог']}
    return list({alias for term in terms for alias in [term,*synonyms.get(term,[])]})


def eligible(conn):
    terms=excluded(conn); equipment=config(conn)['equipment']
    return [r for r in all_recipes(conn) if recipe_fits_equipment(r,equipment) and not any(term in normalize(' '.join([r[0],*r[1]])) for term in terms)]


def previous_week_names(conn,target):
    prev=(date.fromisoformat(target)-timedelta(days=7)).isoformat()
    active=load_plan(conn)
    if active.get('week_start')==prev:
        return {day.get(m,SKIP) for day in active['days'] for m in MEALS}-{SKIP}
    row=conn.execute('SELECT data FROM plan_history WHERE week_start=? ORDER BY id DESC LIMIT 1',(prev,)).fetchone()
    if row:
        plan=json.loads(row[0]);return {day.get(m,SKIP) for day in plan['days'] for m in MEALS}-{SKIP}
    return set()


def carry_sources(row):
    return row.get('sources') or [{'seed':row['source_seed'],'day':row['source_day'],'meal':row['source_meal'],'quantity':row['portions']}]


def frozen_ready(conn,people,target=None):
    active=load_plan(conn)
    reserved={(part['seed'],part['day'],part['meal']) for row in active.get('carryover',[]) for part in carry_sources(row)} if target!=active['week_start'] else set()
    groups=defaultdict(list)
    for row in ready_portions(conn,active):
        if row['storage']=='freezer' and (row['seed'],row['day'],row['meal']) not in reserved:groups[row['name']].append(row)
    bundles=[]
    for group in groups.values():
        pending=sorted(group,key=lambda row:(row['date'],row['prepared']))
        while sum(row['portions'] for row in pending)>=people:
            parts=[]; remaining=people;first=pending[0]
            while remaining:
                row=pending.pop(0); amount=min(remaining,row['portions']);remaining-=amount
                parts.append({'seed':row['seed'],'day':row['day'],'meal':row['meal'],'quantity':amount})
            bundles.append({**first,'portions':people,'sources':parts})
    return bundles


def apply_carryover(plan,catalog,settings,ready,previous,target):
    """Reserve complete frozen household meals, one source per planned meal."""
    days=[{**{meal:SKIP for meal in MEALS},**day} for day in plan['days']]
    carried=[]; occupied=set()
    names={day.get(meal,SKIP) for day in days for meal in MEALS}-{SKIP}
    for source in sorted(ready,key=lambda row:(row['date'],row['prepared'])):
        name=source['name']
        if name not in names:continue
        choices=[(day,meal) for day in range(7) for meal in MEALS if days[day].get(meal,SKIP)==name and (day,meal) not in occupied]
        if not choices:continue
        day,meal=min(choices,key=lambda slot:abs((date.fromisoformat(target)+timedelta(days=slot[0])-date.fromisoformat(source['date'])).days))
        occupied.add((day,meal))
        carried.append({'day':day,'meal':meal,'name':name,'source_seed':source['seed'],'source_day':source['day'],'source_meal':source['meal'],'portions':source['portions'],'sources':source['sources']})
    fresh_names=sorted(names-previous)
    for day in range(7):
        for meal in MEALS:
            if days[day].get(meal,SKIP)!=SKIP and days[day].get(meal,SKIP) in previous and (day,meal) not in occupied:
                if not fresh_names:return None
                days[day][meal]=min(fresh_names,key=lambda name:sum(d.get(m,SKIP)==name for d in days for m in MEALS))
    if len({d.get(m,SKIP) for d in days for m in MEALS}-{SKIP})!=plan['count']:return None
    updated=make_plan(plan['count'],plan['seed'],catalog,settings,days,carried)
    updated['week_start']=target
    return updated


class BudgetError(ValueError):
    pass


def pantry_for_week(conn,target):
    pantry={normalize(row['name']):(row['available'],row['unit']) for row in inventory_view(conn)}
    active=load_plan(conn)
    if active.get('week_start','')>=week_start() and target>active['week_start']:
        for row in purchase_view(conn):
            key=normalize(row['name']); amount,unit=pantry.get(key,(0,row['unit']))
            if unit==row['unit']:pantry[key]=(max(0,amount-row['need']),unit)
    return pantry


def plan_price(conn,plan):
    pantry=pantry_for_week(conn,plan['week_start']); packages=package_catalog(conn)
    finished={row[0] for row in conn.execute('SELECT session FROM finished_batch WHERE seed=?',(plan['seed'],))}
    cost=(conn.execute('SELECT amount FROM actual_cost WHERE seed=?',(plan['seed'],)).fetchone() or [0])[0]; unknown=0; reference=0
    for (product,unit),number in remaining_requirements(plan,finished).items():
        have,have_unit=pantry.get(normalize(product),(0,unit))
        quote=estimate(product,max(0,number-(have if have_unit==unit else 0)),packages.get(product,[]))
        cost+=quote['cost']; unknown+=int(quote['unknown']); reference+=int(quote['estimated'])
    return round(cost,2),unknown,reference


def enforce_plan_budget(conn,plan):
    cost,unknown,reference=plan_price(conn,plan)
    if plan.get('budget_enforced') and (unknown or cost>plan['budget_limit']):
        raise BudgetError(f'Стоимость меню выходит за пределы бюджета {plan["budget_limit"]:g} {currency()} или требует уточнения цены. Оценка: {cost:.0f} {currency()}.')
    plan.update(estimated_cost=cost,unknown_prices=unknown,reference_prices=reference)


def generate(conn,count,target=None,mode='ordinary',locked=None,budget=None,preview=False):
    today=date.today(); current=week_start(today); following=week_start(today+timedelta(days=7))
    target=target or current
    if target not in (current,following):raise ValueError('Можно выбрать текущую или следующую неделю')
    if mode not in ('ordinary','stock','economy','quick','favorites','variety'):raise ValueError('Режим меню')
    if locked is None:locked=[]
    if not isinstance(locked,list) or not all(isinstance(name,str) for name in locked) or len(set(locked))!=len(locked) or len(locked)>count:raise ValueError('Закреплённые блюда')
    previous=previous_week_names(conn,target)
    prefs=config(conn); ready=frozen_ready(conn,prefs['people'],target)
    if budget is not None and (type(budget) not in (int,float) or not 0<=budget<=maximum_budget()):raise BudgetError(f'Укажите бюджет от 0 до {maximum_budget():g} {currency()}.')
    limit=prefs['budget'] if budget is None else budget
    ready_names={row['name'] for row in ready}
    pool=[r for r in eligible(conn) if r[0] not in previous or r[0] in ready_names];
    seed=secrets.randbits(32); rng=random.Random(seed)
    if len(pool)<count: raise ValueError('Недостаточно рецептов без повторов прошлой недели')
    locked_recipes=[r for r in pool if r[0] in locked]
    if len(locked_recipes)!=len(locked):raise ValueError('Закреплённый рецепт не подходит для этой недели')
    liked=[normalize(item) for p in preferences(conn) for item in re.split('[,;\n]+',p['liked']) if item.strip()]
    averages=dict(conn.execute('SELECT recipe,AVG(score) FROM rating GROUP BY recipe'))
    lowest=dict(conn.execute('SELECT recipe,MIN(score) FROM rating GROUP BY recipe'))
    favorite_counts=dict(conn.execute('SELECT recipe,COUNT(*) FROM favorite_recipe GROUP BY recipe'))
    history_frequency=defaultdict(int);seen_weeks=set()
    for (raw,) in conn.execute('SELECT data FROM plan_history WHERE week_start>=? ORDER BY id DESC',( (today-timedelta(days=35)).isoformat(),)):
        previous_plan=json.loads(raw);week=previous_plan.get('week_start')
        if week in seen_weeks:continue
        seen_weeks.add(week)
        for name in {d.get(m,SKIP) for d in previous_plan['days'] for m in MEALS}:history_frequency[name]+=1
    def traits(recipe):
        names=' '.join(normalize(n) for n in recipe[1])
        protein=next((name for name,words in [('птица',('курин','индейк')),('говядина',('говядин','фарш')),('свинина',('свинин','свиной')),('рыба',('тунц','тунец','лосос','треск','минта','кревет','морепродукт')),('растительное',('фасол','нут','чечевиц'))] if any(word in names for word in words)),'прочее')
        garnish=next((word for word in ('картофель','рис','макароны','гречка','булгур','кускус','лаваш') if word in names),'овощи')
        return protein,garnish
    recent={d.get(m,SKIP) for d in load_plan(conn)['days'] for m in MEALS}
    pantry=pantry_for_week(conn,target); packs=package_catalog(conn)
    import math
    expiration={n:expiry for n,expiry in conn.execute("SELECT name,MIN(expires) FROM inventory_lots WHERE expires<>'' AND expires>=? GROUP BY name",(today.isoformat(),))}
    urgent={normalize(n) for n,expiry in expiration.items() if expiry<= (today+timedelta(days=4)).isoformat()}
    best=None; cheapest=None; unknown_candidates=False
    cheapest_recipe={}
    for recipe in pool:
        value=0
        for name,(quantity,unit) in recipe[1].items():
            have,have_unit=pantry.get(normalize(name),(0,unit)); net=max(0,quantity*sum(prefs['scales'])/2-(have if have_unit==unit else 0))
            price=estimate(name,net,packs.get(name,[]))
            value+=price['cost'] if not price['unknown'] else 10000
        cheapest_recipe[recipe[0]]=value
    for attempt in range(96 if budget is not None else 24):
        candidates=[r for r in pool if r[0] not in locked]; selected=locked_recipes[:]; preference_score=0
        carry_candidates=[r for r in candidates if r[0] in ready_names]
        rng.shuffle(carry_candidates)
        for recipe in carry_candidates[:max(0,count-1-len(selected))]:
            selected.append(recipe); candidates.remove(recipe)
        while len(selected)<count:
            weights=[max(.1,(averages.get(r[0],3)/3)*(lowest.get(r[0],3)/3)**.5*(0.6 if r[0] in recent else 1)*(1+0.25*sum(t in normalize(' '.join([r[0],*r[1]])) for t in liked))*(1+.35*favorite_counts.get(r[0],0))/(1+.15*history_frequency[r[0]])) for r in candidates]
            weights=[weight*(1+4*sum(min(pantry.get(normalize(n),(0,u))[0],q)/max(q,1) for n,(q,u) in r[1].items() if pantry.get(normalize(n),(0,u))[1]==u)) for weight,r in zip(weights,candidates)]
            if budget is not None and attempt>=24:
                weights=[weight/(1+cheapest_recipe[r[0]]/100)**3 for weight,r in zip(weights,candidates)]
            choice=min(range(len(candidates)),key=lambda i:cheapest_recipe[candidates[i][0]]) if attempt==0 else rng.choices(range(len(candidates)),weights=weights,k=1)[0]; preference_score+=min(weights[choice],2.0); selected.append(candidates.pop(choice))
        plan=make_plan(count,rng.getrandbits(32),selected,prefs)
        plan=apply_carryover(plan,selected,prefs,ready,previous,target)
        if plan is None:continue
        waste=0; cost=0; stock_used=0; urgent_used=0; missing_prices=0; reference_prices=0
        for product,amount in plan['shopping']:
            number,unit=amount.split(' ',1); need=float(number); have,hu=pantry.get(normalize(product),(0,unit)); have=have if hu==unit else 0; net=max(0,need-have); stock_used+=min(need,have)/max(1,have)
            if normalize(product) in urgent:urgent_used+=min(need,have)/max(1,have)
            quote=estimate(product,net,packs.get(product,[])); cost+=quote['cost']
            if quote['size']:waste+=(quote['buy']-net)/quote['size']
            missing_prices+=int(quote['unknown']); reference_prices+=int(quote['estimated'])
        if not missing_prices:cheapest=cost if cheapest is None else min(cheapest,cost)
        else:unknown_candidates=True
        if budget is not None and (missing_prices or cost>limit):continue
        plan['budget_limit']=limit;plan['budget_enforced']=budget is not None;plan['estimated_cost']=round(cost,2);plan['reference_prices']=reference_prices;plan['unknown_prices']=missing_prices
        base=waste+0.12*len(plan['shopping'])-0.45*preference_score+max(0,cost-limit)/500
        duration=sum(sum(int(step['duration'].split('–')[-1].split()[0]) for step in dish['steps']) for session in plan['sessions'] for dish in session['dishes'])
        favorites=sum(averages.get(r[0],3)+.5*lowest.get(r[0],3) for r in selected)
        repeats=sum((r[0] in recent)+history_frequency[r[0]] for r in selected)
        types=[traits(r) for r in selected];diversity=len({r[0] for r in types})+len({r[1] for r in types})
        score={'ordinary':(-round(stock_used,8),base-.2*diversity),'stock':(-urgent_used,-stock_used,base),'economy':(missing_prices,cost,base,-stock_used),'quick':(duration,base,-stock_used),'favorites':(-favorites,base,-stock_used),'variety':(-diversity,repeats,base,-stock_used)}[mode]
        score=(-len(plan['carryover']),*score)
        if best is None or score<best[0]: best=(score,plan)
    if best is None and budget is not None:
        detail=f' Самый доступный из рассчитанных вариантов — около {math.ceil(cheapest)} {currency()}.' if cheapest is not None else ' Для некоторых продуктов сначала укажите цены.' if unknown_candidates else ''
        raise BudgetError(f'Не удалось подобрать меню на неделю в пределах {budget:g} {currency()} с учётом запасов и текущих предпочтений.{detail}')
    if best is None:raise ValueError('Не удалось совместить замороженные порции и новые блюда')
    best[1]['week_start']=target
    best[1]['mode']=mode
    best[1]['locked']=locked
    if preview:return best[1]
    if target==following:
        return save_draft(conn,best[1])
    active=load_plan(conn)
    if active.get('week_start')==target and conn.execute('SELECT 1 FROM finished_batch WHERE seed=? UNION SELECT 1 FROM batch_timing WHERE seed=?',(active['seed'],active['seed'])).fetchone():
        raise ValueError('Текущая готовка уже началась. Можно подготовить следующую неделю.')
    return replace_plan(conn,best[1])


def calculate_menu_options(conn,data):
    count=data['count']
    if type(count) is not int or count not in range(2,7):
        raise ValueError('Количество блюд')
    return [generate(conn,count,data.get('week_start'),mode,data.get('locked'),data.get('budget'),preview=True)
            for mode in ('economy','stock','ordinary')]


def save_menu_options(conn,options):
    conn.execute('CREATE TABLE IF NOT EXISTS menu_options (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)')
    conn.execute('INSERT OR REPLACE INTO menu_options VALUES(1,?)',(json.dumps(options,ensure_ascii=False),))


def menu_options(conn,data):
    options=calculate_menu_options(conn,data)
    save_menu_options(conn,options)
    return options


def choose_menu_option(conn,data):
    row=conn.execute('SELECT data FROM menu_options WHERE id=1').fetchone()
    if not row:raise ValueError('Сначала подберите варианты')
    plan=next((p for p in json.loads(row[0]) if p['seed']==data['seed']),None)
    if not plan:raise ValueError('Вариант устарел')
    allowed={r[0] for r in eligible(conn)};settings=config(conn)
    if plan['scales']!=settings['scales'] or plan['cook_days']!=settings['cook_days'] or plan.get('meal_types',['lunch','dinner'])!=settings['meal_types'] or any(d.get(m,SKIP)!=SKIP and d.get(m,SKIP) not in allowed for d in plan['days'] for m in MEALS) or not carryover_available(conn,plan):raise ValueError('Настройки изменились, подберите меню повторно')
    enforce_plan_budget(conn,plan)
    if plan['week_start']==week_start(date.today()+timedelta(days=7)):save_draft(conn,plan)
    elif plan['week_start']==week_start():
        active=load_plan(conn)
        if conn.execute('SELECT 1 FROM finished_batch WHERE seed=? UNION SELECT 1 FROM batch_timing WHERE seed=?',(active['seed'],active['seed'])).fetchone():raise ValueError('Готовка уже началась')
        replace_plan(conn,plan)
    else:raise ValueError('Неделя изменилась')
    conn.execute('DELETE FROM menu_options')


def approve_week(conn,data):
    target=data['week_start']; seed=data['seed']
    if target!=week_start(date.today()+timedelta(days=7)):raise ValueError('Подтвердите следующую неделю')
    row=conn.execute('SELECT data FROM weekly_drafts WHERE week_start=?',(target,)).fetchone()
    if not row:raise ValueError('Нет черновика')
    plan=json.loads(row[0]); allowed={r[0] for r in eligible(conn)}; previous=previous_week_names(conn,target)
    carried={(r['day'],r['meal']) for r in plan.get('carryover',[])}
    if any(d.get(m,SKIP)!=SKIP and d.get(m,SKIP) not in allowed or (d.get(m,SKIP) in previous and (i,m) not in carried) for i,d in enumerate(plan['days']) for m in MEALS) or not carryover_available(conn,plan):raise ValueError('Проверьте исключения, прошлую неделю и готовые порции')
    if plan.get('budget_enforced'):enforce_plan_budget(conn,plan)
    confirm_draft(conn,target,seed)


def replace_dish(conn,old,new):
    plan=load_plan(conn); catalog=eligible(conn)
    if conn.execute('SELECT 1 FROM finished_batch WHERE seed=? UNION SELECT 1 FROM batch_timing WHERE seed=?',(plan['seed'],plan['seed'])).fetchone():raise ValueError('Готовка уже завершена. Меню сохранено для учёта порций.')
    names={day.get(meal,SKIP) for day in plan['days'] for meal in MEALS}
    if old==SKIP or old not in names or new in names or new not in {r[0] for r in catalog} or new in previous_week_names(conn,plan.get('week_start',week_start())): raise ValueError('Выбери другое подходящее блюдо без повторов прошлой недели')
    days=[{**{meal:SKIP for meal in MEALS},**day} for day in plan['days']]
    for day in days:
        for meal in MEALS:
            if day.get(meal,SKIP)==old:day[meal]=new
    all_names={d.get(m,SKIP) for d in days for m in MEALS}
    complete=[r for r in all_recipes(conn) if r[0] in all_names]
    settings={**config(conn),'cook_days':plan['cook_days'],'meal_types':plan.get('meal_types',['lunch','dinner']),'scales':plan.get('scales',[1]*plan['people'])}
    updated=make_plan(plan['count'],secrets.randbits(32),complete,settings,days)
    updated['week_start']=plan.get('week_start',week_start())
    updated=apply_carryover(updated,complete,settings,frozen_ready(conn,settings['people'],updated['week_start']),previous_week_names(conn,updated['week_start']),updated['week_start'])
    if updated is None:raise ValueError('Готовые порции изменились. Сформируйте меню заново.')
    if 'budget_limit' in plan:
        updated['budget_limit']=plan['budget_limit'];updated['budget_enforced']=plan.get('budget_enforced',False)
        enforce_plan_budget(conn,updated)
    return replace_plan(conn,updated)


def remaining_requirements(plan,finished=()):
    needs=defaultdict(float)
    for index,session in enumerate(plan['sessions']):
        if index in finished:continue
        for dish in session['dishes']:
            for item in dish['ingredients']:
                name,amount=item.rsplit(' — ',1); quantity,unit=amount.split(' ',1)
                needs[name,unit]+=float(quantity)
    return needs


def edit_meals(conn,data):
    plan=load_plan(conn)
    if data['seed']!=plan['seed'] or data.get('revision',0)!=plan.get('revision',0):raise ValueError('Меню изменилось. Обновите список.')
    def slot(value):
        day,meal=value['day'],value['meal']
        if type(day) is not int or day not in range(7) or meal not in MEALS:raise ValueError('Приём пищи')
        return day,meal
    first=slot(data); action=data['action']; second=slot(data['other']) if action=='swap' else None
    finished={row[0] for row in conn.execute('SELECT session FROM finished_batch WHERE seed=?',(plan['seed'],))}
    starts=plan['cook_days']
    def session_for(day):return next(i for i,start in enumerate(starts) if (day-start)%7<session_length(starts,i))
    carried={(row['day'],row['meal']) for row in plan.get('carryover',[])}
    for position in (first,second) if second else (first,):
        index=session_for(position[0])
        if index in finished or position in carried or conn.execute('SELECT 1 FROM batch_timing WHERE seed=? AND session=? AND finished IS NULL',(plan['seed'],index)).fetchone() or conn.execute('SELECT 1 FROM cooking_progress WHERE seed=? AND task LIKE ? AND done=1',(plan['seed'],f'{index}:%')).fetchone():raise ValueError('Этот приём пищи уже готовится или приготовлен')
    days=[{**{meal:SKIP for meal in MEALS},**day} for day in plan['days']]
    day,meal=first
    if action=='skip':days[day][meal]=SKIP
    elif action=='swap':
        other_day,other_meal=second
        days[day][meal],days[other_day][other_meal]=days[other_day][other_meal],days[day][meal]
    elif action=='replace':
        name=data['name']; allowed={r[0] for r in eligible(conn)}-previous_week_names(conn,plan['week_start'])
        if name not in allowed:raise ValueError('Выберите подходящий рецепт')
        days[day][meal]=name
    else:raise ValueError('Действие')
    names={day.get(meal,SKIP) for day in days for meal in MEALS}-{SKIP}
    catalog=[r for r in all_recipes(conn) if r[0] in names]
    updated=make_plan(len(names),plan['seed'],catalog,{'cook_days':starts,'scales':plan.get('scales',[1]*plan.get('people',2)),'meal_types':plan.get('meal_types',['lunch','dinner'])},days,plan.get('carryover'))
    for index in finished:updated['sessions'][index]=plan['sessions'][index]
    updated['shopping']=[[name,f'{qty:g} {unit}'] for (name,unit),qty in sorted(remaining_requirements(updated).items())]
    for key in ('week_start','budget_limit','budget_enforced','mode','locked'):
        if key in plan:updated[key]=plan[key]
    updated['revision']=plan.get('revision',0)+1
    if 'budget_limit' in updated:enforce_plan_budget(conn,updated)
    replace_plan(conn,updated,archive=False)
    for index in {session_for(first[0]),session_for(second[0])} if second else {session_for(first[0])}:
        conn.execute('DELETE FROM cooking_progress WHERE seed=? AND task LIKE ?',(plan['seed'],f'{index}:%'))
    return updated


def catalog_view(conn,uid):
    ratings=defaultdict(list)
    for user,name,score,comment in conn.execute('SELECT user_id,recipe,score,comment FROM rating'):
        ratings[name].append({'user':user,'score':score,'comment':comment})
    allowed={r[0] for r in eligible(conn)}
    previous=previous_week_names(conn,load_plan(conn).get('week_start',week_start()))
    favorites={row[0] for row in conn.execute('SELECT recipe FROM favorite_recipe WHERE user_id=?',(uid,))}
    custom={row[0] for row in conn.execute('SELECT name FROM recipes')}; photos=dict(conn.execute('SELECT recipe,revision FROM recipe_photos'));settings=config(conn);packages=package_catalog(conn)
    result=[]
    for r in all_recipes(conn):
        quote=recipe_quote(r,settings,{},packages)
        result.append({'name':r[0], 'ingredients':r[1], 'steps':r[2], 'allowed':r[0] in allowed, 'previous_week':r[0] in previous,'ratings':ratings[r[0]],'photo':photo_info(r[0],r[1],photos),'favorite':r[0] in favorites,'custom':r[0] in custom,'minutes':sum(int(step[0].split('–')[-1].split()[0]) for step in r[2]),'estimated_cost':None if quote['unknown'] else quote['cost']})
    return result


def photo_info(name,ingredients,photos):
    if name in photos:return {'url':'/api/recipe/photo?name='+quote(name,safe='')+'&rev='+photos[name],'private':True}
    return recipe_photo(name,ingredients)


def recipe_quote(recipe,settings,pantry,packages):
    items=[];cost=0;unknown=0;covered=0;factor=sum(settings['scales'])/2
    for name,(quantity,unit) in recipe[1].items():
        needed=ceil(quantity*factor); have,have_unit=pantry.get(normalize(name),(0,unit)); have=have if have_unit==unit else 0
        missing=max(0,needed-have);price=estimate(name,missing,packages.get(name,[]));cost+=price['cost'];unknown+=int(price['unknown']);covered+=min(needed,have)/max(1,needed)
        items.append({'name':name,'unit':unit,'needed':needed,'have':min(needed,have),'buy':price['buy'],'cost':price['cost'],'unknown':price['unknown']})
    return {'items':items,'cost':round(cost,2),'unknown':unknown,'coverage':round(covered/max(1,len(items)),3),'missing_count':sum(item['buy']>0 for item in items)}


def free_pantry(conn):
    pantry={normalize(r['name']):(r['available'],r['unit']) for r in inventory_view(conn)}
    plan=load_plan(conn)
    finished={row[0] for row in conn.execute('SELECT session FROM finished_batch WHERE seed=?',(plan['seed'],))}
    for (name,unit),needed in remaining_requirements(plan,finished).items():
        key=normalize(name);quantity,available_unit=pantry.get(key,(0,unit))
        if unit==available_unit:pantry[key]=(max(0,quantity-needed),unit)
    return pantry


def idea_stock_details(ingredients, pantry):
    """Compare the suggested quantities for two portions against usable stock."""
    required=defaultdict(float)
    labels={}
    for item in ingredients:
        name=ALIASES.get(normalize(item['name']), item['name'])
        key=(normalize(name),item['unit'])
        labels.setdefault(key,product_label(name))
        required[key]+=item['qty']
    details=[]
    for (name,unit),needed in required.items():
        quantity,available_unit=pantry.get(name,(0,unit))
        have=min(needed,quantity) if available_unit==unit else 0
        details.append({'name':labels[name,unit],'unit':unit,'needed':needed,
                        'have':have,'missing':needed-have})
    return details if any(item['have']>0 for item in details) else None


def stock_ideas(conn,count=5,people=None,budget=None,minutes=None,free=False):
    if type(count) is not int or count not in range(1,11):raise ValueError('Количество вариантов')
    settings=config(conn)
    if people is not None:
        if type(people) is not int or not 1<=people<=12:raise ValueError('Порции')
        settings={**settings,'people':people,'scales':[1]*people}
    if budget is not None and not 0<=budget<=maximum_budget():raise ValueError('Бюджет')
    if minutes is not None and not 1<=minutes<=1440:raise ValueError('Время')
    pantry=free_pantry(conn) if free else {normalize(r['name']):(r['available'],r['unit']) for r in inventory_view(conn)}
    packages=package_catalog(conn);photos=dict(conn.execute('SELECT recipe,revision FROM recipe_photos'))
    ideas=[]
    for recipe in eligible(conn):
        duration=sum(int(step[0].split('–')[-1].split()[0]) for step in recipe[2])
        if minutes is not None and duration>minutes:continue
        result=recipe_quote(recipe,settings,pantry,packages)
        if not any(item['have'] > 0 for item in result['items']):
            continue
        if budget is not None and (result['unknown'] or result['cost']>budget):continue
        ideas.append({'name':recipe[0],'steps':recipe[2],'photo':photo_info(recipe[0],recipe[1],photos),'people':settings['people'],'minutes':duration,**result})
    return sorted(ideas, key=lambda row: (
        row['missing_count'] > 0,
        -row['coverage'],
        row['missing_count'],
        row['unknown'],
        row['cost'],
    ))[:count]


def stock_action(conn,data):
    people=data['people'];names=data['names'];action=data['action']
    if type(people) is not int or not 1<=people<=12 or not isinstance(names,list) or not 1<=len(names)<=8 or len(set(names))!=len(names):raise ValueError('Выберите блюда и порции')
    catalog={r[0]:r for r in eligible(conn)};settings=config(conn);pantry=free_pantry(conn);packages=package_catalog(conn)
    combined=defaultdict(float)
    for name in names:
        if name not in catalog:raise ValueError('Блюдо больше недоступно')
        recipe=catalog[name]
        for product,(quantity,unit) in recipe[1].items():combined[(product,unit)]+=ceil(quantity*people/2)
    if action=='shop':
        for (name,unit),needed in combined.items():
            available,available_unit=pantry.get(normalize(name),(0,unit));missing=max(0,needed-(available if unit==available_unit else 0))
            if missing:
                qty=estimate(name,missing,packages.get(name,[]))['buy']
                conn.execute('INSERT INTO extra_shopping VALUES(?,?,?,0) ON CONFLICT(name) DO UPDATE SET quantity=MAX(quantity,excluded.quantity),bought=0',(name,qty,unit))
    elif action=='cook':
        request_id=data['request_id']
        if not isinstance(request_id,str) or not 1<=len(request_id)<=100:raise ValueError('Запрос')
        if conn.execute('SELECT 1 FROM spontaneous_batch WHERE request_id=?',(request_id,)).fetchone():return
        for (name,unit),needed in combined.items():
            available,available_unit=pantry.get(normalize(name),(0,unit))
            if available_unit!=unit or available<needed:raise ValueError('Свободных продуктов недостаточно')
        for (name,unit),needed in combined.items():reduce_lots(conn,name,unit,needed,'cooking',only_available=True)
        conn.executemany('INSERT INTO spontaneous_batch(request_id,recipe,portions) VALUES(?,?,?)',[(request_id,name,people) for name in names])
    else:raise ValueError('Действие')


def consume_spontaneous(conn,data):
    if type(data['id']) is not int:raise ValueError('Порции')
    conn.execute('UPDATE spontaneous_batch SET portions=0 WHERE id=?',(data['id'],))


def favorite_recipe(conn,uid,data):
    name=data['name'];favorite=data['favorite']
    if type(favorite) is not bool or name not in {r[0] for r in all_recipes(conn)}:raise ValueError('Рецепт')
    if favorite:conn.execute('INSERT OR IGNORE INTO favorite_recipe VALUES(?,?)',(uid,name))
    else:conn.execute('DELETE FROM favorite_recipe WHERE user_id=? AND recipe=?',(uid,name))


def save_recipe_photo(conn,data):
    name=data['name'];mime=data['mime'];encoded=data['image']
    if not conn.execute('SELECT 1 FROM recipes WHERE name=?',(name,)).fetchone() or mime not in ('image/jpeg','image/png','image/webp') or not isinstance(encoded,str) or len(encoded)>600000:raise ValueError('Фото собственного рецепта')
    try:content=base64.b64decode(encoded,validate=True)
    except (ValueError,TypeError):raise ValueError('Некорректное фото') from None
    valid=(mime=='image/jpeg' and content.startswith(b'\xff\xd8\xff')) or (mime=='image/png' and content.startswith(b'\x89PNG\r\n\x1a\n')) or (mime=='image/webp' and content.startswith(b'RIFF') and content[8:12]==b'WEBP')
    if not valid or not 1<=len(content)<=400000:raise ValueError('Фото должно быть JPEG, PNG или WebP до 400 КБ')
    conn.execute('INSERT OR REPLACE INTO recipe_photos VALUES(?,?,?,?)',(name,mime,content,hashlib.sha256(content).hexdigest()[:20]))


def purchase_view(conn, shopping=None, inventory=None):
    import math
    plan=load_plan(conn)
    finished={row[0] for row in conn.execute('SELECT session FROM finished_batch WHERE seed=?',(plan['seed'],))}
    remaining=remaining_requirements(plan,finished)
    pantry={normalize(r['name']):(r.get('available',r['quantity']),r['unit']) for r in (inventory_view(conn) if inventory is None else inventory)}
    packages=package_catalog(conn)
    rows=[]
    for idx,name,amount,bought in (conn.execute('SELECT id,name,amount,bought FROM shopping ORDER BY id') if shopping is None else shopping):
        number,unit=amount.split(' ',1); need=remaining[name,unit]; have,have_unit=pantry.get(normalize(name),(0,unit)); have=have if have_unit==unit else 0; net=max(0,need-have); quote=estimate(name,net,packages.get(name,[]))
        session_needs=[]; available=have
        for index,session in enumerate(plan['sessions']):
            if index in finished:continue
            needed=sum(float(item.rsplit(' — ',1)[1].split(' ',1)[0]) for dish in session['dishes'] for item in dish['ingredients'] if item.rsplit(' — ',1)[0]==name and item.rsplit(' ',1)[1]==unit)
            if needed:
                session_needs.append({'day':session['day'],'need':needed,'missing':max(0,needed-available)})
                available=max(0,available-needed)
        rows.append({'id':idx,'name':name,'need':need,'unit':unit,'have':have,**quote,'bought':bool(bought),'sessions':session_needs})
    return rows


def package_catalog(conn):
    options=defaultdict(dict)
    for name,size,price in conn.execute('SELECT name,size,price FROM packaging UNION ALL SELECT name,size,price FROM package_options'):
        if size>0:options[name][size]=price
    for name,unit_price in conn.execute('SELECT name,unit_price FROM learned_prices'):
        sizes=list(options.get(name,{}))
        if not sizes:
            reference=REFERENCE.get(name)
            sizes=[reference[0]] if reference and reference[2] else [0]
        options[name]={size:unit_price*size if size else unit_price for size in sizes}
    return {name:list(values.items()) for name,values in options.items()}


def choose_package(options,net):
    options=[pair for pair in options if pair[0]>0]
    if not options:return (0,0)
    import math
    return min(options,key=lambda pair:(pair[1]==0,math.ceil(net/pair[0])*pair[1] if pair[1] else float('inf'),math.ceil(net/pair[0])*pair[0]-net))


def minimum_stock(conn,data):
    product=canonical_product(conn,data['name']);qty=float(data['quantity']);store=str(data.get('store','')).strip()[:80]
    if not product or not 0<=qty<=100000:raise ValueError('Минимальный запас')
    if qty:conn.execute('INSERT OR REPLACE INTO stock_minimum VALUES(?,?,?,?)',(product['name'],qty,product['unit'],store))
    else:conn.execute('DELETE FROM stock_minimum WHERE name=?',(product['name'],))


def stock_topups(conn,apply=False):
    pantry=free_pantry(conn);packages=package_catalog(conn); result=[]
    for name,quantity,unit,store in conn.execute('SELECT name,quantity,unit,store FROM stock_minimum ORDER BY store,name'):
        have,have_unit=pantry.get(normalize(name),(0,unit));missing=max(0,quantity-(have if have_unit==unit else 0))
        quote=estimate(name,missing,packages.get(name,[]))
        result.append({'name':name,'quantity':quantity,'unit':unit,'store':store,'missing':missing,**quote})
        if apply and missing:conn.execute('INSERT INTO extra_shopping VALUES(?,?,?,0) ON CONFLICT(name) DO UPDATE SET quantity=MAX(quantity,excluded.quantity),bought=0',(name,quote['buy'],unit))
    return result


def extra_purchases(conn):
    return [dict(name=n,quantity=q,unit=u,bought=bool(b)) for n,q,u,b in conn.execute('SELECT name,quantity,unit,bought FROM extra_shopping ORDER BY name')]


def save_extra_purchase(conn,data):
    product=canonical_product(conn,str(data['name']))
    quantity=float(data['quantity']); bought=data.get('bought',False)
    if not product or not 0<=quantity<=100000 or type(bought) is not bool:raise ValueError('Дополнительная покупка')
    if not quantity:
        conn.execute('DELETE FROM extra_shopping WHERE name=?',(product['name'],))
        return
    conn.execute('INSERT OR REPLACE INTO extra_shopping VALUES(?,?,?,?)',(product['name'],quantity,product['unit'],int(bought)))


def save_package(conn,data):
    name=str(data['name']).strip()[:100]; size=float(data['size']); price=float(data['price'])
    if not name or not 0<=size<=100000 or not 0<=price<=100000: raise ValueError('Размер и цена упаковки должны быть от 0 до 100 000.')
    if data.get('alternative') is True:
        if not size:raise ValueError('Размер упаковки')
        conn.execute('INSERT OR REPLACE INTO package_options VALUES(?,?,?)',(name,size,price))
    else:conn.execute('INSERT OR REPLACE INTO packaging VALUES(?,?,?)',(name,size,price))
    if price>0:conn.execute('DELETE FROM learned_prices WHERE name=?',(name,))


def price_history(conn):
    result={}
    for name,unit,total,quantity,count,last in conn.execute('SELECT name,unit,SUM(cost),SUM(quantity),COUNT(*),MAX(created) FROM purchase_events WHERE cost>0 GROUP BY name,unit'):
        result[name]={'unit':unit,'average':round(total/quantity,4),'count':count,'last_purchase':last,'last_price':None}
    for name,unit,price,updated in conn.execute('SELECT name,unit,unit_price,updated FROM learned_prices'):
        row=result.setdefault(name,{'unit':unit,'average':price,'count':0,'last_purchase':None})
        row.update(last_price=round(price,4),updated=updated)
    return result


def ready_portions(conn,active):
    plans={active['seed']:active}
    for (raw,) in conn.execute("SELECT data FROM plan_history WHERE json_extract(data,'$.seed') IN (SELECT seed FROM finished_batch) ORDER BY id DESC"):
        plan=json.loads(raw)
        plans.setdefault(plan['seed'],plan)
    ready=[]
    for seed,plan in plans.items():
        finished=[row[0] for row in conn.execute('SELECT session FROM finished_batch WHERE seed=?',(seed,))]
        if not finished:continue
        consumed={(d,m) for d,m in conn.execute('SELECT day,meal FROM meal_consumed WHERE seed=?',(seed,))}
        partial={(d,m):q for d,m,q in conn.execute('SELECT day,meal,consumed FROM meal_portions WHERE seed=?',(seed,))}
        details={(d,m):(storage,target) for d,m,storage,target in conn.execute('SELECT day,meal,storage,target FROM ready_details WHERE seed=?',(seed,))}
        prepared=dict(conn.execute('SELECT session,prepared FROM prepared_batch WHERE seed=?',(seed,)))
        cook_days=plan.get('cook_days',[0,3]); start_date=date.fromisoformat(plan['week_start'])
        carried={(row['day'],row['meal']) for row in plan.get('carryover',[])}
        for session in finished:
            start=cook_days[session]; length=session_length(cook_days,session)
            for offset in range(length):
                day=(start+offset)%7
                for meal in MEALS:
                    portions=plan.get('people',len(plan.get('scales',[1,1])))-partial.get((day,meal),0)
                    if plan['days'][day].get(meal,SKIP)!=SKIP and (day,meal) not in consumed and (day,meal) not in carried and portions>0:
                        storage,target=details.get((day,meal),('',''))
                        ready.append({'seed':seed,'day':day,'date':target or (start_date+timedelta(days=day)).isoformat(),'prepared':prepared.get(session,''),'storage':storage,'meal':meal,'name':plan['days'][day][meal],'portions':portions})
    return ready


def carryover_available(conn,plan):
    active=load_plan(conn);available={(r['seed'],r['day'],r['meal']):r['portions'] for r in ready_portions(conn,active) if r['storage']=='freezer'}
    reserved={(part['seed'],part['day'],part['meal']) for row in active.get('carryover',[]) for part in carry_sources(row)} if plan['week_start']!=active['week_start'] else set()
    needed=defaultdict(int)
    for row in plan.get('carryover',[]):
        for part in carry_sources(row):needed[part['seed'],part['day'],part['meal']]+=part['quantity']
    return all(key not in reserved and available.get(key,0)>=qty for key,qty in needed.items())


def consume_carried(conn,data):
    plan=load_plan(conn); day,meal=data['day'],data['meal']
    if data['seed']!=plan['seed'] or type(day) is not int or meal not in MEALS:raise ValueError('Приём пищи')
    if conn.execute('SELECT 1 FROM carried_consumed WHERE seed=? AND day=? AND meal=?',(plan['seed'],day,meal)).fetchone():return
    row=next((r for r in plan.get('carryover',[]) if r['day']==day and r['meal']==meal),None)
    if row is None:raise ValueError('Готовые порции не найдены')
    available={(r['seed'],r['day'],r['meal']):r['portions'] for r in ready_portions(conn,plan)}
    for part in carry_sources(row):
        remaining=available.get((part['seed'],part['day'],part['meal']),0)
        if remaining:consume(conn,{**part,'quantity':min(remaining,part['quantity'])})
    conn.execute('INSERT INTO carried_consumed VALUES(?,?,?)',(plan['seed'],day,meal))


@lru_cache(maxsize=32)
def cached_schedule(dishes,cooks,burners,oven):
    return cooking_schedule(json.loads(dishes),cooks,burners,oven)


def snapshot(conn,uid,plan=None,shopping=None):
    plan=load_plan(conn) if plan is None else plan
    profiles=preferences(conn); inventory=inventory_view(conn); kitchen=config(conn,profiles)
    finished=[row[0] for row in conn.execute('SELECT session FROM finished_batch WHERE seed=?',(plan['seed'],))]
    ready=ready_portions(conn,plan)
    private_photos=dict(conn.execute('SELECT recipe,revision FROM recipe_photos'))
    photos={d['name']:photo_info(d['name'],[item.rsplit(' — ',1)[0] for item in d['ingredients']],private_photos) for s in plan['sessions'] for d in s['dishes']}
    return {'uid':uid,'reminders':reminder_config(conn,uid),'preferences':profiles,'settings':kitchen,'inventory':inventory,'stock_minimum':stock_topups(conn),'spontaneous':[dict(id=i,recipe=n,portions=q) for i,n,q in conn.execute('SELECT id,recipe,portions FROM spontaneous_batch WHERE portions>0 ORDER BY id DESC')],'extra_purchases':extra_purchases(conn),'ingredient_catalog':ingredient_catalog(conn),'preference_catalog':preference_catalog(conn),'purchases':purchase_view(conn,shopping,inventory),'progress':[dict(task=t,done=bool(d),assignee=a) for t,d,a in conn.execute('SELECT task,done,assignee FROM cooking_progress WHERE seed=?',(plan['seed'],))], 'finished':finished,'started':[row[0] for row in conn.execute('SELECT session FROM batch_timing WHERE seed=? AND finished IS NULL',(plan['seed'],))],'carried_consumed':[{'day':d,'meal':m} for d,m in conn.execute('SELECT day,meal FROM carried_consumed WHERE seed=?',(plan['seed'],))],'ready':ready,'photos':photos,'schedules':[cached_schedule(json.dumps(session['dishes'],ensure_ascii=False),kitchen.get('cooks',min(2,max(1,len(profiles)))),kitchen.get('burners',4),kitchen.get('oven',True)) for session in plan['sessions']],'actual_cost':(conn.execute('SELECT amount FROM actual_cost WHERE seed=?',(plan['seed'],)).fetchone() or [0])[0]}


def rate(conn,uid,data):
    name=data['name']; score=int(data['score']); comment=str(data.get('comment',''))[:1000]
    if not 1<=score<=5 or name not in {r[0] for r in all_recipes(conn)}: raise ValueError('Оценка')
    conn.execute('INSERT OR REPLACE INTO rating VALUES(?,?,?,?)',(uid,name,score,comment))


def save_recipe(conn,data):
    name=str(data['name']).strip()[:100]; ingredients={}; steps=[]
    editing=data.get('editing') is True
    if not name or name==SKIP or (editing and not conn.execute('SELECT 1 FROM recipes WHERE name=?',(name,)).fetchone()) or (not editing and normalize(name) in {normalize(r[0]) for r in all_recipes(conn)}): raise ValueError('Рецепт уже существует или недоступен для изменения')
    known={normalize(n):n for r in all_recipes(conn) for n in r[1]}
    for item in data['ingredients']:
        product=str(item['name']).strip()[:100]; qty=float(item['qty']); unit=item['unit']
        product=known.get(normalize(ALIASES.get(normalize(product),product)),product_label(product))
        if not product or not 0<qty<=2000 or unit not in ('г','мл','шт') or product in ingredients:raise ValueError('Ингредиент')
        canonical=canonical_product(conn,product)
        if canonical and canonical['unit']!=unit:raise ValueError('Единица измерения ингредиента')
        ingredients[product]=(qty,unit)
    for step in data['steps']:
        minutes=int(step['minutes']); text=str(step['text']).strip()[:500]
        if not 1<=minutes<=180 or not text:raise ValueError('Шаг')
        steps.append((f'{minutes} мин',text))
    if not 1<=len(ingredients)<=12 or not 1<=len(steps)<=6:raise ValueError('Некорректный рецепт')
    conn.execute('INSERT OR REPLACE INTO recipes VALUES(?,?)',(name,json.dumps([name,ingredients,steps],ensure_ascii=False)))


def reject_idea(conn,data):
    name=normalize(str(data['name']))[:100]
    if not name:raise ValueError('Название идеи')
    conn.execute('INSERT OR IGNORE INTO rejected_ideas(name) VALUES(?)',(name,))


REMINDERS={'menu':False,'shopping':True,'cooking':True,'expiry':True,'version':True}


def reminder_config(conn,uid):
    row=conn.execute('SELECT data FROM reminder_settings WHERE user_id=?',(uid,)).fetchone()
    return {**REMINDERS,**(json.loads(row[0]) if row else {})}


def save_reminders(conn,uid,data):
    if set(data)!=set(REMINDERS) or not all(type(value) is bool for value in data.values()):raise ValueError('Настройки уведомлений')
    conn.execute('INSERT OR REPLACE INTO reminder_settings VALUES(?,?)',(uid,json.dumps(data)))


def pending_reminders(conn,now,latest=None,installed=None):
    today=now.date(); stamp=today.isoformat(); weekday=today.weekday(); settings=config(conn)
    candidates={}
    if now.hour>=9:
        if weekday==5:candidates['menu']='🍽️ Пора выбрать меню на следующую неделю.'
        if (weekday+1)%7 in settings['cook_days'] and any(row['buy']>0 for row in purchase_view(conn)):candidates['shopping']='🛒 Завтра готовка. Проверьте покупки и разморозьте нужные продукты.'
        if weekday in settings['cook_days'] and now.strftime('%H:%M')>=settings['time']:candidates['cooking']='🍳 Сегодня готовим. Откройте расписание приготовления.'
        expiry=[row['name'] for row in inventory_view(conn) if any(lot['expires'] and lot['expires']<=(today+timedelta(days=2)).isoformat() for lot in row['lots'])]
        if expiry:candidates['expiry']='📦 Проверьте сроки годности: '+', '.join(expiry[:8])
    def version_parts(value):
        try:return tuple(int(part) for part in value.removeprefix('v').split('.'))
        except (ValueError,AttributeError):return (0,)
    if version_parts(latest)>version_parts(installed):candidates['version:'+latest.removeprefix('v')]='⬆️ Доступна версия HomeKitchen v'+latest.removeprefix('v')
    result=[]
    for profile in preferences(conn):
        uid=profile['id']; options=reminder_config(conn,uid)
        sent={row[0] for row in conn.execute('SELECT kind FROM reminder_sent WHERE user_id=? AND day=?',(uid,stamp))}
        for kind,message in candidates.items():
            option=kind.partition(':')[0]
            seen=kind in sent or option=='version' and conn.execute('SELECT 1 FROM reminder_sent WHERE user_id=? AND kind=?',(uid,kind)).fetchone()
            if options[option] and not seen:result.append((uid,stamp,kind,message))
    return result


def statistics(conn):
    records={}
    for row in conn.execute('SELECT data FROM plan_history ORDER BY id'):
        plan=json.loads(row[0]); records[plan['seed']]=plan
    active=load_plan(conn);records[active['seed']]=active
    costs=dict(conn.execute('SELECT seed,amount FROM actual_cost'))
    weeks=defaultdict(float); dishes=defaultdict(int); monthly=defaultdict(float); comparisons=defaultdict(lambda:{'planned':0,'actual':0,'planned_known':False,'portions':0}); reused=0
    completed=defaultdict(set)
    for seed,session in conn.execute('SELECT seed,session FROM finished_batch'):completed[seed].add(session)
    carried_done={(seed,day,meal) for seed,day,meal in conn.execute('SELECT seed,day,meal FROM carried_consumed')}
    for seed,plan in records.items():
        week=plan['week_start'];comparison=comparisons[week]
        if seed in costs:
            weeks[week]+=costs[seed];monthly[week[:7]]+=costs[seed];comparison['actual']+=costs[seed]
        if (seed in costs or completed[seed] or seed==active['seed']) and plan.get('estimated_cost') is not None:
            comparison['planned_known']=True;comparison['planned']+=plan['estimated_cost']
        finished=completed[seed]
        if finished:
            for index,session in enumerate(plan['sessions']):
                if index not in finished:continue
                for dish in session['dishes']:dishes[dish['name']]+=1;comparison['portions']+=dish['portions']
        for row in plan.get('carryover',[]):
            if (seed,row['day'],row['meal']) in carried_done:reused+=row['portions']
    used=conn.execute("SELECT name,SUM(-quantity),unit FROM inventory_movements WHERE reason='cooking' GROUP BY name,unit ORDER BY SUM(-quantity) DESC LIMIT 10").fetchall()
    timing=conn.execute("SELECT COUNT(*),COALESCE(SUM((julianday(finished)-julianday(started))*1440),0) FROM batch_timing WHERE finished IS NOT NULL").fetchone()
    return {'weekly_costs':sorted(weeks.items(),reverse=True)[:12],'monthly_costs':sorted(monthly.items(),reverse=True)[:12],'weekly_comparison':[{'week':week,**row,'cost_per_portion':round(row['actual']/row['portions'],2) if row['portions'] and week in weeks else None} for week,row in sorted(comparisons.items(),reverse=True)[:12]],'popular_dishes':sorted(dishes.items(),key=lambda item:-item[1])[:10],'used_products':used,'reused_portions':reused,'timed_batches':timing[0],'cooking_minutes':round(timing[1]),'total_portions':sum(row['portions'] for row in comparisons.values())}


def cooking_timer(conn,uid,data):
    plan=load_plan(conn);task=data['task'];duration=data['minutes']
    if data['seed']!=plan['seed'] or type(duration) is not int or not 0<=duration<=180 or not isinstance(task,str) or len(task)>250:raise ValueError('Таймер')
    valid={f"{index}:{dish['name']}:{i}" for index,session in enumerate(plan['sessions']) for dish in session['dishes'] for i in range(len(dish['steps']))}
    if task not in valid:raise ValueError('Шаг готовки')
    if duration:conn.execute('INSERT OR REPLACE INTO cooking_timers VALUES(?,?,?,?)',(uid,plan['seed'],task,time.time()+duration*60))
    else:conn.execute('DELETE FROM cooking_timers WHERE user_id=? AND seed=? AND task=?',(uid,plan['seed'],task))


def start_batch(conn,data):
    plan=load_plan(conn);index=data['session']
    if data['seed']!=plan['seed'] or data.get('revision',0)!=plan.get('revision',0) or type(index) is not int or index not in range(len(plan['sessions'])):raise ValueError('План изменился')
    if not conn.execute('SELECT 1 FROM finished_batch WHERE seed=? AND session=?',(plan['seed'],index)).fetchone():
        conn.execute('INSERT OR IGNORE INTO batch_timing(seed,session) VALUES(?,?)',(plan['seed'],index))


def progress(conn,data):
    plan=load_plan(conn)
    if data['seed']!=plan['seed'] or data.get('revision',0)!=plan.get('revision',0) or not isinstance(data['task'],str) or len(data['task'])>200 or data['assignee'] not in ('', *(p['name'] for p in preferences(conn))) or type(data['done']) is not bool: raise ValueError('Задача приготовления')
    conn.execute('INSERT OR REPLACE INTO cooking_progress VALUES(?,?,?,?)',(plan['seed'],data['task'],int(data['done']),data['assignee']))


def actual_cost(conn,data):
    value=float(data['amount']); seed=load_plan(conn)['seed']
    if not 0<=value<=100000: raise ValueError('Сумма')
    conn.execute('INSERT OR REPLACE INTO actual_cost VALUES(?,?)',(seed,value))


def receive_purchases(conn):
    plan=load_plan(conn); total=0
    for row in purchase_view(conn):
        if not row['bought'] or row['buy']<=0: continue
        name,qty,unit=row['name'],row['buy'],row['unit']
        if conn.execute('SELECT 1 FROM stock_receipts WHERE seed=? AND name=?',(plan['seed'],name)).fetchone():continue
        old=conn.execute('SELECT quantity,unit FROM inventory WHERE name=?',(name,)).fetchone()
        if old and old[1]!=unit: raise ValueError('Несовместимые единицы в запасах')
        save_inventory(conn,{'name':name,'quantity':(old[0] if old else 0)+qty,'unit':unit},'purchase')
        conn.execute('INSERT INTO stock_receipts VALUES(?,?,?,?)',(plan['seed'],name,qty,unit))
        if not row['estimated'] and not row['unknown']:total+=row['cost']
    for row in extra_purchases(conn):
        if not row['bought']:continue
        old=conn.execute('SELECT quantity FROM inventory WHERE name=?',(row['name'],)).fetchone()
        save_inventory(conn,{'name':row['name'],'quantity':(old[0] if old else 0)+row['quantity'],'unit':row['unit']},'purchase')
        conn.execute('DELETE FROM extra_shopping WHERE name=?',(row['name'],))
    if total: conn.execute('INSERT INTO actual_cost VALUES(?,?) ON CONFLICT(seed) DO UPDATE SET amount=amount+excluded.amount',(plan['seed'],total))


def receive_partial(conn,data):
    plan=load_plan(conn)
    if data['seed']!=plan['seed'] or data.get('revision',0)!=plan.get('revision',0): raise ValueError('План изменился')
    request_id=data['request_id']; quantity=float(data['quantity']); cost=float(data['cost'])
    if not isinstance(request_id,str) or not 1<=len(request_id)<=100 or not 0<quantity<=100000 or not 0<=cost<=100000: raise ValueError('Количество или цена покупки')
    if conn.execute('SELECT 1 FROM purchase_events WHERE request_id=?',(request_id,)).fetchone(): return
    row=next((r for r in purchase_view(conn) if r['id']==data['id']),None)
    if row is None: raise ValueError('Товар не найден')
    name,unit=row['name'],row['unit']
    old=conn.execute('SELECT quantity FROM inventory WHERE name=?',(name,)).fetchone()
    save_inventory(conn,{'name':name,'unit':unit,'quantity':(old[0] if old else 0)+quantity,'location':data.get('location',''),'expires':data.get('expires','')},'purchase')
    conn.execute('INSERT INTO purchase_events(request_id,seed,name,quantity,unit,cost,created) VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP)',(request_id,plan['seed'],name,quantity,unit,cost))
    if cost>0 and data.get('learn_price',True) is True:
        conn.execute('INSERT INTO learned_prices(name,unit,unit_price) VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET unit=excluded.unit,unit_price=excluded.unit_price,updated=CURRENT_TIMESTAMP',(name,unit,cost/quantity))
    conn.execute('INSERT INTO actual_cost VALUES(?,?) ON CONFLICT(seed) DO UPDATE SET amount=amount+excluded.amount',(plan['seed'],cost))
    conn.execute('UPDATE shopping SET bought=? WHERE id=?',(int(quantity+row['have']>=row['need']),row['id']))


def finish_batch(conn,data):
    plan=load_plan(conn); index=int(data['session'])
    if plan['seed']!=data['seed'] or data.get('revision',0)!=plan.get('revision',0) or index not in range(len(plan['sessions'])):raise ValueError('План изменился')
    if conn.execute('SELECT 1 FROM finished_batch WHERE seed=? AND session=?',(plan['seed'],index)).fetchone():return
    for dish in plan['sessions'][index]['dishes']:
        for item in dish['ingredients']:
            name,quantity=item.rsplit(' — ',1); qty,unit=quantity.split(' ',1)
            old=conn.execute('SELECT quantity,unit FROM inventory WHERE name=?',(name,)).fetchone()
            if old and old[1]==unit:reduce_lots(conn,name,unit,float(qty),'cooking',only_available=True)
    conn.execute('INSERT INTO finished_batch VALUES(?,?)',(plan['seed'],index))
    conn.execute('INSERT INTO prepared_batch VALUES(?,?,?)',(plan['seed'],index,date.today().isoformat()))
    conn.execute('UPDATE batch_timing SET finished=CURRENT_TIMESTAMP WHERE seed=? AND session=? AND finished IS NULL',(plan['seed'],index))


def consume(conn,data):
    plan=load_plan(conn); day=data['day']; meal=data['meal']
    if type(data['seed']) is not int or type(day) is not int or day not in range(7) or meal not in MEALS:raise ValueError('Приём пищи')
    ready=next((r for r in ready_portions(conn,plan) if r['seed']==data['seed'] and r['day']==day and r['meal']==meal),None)
    if not ready:raise ValueError('Порции не готовы или уже отмечены')
    quantity=data.get('quantity',ready['portions'])
    if type(quantity) is not int or not 1<=quantity<=ready['portions']:raise ValueError('Количество порций')
    conn.execute('INSERT INTO meal_portions VALUES(?,?,?,?) ON CONFLICT(seed,day,meal) DO UPDATE SET consumed=consumed+excluded.consumed',(data['seed'],day,meal,quantity))


def update_ready(conn,data):
    seed,day,meal=data['seed'],data['day'],data['meal']; storage,target=data['storage'],data['date']
    if storage not in ('','fridge','freezer') or not isinstance(target,str) or not any(r['seed']==seed and r['day']==day and r['meal']==meal for r in ready_portions(conn,load_plan(conn))):raise ValueError('Готовая порция')
    if target:date.fromisoformat(target)
    conn.execute('INSERT OR REPLACE INTO ready_details VALUES(?,?,?,?,?)',(seed,day,meal,storage,target))
