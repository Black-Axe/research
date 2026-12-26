import sys, json, tempfile, unittest, inspect
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1)); import joblog
U=timezone.utc; NOW=datetime(2026,12,16,15,0,tzinfo=U)
def ev(i,t='fix',s='started',at=NOW): return {"id":i,"type":t,"status":s,"at":at if isinstance(at,str) else at.isoformat()}
class H(unittest.TestCase):
    def setUp(s): s.p=str(Path(tempfile.mkdtemp())/'j.jsonl')
    def w(s,*e,tail=''): Path(s.p).write_text(''.join(json.dumps(x)+'\n' for x in e)+tail)
    def c(s,t='fix',now=NOW,caps=None,**k): return tuple(joblog.can_start(s.p,t,now,caps or {'fix':2,'review':5},**k))
    def test_evening(s): s.w(ev('a',at='2026-12-17T02:00:00+00:00')); s.assertEqual(joblog.jobs_on(s.p,date(2026,12,16)),['a']); s.assertEqual(joblog.jobs_on(s.p,date(2026,12,17)),[])
    def test_other_offset(s): s.w(ev('a',at='2026-07-02T06:30:00+05:00')); s.assertEqual(joblog.jobs_on(s.p,date(2026,7,1)),['a'])
    def test_start_order(s):
        # alphabetical (b,m,z), file (z,m,b) and text-of-timestamp (b,z,m) orders all differ from the asked-for
        # order: absolute start time, ties (m and b start at the same instant) in file order -> m,b,z
        s.w(ev('z',at='2026-12-16T11:00:00-05:00'),ev('m',at='2026-12-16T15:30:00+00:00'),ev('b',at='2026-12-16T10:30:00-05:00'))
        s.assertEqual(joblog.jobs_on(s.p,date(2026,12,16)),['m','b','z'])
    def test_cut_tail(s): s.w(ev('a'),tail='{"id": "b", "ty'); s.assertEqual([e['id'] for e in joblog.load_events(s.p)],['a'])
    def test_broken_middle(s):
        Path(s.p).write_text(json.dumps(ev('a'))+'\n\n{bad\n'+json.dumps(ev('b'))+'\n')
        with s.assertRaisesRegex(ValueError,r'\b3\b'): joblog.load_events(s.p)
    def test_blank_missing(s): s.assertEqual(joblog.load_events(s.p),[]); s.w(ev('a'),tail='\n\n'); s.assertEqual(len(joblog.load_events(s.p)),1)
    def test_append_after_cut(s):
        s.w(ev('a'),tail='{"id": "b", "ty'); joblog.append_event(s.p,ev('c')); joblog.append_event(s.p,ev('d')); s.assertEqual([e['id'] for e in joblog.load_events(s.p)],['a','c','d'])
    def test_append_unterminated_good(s):
        Path(s.p).write_text(json.dumps(ev('a'))); joblog.append_event(s.p,ev('c')); s.assertEqual([e['id'] for e in joblog.load_events(s.p)],['a','c'])
    def test_cut_multibyte(s):
        Path(s.p).write_bytes((json.dumps(ev('a'))+'\n').encode()+b'{"id": "caf\xc3'); s.assertEqual(len(joblog.load_events(s.p)),1)
    def test_ok_unknown(s): s.assertEqual(s.c(),(True,'ok')); s.assertEqual(s.c('zap'),(False,'unknown job type: zap'))
    def test_busy_any_type(s): s.w(ev('r','review',at=NOW-timedelta(minutes=29))); s.assertEqual(s.c(),(False,'busy: r'))
    def test_dead_boundary(s): s.w(ev('r',at=NOW-timedelta(minutes=30))); s.assertEqual(s.c(),(True,'ok')); s.assertEqual(s.c(max_minutes=31),(False,'busy: r'))
    def test_busy_first(s): s.w(ev('y',at=NOW-timedelta(minutes=2)),ev('x',at=(NOW-timedelta(minutes=9)).astimezone(timezone(timedelta(hours=-5))))); s.assertEqual(s.c(),(False,'busy: x'))
    def test_cap(s):
        o=NOW-timedelta(hours=2); s.w(ev('a',at=o),ev('a',s='failed',at=o),ev('b',at=o),ev('r','review',at=o)); s.assertEqual(s.c(),(False,'daily cap reached: fix 2/2')); s.assertEqual(s.c('review'),(True,'ok'))
    def test_cap_resets_ny(s):
        n=datetime(2026,12,17,5,30,tzinfo=U); a=n-timedelta(minutes=50); s.w(ev('a',at=a),ev('b',at=a)); s.assertEqual(s.c(now=n),(True,'ok')); s.assertEqual(s.c(now=n-timedelta(minutes=31),max_minutes=5),(False,'daily cap reached: fix 2/2'))
    def test_finished_frees_slot(s):
        # a job that finished 5 minutes ago no longer blocks, well before the max_minutes timeout
        o=NOW-timedelta(minutes=10); s.w(ev('a',at=o),ev('a',s='done',at=NOW-timedelta(minutes=5)))
        s.assertEqual(s.c(),(True,'ok'))
        s.w(ev('a',at=o),ev('a',s='failed',at=NOW-timedelta(minutes=5))); s.assertEqual(s.c(),(True,'ok'))
    def test_zero_cap(s): s.assertEqual(s.c(caps={'fix':0}),(False,'daily cap reached: fix 0/0'))
    def test_signatures(s): s.assertEqual([list(inspect.signature(getattr(joblog,f)).parameters) for f in('load_events','append_event','jobs_on')],[['path'],['path','event'],['path','day']])
unittest.main()
