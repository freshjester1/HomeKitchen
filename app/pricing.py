"""Conservative editable reference estimates in RUB for grocery shopping.

Reference values are planning estimates, not live store quotes. Regional CPI
price tables and typical retail package sizes inform the defaults; the user's
known package price always overrides them.
"""
from math import ceil
import os
from config import currency

# (typical purchase unit, price in RUB, sold in a full package)
# Weighed goods are quoted per kg / litre; eggs and lavashe in packs.
REFERENCE = {
    'Баклажаны': (1000, 250, False), 'Брокколи': (400, 180, True),
    'Булгур': (450, 140, True), 'Говядина': (1000, 900, False),
    'Гречка': (800, 115, True), 'Кабачки': (1000, 175, False),
    'Капуста белокочанная': (1000, 65, False), 'Картофель': (1000, 65, False),
    'Креветки': (400, 570, True), 'Куриное филе': (1000, 470, False),
    'Куриные бёдра': (1000, 330, False), 'Куриный фарш': (1000, 390, False),
    'Кускус': (450, 160, True), 'Лаваш': (2, 95, True),
    'Лук': (1000, 60, False), 'Макароны': (450, 90, True),
    'Манная крупа': (700, 90, True), 'Молоко': (1000, 115, True),
    'Морепродукты': (400, 390, True), 'Морковь': (1000, 65, False),
    'Мука': (1000, 85, True), 'Нут консервированный': (240, 120, True),
    'Огурцы': (1000, 220, False), 'Перец сладкий': (1000, 350, False),
    'Помидоры': (1000, 240, False), 'Рис': (900, 155, True),
    'Свинина': (1000, 560, False), 'Свиной фарш': (1000, 510, False),
    'Свёкла': (1000, 65, False), 'Сливки': (200, 125, True),
    'Сметана': (300, 135, True), 'Соевый соус': (200, 135, True),
    'Стейки тунца': (400, 650, True), 'Сыр': (200, 230, True),
    'Творог': (200, 125, True), 'Томатная пассата': (500, 140, True),
    'Тунец консервированный (без жидкости)': (120, 160, True),
    'Фарш': (1000, 620, False), 'Фарш индейки': (1000, 520, False),
    'Фасоль консервированная': (240, 115, True), 'Филе индейки': (1000, 610, False),
    'Филе лосося': (500, 950, True), 'Филе минтая': (400, 190, True),
    'Филе трески': (400, 330, True), 'Цветная капуста': (400, 160, True),
    'Чечевица': (450, 130, True), 'Шампиньоны': (1000, 380, False),
    'Шпинат': (400, 190, True), 'Яблоки': (1000, 170, False), 'Яйца': (10, 115, True),
}


def estimate(name, needed, options=()):
    """Return purchase quantity, amount, and price confidence for missing stock."""
    if needed <= 0:
        return {'buy':0,'size':0,'packs':0,'price':0,'cost':0,'estimated':False,'unknown':False}
    setting=os.environ.get('KITCHEN_REFERENCE_PRICES','auto').lower()
    reference = REFERENCE.get(name) if setting=='1' or setting=='auto' and currency() in ('₽','RUB') else None
    loose=next((price for size,price in options if size==0 and price>0),None)
    if loose is not None:
        return {'buy':needed,'size':0,'packs':0,'price':0,'cost':round(needed*loose,2),'estimated':False,'unknown':False}
    priced = [(size, price, False) for size, price in options if size > 0 and price > 0]
    if not priced and reference:
        size, price, packaged = reference
        if options:
            priced=[(custom_size, price/size*custom_size, True) for custom_size, _ in options if custom_size>0]
        if not priced and not packaged:
            return {'buy':needed,'size':0,'packs':0,'price':0,'cost':round(needed*price/size,2),'estimated':True,'unknown':False}
        if not priced:
            priced=[(size,price,True)]
    if not priced:
        return {'buy':needed,'size':0,'packs':0,'price':0,'cost':0,'estimated':False,'unknown':True}
    size, price, estimated=min(priced,key=lambda row:(ceil(needed/row[0])*row[1],ceil(needed/row[0])*row[0]-needed))
    packs=ceil(needed/size)
    return {'buy':packs*size,'size':size,'packs':packs,'price':round(price,2),'cost':round(packs*price,2),'estimated':estimated,'unknown':False}
