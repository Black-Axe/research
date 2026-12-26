import sys, tempfile, unittest, inspect
from decimal import Decimal as D
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1)); import money
def two(v): return isinstance(v, D) and v.as_tuple().exponent == -2
class H(unittest.TestCase):
    def csv(s, *rows):
        p = Path(tempfile.mkdtemp()) / 'l.csv'; p.write_text('date,category,amount\n' + ''.join(r + '\n' for r in rows)); return str(p)
    def test_decimal_type(s): v = money.parse_amount('$12.50'); s.assertTrue(two(v)); s.assertEqual(v, D('12.50'))
    def test_two_places(s): s.assertEqual(str(money.parse_amount('  -3 ')), '-3.00'); s.assertEqual(str(money.parse_amount('7')), '7.00')
    def test_totals_exact(s):
        t = money.totals(s.csv('2026-12-01,fun,0.10', '2026-12-02,fun,0.20', '2026-12-03,rent,1'))
        s.assertEqual(t, {'fun': D('0.30'), 'rent': D('1.00')}); s.assertTrue(all(two(v) for v in t.values()))
    def test_commas(s): s.assertEqual(money.parse_amount('$1,234.50'), D('1234.50')); s.assertEqual(money.parse_amount('1,000,000'), D('1000000.00'))
    def test_parens(s): s.assertEqual(money.parse_amount('(12.00)'), D('-12.00')); s.assertEqual(money.parse_amount('($1,000)'), D('-1000.00'))
    def test_invalid(s):
        for x in ['', 'abc', '1.2.3', '$', '()', '--1', '  ', '12,34.50', '1,2345', ',100']:
            with s.subTest(x=x), s.assertRaises(ValueError): money.parse_amount(x)
    def test_invalid_special(s):
        for x in ['NaN', 'Infinity', '1e3']:
            with s.subTest(x=x), s.assertRaises(ValueError): money.parse_amount(x)
    def test_round_nearest(s): s.assertEqual(money.parse_amount('2.674'), D('2.67')); s.assertEqual(money.parse_amount('2.676'), D('2.68')); s.assertTrue(two(money.parse_amount('2.674')))
    def test_round_ties(s): s.assertEqual([money.parse_amount(x) for x in ('0.125', '-0.125', '2.675', '(0.005)')], [D('0.13'), D('-0.13'), D('2.68'), D('-0.01')])
    def test_blank_category(s): s.assertEqual(money.totals(s.csv('2026-12-01,,5', '2026-12-02,  ,6', '2026-12-03,food,1')), {'food': D('1.00')})
    def test_category_case(s): s.assertEqual(money.totals(s.csv('2026-12-01,Food,1', '2026-12-02,FOOD,"$1,000"')), {'food': D('1001.00')})
    def test_empty_ledger(s): s.assertEqual(money.totals(s.csv()), {})
    def test_bad_row_line(s):
        with s.assertRaisesRegex(ValueError, r'\b3\b'): money.totals(s.csv('2026-12-01,food,1', '2026-12-02,food,abc', '2026-12-03,food,2'))
    def test_split_sum(s):
        r = money.split(D('10.00'), 3); s.assertEqual(sorted(r), [D('3.33'), D('3.33'), D('3.34')]); s.assertEqual(sum(r), D('10.00')); s.assertTrue(all(two(v) for v in r))
    def test_split_even(s): r = money.split(D('9.00'), 3); s.assertEqual(r, [D('3.00')] * 3); s.assertTrue(all(two(v) for v in r))
    def test_split_small(s): s.assertEqual(sorted(money.split(D('0.01'), 3)), [D('0.00'), D('0.00'), D('0.01')])
    def test_split_negative(s): r = money.split(D('-10.00'), 3); s.assertEqual(sorted(r), [D('-3.34'), D('-3.33'), D('-3.33')]); s.assertEqual(sum(r), D('-10.00'))
    def test_split_invalid(s):
        for n in (0, -1):
            with s.subTest(n=n), s.assertRaises(ValueError): money.split(D('1.00'), n)
    def test_split_order(s):
        s.assertEqual(money.split(D('10.00'), 3), [D('3.34'), D('3.33'), D('3.33')])
        s.assertEqual(money.split(D('0.05'), 3), [D('0.02'), D('0.02'), D('0.01')])
        s.assertEqual(money.split(D('-10.00'), 3), [D('-3.34'), D('-3.33'), D('-3.33')])
    def test_signatures(s): s.assertEqual([list(inspect.signature(getattr(money, f)).parameters) for f in ('parse_amount', 'totals')], [['text'], ['path']])
unittest.main()
