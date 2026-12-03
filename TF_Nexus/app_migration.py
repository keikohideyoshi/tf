"""One-time addition of the 1.6 application cards."""
import re

NEW_APPS = [
    dict(id='journal', name='TF Journal', description='Karaktered utazásainak krónikája', category='Elemzés', color='#ad9ac9', icon='journal', script='', enabled=True),
    dict(id='profile-studio', name='TF Profile Studio', description='Karakterprofilok és egyedi arculatok', category='Segédprogramok', color='#b28ed6', icon='profile-studio', script='', enabled=True),
    dict(id='atlas', name='TF Atlas', description='Interaktív térkép és útvonaltervező', category='Térképek', color='#79b5bb', icon='atlas', script='', enabled=True),
]

def normalize(value):
    return re.sub(r'[^a-z0-9]', '', str(value).casefold())

def migrate(cfg):
    if cfg.get('cards_16_initialized'):
        return False
    apps = cfg.setdefault('applications', [])
    for default in NEW_APPS:
        names = {normalize(default['name']), normalize(default['id'])}
        existing = next((a for a in apps if normalize(a.get('name','')) in names or normalize(a.get('id','')) in names), None)
        if existing is None:
            apps.append(default.copy())
        elif existing.get('icon','portal') == 'portal':
            existing['icon'] = default['icon']
    cfg['cards_16_initialized'] = True
    return True
