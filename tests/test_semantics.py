import unittest

from service.domain import semantics


def reception(**changes):
    source = {'id': 'radio-one', 'callcode': 'K1ABC', 'aliases': ['K1ABG'], 'receiver': 'North pier',
              'band': 'vhf', 'minute': 1430}
    source.update(changes)
    return dict(semantics.clean_record(source), id=source['id'], source_revision='morning')


class CallcodeTests(unittest.TestCase):
    def test_fullwidth_and_portable_suffix_are_normalized(self):
        self.assertEqual(semantics.receiver('Ｋ１-ＡＢＣ/p'), 'k1abc')

    def test_digit_only_capture_is_quarantined(self):
        with self.assertRaisesRegex(ValueError, 'unrecognizable_callcode'):
            semantics.receiver('111222')

    def test_weighted_distance_prefers_visual_confusion_and_transposition(self):
        self.assertEqual(semantics.signal_distance('k1abc', 'kiabc'), 1)
        self.assertEqual(semantics.signal_distance('k1abc', 'k1acb'), 2)
        self.assertEqual(semantics.signal_distance('k1abc', 'k1abx'), 3)

    def test_similar_receiver_signal_across_midnight_is_retained(self):
        hits, _ = semantics.select([reception()], {'callcode': 'K1ABG', 'minute': 5})
        self.assertEqual(hits[0]['minute_gap'], 15)
        self.assertEqual(hits[0]['rule'], 'published_alias')

    def test_fuzzy_signal_requires_operator_confirmation(self):
        hits, _ = semantics.select([reception()], {'callcode': 'K1ABX'})
        self.assertEqual(semantics.outcome(hits, {}), 'needs_listening_review')

    def test_alias_collision_across_two_canonical_calls_declines_resolution(self):
        one = reception()
        two = reception(id='radio-two', callcode='K1ABB')
        hits, _ = semantics.select([one, two], {'callcode': 'K1ABG', 'band': 'vhf'})
        self.assertEqual(semantics.outcome(hits, {}), 'ambiguous_alias')

    def test_conflicting_bands_do_not_coalesce_separate_logs(self):
        hits, _ = semantics.select([reception()], {'callcode': 'K1ABC', 'band': 'uhf'})
        self.assertEqual(hits, [])
