"""Check release request authorization and host selection against test data."""

import test_support
import importlib.util
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ['KITCHEN_DB'] = ':memory:'
import bot
import release_updates as updates

with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    (folder / 'VERSION').write_text('0.0.10')
    (folder / 'latest-release.txt').write_text('0.0.11')
    bot.DB.executemany('INSERT INTO member VALUES(?,?)', [(11,'Owner'),(12,'Member')])
    with patch.object(bot,'DATABASE',str(folder/'kitchen.sqlite3')), patch.object(bot,'VERSION_FILE',folder/'VERSION'), patch.object(bot,'owner_id',return_value=11), patch.object(bot,'host_updates_enabled',return_value=True), patch.object(bot,'say') as say, patch.object(bot,'api'):
        def callback(user, action, version='0.0.11', kind='private'):
            bot.callback({'id':'test','from':{'id':user},'message':{'chat':{'id':user,'type':kind}},'data':f'release:{action}:{version}'})
        callback(12,'install')
        callback(11,'install',kind='group')
        callback(11,'install','0.0.99')
        callback(11,'review')
        assert not (folder / updates.REQUEST).exists()
        assert say.call_args.args[2][0][0]['callback_data']=='release:install:0.0.11'
        callback(11,'install')
        assert (folder / updates.REQUEST).read_text().strip()=='0.0.11'
        callback(11,'install')
        assert 'уже запрошено' in say.call_args.args[1]
        (folder / updates.RESULT).write_text('{"version":"0.0.11","success":true}')
        assert updates.release_result(folder)['success']
    assert updates.available_release(folder,'0.0.12') is None

with patch.object(bot,'owner_id',return_value=11), patch.object(bot,'host_updates_enabled',return_value=True), patch.object(bot,'MINI_APP_URL','https://kitchen.example.org'), patch.object(bot,'say') as say, patch.object(bot,'api') as api:
    bot.register_commands()
    assert [[row['command'] for row in call.kwargs['commands']] for call in api.call_args_list[:3]]==[
        ['start'], ['start'], ['start','update'],
    ]
    assert api.call_args_list[-1].args==('setChatMenuButton',)
    assert api.call_args_list[-1].kwargs['menu_button']=={
        'type':'web_app','text':'Кухня','web_app':{'url':'https://kitchen.example.org'},
    }
    for user in (11,12):
        bot.message({'chat':{'type':'private','id':user},'from':{'id':user},'text':'/start@cookingpup'})
        assert say.call_args.args[2]==[[{'text':'Кухня','web_app':{'url':'https://kitchen.example.org'}}]]
    bot.message({'chat':{'type':'private','id':12},'from':{'id':12},'text':'/update'})
    assert 'владельцу кухни' in say.call_args.args[1]
    bot.message({'chat':{'type':'private','id':13},'from':{'id':13},'text':'/start'})
    assert 'Доступ закрыт' in say.call_args.args[1]
    with patch.object(bot,'host_updates_enabled',return_value=False):
        assert [row[0] for row in bot.commands_for(is_owner=True)]==['start']

host_path=test_support.ROOT/'ops'/'host-update.py'
if host_path.is_file():
    spec=importlib.util.spec_from_file_location('host_update',host_path)
    host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
    name='cookingpup-0.0.11-linux-amd64.tar.gz'
    release={'tag_name':'v0.0.11','draft':False,'prerelease':False,'assets':[{'name':name,'state':'uploaded'},{'name':name+'.sha256','state':'uploaded'}]}
    assert host.release_assets(release)[:2]==('0.0.11',name)
    for invalid in ({**release,'draft':True},{**release,'assets':[]}):
        try:host.release_assets(invalid)
        except ValueError:pass
        else:raise AssertionError('Incomplete release accepted')
    assert host.version_parts('0.0.9') < host.version_parts('0.0.100') < host.version_parts('0.1.0')
print('Owner-only confirmation, version pinning, duplicate request and stable release validation passed')
