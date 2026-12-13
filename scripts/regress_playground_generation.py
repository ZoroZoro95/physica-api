"""HTTP generation contract with scripted model calls, not live AI acceptance."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from core.playground.main import app
from core.playground import generation
from regress_playground_agent import call, scripted
from regress_playground_builder import recipe


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.addCleanup(self.api.close)
        temp = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(generation, 'REPORT_ROOT', Path(temp)))
        self.enterContext(patch.dict(os.environ, {'PLAYGROUND_AI_ENABLED': '1',
            'GROQ_API_KEY': 'private-test-key', 'PLAYGROUND_MODEL': 'test-model'}))
        self.provider = self.enterContext(patch.object(generation, 'Groq'))

    def generate(self, message):
        with patch.object(generation, 'model_completion', return_value=scripted(message)):
            return self.api.post('/v1/generate', json={'question': 'Test question'})

    def test_review_has_matching_geometry_and_original_horizon(self):
        response = self.generate(call('build_and_simulate', recipe()))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['status'], 'review')
        self.assertEqual(body['simulation']['contact']['face'], 'tread:21')
        self.assertEqual(body['scene']['revision'], body['simulation']['revision'])
        self.assertEqual(body['meshes'][0]['id'], body['scene']['surfaces'][0]['id'])
        self.assertNotIn('operations', body)
        self.assertNotIn('private-test-key', response.text)
        report = json.loads((generation.REPORT_ROOT/body['report_id']/'report.json').read_text())
        self.assertEqual(report['simulation'], body['simulation'])
        self.assertEqual(report['operations'][-1]['request']['max_time'], 5)

    def test_scheduled_ensemble_returns_all_tracks_and_meeting(self):
        body = self.ensemble_recipe()
        response = self.generate(call('build_and_simulate', body)).json()
        self.assertEqual(response['status'], 'review')
        self.assertEqual(response['max_time'], 3)
        self.assertEqual(len(response['ensemble']['tracks']), 2)
        self.assertEqual(response['ensemble']['encounters'][0]['time'], 2)
        self.assertEqual(response['ensemble']['encounters'][0]['position'], {'x': 4, 'y': 30})
        self.assertEqual(response['scene']['particles'][1]['launch_time'], 1)
        self.assertEqual(response['simulation']['particle_id'], 'Q')
        report = json.loads((generation.REPORT_ROOT/response['report_id']/'report.json').read_text())
        self.assertEqual(report['ensemble'], response['ensemble'])

    def test_wall_recipe_returns_engine_contact_and_mesh(self):
        body = dict(gravity=10, commands=[
            dict(op='add_surface', surface=dict(kind='wall', id='wall', x=10, y_min=0, y_max=20)),
            dict(op='add_particle', id='P', position=dict(x=0,y=20)),
            dict(op='set_launch', particle_id='P', speed=10, direction='angle', angle_deg=0)],
            simulation=dict(particle_id='P',max_time=3), assumptions=[])
        response = self.generate(call('build_and_simulate', body)).json()
        self.assertEqual(response['status'], 'review')
        self.assertEqual(response['simulation']['contact']['time'], 1)
        self.assertEqual(response['meshes'][0]['kind'], 'wall')
        self.assertEqual(response['simulation']['contact']['position'], dict(x=10, y=15))

    @staticmethod
    def ensemble_recipe():
        return dict(gravity=10, commands=[
            {'op': 'add_particle', 'id': 'P', 'position': {'x': 0, 'y': 50}},
            {'op': 'set_launch', 'particle_id': 'P', 'speed': 2, 'direction': 'angle', 'angle_deg': 0},
            {'op': 'add_particle', 'id': 'Q', 'position': {'x': 6, 'y': 45}},
            {'op': 'set_launch', 'particle_id': 'Q', 'speed': 104**.5, 'direction': 'angle', 'angle_deg': -101.30993247402021}],
            launches=[{'particle_id': 'Q', 'launch_time': 1}],
            simulation={'particle_id': 'Q', 'max_time': 3}, assumptions=[])

    def test_invalid_schedules_and_multi_extent_export_no_partial_result(self):
        for mutation in ['unknown', 'duplicate', 'negative', 'selected', 'continuing', 'too_many']:
            body = self.ensemble_recipe()
            if mutation == 'unknown': body['launches'][0]['particle_id'] = 'R'
            if mutation == 'duplicate': body['launches'] *= 2
            if mutation == 'negative': body['launches'][0]['launch_time'] = -1
            if mutation == 'selected': body['simulation']['particle_id'] = 'R'
            if mutation == 'continuing': body['simulation']['continuing_staircases'] = ['stairs']
            if mutation == 'too_many':
                for id in ['R', 'S', 'T']:
                    body['commands'].append({'op': 'add_particle', 'id': id, 'position': {'x': 0, 'y': 50}})
            response = self.generate(call('build_and_simulate', body)).json()
            self.assertEqual(response['status'], 'failed')
            for field in ['scene', 'simulation', 'ensemble', 'max_time']:
                self.assertIsNone(response[field])

    def test_declines_have_no_scene_and_do_not_replace_anything(self):
        for status in ['needs_clarification', 'unsupported']:
            response = self.generate(call('finish_scene', {'status': status,
                'reason': 'Missing speed' if status == 'needs_clarification' else 'Drag not supported', 'assumptions': []}))
            body = response.json()
            self.assertEqual(body['status'], status)
            self.assertIsNone(body['scene'])
            self.assertIsNone(body['simulation'])
            self.assertEqual(body['meshes'], [])

    def test_disabled_by_default(self):
        with patch.dict(os.environ, {'PLAYGROUND_AI_ENABLED': ''}):
            self.assertEqual(self.api.post('/v1/generate', json={'question': 'Test'}).status_code, 503)
        self.provider.assert_not_called()

    def test_missing_credentials_and_busy_are_explicit(self):
        with patch.dict(os.environ, {'GROQ_API_KEY': ''}):
            self.assertEqual(self.api.post('/v1/generate', json={'question': 'Test'}).status_code, 503)
        generation.generation_lock.acquire()
        try:
            self.assertEqual(self.api.post('/v1/generate', json={'question': 'Test'}).status_code, 429)
        finally:
            generation.generation_lock.release()
        self.provider.assert_not_called()

    def test_input_bounds_and_no_client_provider_overrides(self):
        for data in [{'question': '  '}, {'question': 'x'*12001},
                     {'question': 'Test', 'api_url': 'https://other.example'}]:
            self.assertEqual(self.api.post('/v1/generate', json=data).status_code, 422)
        self.provider.assert_not_called()

    def test_provider_error_is_sanitized_and_lock_is_released(self):
        def broken(*args):
            raise RuntimeError('private-test-key')
        with patch.object(generation, 'model_completion', return_value=broken):
            response = self.api.post('/v1/generate', json={'question': 'Test'})
        self.assertEqual(response.json()['status'], 'failed')
        self.assertNotIn('private-test-key', response.text)
        self.assertFalse(generation.generation_lock.locked())

    def test_truncated_provider_response_never_executes_tools(self):
        client = self.provider.return_value.__enter__.return_value
        choice = client.chat.completions.create.return_value.choices.__getitem__.return_value
        choice.finish_reason = 'length'
        response = self.api.post('/v1/generate', json={'question': 'Test'})
        body = response.json()
        self.assertEqual(body['status'], 'failed')
        self.assertIn('response budget', body['reason'])
        self.assertIsNone(body['scene'])
        report = json.loads((generation.REPORT_ROOT/body['report_id']/'report.json').read_text())
        self.assertEqual(report['operations'], [])
        self.assertEqual(client.chat.completions.create.call_args.kwargs['max_completion_tokens'], 2000)
        self.assertFalse(generation.generation_lock.locked())

    def test_vector_surface_target_has_concise_repair_feedback(self):
        from core.playground.models import Scene
        adapter = generation.LocalPlaygroundAPI()
        body = recipe()
        body['commands'].append({'op': 'set_annotation', 'annotation':
            {'target': 'steps', 'quantity': 'gravity'}})
        response = adapter.post('/v1/scenes/apply', json={
            'scene': Scene().model_dump(mode='json'), 'commands': body['commands']})
        self.assertEqual(response.status_code, 422)
        detail = response.json()['detail']
        self.assertIn('Vector annotations require a particle', detail)
        self.assertNotIn('input_value', detail)
        self.assertNotIn('pydantic.dev', detail)
        self.assertLess(len(detail), 100)


if __name__ == '__main__':
    unittest.main(verbosity=2)
