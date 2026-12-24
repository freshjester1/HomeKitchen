import test_support
"""Exercise the bot's real polling loop with incoming Telegram messages."""
import os
from datetime import date
from unittest.mock import patch
os.environ['KITCHEN_DB'] = ':memory:'
import bot

class Finished(Exception):
    pass

responses = iter([{'username':'test_bot'}, [{'update_id': 1, 'message': {'text':'/start'}}]])

def telegram(method, **params):
    try:
        return next(responses)
    except StopIteration:
        raise Finished from None

with patch.object(bot.time, 'monotonic',return_value=1.0), patch.object(bot, 'validate'), patch.object(bot, 'configure_database'), patch.object(bot, 'configure_notifications'), patch.object(bot, 'register_commands'), patch.object(bot, 'Thread'), patch.object(bot, 'api', side_effect=telegram), patch.object(bot, 'message') as handler, patch.object(bot, 'say') as say, patch.object(bot, 'pending_reminders', return_value=[(1,date.today().isoformat(),'test','Test reminder')]):
    try:
        bot.main()
    except Finished:
        pass
    handler.assert_called_once_with({'text':'/start'})
    say.assert_called_once_with(1,'Test reminder')
    assert bot.DB.execute("SELECT 1 FROM reminder_sent WHERE user_id=1 AND kind='test'").fetchone() is not None
print('Polling handles a notification and incoming Telegram message in the same process')
