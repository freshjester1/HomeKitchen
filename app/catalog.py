"""Recipe and ingredient catalog shared by all kitchen services."""
import hashlib
import json
from functools import lru_cache
from planner import RECIPES

def product_label(value):
    return value[:1].upper()+value[1:]


def normalize(value):
    return value.lower().replace('ё','е').strip()


# Canonical catalog names match the actual recipe ingredients. Fresh fish stays separate from canned fish.
ALIASES = {'куриная грудка':'Куриное филе','куриные грудки':'Куриное филе','филе курицы':'Куриное филе','филе куриной грудки':'Куриное филе','куриная грудка без кости':'Куриное филе','стейк тунца':'Стейки тунца','тунец стейк':'Стейки тунца','болгарский перец':'Перец сладкий','сладкий перец':'Перец сладкий','репчатый лук':'Лук','капуста':'Капуста белокочанная','паста':'Макароны'}
PREFERENCE_GROUPS=('Курица','Индейка','Рыба','Тунец','Консервированный тунец','Морепродукты','Грибы','Бобовые','Молочное')


def ingredient_catalog(conn):
    custom = tuple(row[0] for row in conn.execute('SELECT data FROM recipes ORDER BY name'))
    inventory = tuple(conn.execute('SELECT name,unit FROM inventory ORDER BY name'))
    return list(_ingredient_catalog(custom, inventory))


@lru_cache(maxsize=16)
def _ingredient_catalog(custom, inventory):
    groups = {'Мясо и птица':{'Куриное филе','Куриный фарш','Филе индейки','Свинина','Говядина','Фарш','Куриные бёдра','Свиной фарш','Фарш индейки'},'Рыба и морепродукты':{'Стейки тунца','Тунец консервированный (без жидкости)','Морепродукты','Креветки','Филе лосося','Филе минтая','Филе трески'},'Овощи, фрукты и грибы':{'Картофель','Лук','Морковь','Кабачки','Капуста белокочанная','Огурцы','Помидоры','Перец сладкий','Шампиньоны','Баклажаны','Брокколи','Цветная капуста','Свёкла','Яблоки','Шпинат'},'Молочные продукты и яйца':{'Сыр','Сметана','Сливки','Молоко','Яйца','Творог'},'Бобовые':{'Чечевица','Нут консервированный','Фасоль консервированная'},'Крупы, макароны и хлеб':{'Рис','Гречка','Макароны','Лаваш','Булгур','Кускус','Манная крупа','Мука'}}
    products={name:unit for _,ingredients,_ in [*RECIPES, *map(json.loads,custom)] for name,(_,unit) in ingredients.items()}
    for name,unit in inventory:
        products.setdefault(name,unit)
    return [{'id':hashlib.sha256(normalize(name).encode()).hexdigest()[:20],'name':name,'unit':unit,'category':next((group for group,items in groups.items() if name in items),'Соусы и другие продукты'),'aliases':[alias for alias,canonical in ALIASES.items() if canonical==name]} for name,unit in sorted(products.items(),key=lambda item:normalize(item[0]))]


def canonical_product(conn,name):
    target=ALIASES.get(normalize(name),name)
    known={normalize(item['name']):item for item in ingredient_catalog(conn)}
    return known.get(normalize(target))


def preference_catalog(conn):
    products=ingredient_catalog(conn)
    known={normalize(product['name']) for product in products}
    groups=[{'name':name,'category':'Группы продуктов','aliases':[]} for name in PREFERENCE_GROUPS if normalize(name) not in known]
    return groups+products


def all_recipes(conn):
    return [*RECIPES, *[json.loads(row[0]) for row in conn.execute('SELECT data FROM recipes ORDER BY name')]]
