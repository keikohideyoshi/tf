import re
from urllib.parse import urlsplit, parse_qs
from public_turns import Turn

def identify(href, neighbors):
    # Prefer the exact adjacent round link, never infer from a whole row.
    candidates = set()
    for link in neighbors:
        m = re.fullmatch(r'\s*javascript:\s*openurl\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)\s*;?\s*', link or '', re.I)
        if m: candidates.add(Turn(*map(int,m.groups())))
    if len(candidates)==1: return candidates.pop()
    if candidates: return None
    q = parse_qs(urlsplit(href).query)
    if 'fordulo' in q:
        try: return Turn(*(int(q.get(k,['0'])[0]) for k in ('fordulo','bul','oli','gf','tcs')),1)
        except ValueError: pass
    return None
