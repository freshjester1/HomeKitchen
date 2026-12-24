import json
import random
from collections import Counter, defaultdict
from datetime import date, timedelta

# Quantities of raw ingredients for two servings (one meal for the couple).
RECIPES = [
    ('Сливочная паста с курицей', {'Куриное филе': (350, 'г'), 'Макароны': (180, 'г'), 'Сливки': (150, 'мл'), 'Лук': (70, 'г'), 'Сыр': (60, 'г')},
     [('8–12 мин', 'Нарежь курицу небольшими кусочками, лук — кубиками, натри сыр.'), ('12–15 мин', 'Обжарь лук и курицу на сковороде. Одновременно вари пасту по инструкции на упаковке.'), ('5–8 мин', 'Добавь сливки к курице, прогрей соус, смешай с пастой и сыром.')]),
    ('Тефтели с рисом в томатном соусе', {'Фарш': (350, 'г'), 'Рис': (150, 'г'), 'Лук': (70, 'г'), 'Морковь': (70, 'г'), 'Томатная пассата': (200, 'г')},
     [('10–15 мин', 'Измельчи лук, смешай с фаршем, солью и специями, сформируй тефтели.'), ('10 мин', 'Натри морковь, обжарь её с оставшимся луком; добавь пассату. Поставь рис вариться.'), ('20–25 мин', 'Туши тефтели в соусе под крышкой до готовности, пока варится рис.')]),
    ('Свинина с картофелем и морковью', {'Свинина': (350, 'г'), 'Картофель': (450, 'г'), 'Морковь': (100, 'г'), 'Лук': (80, 'г')},
     [('10–15 мин', 'Нарежь свинину, смешай с маслом, солью и мягкими специями. Оставь мариноваться.'), ('10–15 мин', 'Пока мясо маринуется, очисти и нарежь картофель, морковь и лук.'), ('40–55 мин', 'Разложи мясо и овощи на противне, запекай при 190–200 °C до полной готовности; в это время готовь другое блюдо.')]),
    ('Гречка с индейкой и овощами', {'Филе индейки': (350, 'г'), 'Гречка': (150, 'г'), 'Лук': (70, 'г'), 'Морковь': (100, 'г'), 'Помидоры': (150, 'г')},
     [('10–15 мин', 'Нарежь индейку, лук, морковь и помидоры. Промой гречку.'), ('12–15 мин', 'Обжарь индейку с луком и морковью, добавь помидоры; параллельно поставь гречку вариться.'), ('10–15 мин', 'Доведи индейку с овощами до готовности, соедини с гречкой или разложи отдельно.')]),
    ('Паста с консервированным тунцом', {'Тунец консервированный (без жидкости)': (220, 'г'), 'Макароны': (180, 'г'), 'Томатная пассата': (200, 'г'), 'Лук': (70, 'г'), 'Сыр': (45, 'г')},
     [('5–8 мин', 'Слей жидкость с тунца, измельчи лук, натри сыр.'), ('10–12 мин', 'Вари макароны, одновременно обжарь лук и протуши его с пассатой.'), ('5 мин', 'Добавь тунец в соус, прогрей, смешай с пастой и посыпь сыром.')]),
    ('Курица в соевом соусе с рисом', {'Куриное филе': (350, 'г'), 'Рис': (150, 'г'), 'Морковь': (100, 'г'), 'Перец сладкий': (150, 'г'), 'Соевый соус': (30, 'мл')},
     [('10 мин', 'Нарежь курицу, смешай с соевым соусом и оставь на 15 минут.'), ('10–15 мин', 'Пока курица маринуется, нарежь перец и морковь, промой рис и поставь вариться.'), ('15–20 мин', 'Обжарь курицу, добавь овощи и доведи до полной готовности. Разложи с рисом.')]),
    ('Говядина с картофельным пюре', {'Говядина': (350, 'г'), 'Картофель': (450, 'г'), 'Молоко': (100, 'мл'), 'Лук': (80, 'г'), 'Морковь': (80, 'г')},
     [('12–15 мин', 'Нарежь говядину, лук и морковь. Очисти картофель.'), ('45–60 мин', 'Обжарь говядину, добавь овощи и воду, туши до мягкости. Параллельно отвари картофель.'), ('8–10 мин', 'Слей воду, разомни картофель с тёплым молоком, разложи с мясом и подливой.')]),
    ('Картофельная запеканка с фаршем', {'Фарш': (350, 'г'), 'Картофель': (450, 'г'), 'Сметана': (100, 'г'), 'Лук': (70, 'г'), 'Сыр': (70, 'г')},
     [('12–15 мин', 'Нарежь картофель тонкими ломтиками, лук — кубиками; натри сыр.'), ('12–15 мин', 'Обжарь фарш с луком до готовности; смажь форму.'), ('40–50 мин', 'Выложи картофель, фарш и сметану слоями, запекай при 190 °C; в конце добавь сыр. Проверь мягкость картофеля.')]),
    ('Рис с морепродуктами и овощами', {'Морепродукты': (350, 'г'), 'Рис': (150, 'г'), 'Перец сладкий': (120, 'г'), 'Морковь': (80, 'г'), 'Соевый соус': (25, 'мл')},
     [('10 мин', 'Подготовь морепродукты по инструкции на упаковке, нарежь овощи, промой рис.'), ('15–20 мин', 'Отвари рис, одновременно обжарь овощи на сковороде.'), ('5–10 мин', 'Добавь морепродукты и приготовь по инструкции, смешай с рисом и соусом.')]),
    ('Индейка в сливочном соусе с макаронами', {'Филе индейки': (350, 'г'), 'Макароны': (180, 'г'), 'Сливки': (150, 'мл'), 'Лук': (70, 'г'), 'Сыр': (50, 'г')},
     [('10 мин', 'Нарежь индейку и лук, натри сыр.'), ('15–20 мин', 'Обжарь индейку с луком до готовности; параллельно поставь макароны.'), ('5 мин', 'Добавь сливки и сыр, прогрей соус, разложи с макаронами.')]),
    ('Куриные котлеты с гречкой', {'Куриный фарш': (350, 'г'), 'Гречка': (150, 'г'), 'Лук': (70, 'г'), 'Яйца': (1, 'шт'), 'Сметана': (60, 'г')},
     [('10–15 мин', 'Измельчи лук, смешай с фаршем, яйцом и специями; сформируй котлеты.'), ('15–20 мин', 'Жарь котлеты партиями до готовности, одновременно вари гречку.'), ('5 мин', 'Разложи гречку с котлетами, сметану добавляй при подаче.')]),
    ('Говяжий фарш с пастой в томатном соусе', {'Фарш': (350, 'г'), 'Макароны': (180, 'г'), 'Томатная пассата': (250, 'г'), 'Лук': (80, 'г'), 'Морковь': (80, 'г')},
     [('10 мин', 'Нарежь лук, натри морковь, поставь воду для пасты.'), ('15–20 мин', 'Обжарь фарш с овощами; параллельно отвари макароны.'), ('8–10 мин', 'Добавь томатную пассату и протуши, затем разложи пасту с соусом.')]),
]
from recipes.extra_recipes import EXTRA_RECIPES
RECIPES.extend(EXTRA_RECIPES)
RECIPES.extend([
 ('Стейк тунца с рисом и сладким перцем', {'Стейки тунца':(400,'г'),'Рис':(150,'г'),'Перец сладкий':(150,'г'),'Соевый соус':(20,'мл')}, [('10 мин','Промой рис и поставь вариться. Обсуши стейки; смешай соевый соус с 1 ч. л. масла, смажь рыбу и оставь на 10 минут в холодильнике.'),('15 мин','Нарежь перец полосками, обжарь на среднем огне 5–7 минут. На другой сковороде обжарь стейки до готовности; рыба должна достичь 63 °C в центре.'),('5 мин','Разложи рис, перец и тунца по порциям. Остуди оставшееся блюдо и убери в холодильник.')]),
 ('Стейк тунца с картофелем и кабачками', {'Стейки тунца':(400,'г'),'Картофель':(450,'г'),'Кабачки':(200,'г')}, [('15 мин','Разогрей духовку до 200 °C. Нарежь картофель кубиками и кабачок крупными кусочками. Стейки обсуши, смажь маслом, добавь соль, чёрный перец и по желанию сушёный чеснок.'),('30 мин','Запекай картофель 20–25 минут, затем добавь кабачки. На сковороде обжарь тунца до 63 °C в центре, пока овощи допекаются.'),('5 мин','Проверь мягкость картофеля. Разложи рыбу с овощами и убери оставшиеся порции в холодильник.')])
])
from recipes.recipe_details import enrich
enrich(RECIPES)
from recipes.more_recipes import MORE_RECIPES
RECIPES.extend(MORE_RECIPES)
COOKING_TIMES = {12:'35–45 мин',19:'35–45 мин',25:'30–45 мин',28:'35–55 мин',29:'30–45 мин',30:'45–75 мин',34:'45–75 мин',35:'30–40 мин',40:'35–45 мин',44:'35–50 мин',50:'35–45 мин',54:'35–45 мин',61:'35–45 мин',64:'35–60 мин',65:'35–55 мин',66:'45–75 мин',67:'45–75 мин',69:'35–45 мин',70:'20–35 мин',71:'20–30 мин',73:'25–35 мин',75:'35–45 мин',78:'35–45 мин',84:'35–40 мин',87:'45–55 мин',89:'30–40 мин',90:'40–55 мин',91:'40–60 мин'}
for i,(name,ingredients,steps) in enumerate(RECIPES):
    if i in COOKING_TIMES:
        steps=list(steps);steps[1]=(COOKING_TIMES[i],steps[1][1]);RECIPES[i]=(name,ingredients,steps)
    products=set(ingredients)
    temperature = ('Доведи запеканку до 74 °C в центре.' if 'запеканка' in name.lower() else
                   'Проверь, что птица достигла 74 °C в центре.' if products & {'Куриное филе','Куриные бёдра','Куриный фарш','Филе индейки','Фарш индейки'} else
                   'Проверь, что фарш достиг 71 °C в центре.' if products & {'Фарш','Свиной фарш'} else
                   'Проверь температуру мяса: 63 °C в центре и минимум 3 минуты отдыха, либо туши до мягкости.' if products & {'Говядина','Свинина'} else
                   'Проверь температуру рыбы: 63 °C в центре.' if products & {'Стейки тунца','Филе лосося','Филе трески','Филе минтая'} else '')
    if temperature:
        steps=list(steps); duration,text=steps[-1];steps[-1]=(duration,text+' '+temperature);RECIPES[i]=(name,ingredients,steps)
DAYS = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
SKIP = 'Пропустить приём пищи'


def amount(value, unit):
    return f'{value} {unit}'


def week_start(day=None):
    day = day or date.today()
    return (day-timedelta(days=day.weekday())).isoformat()


def cooking_schedule(dishes, cooks=2, burners=4, oven=True):
    """Schedule recipe steps in order, conservatively reserving their resources."""
    workers=[0]*cooks
    stove=[0]*burners
    oven_free=0
    pending=[(dish,0,0) for dish in dishes]
    agenda=[]
    while pending:
        choices=[]
        for dish,index,ready in pending:
            step=dish['steps'][index]
            text=step['text'].lower()
            minutes=int(step['duration'].split('–')[-1].split()[0])
            uses_oven=oven and any(word in text for word in ('запека','духовк','противен'))
            uses_stove=any(word in text for word in ('обжар','вари','туши','сковород','кастрюл','кип','вариться','конфор'))
            passive=step.get('passive',False) or (text.startswith(('оставь мариноваться','оставьте мариноваться','маринуй','маринуйте')) and not any(word in text for word in ('нареж','смеш','добав','обжар','перемеша')))
            count=min(burners,2 if uses_stove and any(word in text for word in ('одновременно','параллельно','другой сковород')) else int(uses_stove))
            slots=sorted(range(burners),key=lambda i:stove[i])[:count]
            worker=min(range(cooks),key=lambda i:workers[i])
            begin=max([ready,workers[worker],oven_free if uses_oven else 0,*[stove[i] for i in slots]])
            choices.append((begin,-minutes,dish,index,worker,slots,uses_oven,passive))
        begin,negative,dish,index,worker,slots,uses_oven,passive=min(choices,key=lambda item:(item[0],item[1]))
        end=begin-negative
        workers[worker]=min(end,begin+1) if passive else end
        for slot in slots:stove[slot]=end
        if uses_oven:oven_free=end
        agenda.append({'start':begin,'end':end,'worker':worker,'passive':passive,'dish':dish['name'],'step':index,'equipment':(['Духовка'] if uses_oven else [])+['Конфорка '+str(i+1) for i in slots]})
        pending=[entry for entry in pending if entry[0] is not dish]
        if index+1<len(dish['steps']):pending.append((dish,index+1,end))
    return sorted(agenda,key=lambda task:task['start'])


MEALS=('breakfast','lunch','dinner')
MEAL_LABELS={'breakfast':'завтрак','lunch':'обед','dinner':'ужин'}

def session_length(days,index):
    return (days[(index+1)%len(days)]-days[index])%7 or 7


def make_plan(count, seed, catalog=None, settings=None, assignments=None, carryover=None):
    if type(count) is not int or not (0<=count<=21 if assignments is not None else 2<=count<=6):
        raise ValueError('Допустимо от 2 до 6 блюд')
    catalog = RECIPES if catalog is None else catalog
    settings = settings or {}
    cook_days = settings.get('cook_days',[0,3])
    meal_types=settings.get('meal_types',['lunch','dinner'])
    if not meal_types or assignments is None and count>7*len(meal_types):raise ValueError('Недостаточно приёмов пищи')
    scales = settings.get('scales',[1,1])
    multiplier = sum(scales)/2
    people = len(scales)
    carryover=carryover or []
    carried={(row['day'],row['meal']) for row in carryover}
    if len(catalog)<count:
        raise ValueError('Недостаточно подходящих рецептов для меню')
    names = random.Random(seed).sample(range(len(catalog)), count)
    # Two sessions; a dish may be cooked again in the second session for counts 2/3.
    if count <= 4:
        groups = [names[:2], names[-3:]]
    else:
        first = count // 2
        groups = [names[:first], names[first:]]
    days = [None]*7
    shopping = defaultdict(int)
    sessions = []
    ranges = [[(start+i)%7 for i in range(session_length(cook_days,j))] for j,start in enumerate(cook_days)]
    default= len(cook_days)==2 and meal_types==['lunch','dinner'] and session_length(cook_days,0) in (3,4)
    cursor=0
    for session,day_indices in enumerate(ranges):
        positions=[(day,meal) for day in day_indices for meal in MEALS]
        slots=[]
        for day,meal in positions:
            if assignments is not None:
                value=assignments[day].get(meal,SKIP);slots.append(None if value==SKIP else next(i for i,r in enumerate(catalog) if r[0]==value))
            elif meal not in meal_types:slots.append(None)
            elif default:
                group=groups[session];slots.append(group[cursor%len(group)]);cursor+=1
            else:
                slots.append(names[cursor%len(names)]);cursor+=1
        if default:cursor=0
        for day in day_indices:days[day]={'day':DAYS[day],**{meal:SKIP for meal in MEALS}}
        for slot,(day,meal) in zip(slots,positions):
            if slot is not None:days[day][meal]=catalog[slot][0]
        fresh_slots=[slot for slot in range(len(slots)) if slots[slot] is not None and positions[slot] not in carried]
        batch = Counter(slots[slot] for slot in fresh_slots)
        dishes = []
        for index, meals in batch.items():
            name, ingredients, steps = catalog[index]
            supplies = []
            for product, (quantity, unit) in ingredients.items():
                total = int(quantity * meals * multiplier + 0.999999)
                shopping[(product, unit)] += total
                supplies.append(f'{product} — {amount(total, unit)}')
            uses = [f'{DAYS[positions[slot][0]]} — {MEAL_LABELS[positions[slot][1]]}'
                    for slot in fresh_slots if slots[slot] == index]
            dishes.append({'name': name, 'portions': people * meals, 'ingredients': supplies, 'uses': uses,
                           'steps': [{'duration': duration, 'text': text} for duration, text in steps]})
        dishes.sort(key=lambda dish: sum(int(step['duration'].split('–')[-1].split()[0]) for step in dish['steps']), reverse=True)
        longest = dishes[0]['name'] if dishes else ''
        others = ', '.join(dish['name'] for dish in dishes[1:])
        sessions.append({'day': DAYS[day_indices[0]], 'portions': sum(slot is not None for slot in slots) * people, 'cook_portions':len(fresh_slots)*people, 'dishes': dishes,
                         'prep': '10–20 мин: проверь запасы, подготовь контейнеры, взвесь ингредиенты. Сначала поставь мариноваться мясо, если нужен маринад. Затем нарежь овощи и разложи продукты по блюдам.',
                         'parallel': f'Начни с блюда «{longest}». Когда оно запекается или тушится, подготовь ингредиенты и гарниры для следующих блюд: {others}. На свободной конфорке можно варить гарнир, пока обжаривается мясо; если посуды не хватает, готовь партиями. Время в рецептах примерное и зависит от объёма.' if dishes else 'Все порции этого сеанса уже готовы.',
                         'finish': 'Разложи в неглубокие контейнеры по дням. Охлади и убери готовую еду в холодильник или морозилку в течение 2 часов. Рис охлади в течение часа; порции с рисом на срок более 24 часов заморозь. Остальные блюда на третий-четвёртый день храни при температуре до 4 °C или заморозь. Разогревай порцию до 74 °C.'})
    return {'count': count, 'seed': seed, 'week_start':week_start(), 'days': days, 'sessions': sessions, 'cook_days': cook_days, 'meal_types':meal_types, 'scales': scales, 'people':people,'carryover':carryover,
            'shopping': [[product, amount(quantity, unit)] for (product, unit), quantity in sorted(shopping.items())]}


def save_plan(conn, count, seed):
    plan = make_plan(count, seed)
    return replace_plan(conn, plan)


def replace_plan(conn, plan, archive=True):
    row = conn.execute('SELECT data FROM weekly_plan WHERE id=1').fetchone()
    same_week=False
    if row:
        snapshot = conn.execute('SELECT id,name,amount,bought FROM shopping ORDER BY id').fetchall()
        previous=json.loads(row[0])
        same_week=previous.get('week_start')==plan.get('week_start')
        if archive:conn.execute('INSERT INTO plan_history(data,shopping,week_start,dish_count) VALUES(?,?,?,?)', (row[0], json.dumps(snapshot, ensure_ascii=False),previous.get('week_start',week_start()),previous['count']))
    # Preserve checked products only when exactly the same amount is required.
    previous = {(name, qty): bought for name, qty, bought in conn.execute('SELECT name,amount,bought FROM shopping')} if same_week else {}
    conn.execute('DELETE FROM shopping')
    conn.executemany('INSERT INTO shopping(id,name,amount,bought) VALUES(?,?,?,?)',
                     [(i, name, qty, previous.get((name, qty), 0)) for i, (name, qty) in enumerate(plan['shopping'], 1)])
    conn.execute('INSERT OR REPLACE INTO weekly_plan VALUES(1,?)', (json.dumps(plan, ensure_ascii=False),))
    return plan


def initialize(conn, settings=None):
    conn.execute('CREATE TABLE IF NOT EXISTS weekly_plan (id INTEGER PRIMARY KEY, data TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS weekly_drafts (week_start TEXT PRIMARY KEY, data TEXT NOT NULL, confirmed INTEGER NOT NULL DEFAULT 0)')
    conn.execute('CREATE TABLE IF NOT EXISTS plan_history (id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT DEFAULT CURRENT_TIMESTAMP, data TEXT NOT NULL, shopping TEXT NOT NULL)')
    columns={row[1] for row in conn.execute('PRAGMA table_info(plan_history)')}
    if 'week_start' not in columns: conn.execute('ALTER TABLE plan_history ADD COLUMN week_start TEXT')
    if 'dish_count' not in columns: conn.execute('ALTER TABLE plan_history ADD COLUMN dish_count INTEGER')
    if 'deleted_at' not in columns: conn.execute('ALTER TABLE plan_history ADD COLUMN deleted_at TEXT')
    for ident,created,raw in conn.execute('SELECT id,created,data FROM plan_history WHERE week_start IS NULL OR dish_count IS NULL').fetchall():
        old=json.loads(raw);old['week_start']=old.get('week_start',week_start(date.fromisoformat(created[:10])))
        conn.execute('UPDATE plan_history SET week_start=?,dish_count=?,data=? WHERE id=?',(old['week_start'],old['count'],json.dumps(old,ensure_ascii=False),ident))
    conn.execute('CREATE INDEX IF NOT EXISTS plan_history_week ON plan_history(week_start,id DESC)')
    if not conn.execute('SELECT 1 FROM weekly_plan WHERE id=1').fetchone():
        replace_plan(conn, make_plan(4, date.today().isocalendar().week, settings=settings))
    else:
        plan = load_plan(conn)
        if 'week_start' not in plan:
            plan['week_start'] = week_start()
            conn.execute('UPDATE weekly_plan SET data=? WHERE id=1',(json.dumps(plan,ensure_ascii=False),))
    conn.commit()


def load_plan(conn):
    return detailed_plan(json.loads(conn.execute('SELECT data FROM weekly_plan WHERE id=1').fetchone()[0]))


def drafts(conn):
    return [{'plan':detailed_plan(json.loads(raw)),'confirmed':bool(confirmed)} for raw,confirmed in conn.execute('SELECT data,confirmed FROM weekly_drafts ORDER BY week_start')]


def save_draft(conn,plan):
    conn.execute('INSERT OR REPLACE INTO weekly_drafts VALUES(?,?,0)',(plan['week_start'],json.dumps(plan,ensure_ascii=False)))
    return plan


def confirm_draft(conn,week,seed):
    row=conn.execute('SELECT data FROM weekly_drafts WHERE week_start=?',(week,)).fetchone()
    if not row or json.loads(row[0])['seed']!=seed: raise ValueError('Черновик изменился')
    conn.execute('UPDATE weekly_drafts SET confirmed=1 WHERE week_start=?',(week,))


def activate_due_draft(conn,today=None):
    target=week_start(today)
    row=conn.execute('SELECT data FROM weekly_drafts WHERE week_start=? AND confirmed=1',(target,)).fetchone()
    if not row:return False
    plan=json.loads(row[0])
    if plan.get('carryover'):
        from features import carryover_available
        if not carryover_available(conn,plan):
            conn.execute('UPDATE weekly_drafts SET confirmed=0 WHERE week_start=?',(target,))
            return False
    if plan.get('budget_enforced'):
        from features import enforce_plan_budget, BudgetError
        try:enforce_plan_budget(conn,plan)
        except BudgetError:
            conn.execute('UPDATE weekly_drafts SET confirmed=0 WHERE week_start=?',(target,))
            return False
    replace_plan(conn,plan)
    conn.execute('DELETE FROM weekly_drafts WHERE week_start=?',(target,))
    return True


def detailed_plan(plan):
    details={name:steps for name,_,steps in RECIPES}
    for session in plan['sessions']:
        for dish in session['dishes']:
            if dish['name'] in details:
                dish['steps']=[{'duration':duration,'text':text} for duration,text in details[dish['name']]]
    return plan


def preview_history(conn, history_id):
    row=conn.execute('SELECT data FROM plan_history WHERE id=? AND deleted_at IS NULL',(history_id,)).fetchone()
    if not row:raise ValueError('История не найдена')
    return detailed_plan(json.loads(row[0]))

def history(conn):
    return [{'id': row[0], 'created': row[1], 'count':row[2], 'week_start':row[3]} for row in conn.execute('SELECT id,created,dish_count,week_start FROM plan_history WHERE deleted_at IS NULL ORDER BY id DESC LIMIT 50')]


def delete_history(conn,ids):
    """Remove selected snapshots from the visible history, retaining stock references."""
    if not isinstance(ids,list) or not 1<=len(ids)<=50 or not all(type(ident) is int and ident>0 for ident in ids):
        raise ValueError('Выберите записи истории')
    placeholders=','.join('?' for _ in ids)
    conn.execute(f'UPDATE plan_history SET deleted_at=CURRENT_TIMESTAMP WHERE deleted_at IS NULL AND id IN ({placeholders})',ids)


def restore_plan(conn, history_id):
    row = conn.execute('SELECT data,shopping FROM plan_history WHERE id=? AND deleted_at IS NULL', (history_id,)).fetchone()
    if not row:
        raise ValueError('История не найдена')
    plan = replace_plan(conn, json.loads(row[0]))
    conn.execute('DELETE FROM shopping')
    conn.executemany('INSERT INTO shopping(id,name,amount,bought) VALUES(?,?,?,?)', json.loads(row[1]))
    return plan
