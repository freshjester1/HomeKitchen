import json
import os
from pathlib import Path
from config import PROJECT_ROOT

PHOTO_DIR=Path(os.environ.get('KITCHEN_PHOTOS_DIR',str(PROJECT_ROOT / 'photos')))
FILES={
 'pasta_cream':'Chicken fettuccine alfredo.JPG',
 'pasta_tomato':'Pasta with meatballs 1.jpg',
 'potato_meat':'Roasted potatoes chicken.jpg',
 'rice_meat':'Fried chicken with vegetables and rice.jpg',
 'buckwheat':'Grechka and beef 1.jpg',
 'tuna':'Pasta with Tuna (4690354038).jpg',
 'seafood':'Shrimp Fried Rice (Taiwan).jpg',
 'stew':'Beef stew with potatoes and carrots - Massachusetts.jpg',
 'wrap':'Shawarma closeup.png',
 'omelette':'A potato omelette.jpg',
 'casserole':'Potato gratin on stove.jpg',
 'mushroom':'Creamy Mushroom Pasta.jpg',
 'meatballs':'Meat balls in tomatoes sauce (9368881060).jpg',
}
_cache={};_stamp=None


def manifest():
    global _cache,_stamp
    path=PHOTO_DIR/'generated-manifest.json'
    try:
        stamp=path.stat().st_mtime_ns
        if stamp!=_stamp:
            data=json.loads(path.read_text(encoding='utf-8'))
            _cache={key:value for key,value in data.items() if value.get('recipe')==key and value.get('generated') is True and (PHOTO_DIR/value['file']).is_file()}
            _stamp=stamp
    except (OSError,ValueError,KeyError):
        pass
    return _cache


def category(name, ingredients=None):
    text=name.lower().replace('ё','е')
    combined=' '.join([text,*(ingredients or {})]).lower().replace('ё','е')
    if 'шаурм' in text or 'лаваш' in combined: return 'wrap'
    if 'омлет' in text: return 'omelette'
    if 'запекан' in text or 'гратен' in text: return 'casserole'
    if 'тефтел' in text or 'фрикадел' in text or 'котлет' in text or 'голубц' in text: return 'meatballs'
    if 'тунец' in combined or 'тунц' in combined: return 'tuna'
    if 'морепродукт' in combined or 'кревет' in combined: return 'seafood'
    if 'греч' in combined: return 'buckwheat'
    if ('паст' in text or 'макарон' in combined or 'лапш' in combined):
        if 'гриб' in combined or 'шампиньон' in combined: return 'mushroom'
        return 'pasta_tomato' if 'томат' in combined or 'фарш' in combined else 'pasta_cream'
    if 'рис' in combined: return 'rice_meat'
    if 'картоф' in combined: return 'potato_meat'
    return 'stew'


def recipe_photo(name,ingredients=None):
    data=manifest().get(name)
    return dict(data,url='/photos/'+data['file']) if data else None
