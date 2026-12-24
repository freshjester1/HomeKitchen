import test_support
import os
import sqlite3
from unittest.mock import patch
from config import members, owner_id, sync_members, validate
from planner import make_plan, initialize, load_plan
from features import initialize_features, config, generate, save_config

with patch.dict(os.environ, {
    "KITCHEN_MEMBERS": '{"101":"А","102":"Б","103":"В"}',
    "KITCHEN_OWNER_ID": "102",
    "KITCHEN_PEOPLE": "4",
    "MINI_APP_URL": "https://example.invalid",
    "TELEGRAM_BOT_TOKEN": "test-token",
}):
    validate()
    assert len(members()) == 3 and owner_id() == 102
    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE member(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE shopping(id INTEGER PRIMARY KEY,name TEXT,amount TEXT,bought INTEGER DEFAULT 0);")
    sync_members(db)
    initialize_features(db)
    initialize(db, config(db))
    assert sum(s["portions"] for s in load_plan(db)["sessions"]) == 56
    for people in (3, 4, 6, 12):
        save_config(db, {"cook_days": [0, 3], "time": "10:00", "budget": 1000, "people": people})
        plan = generate(db, 3)
        assert plan["people"] == people and sum(s["portions"] for s in plan["sessions"]) == people * 14
    with patch.dict(os.environ, {"KITCHEN_MEMBERS": '{"102":"Б"}'}):
        sync_members(db)
        assert db.execute("SELECT id FROM member").fetchall() == [(102,)]
    for people in (1, 2, 12):
        plan = make_plan(4, 123, settings={"scales":[1]*people})
        assert sum(d["portions"] for s in plan["sessions"] for d in s["dishes"]) == 14 * people
print("Household configuration, initial menu, portion scaling and member removal passed")
