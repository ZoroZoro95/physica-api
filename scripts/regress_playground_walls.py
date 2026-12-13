"""Finite-wall acceptance via public API, independent of rendering samples."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from core.playground.main import app


class Walls(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.addCleanup(self.api.close)

    def post(self, route, body):
        response = self.api.post('/v1/' + route, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def scene(self, x=10, bottom=0, top=20, position=(0, 20), velocity=(10, 0), delay=0):
        return dict(gravity=10, surfaces=[dict(kind='wall', id='barrier', x=x, y_min=bottom, y_max=top)],
            particles=[dict(id='P', position=dict(zip(('x', 'y'), position)),
                velocity=dict(zip(('x', 'y'), velocity)), launch_set=True, launch_time=delay)])

    def simulate(self, scene, samples=2, horizon=10):
        return self.post('simulations', dict(scene=scene, particle_id='P', samples=samples, max_time=horizon))

    def test_hits_from_either_side_with_translated_origins(self):
        for sign in (-1, 1):
            for ox, oy in [(0, 0), (34, -23), (-17, 100)]:
                scene = self.scene(x=ox+sign*10, bottom=oy, top=oy+20,
                    position=(ox, oy+20), velocity=(sign*10, 0))
                expected = None
                for count in (2, 17, 1001):
                    hit = self.simulate(scene, count)['contact']
                    self.assertEqual(hit['time'], 1)
                    self.assertEqual(hit['position'], dict(x=ox+sign*10, y=oy+15))
                    self.assertEqual(hit['velocity'], dict(x=sign*10, y=-10))
                    self.assertEqual(hit['face'], 'wall')
                    if expected is not None:
                        self.assertEqual(hit, expected)
                    expected = hit

    def test_passes_above_below_and_behind(self):
        for scene in [self.scene(top=14), self.scene(bottom=16), self.scene(x=-10)]:
            self.assertIsNone(self.simulate(scene)['contact'])

    def test_endpoints_and_horizon(self):
        for bottom, top in [(15, 25), (0, 15)]:
            scene = self.scene(bottom=bottom, top=top)
            self.assertEqual(self.simulate(scene, horizon=1)['contact']['time'], 1)
            self.assertIsNone(self.simulate(scene, horizon=1-1e-7)['contact'])

    def test_collinear_vertical_entry_and_no_reach(self):
        falling = self.scene(x=0, position=(0, 25), velocity=(0, 0))
        self.assertEqual(self.simulate(falling)['contact']['time'], 1)
        rising = self.scene(x=0, bottom=5, top=10, position=(0, 0), velocity=(0, 20))
        self.assertAlmostEqual(self.simulate(rising)['contact']['time'], (20-math.sqrt(300))/10)
        missed = self.scene(x=0, bottom=5, top=10, position=(0, 0), velocity=(0, 1))
        self.assertIsNone(self.simulate(missed)['contact'])
        self.assertIsNone(self.simulate(self.scene(x=1, velocity=(0, 0)))['contact'])

    def test_contact_at_launch_and_delayed_launch(self):
        for velocity in [(10, 0), (-10, 0), (0, 0), (0, 10)]:
            scene = self.scene(x=0, velocity=velocity, delay=2)
            self.assertEqual(self.simulate(scene, horizon=1)['status'], 'waiting')
            hit = self.simulate(scene)['contact']
            self.assertEqual(hit['time'], 2)
        scene = self.scene(delay=2)
        self.assertEqual(self.simulate(scene)['contact']['time'], 3)

    def test_small_horizontal_velocity_is_not_collinear(self):
        scene = self.scene(x=1e-9, position=(0, 20), velocity=(1e-9, 0))
        self.assertEqual(self.simulate(scene)['contact']['time'], 1)

    def test_earliest_surface_and_shared_corner_are_order_independent(self):
        scene = self.scene(bottom=15)
        scene['surfaces'].append(dict(kind='ground', id='ground', y=15))
        first = self.simulate(scene)['contact']
        scene['surfaces'].reverse()
        self.assertEqual(self.simulate(scene)['contact'], first)
        self.assertEqual(len(first['touching_faces']), 2)
        scene['surfaces'][0]['y'] = 19
        self.assertEqual(self.simulate(scene)['contact']['surface_id'], 'ground')

    def test_geometry_measurements_and_depth_do_not_change_contact(self):
        scene = self.scene()
        before = self.simulate(scene)
        height = next(m for m in before['measurements'] if m['label'] == 'Wall height')
        self.assertEqual(height['value'], 20)
        self.assertEqual(height['points'], [dict(x=10, y=0), dict(x=10, y=20)])
        for depth in (0.01, 10):
            scene['surfaces'][0]['depth'] = depth
            mesh = self.post('geometry', scene)['meshes'][0]
            self.assertEqual(mesh['kind'], 'wall')
            self.assertEqual({v[0] for v in mesh['vertices']}, {10})
            self.assertEqual({v[1] for v in mesh['vertices']}, {0, 20})
            self.assertEqual({v[2] for v in mesh['vertices']}, {-depth/2, depth/2})
            self.assertEqual(mesh['collision_faces'][0]['from'], dict(x=10, y=0))
            self.assertEqual(mesh['collision_faces'][0]['to'], dict(x=10, y=20))
            self.assertEqual(self.simulate(scene)['contact'], before['contact'])

    def test_invalid_extent_and_ambiguous_launch_are_rejected(self):
        for bottom, top in [(2, 1), (1, 1), (0, 1e-7)]:
            self.assertEqual(self.api.post('/v1/scenes/validate', json=self.scene(bottom=bottom, top=top)).status_code, 422)
        scene = self.post('scenes/validate', self.scene())
        for command in [dict(op='add_particle', id='Q', on_surface=dict(surface_id='barrier', fraction=0.5)),
                        dict(op='set_launch', particle_id='P', speed=5, direction='surface_normal', surface_id='barrier')]:
            response = self.api.post('/v1/scenes/apply', json=dict(scene=scene, commands=[command]))
            self.assertEqual(response.status_code, 422)
        restored = self.post('scenes/validate', scene)
        self.assertEqual(restored, scene)


if __name__ == '__main__':
    unittest.main()
