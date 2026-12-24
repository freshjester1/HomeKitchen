"""Check release request authorization and host selection against test data."""

import test_support
import importlib.util
import json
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
    with patch.object(bot,'DATABASE',str(folder/'kitchen.sqlite3')), patch.object(bot,'VERSION_FILE',folder/'VERSION'), patch.object(bot,'owner_id',return_value=11), patch.object(bot,'host_updates_enabled',return_value=True), patch.object(bot,'say') as say, patch.object(bot,'api') as api:
        def callback(user, action, version='0.0.11', kind='private'):
            bot.callback({'id':'test','from':{'id':user},'message':{'message_id':48,'chat':{'id':user,'type':kind}},'data':f'release:{action}:{version}'})
        callback(12,'install')
        callback(11,'install',kind='group')
        callback(11,'install','0.0.99')
        callback(11,'review')
        assert not (folder / updates.REQUEST).exists()
        assert say.call_args.args[2][0][0]['callback_data']=='release:install:0.0.11'
        callback(11,'install')
        assert (folder / updates.REQUEST).read_text().strip()=='0.0.11'
        assert api.call_args.args==('editMessageText',) and 'Запрос' in api.call_args.kwargs['text']
        assert api.call_args.kwargs['message_id']==48
        callback(11,'install')
        assert 'уже запрошено' in api.call_args.kwargs['text']
        assert updates.release_message(folder)['phase']=='queued'
        (folder / updates.PROGRESS).write_text('0.0.11')
        bot.publish_release_status(folder,11)
        assert 'устанавливает' in api.call_args.kwargs['text']
        bot.message({'chat':{'type':'private','id':11},'from':{'id':11},'text':'/update'})
        assert 'устанавливает' in say.call_args.args[1] and len(say.call_args.args)==2
        calls=api.call_count
        bot.publish_release_status(folder,11)
        assert api.call_count==calls
        (folder / updates.RESULT).write_text('{"version":"0.0.11","success":true}')
        assert updates.release_result(folder)['success']
        bot.publish_release_status(folder,11)
        assert api.call_args.args==('editMessageText',) and 'обновлён' in api.call_args.kwargs['text']
        assert updates.release_message(folder) is None and updates.release_result(folder) is None
        (folder / updates.RESULT).write_text('{"version":"0.0.11","success":false}')
        bot.publish_release_status(folder,11)
        assert 'Текущая версия — v0.0.10' in say.call_args.args[1]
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
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        request,progress,result=(folder/name for name in (updates.REQUEST,updates.PROGRESS,updates.RESULT))
        def verify_install(version,archive,asset):
            assert version=='0.0.11' and progress.read_text().strip()==version and request.exists()
        with patch.object(host,'REQUEST',request), patch.object(host,'RESULT',result), patch.object(host,'PROGRESS',progress), patch.object(host,'latest_release',return_value=('0.0.11',name,{})), patch.object(host,'installed_version',return_value='0.0.10'), patch.object(host,'read_request',return_value='0.0.11'), patch('sys.argv',['host-update.py','apply']):
            for fail in (False,True):
                request.write_text('0.0.11')
                def install(*args):
                    verify_install(*args)
                    if fail:
                        raise RuntimeError('Simulated deployment failure')
                with patch.object(host,'install',side_effect=install):
                    try:
                        host.main()
                    except RuntimeError as exc:
                        assert fail and str(exc)=='Simulated deployment failure'
                assert json.loads(result.read_text())=={'version':'0.0.11','success':not fail}
                assert not request.exists() and not progress.exists()
print('Owner-only confirmation, version pinning, duplicate request and stable release validation passed')
