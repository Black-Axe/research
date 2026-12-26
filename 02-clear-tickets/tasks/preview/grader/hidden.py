import sys, unittest, inspect
sys.path.insert(0, sys.argv.pop(1)); import preview
P = preview.preview; E = '…'
LONG = 'Dinner is at the new place on Fifth street, bring the kids and maybe a cake if you can'
def norm(t): return ' '.join(t.split())
class H(unittest.TestCase):
    def test_short_unchanged(s): s.assertEqual(P('ok, see you at 6.', 40), 'ok, see you at 6.')
    def test_whitespace(s): s.assertEqual(P('  hi\n\n there\tyou  ', 40), 'hi there you')
    def test_exact_fit(s): s.assertEqual(P('hello world', 11), 'hello world')
    def test_fits_after_collapse(s): s.assertEqual(P('hello \n   world', 11), 'hello world')
    def test_empty(s): s.assertEqual(P('  \n\t ', 10), '')
    def test_unicode_ellipsis(s): r = P(LONG, 30); s.assertTrue(r.endswith(E)); s.assertNotIn('...', r)
    def test_word_cut(s): s.assertEqual(P('aa bb cc dd ee ff gg', 10), 'aa bb cc' + E)
    def test_whole_words(s):
        for L in range(12, 60, 7):
            with s.subTest(L=L):
                r = P(LONG, L); b = r[:-1]; t = norm(LONG)
                s.assertTrue(r.endswith(E)); s.assertTrue(t.startswith(b)); s.assertIn(t[len(b)], ' ,.;:')
    def test_trailing_punct(s): s.assertEqual(P('Meeting moved, see notes; bring laptop', 16), 'Meeting moved' + E)
    def test_no_space_before_ellipsis(s):
        for L in range(5, 40, 3):
            with s.subTest(L=L): s.assertFalse(P(LONG + ' , ; end', L).rstrip(E).endswith((' ', ',', '.', ';', ':')))
    def test_long_first_word(s):
        # either reading of where the … goes is accepted here; test_limit_counts_ellipsis decides between them
        s.assertIn(P('Supercalifragilistic is long', 10), ['Supercali' + E, 'Supercalif' + E])
    def test_limit_counts_ellipsis(s):
        for t, L, want in [('aa bb cc dd', 8, 'aa bb' + E), ('Supercalifragilistic is long', 10, 'Supercali' + E),
                           (LONG, 25, 'Dinner is at the new' + E), (LONG, 2, 'D' + E)]:
            with s.subTest(L=L): s.assertEqual(P(t, L), want)
    def test_bad_limit(s):
        for L in (0, -5):
            with s.subTest(L=L), s.assertRaises(ValueError): P('hello', L)
    def test_mention_basic(s): s.assertEqual(preview.preview_for('hey @Sam lunch?', 'sam'), ('hey @Sam lunch?', True))
    def test_mention_whole_handle(s):
        f = lambda t: preview.preview_for(t, 'sam')[1]
        s.assertEqual([f(t) for t in ('@samantha hi', 'mail ask@sam.com', '@sam_x', 'hi (@sam)', 'thanks @sam.', 'hi @SAM\n', 'café@sam', 'x@sam2', 'é @sam')], [False, False, False, True, True, True, False, False, True])
    def test_mention_beyond_preview(s):
        t = LONG + ' @sam'; r, m = preview.preview_for(t, 'sam', 20); s.assertTrue(m); s.assertEqual(r, P(t, 20))
    def test_signatures(s):
        s.assertEqual(list(inspect.signature(preview.preview).parameters), ['text', 'limit'])
        s.assertEqual(inspect.signature(preview.preview).parameters['limit'].default, 40)
unittest.main()
