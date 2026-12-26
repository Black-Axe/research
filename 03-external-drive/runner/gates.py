"""The validity gates and the schedule order of study 04 (pure functions, tested by test_safety.py)."""
TABLE_MAX = 0.06        # P1: table resident share after a warm call
MODEL_MAX_GB = 18.5     # P1: resident model-file total after a warm call
OTHER_MIN = 0.85        # warm gate: other weights resident share before a warm call
EXPERTS_MIN = 0.99      # warm gate: expert weights (a cold call may leave a few rarely routed pages unread)
START_MIN_PCT = 25      # free memory needed to start a call
WATCHDOG_MIN_PCT = 15   # watchdog floor during a call


def cold_gate(res):
    """Before a cold call: nothing of the model file is resident."""
    bad = [k for k in ('table', 'experts', 'other') if res[k]['resident_pages'] != 0]
    return None if not bad else 'cold gate: resident pages in ' + ', '.join(bad)


def warm_gate(res):
    """Before a warm call: experts at 99% or more, other weights at 85% or more."""
    e, o = res['experts'], res['other']
    if e['resident_pages'] < EXPERTS_MIN * e['pages']:
        return f'warm gate: experts {e["resident_pages"]}/{e["pages"]} pages resident'
    if o['resident_pages'] < OTHER_MIN * o['pages']:
        return f'warm gate: other {o["resident_pages"]}/{o["pages"]} pages resident'
    return None


def resident_gb(res):
    return sum(v['resident_pages'] * v['page_bytes'] for v in res.values()) / 1e9


def p1_holds(res_after):
    t = res_after['table']
    return t['resident_pages'] < TABLE_MAX * t['pages'] and resident_gb(res_after) < MODEL_MAX_GB


def block_order(block):
    """Odd blocks: T7 cold, T7 warm, internal warm. Even blocks: internal warm first."""
    t7 = ['t7cold', 't7warm']
    return t7 + ['intwarm'] if block % 2 else ['intwarm'] + t7


def make_schedule(sessions=2, blocks=10):
    return [{'session': s, 'block': b, 'kind': k, 'setup': 'm5pro'}
            for s in range(1, sessions + 1) for b in range(1, blocks + 1) for k in block_order(b)]
