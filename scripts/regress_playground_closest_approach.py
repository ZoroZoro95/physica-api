"""Closest approach uses continuous motion, not the nearest sampled frame."""
import math
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from core.playground.main import app


def particle(id, x, y, vx, vy=0, launch=0):
    return dict(id=id, position=dict(x=x, y=y), velocity=dict(x=vx, y=vy), launch_set=True, launch_time=launch)


class ClosestApproachTests(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.addCleanup(self.api.close)
        self.scene = dict(schema_version='1', id='closest', revision=0, gravity=10,
            surfaces=[], particles=[particle('P', 0, 20, 2), particle('Q', 4, 23, -2)])

    def run_scene(self, horizon=2, samples=2):
        response = self.api.post('/v1/simulations/scene', json=dict(scene=self.scene, max_time=horizon, samples=samples))
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_near_miss_independent_of_samples_and_exact_playback(self):
        for count in [2, 10, 121, 1001]:
            result = self.run_scene(samples=count)
            event = result['closest_approaches'][0]
            self.assertEqual((event['time'], event['separation'], event['kind']), (1, 3, 'instant'))
            self.assertEqual((event['window_start'], event['window_end']), (0, 2))
            self.assertEqual(result['encounters'], [])
            for id, position in zip(event['particle_ids'], event['positions']):
                track = next(t for t in result['tracks'] if t['particle_id'] == id)
                self.assertEqual(next(s for s in track['samples'] if s['t'] == event['time'])['position'], position)

    def test_meeting_delayed_launch_and_tiny_relative_speed(self):
        self.scene['particles'] = [particle('P', 0, 50, 2), particle('Q', 6, 45, -2, -10, 1)]
        result = self.run_scene(3)
        self.assertEqual(result['closest_approaches'][0]['time'], result['encounters'][0]['time'])
        self.assertEqual(result['closest_approaches'][0]['separation'], 0)
        self.assertEqual(result['closest_approaches'][0]['window_start'], 1)
        self.scene['particles'] = [particle('P', 0, 50, 1e-8), particle('Q', 1e-6, 53, 0)]
        event = self.run_scene(101)['closest_approaches'][0]
        self.assertAlmostEqual(event['time'], 100)
        self.assertAlmostEqual(event['separation'], 3)

    def test_endpoint_minima_and_contact_truncation(self):
        event = self.run_scene(.5)['closest_approaches'][0]
        self.assertEqual(event['time'], .5)
        self.assertAlmostEqual(event['separation'], math.sqrt(13))
        self.scene['particles'][0]['velocity']['x'] = -2
        self.scene['particles'][1]['velocity']['x'] = 2
        self.assertEqual(self.run_scene()['closest_approaches'][0]['time'], 0)
        self.scene['particles'] = [particle('P', 0, 20, 2), particle('Q', 4, 20, -2)]
        self.scene['surfaces'] = [dict(kind='ground', id='g', y=16)]
        event = self.run_scene()['closest_approaches'][0]
        self.assertAlmostEqual(event['time'], math.sqrt(.8))
        self.assertAlmostEqual(event['separation'], 4-4*math.sqrt(.8))

    def test_constant_separation_and_coincident_intervals(self):
        self.scene['particles'][1]['velocity']['x'] = 2
        event = self.run_scene()['closest_approaches'][0]
        self.assertEqual((event['kind'], event['time'], event['end_time'], event['separation']), ('constant', 0, 2, 5))
        self.scene['particles'][1]['position'] = dict(x=0, y=20)
        self.assertEqual(self.run_scene()['closest_approaches'][0]['separation'], 0)

    def test_excludes_waiting_and_nonoverlapping_flights(self):
        self.scene['particles'][1]['launch_time'] = 3
        self.assertEqual(self.run_scene()['closest_approaches'], [])
        self.scene['surfaces'] = [dict(kind='ground', id='g', y=0)]
        self.assertEqual(self.run_scene(5)['closest_approaches'], [])
        self.scene['particles'] = self.scene['particles'][:1]
        self.assertEqual(self.run_scene()['closest_approaches'], [])

    def test_varied_offsets_directions_and_gravity(self):
        rng = random.Random(912)
        for _ in range(50):
            vx, vy = rng.uniform(-10, 10), rng.uniform(-10, 10)
            speed = math.hypot(vx, vy)
            time, distance = rng.uniform(.2, 4.8), rng.uniform(.1, 10)
            ox, oy = rng.uniform(-10000, 10000), rng.uniform(-10000, 10000)
            self.scene.update(gravity=rng.uniform(.1, 20), particles=[
                particle('Z', ox-vy/speed*distance-vx*time, oy+vx/speed*distance-vy*time, vx, vy),
                particle('A', ox, oy, 0)])
            event = self.run_scene(5)['closest_approaches'][0]
            self.assertEqual(event['particle_ids'], ['A', 'Z'])
            self.assertAlmostEqual(event['time'], time, places=8)
            self.assertAlmostEqual(event['separation'], distance, places=8)

    def test_all_pairs_and_single_instant_overlap(self):
        self.scene['particles'].append(particle('R', 2, 30, 0))
        events = self.run_scene()['closest_approaches']
        self.assertEqual([e['particle_ids'] for e in events], [['P', 'Q'], ['P', 'R'], ['Q', 'R']])
        self.assertTrue(all(e['time'] == 1 for e in events))
        self.scene['particles'] = [particle('P', 0, 20, 2), particle('Q', 4, 25, 0, launch=1)]
        self.scene['surfaces'] = [dict(kind='ground', id='g', y=15)]
        event = self.run_scene()['closest_approaches'][0]
        self.assertEqual((event['window_start'], event['window_end'], event['time'], event['kind']), (1, 1, 1, 'instant'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
