"""Resolve call signs recorded on club listening logs, with uncertainty intact."""
import re
import unicodedata

READY = 'callcode_resolved'
ACTION = 'resolve-callcode'
CONFUSIONS = {frozenset(pair) for pair in ('0o', '1i', '1l', '2z', '5s', '8b')}
BANDS = ('hf', 'vhf', 'uhf', 'unknown')
SIGN = re.compile(r'[a-z0-9]{3,8}\Z')
NOISE = re.compile(r'[/\s-]+')
SUFFIXES = {'p', 'm', 'mm', 'am'}


def receiver(value):
    raw = folded(field(value, 'callcode', 40))
    pieces = [part for part in NOISE.split(raw) if part]
    if len(pieces) > 1 and pieces[-1] in SUFFIXES:
        pieces.pop()
    sign = ''.join(pieces)
    if not SIGN.fullmatch(sign) or not any(char.isdigit() for char in sign):
        raise ValueError('unrecognizable_callcode')
    if not any(char.isalpha() for char in sign):
        raise ValueError('unrecognizable_callcode')
    return sign


def clean_record(entry):
    if not isinstance(entry.get('aliases', []), list):
        raise ValueError('aliases must be a list')
    calls = entry.get('aliases', [])
    if len(calls) > 12:
        raise ValueError('too_many_aliases')
    sign = receiver(entry.get('callcode'))
    venue = field(entry.get('receiver'), 'receiver')
    band = enum(entry.get('band', 'unknown'), BANDS, 'band')
    minute = entry.get('minute')
    if type(minute) is not int or not 0 <= minute < 1440:
        raise ValueError('minute must be a UTC minute of day')
    aliases = sorted({receiver(item) for item in calls} - {sign})
    return {'callcode': sign, 'aliases': aliases, 'receiver': venue, 'band': band, 'minute': minute}


def substitution(source, target):
    if source == target:
        return 0
    return 1 if frozenset((source, target)) in CONFUSIONS else 3


def signal_distance(source, target):
    cost = 3
    table = [[row * cost] + [0] * len(target) for row in range(len(source) + 1)]
    table[0] = list(range(0, (len(target) + 1) * cost, cost))
    for left, first in enumerate(source, 1):
        for right, second in enumerate(target, 1):
            table[left][right] = min(table[left - 1][right] + cost,
                                     table[left][right - 1] + cost,
                                     table[left - 1][right - 1] + substitution(first, second))
            if left > 1 and right > 1 and source[left - 2:left] == target[right - 2:right][::-1]:
                table[left][right] = min(table[left][right], table[left - 2][right - 2] + 2)
    return table[-1][-1]


def tune(query, row, band, minute):
    sign = row['callcode']
    if band and row['band'] not in (band, 'unknown'):
        return None
    if query == sign:
        cost, rule = 0, 'exact_call'
    elif query in row['aliases']:
        cost, rule = 1, 'published_alias'
    else:
        distance = signal_distance(query, sign)
        if distance > 3:
            return None
        cost, rule = distance + 2, 'uncertain_signal'
    minute_gap = None
    if minute is not None:
        gap = abs(row['minute'] - minute)
        minute_gap = min(gap, 1440 - gap)
        if minute_gap > 90 and rule != 'exact_call':
            return None
    return dict(row, rule=rule, cost=cost, minute_gap=minute_gap, band_confirmed=band == row['band'])


def order(hit):
    gap = hit['minute_gap'] if hit['minute_gap'] is not None else 0
    return hit['cost'], not hit['band_confirmed'], gap, hit['id']


def select(rows, data):
    query = receiver(data.get('callcode'))
    band = data.get('band')
    if band is not None:
        enum(band, BANDS, 'band')
    minute = data.get('minute')
    if minute is not None and (type(minute) is not int or not 0 <= minute < 1440):
        raise ValueError('minute must be a UTC minute of day')
    hits = []
    for item in rows:
        match = tune(query, item, band, minute)
        if match:
            hits.append(match)
    hits.sort(key=order)
    return hits, {'normalized_callcode': query, 'band': band, 'minute': minute}


def outcome(hits, data):
    if not hits:
        return 'no_reception_match'
    first = hits[0]
    if first['rule'] == 'uncertain_signal':
        return 'needs_listening_review'
    peers = [hit for hit in hits if order(hit)[:3] == order(first)[:3]]
    if len({row['callcode'] for row in peers}) > 1:
        return 'ambiguous_alias'
    return READY


def alias_conflicts(db, data):
    from . import records, revisions
    name = revisions.key(data.get('revision'))
    revisions.get(db, name)
    owners = {}
    for row in records.load(db, name):
        for value in (row['callcode'], *row['aliases']):
            item = {'id': row['id'], 'callcode': row['callcode'], 'band': row['band']}
            owners.setdefault(value, []).append(item)
    collisions = [{'callcode': value, 'observations': items} for value, items in sorted(owners.items())
                  if len({x['callcode'] for x in items}) > 1]
    return {'revision': name, 'alias_collisions': collisions}


def field(value, label, max_length=100):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= max_length:
        raise ValueError(f'{label} must contain 1–{max_length} characters')
    if any(unicodedata.category(ch).startswith('C') for ch in value):
        raise ValueError(f'{label} contains disallowed control characters')
    return value.strip()



def folded(value):
    return unicodedata.normalize('NFKC', value).casefold()



def enum(value, options, label):
    if value not in options:
        raise ValueError(f'{label} must be one of {", ".join(options)}')
    return value
