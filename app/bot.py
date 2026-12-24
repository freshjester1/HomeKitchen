import json
import logging
import os
import sqlite3
import time
from threading import Lock, Thread
from pathlib import Path
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from planner import initialize, load_plan, activate_due_draft, MEAL_LABELS, SKIP
from config import owner_id, sync_members, validate, PROJECT_ROOT, VERSION_FILE, WEB_DIR
from ai import suggest_dishes, configure_notifications, configure_database
from contextlib import closing
from catalog import product_label
from release_updates import available_release, queue_release, release_result, RESULT
from features import config as kitchen_config, initialize_features, purchase_view, pending_reminders

BASE = Path(__file__).resolve().parent
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
MINI_APP_URL = os.environ.get('MINI_APP_URL', '')
DATABASE = os.environ.get('KITCHEN_DB', str(PROJECT_ROOT / 'kitchen.sqlite3'))
DB = sqlite3.connect(DATABASE)
DB.execute('PRAGMA journal_mode=WAL')
DB.executescript('''
CREATE TABLE IF NOT EXISTS member (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS shopping (id INTEGER PRIMARY KEY, name TEXT, amount TEXT, bought INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS widget (chat INTEGER, message INTEGER, page TEXT, PRIMARY KEY(chat,message));
''')
DEMO_SHOPPING = [(1, 'Куриное филе', '1 кг'), (2, 'Макароны', '450 г'), (3, 'Картофель', '1 кг'),
                 (4, 'Сливки', '200 мл'), (5, 'Морковь', '400 г'), (6, 'Томаты', '500 г')]
sync_members(DB)
initialize_features(DB)
initialize(DB, kitchen_config(DB))
DEMO_MENU = [['Пн–Вт', 'Паста с курицей'], ['Ср–Чт', 'Тефтели с рисом'],
             ['Пт–Сб', 'Мясо с картофелем'], ['Вс', 'Курица с овощами']]
DEMO_COOK = [['00:00–00:10', 'Замариновать мясо, включить духовку'],
             ['00:10–00:25', 'Нарезать овощи и картофель'],
             ['00:25–00:45', 'Запекание / приготовление соуса'],
             ['00:45–01:00', 'Разложить готовые блюда по контейнерам']]
HTML = (WEB_DIR / 'widget.html').read_text(encoding='utf-8')
IDEAS_LOCK = Lock()


class TelegramError(Exception):
    pass


def api(method, **params):
    request = Request(f'https://api.telegram.org/bot{TOKEN}/{method}',
                      json.dumps(params, ensure_ascii=False).encode(),
                      {'Content-Type': 'application/json'})
    try:
        with urlopen(request, timeout=40) as response:
            data = json.load(response)
    except HTTPError as exc:
        try:
            error = json.load(exc)
            description = error.get('description', f'HTTP {exc.code}')
        except ValueError:
            description = f'HTTP {exc.code}'
        raise TelegramError(f'{method}: {description}') from None
    except (URLError, TimeoutError) as exc:
        raise TelegramError(f'{method}: connection error ({type(exc).__name__})') from None
    if not data.get('ok'):
        raise TelegramError(f'{method}: {data.get("description", "unknown error")}')
    return data['result']


def say(chat, message, keyboard=None):
    kwargs = {'chat_id': chat, 'text': message}
    if keyboard:
        kwargs['reply_markup'] = {'inline_keyboard': keyboard}
    return api('sendMessage', **kwargs)


def notify_owner(message):
    def deliver():
        try:
            with closing(sqlite3.connect(DATABASE, timeout=5)) as connection:
                owner = connection.execute('SELECT id FROM member WHERE id=?', (owner_id(),)).fetchone()
            if owner:
                say(owner[0], message)
                logging.info('AI status notification delivered to owner')
        except (sqlite3.Error, TelegramError):
            logging.exception('AI status notification delivery failed')
    thread = Thread(target=deliver, daemon=True)
    thread.start()
    return thread


def member(user_id):
    return DB.execute('SELECT name FROM member WHERE id=?', (user_id,)).fetchone()


def state(page):
    if page == 'shop':
        rows = [(ident,product_label(name),amount,bought) for ident,name,amount,bought in DB.execute('SELECT id,name,amount,bought FROM shopping ORDER BY id')]
    elif page == 'menu':
        rows = DEMO_MENU
    else:
        rows = DEMO_COOK
    value = json.dumps({'p': page, 'r': rows}, ensure_ascii=False, separators=(',', ':'))
    if len(value.encode()) > 1024:
        raise ValueError('Widget state exceeds 1024 bytes')
    return value


COMMANDS = (
    ('start', 'Открыть кухню', 'показывает кнопку Mini App и быстрые действия.'),
    ('help', 'Как пользоваться командами', 'открывает этот список.'),
    ('menu', 'Меню недели', 'показывает сохранённые блюда по дням.'),
    ('shop', 'Покупки', 'показывает список и позволяет отметить купленное в чате.'),
    ('cook', 'План готовки', 'показывает ингредиенты и шаги для каждой готовки.'),
    ('ideas', 'Новые блюда от ИИ', 'запрашивает идеи, если подключён ИИ-провайдер.'),
)
OWNER_COMMAND = ('update', 'Проверить обновление', 'владелец может установить доступный релиз после подтверждения.')


def commands_for(is_owner=False):
    return COMMANDS + (OWNER_COMMAND,) if is_owner and host_updates_enabled() else COMMANDS


def help_message(chat):
    commands = commands_for(chat == owner_id())
    lines = [f'/{name} — {description}' for name, _, description in commands]
    return say(chat, 'Команды CookingPup\n\n' + '\n'.join(lines),
               [[{'text':'Вернуться к кухне','callback_data':'home'}]])


def register_commands():
    scopes = [({'type':'all_private_chats'},commands_for())]
    owner=owner_id()
    if owner:
        scopes.append(({'type':'chat','chat_id':owner},commands_for(True)))
    for scope,commands in scopes:
        try:
            api('setMyCommands',scope=scope,commands=[{'command':name,'description':short} for name,short,_ in commands])
        except TelegramError as exc:
            logging.warning('Cannot register Telegram command list: %s',exc)


def home(chat):
    keyboard = [[{'text': 'Открыть приложение', 'web_app': {'url': MINI_APP_URL}}]] if MINI_APP_URL else []
    keyboard.extend([
        [{'text': 'Список покупок', 'callback_data': 'shop'}],
        [{'text': 'Меню', 'callback_data': 'menu'}, {'text': 'Готовка', 'callback_data': 'cook'}],
        [{'text': '✨ Предложить новые блюда', 'callback_data': 'ideas'}],
        [{'text': 'Команды', 'callback_data': 'help'}]])
    names = ', '.join(row[0] for row in DB.execute('SELECT name FROM member ORDER BY id'))
    return say(chat, f'CookingPup 🍳\n{names}\n\nМеню, покупки и план готовки на неделю.', keyboard)


def ideas(chat):
    if not IDEAS_LOCK.acquire(blocking=False):
        return say(chat, 'Уже подбираю идеи. Подожди немного.')
    say(chat, 'Подбираю 4 идеи для вас…')

    def run():
        try:
            with closing(sqlite3.connect(DATABASE, timeout=5)) as connection:
                from features import preferences, excluded, config
                context = json.dumps({'profiles': [{k: p[k] for k in ('liked','disliked','excluded')} for p in preferences(connection)], 'excluded_terms': excluded(connection), 'equipment':config(connection)['equipment']}, ensure_ascii=False)
            result = suggest_dishes(structured=True, context=context)
            say(chat, '✨ Идеи блюд от ИИ\n\n' + result['text'][:3800])
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError, IndexError, RuntimeError, TelegramError):
            say(chat, 'Бесплатная модель сейчас недоступна. Попробуй немного позже.')
        finally:
            IDEAS_LOCK.release()

    Thread(target=run, daemon=True).start()


def fallback(chat, page):
    if page == 'shop':
        seed=load_plan(DB)['seed']
        rows = [[{'text': f'{"✅" if row["bought"] else "⬜"} {product_label(row["name"])} · {row["buy"]:g} {row["unit"]}', 'callback_data': f'setp:{seed}:{row["id"]}:{0 if row["bought"] else 1}'}] for row in purchase_view(DB)]
        rows.append([{'text': 'Обновить', 'callback_data': 'shop'}])
        return say(chat, '🛒 Список покупок', rows)
    plan = load_plan(DB)
    if page == 'menu':
        text = f'🍽️ Меню недели · {plan["count"]} блюда · {sum(s["portions"] for s in plan["sessions"])} порций\n\n'
        return say(chat, text + '\n\n'.join(day['day']+'\n'+'\n'.join(label.capitalize()+': '+day[meal] for meal,label in MEAL_LABELS.items() if day.get(meal,SKIP)!=SKIP) for day in plan['days']))
    for session in plan['sessions']:
        lines = [f'👨‍🍳 {session["day"]} · {session["portions"]} порций', session['prep'], session['parallel']]
        for dish in session['dishes']:
            lines.extend([f'\n{dish["name"]} · {dish["portions"]} порций', ', '.join(map(product_label,dish['ingredients']))])
            lines.extend(f'{step["duration"]} — {step["text"]}' for step in dish['steps'])
        lines.append(session['finish'])
        say(chat, '\n'.join(lines)[:4000])


def send_widget(chat):
    try:
        message = api('sendWidget', chat_id=chat, html=HTML, caption='Наша кухня · тестовый интерфейс',
                      allow_queries=True, chat_data=state('shop'))
    except TelegramError as exc:
        logging.warning('Widget API unavailable: %s', exc)
        say(chat, 'Не удалось отправить виджет. Показываю обычные кнопки Telegram.')
        return fallback(chat, 'shop')
    DB.execute('INSERT OR REPLACE INTO widget VALUES(?,?,?)', (chat, message['message_id'], 'shop'))
    DB.commit()


def refresh_widgets():
    widgets = DB.execute('SELECT chat,message,page FROM widget').fetchall()
    for chat, msg, page in widgets:
        try:
            api('editMessageWidgetData', chat_id=chat, message_id=msg, chat_data=state(page))
        except TelegramError as exc:
            logging.warning('Widget edit: %s', exc)


def change_item(command):
    parts = command.split(':')
    if len(parts) != 3 or parts[2] not in ('0', '1') or not parts[1].isdigit():
        raise ValueError('Некорректная команда')
    DB.execute('UPDATE shopping SET bought=? WHERE id=?', (int(parts[2]), int(parts[1])))
    DB.commit()


def message(update):
    chat = update['chat']
    if chat['type'] != 'private' or 'from' not in update:
        return
    user_id = update['from']['id']
    text = update.get('text', '')
    command = text.strip().partition(' ')[0].partition('@')[0].lower()
    if not member(user_id):
        return say(chat['id'], 'Доступ закрыт. Кухня доступна только зарегистрированным участникам.')
    if command == '/help':
        return help_message(chat['id'])
    if command == '/join':
        return say(chat['id'], 'Вы уже зарегистрированы. Для открытия кухни используй /start.')
    if command in ('/widget', '/test'):
        return home(chat['id'])
    if command in ('/shop', '/menu', '/cook'):
        return fallback(chat['id'], command[1:])
    if command == '/update':
        if user_id != owner_id():
            return say(chat['id'], 'Обновление доступно владельцу кухни.')
        latest=available_release(Path(DATABASE).parent,VERSION_FILE.read_text().strip())
        if not host_updates_enabled():
            return say(chat['id'], 'Обновление выполняется на сервере.')
        if not latest:
            return say(chat['id'], 'Новой версии пока нет.')
        return say(chat['id'], f'Доступна версия v{latest}.', update_button(latest))
    if command == '/ideas':
        return ideas(chat['id'])
    return home(chat['id'])


def widget_query(query):
    user_id = query['from']['id']
    chat = query.get('chat', {}).get('id')
    msg = query.get('message_id')
    record = DB.execute('SELECT page FROM widget WHERE chat=? AND message=?', (chat, msg)).fetchone()
    if not member(user_id) or not record:
        return api('answerWidgetQuery', widget_query_id=query['id'], data='{}')
    page = record[0]
    command = query.get('data', '')
    if command.startswith('page:') and command[5:] in ('menu', 'shop', 'cook'):
        page = command[5:]
        DB.execute('UPDATE widget SET page=? WHERE chat=? AND message=?', (page, chat, msg))
        DB.commit()
    elif command.startswith('set:'):
        change_item(command)
    api('answerWidgetQuery', widget_query_id=query['id'], data=state(page))
    refresh_widgets()


def host_updates_enabled():
    return DATABASE != ':memory:' and os.environ.get('KITCHEN_HOST_UPDATES') == '1'


def update_button(version, confirmed=False):
    label = 'Подтвердить обновление' if confirmed else 'Обновить приложение'
    action = 'install' if confirmed else 'review'
    return [[{'text': label, 'callback_data': f'release:{action}:{version}'}]]


def update_callback(query, command):
    user=query['from']['id'];chat=query.get('message',{}).get('chat',{})
    if not host_updates_enabled() or user != owner_id() or chat.get('type') != 'private' or chat.get('id') != user:
        return api('answerCallbackQuery', callback_query_id=query['id'], text='Обновление доступно владельцу кухни')
    parts=command.split(':')
    if len(parts)!=3 or parts[1] not in ('review','install'):
        return api('answerCallbackQuery', callback_query_id=query['id'], text='Запрос устарел')
    action,requested=parts[1:];directory=Path(DATABASE).parent;installed=VERSION_FILE.read_text().strip()
    if requested != available_release(directory,installed):
        return api('answerCallbackQuery', callback_query_id=query['id'], text='Версия уже установлена или другая версия стала доступна')
    api('answerCallbackQuery', callback_query_id=query['id'])
    if action=='review':
        return say(user,f'Установить v{requested}? Во время переключения приложение ненадолго станет недоступно.',update_button(requested,confirmed=True))
    try:
        queued=queue_release(directory,requested,installed)
    except OSError:
        return say(user,'Не удалось передать запрос серверу. Проверьте конфигурацию обновлений.')
    return say(user,f'Обновление до v{requested} передано серверу.' if queued else 'Обновление уже запрошено или версия изменилась.')


def callback(query):
    user = query['from']['id']
    if not member(user):
        return api('answerCallbackQuery', callback_query_id=query['id'], text='Нет доступа')
    command = query.get('data', '')
    if command.startswith('release:'):
        return update_callback(query,command)
    api('answerCallbackQuery', callback_query_id=query['id'])
    chat = query['message']['chat']['id']
    if command in ('widget','home'):
        return home(chat)
    if command == 'help' and query['message']['chat'].get('type')=='private':
        return help_message(chat)
    if command == 'ideas':
        return ideas(chat)
    if command.startswith('set:'):
        return fallback(chat, 'shop')
    if command.startswith('setp:'):
        parts=command.split(':')
        if len(parts)==4 and parts[1].isdigit() and int(parts[1])==load_plan(DB)['seed']:
            change_item('set:'+parts[2]+':'+parts[3])
        return fallback(chat,'shop')
    if command in ('shop', 'menu', 'cook'):
        return fallback(chat, command)


def main():
    validate()
    info = api('getMe')
    register_commands()
    configure_notifications(notify_owner)
    configure_database(DATABASE)
    from webapp import serve
    polling_state={'last_ok':time.monotonic()}
    Thread(target=serve, args=(TOKEN, DATABASE), kwargs={'health_probe':lambda:time.monotonic()-polling_state['last_ok']<90}, daemon=True).start()
    logging.info('Bot started: @%s', info['username'])
    offset = None
    last_reminder_check=float('-inf')
    while True:
        try:
            with DB:
                DB.execute('BEGIN IMMEDIATE')
                activate_due_draft(DB)
            if time.monotonic()-last_reminder_check>=300:
                last_reminder_check=time.monotonic()
                try:
                    latest=(Path(DATABASE).parent/'latest-release.txt').read_text().strip()
                except OSError:latest=None
                installed=VERSION_FILE.read_text().strip()
                for uid,day,kind,reminder_text in pending_reminders(DB,datetime.now(),latest,installed):
                    try:
                        if kind.startswith('version') and uid==owner_id() and host_updates_enabled() and available_release(Path(DATABASE).parent,installed):
                            say(uid,reminder_text,update_button(latest.removeprefix('v')))
                        else:
                            say(uid,reminder_text)
                        with DB:DB.execute('INSERT OR IGNORE INTO reminder_sent VALUES(?,?,?)',(uid,day,kind))
                    except TelegramError as exc:logging.warning('Reminder delivery failed: %s',exc)
                with DB:DB.execute("DELETE FROM reminder_sent WHERE day<date('now','-90 days')")
            if host_updates_enabled() and owner_id():
                directory=Path(DATABASE).parent
                result=release_result(directory)
                if result:
                    version=result['version']
                    notice=(f'✅ CookingPup обновлён до v{version}.' if result['success'] else
                            f'⚠️ Обновление до v{version} не завершилось. Текущую версию можно проверить в приложении.')
                    try:
                        say(owner_id(),notice)
                        (directory / RESULT).unlink(missing_ok=True)
                    except TelegramError as exc:
                        logging.warning('Update result delivery failed: %s',exc)
            for uid,seed,task in DB.execute('SELECT user_id,seed,task FROM cooking_timers WHERE deadline<=?',(time.time(),)).fetchall():
                if member(uid):
                    try:say(uid,'⏰ Таймер готовки завершён: '+task.split(':',2)[1])
                    except TelegramError:continue
                with DB:DB.execute('DELETE FROM cooking_timers WHERE user_id=? AND seed=? AND task=?',(uid,seed,task))
            params = {'timeout': 25, 'allowed_updates': ['message', 'callback_query', 'widget_query', 'shared_widget_query']}
            if offset is not None:
                params['offset'] = offset
            updates=api('getUpdates', **params)
            polling_state['last_ok']=time.monotonic()
            for update in updates:
                offset = update['update_id'] + 1
                try:
                    if 'message' in update:
                        message(update['message'])
                    elif 'callback_query' in update:
                        callback(update['callback_query'])
                    elif 'widget_query' in update:
                        widget_query(update['widget_query'])
                    elif 'shared_widget_query' in update:
                        api('answerWidgetQuery', widget_query_id=update['shared_widget_query']['id'], data='{}')
                except (TelegramError, ValueError, KeyError) as exc:
                    logging.warning('Update failed: %s', exc)
                except Exception as exc:
                    logging.error('Unexpected Telegram update failure (%s)',type(exc).__name__)
        except (TelegramError,sqlite3.Error) as exc:
            logging.warning('Polling failure: %s', exc)
            time.sleep(5)


if __name__ == '__main__':
    main()
