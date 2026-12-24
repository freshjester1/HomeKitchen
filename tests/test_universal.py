import test_support
import os
import sqlite3
from unittest.mock import patch
from config import validate, sync_members
from features import initialize_features, config, save_config
from pricing import estimate

with patch.dict(os.environ, {'KITCHEN_MEMBERS':'{"301":"Member A"}', 'KITCHEN_OWNER_ID':'301','KITCHEN_PEOPLE':'5','MINI_APP_URL':'https://example.invalid','TELEGRAM_BOT_TOKEN':'test-token','KITCHEN_CURRENCY':'EUR','KITCHEN_DEFAULT_BUDGET':'80','KITCHEN_MAX_BUDGET':'250','KITCHEN_REFERENCE_PRICES':'auto'}):
    validate()
    conn=sqlite3.connect(':memory:')
    conn.executescript('CREATE TABLE member(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE shopping(id INTEGER PRIMARY KEY,name TEXT,amount TEXT,bought INTEGER DEFAULT 0);')
    sync_members(conn)
    initialize_features(conn)
    settings=config(conn)
    assert settings['people']==5 and settings['budget']==80 and settings['currency']=='EUR' and settings['max_budget']==250
    assert estimate('Рис',100)['unknown']
    assert estimate('Рис',100,[(500,2)])['cost']==2
    for people in (1,5,12):
        save_config(conn,{'cook_days':[0,3],'time':'10:00','budget':80,'people':people})
        assert len(config(conn)['scales'])==people
    try:save_config(conn,{'cook_days':[0,3],'time':'10:00','budget':251,'people':5})
    except ValueError:pass
    else:raise AssertionError('Custom budget limit not respected')
print('Universal members, household sizes, currency, prices and budget passed')
