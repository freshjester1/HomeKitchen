"""Disposable authenticated HTTP server used by browser tests."""
import test_support
import hashlib,hmac,json,os,tempfile,time
from urllib.parse import urlencode
with tempfile.TemporaryDirectory() as temp:
    os.environ.update(KITCHEN_DB=os.path.join(temp,'ui.sqlite3'),KITCHEN_PORT='0',KITCHEN_BIND='127.0.0.1',KITCHEN_MEMBERS='{"501":"Test"}',KITCHEN_OWNER_ID='501',KITCHEN_PEOPLE='2')
    import bot
    from webapp import serve
    from features import save_lot
    save_lot(bot.DB,{'name':'Рис','quantity':2000});bot.DB.commit()
    def ready(server):
        token='fake-ui-token';values={'auth_date':str(int(time.time())),'user':json.dumps({'id':501})};check='\n'.join(f'{key}={value}' for key,value in sorted(values.items()));secret=hmac.new(b'WebAppData',token.encode(),hashlib.sha256).digest();values['hash']=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
        print(json.dumps({'origin':f'http://127.0.0.1:{server.server_port}','initData':urlencode(values)}),flush=True)
    serve('fake-ui-token',bot.DATABASE,ready)
