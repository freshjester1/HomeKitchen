"""Inventory lots, adjustments and reversible manual operations."""
import json
from datetime import date
from collections import defaultdict
from catalog import canonical_product

def inventory_view(conn):
    lots=defaultdict(list);today=date.today().isoformat()
    for ident,name,qty,unit,location,expires,received in conn.execute('SELECT id,name,quantity,unit,location,expires,received FROM inventory_lots ORDER BY name,expires,id'):
        lots[name].append({'id':ident,'quantity':qty,'unit':unit,'location':location,'expires':expires,'received':received,'expired':bool(expires and expires<today)})
    return [{'name':name,'quantity':qty,'available':sum(lot['quantity'] for lot in lots[name] if not lot['expired']),'unit':unit,'location':location or '', 'expires':expires or '', 'lots':lots[name]} for name,qty,unit,location,expires in conn.execute('SELECT i.name,i.quantity,i.unit,d.location,d.expires FROM inventory i LEFT JOIN inventory_details d ON d.name=i.name ORDER BY i.name')]


def stock_details(data):
    location=data.get('location','');expires=data.get('expires','')
    if location not in ('','fridge','freezer','pantry') or not isinstance(expires,str):raise ValueError('Место хранения или срок годности')
    if expires:date.fromisoformat(expires)
    return location,expires


def update_stock_total(conn,name,unit,reason):
    old=conn.execute('SELECT quantity FROM inventory WHERE name=?',(name,)).fetchone();previous=old[0] if old else 0
    rows=conn.execute('SELECT quantity,location,expires FROM inventory_lots WHERE name=? ORDER BY id',(name,)).fetchall()
    total=sum(row[0] for row in rows)
    if total:
        if total>100000:raise ValueError('Количество продукта превышает допустимое')
        conn.execute('INSERT OR REPLACE INTO inventory VALUES(?,?,?)',(name,total,unit))
        location,expires=rows[0][1:] if len(rows)==1 else ('','')
        conn.execute('INSERT OR REPLACE INTO inventory_details VALUES(?,?,?)',(name,location,expires))
    else:
        conn.execute('DELETE FROM inventory WHERE name=?',(name,));conn.execute('DELETE FROM inventory_details WHERE name=?',(name,))
    if total!=previous:conn.execute('INSERT INTO inventory_movements(name,quantity,unit,reason) VALUES(?,?,?,?)',(name,total-previous,unit,reason))


def reduce_lots(conn,name,unit,quantity,reason,only_available=False):
    rows=conn.execute("SELECT id,quantity,expires FROM inventory_lots WHERE name=? AND unit=? ORDER BY expires='',expires,id",(name,unit)).fetchall()
    for ident,have,expires in rows:
        if quantity<=0:break
        if only_available and expires and expires<date.today().isoformat():continue
        used=min(have,quantity);quantity-=used
        if have==used:conn.execute('DELETE FROM inventory_lots WHERE id=?',(ident,))
        else:conn.execute('UPDATE inventory_lots SET quantity=? WHERE id=?',(have-used,ident))
    update_stock_total(conn,name,unit,reason)


def save_lot(conn,data):
    product=canonical_product(conn,str(data['name']));quantity=float(data['quantity']);ident=data.get('id');location,expires=stock_details(data)
    if not product or not 0<=quantity<=100000:raise ValueError('Партия продукта')
    name,unit=product['name'],product['unit'];before=lot_snapshot(conn,name)
    if ident is not None:
        if type(ident) is not int or not conn.execute('SELECT 1 FROM inventory_lots WHERE id=? AND name=?',(ident,name)).fetchone():raise ValueError('Партия не найдена')
        if quantity:conn.execute('UPDATE inventory_lots SET quantity=?,location=?,expires=? WHERE id=?',(quantity,location,expires,ident))
        else:conn.execute('DELETE FROM inventory_lots WHERE id=?',(ident,))
    elif quantity:conn.execute('INSERT INTO inventory_lots(name,quantity,unit,location,expires) VALUES(?,?,?,?,?)',(name,quantity,unit,location,expires))
    update_stock_total(conn,name,unit,'adjustment')
    after=lot_snapshot(conn,name)
    if before!=after:conn.execute('INSERT OR REPLACE INTO inventory_undo VALUES(?,?,?,?)',(name,unit,json.dumps(before),json.dumps(after)))


def save_inventory(conn,data,reason='adjustment'):
    name=str(data['name']).strip()[:100]; quantity=float(data['quantity']); unit=data['unit']
    if not name or not 0<=quantity<=100000 or unit not in ('г','мл','шт'): raise ValueError('Количество или единица измерения')
    product=canonical_product(conn,name)
    if not product or product['unit']!=unit: raise ValueError('Выберите продукт и его единицу измерения из каталога')
    name=product['name']
    old=conn.execute('SELECT quantity FROM inventory WHERE name=?',(name,)).fetchone()
    previous=old[0] if old else 0
    if quantity>previous:
        location,expires=stock_details(data);conn.execute('INSERT INTO inventory_lots(name,quantity,unit,location,expires) VALUES(?,?,?,?,?)',(name,quantity-previous,unit,location,expires))
    elif quantity<previous:
        reduce_lots(conn,name,unit,previous-quantity,reason);return
    elif quantity and ('location' in data or 'expires' in data):
        rows=conn.execute('SELECT id,location,expires FROM inventory_lots WHERE name=?',(name,)).fetchall()
        if len(rows)!=1:raise ValueError('Измените конкретную партию продукта')
        ident,location,expires=rows[0];location,expires=stock_details({'location':data.get('location',location),'expires':data.get('expires',expires)})
        conn.execute('UPDATE inventory_lots SET location=?,expires=? WHERE id=?',(location,expires,ident))
    update_stock_total(conn,name,unit,reason)



def lot_snapshot(conn,name):
    return [list(row) for row in conn.execute('SELECT id,name,quantity,unit,location,expires,received FROM inventory_lots WHERE name=? ORDER BY id',(name,))]


def available_undos(conn):
    return [name for name,after in conn.execute('SELECT name,after FROM inventory_undo ORDER BY name') if lot_snapshot(conn,name)==json.loads(after)]


def undo_inventory(conn,data):
    name=data['name'];row=conn.execute('SELECT unit,before,after FROM inventory_undo WHERE name=?',(name,)).fetchone()
    if not row or lot_snapshot(conn,name)!=json.loads(row[2]):raise ValueError('Остатки уже изменились, отмена невозможна')
    conn.execute('DELETE FROM inventory_lots WHERE name=?',(name,))
    conn.executemany('INSERT INTO inventory_lots(id,name,quantity,unit,location,expires,received) VALUES(?,?,?,?,?,?,?)',json.loads(row[1]))
    update_stock_total(conn,name,row[0],'undo')
    conn.execute('DELETE FROM inventory_undo WHERE name=?',(name,))
