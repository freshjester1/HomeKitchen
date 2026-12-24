import test_support
import os
import json
import time
from unittest.mock import patch

import ai

alerts = []
ai.configure_notifications(alerts.append)
keys = {'GROQ_API_KEY': 'primary', 'GROQ_API_KEY_2': 'reserve', 'GROQ_ACTIVE_KEY': '1',
        'OPENROUTER_API_KEY': 'router', 'OPENROUTER_API_KEY_2': 'router-reserve', 'OPENROUTER_ACTIVE_KEY': '1'}


def reset():
    ai.COOLDOWNS.clear()
    ai.LAST_ALERT.clear()
    ai.ACTIVE_SLOTS.clear()
    alerts.clear()


with patch.dict(os.environ, keys):
    calls = []
    def auth_request(prompt, key):
        calls.append(key)
        if key == 'primary':
            raise ai.ProviderError(401)
        return 'ok', {}

    assert ai.run_with_keys('Groq', 'test', 'GROQ', auth_request) == 'ok'
    assert calls == ['primary', 'reserve']
    assert ai.ACTIVE_SLOTS['Groq'] == '2'
    assert len(alerts) == 2
    assert ai.run_with_keys('Groq', 'test', 'GROQ', auth_request) == 'ok'
    assert calls[-1] == 'reserve'

    reset()
    calls.clear()
    def limit_request(prompt, key):
        calls.append(key)
        raise ai.ProviderError(429, {'retry-after': '120'})

    result = json.dumps([{'name': f'Блюдо {i}', 'ingredients':[{'name':'курица','qty':300,'unit':'г'}], 'description':'Тест','steps':[{'minutes':15,'text':'Приготовить'}]} for i in range(4)])
    with patch.object(ai, 'groq_request', limit_request), patch.object(ai, 'openrouter_request', limit_request), patch.object(ai, 'cloudflare_ideas', return_value=result):
        assert 'Блюдо 0' in ai.suggest_dishes()
        assert calls == ['primary', 'router']
        assert len(alerts) == 2
        assert 'Блюдо 0' in ai.suggest_dishes()
        assert calls == ['primary', 'router']
        assert not ai.available('Groq')
        assert not ai.available('OpenRouter')

    ai.COOLDOWNS['Groq'] = time.monotonic() - 1
    assert ai.run_with_keys('Groq', 'test', 'GROQ', lambda p, k: ('ok', {'x-ratelimit-remaining-requests': '0', 'x-ratelimit-reset-requests': '2m'})) == 'ok'
    assert not ai.available('Groq')
    assert any('снова доступен' in message for message in alerts)

    reset()
    with patch.object(ai, 'groq_ideas', return_value=None), patch.object(ai, 'run_with_keys', return_value=None), patch.object(ai, 'cloudflare_ideas', return_value=None):
        try:
            ai.suggest_dishes()
        except RuntimeError:
            pass
        else:
            raise AssertionError('Expected unavailable status')
        assert len(alerts) == 1 and 'все бесплатные' in alerts[0].lower()

print('401 reserve-key switch, 429 provider fallback, cooldown, deduplicated alerts and total failure passed')
