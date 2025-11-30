from django.test import TestCase
from .scoring import compute_scores, detect_circular_dependencies
from datetime import datetime, timedelta

class ScoringTests(TestCase):
    def test_basic_ordering(self):
        today = datetime.utcnow().date()
        tasks = [
            {'id':'a','title':'A','due_date': (today + timedelta(days=1)).isoformat(), 'estimated_hours':5, 'importance':5, 'dependencies':[]},
            {'id':'b','title':'B','due_date': (today + timedelta(days=10)).isoformat(), 'estimated_hours':1, 'importance':6, 'dependencies':[]},
            {'id':'c','title':'C','due_date': (today - timedelta(days=2)).isoformat(), 'estimated_hours':8, 'importance':9, 'dependencies':[]},
        ]
        results, cycles = compute_scores(tasks, today=today)
        # expect past-due or high importance to surface: c or b
        self.assertEqual(len(results), 3)
        self.assertTrue(results[0]['id'] in ('c','b'))

    def test_circular_detection(self):
        tasks = [
            {'id':'1','dependencies':['2']},
            {'id':'2','dependencies':['3']},
            {'id':'3','dependencies':['1']},
            {'id':'4','dependencies':[]}
        ]
        cycles = detect_circular_dependencies({t['id']:t for t in tasks})
        self.assertTrue(set(cycles) >= {'1','2','3'})