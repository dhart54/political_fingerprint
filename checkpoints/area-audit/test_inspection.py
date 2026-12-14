import unittest
import oversight as o


class Inspection(unittest.TestCase):
    def test_separate_stages(self):
        pin = o.inspection(o.inspection_packet())
        self.assertEqual(pin['action'], 'house:118:2:220')
        self.assertEqual(pin['question'], 'On Motion to Suspend the Rules and Pass, as Amended')
        self.assertEqual(len({pin[k] for k in ('source', 'law', 'report', 'release')}), 4)
        self.assertNotIn('Canaan', ' '.join(pin['paragraphs']))

    def test_wrong_clocks_and_events(self):
        for field, old, new in [('schedule','more frequent','annual'), ('risk','18 months','6 months'),
                                ('report','completion','on-site visit'), ('response','60 days','90 days'),
                                ('effective','appropriations are made available','enactment occurs')]:
            p = o.inspection_packet()
            for stage in ('house','law'):
                p[stage][field] = p[stage][field].replace(old, new)
            with self.subTest(field=field), self.assertRaises(ValueError):
                o.inspection(p)
        for field, old, new in [('visit','Inspector General','Ombudsman'), ('heading','Canaan','Berlin'),
                                ('release','2026','2025'), ('report','055','056'),
                                ('basis','consistent with','mandated by'), ('url','055','056')]:
            p = o.inspection_packet()
            p['agency'][field] = p['agency'][field].replace(old, new)
            with self.subTest(field=field), self.assertRaises(ValueError):
                o.inspection(p)
