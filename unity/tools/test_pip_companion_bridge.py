"""Offline adapter contracts. No credentials or billable network requests."""
import importlib.util
import json
from pathlib import Path
import threading
import unittest
import urllib.error
import urllib.request

spec = importlib.util.spec_from_file_location('pip_bridge', Path(__file__).with_name('pip_companion_bridge.py'))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class Contracts(unittest.TestCase):
    def setUp(self):
        self.choice = dict(id='freight:rail', action='inspect', facts='A visible loading rail. Check the manifest.')

    def test_limits_observations_and_rejects_engine_commands(self):
        for data in ({}, dict(choices=[]), dict(choices=[self.choice]*9),
                     dict(choices=[dict(self.choice, action='attack')]), dict(choices=[self.choice,self.choice]),
                     dict(choices=[dict(self.choice, facts='x'*1101)])):
            with self.subTest(data=data), self.assertRaises(ValueError):
                bridge.choices_from(data)

    def test_rejects_non_object_choices_and_non_string_fields(self):
        for choice in (None, 3, dict(self.choice, id=[]), dict(self.choice, facts={})):
            with self.subTest(choice=choice), self.assertRaises(ValueError):
                bridge.choices_from(dict(choices=[choice]))

    def test_choice_identity_must_be_offered_by_the_engine(self):
        with self.assertRaises(ValueError):
            bridge.validate_decision(dict(choice_id='invented-wheel', text='Turn it'), [self.choice])
        self.assertEqual(bridge.validate_decision(dict(choice_id='freight:rail', text='Check the rail.'), [self.choice])['text'], 'Check the rail.')

    def test_rejects_empty_oversized_and_control_character_speech(self):
        for text in ('', ' ', 'x'*221, 'bad\nline', ['not text'], 'word '*39):
            with self.subTest(text=text), self.assertRaises(ValueError):
                bridge.validate_decision(dict(choice_id='freight:rail', text=text), [self.choice])

    def test_reusable_library_is_compact_and_has_three_distinct_variants(self):
        self.assertEqual(len(bridge.LINES), 12)
        for lines in bridge.LINES.values():
            self.assertEqual(len(lines), 3)
            self.assertEqual(len(set(lines)), 3)
        self.assertLess(sum(len(line) for lines in bridge.LINES.values() for line in lines), 1600)

    def test_control_labels_are_not_given_to_the_voice_model(self):
        choice=dict(self.choice,facts='Known objective: Read the report. Available interaction: E · Read cached worker report. See J → Ward Notes.')
        facts=bridge.choices_from(dict(choices=[choice]))[0]['facts']
        self.assertEqual(facts,'Known objective: Read the report. Available interaction: Read cached worker report. See Ward Notes.')

    def test_spoken_key_instruction_keeps_the_actual_world_action(self):
        answer=bridge.validate_decision(dict(choice_id='freight:rail',text='There is a report here. Press E to read it.'),[self.choice])
        self.assertEqual(answer['text'],'There is a report here. Read it.')
        answer=bridge.validate_decision(dict(choice_id='freight:rail',text='Hold this spot. The rail might be useful.'),[self.choice])
        self.assertEqual(answer['text'],'Hold this spot. The rail might be useful.')
        answer=bridge.validate_decision(dict(choice_id='freight:rail',text='Hold a safe position near the rail.'),[self.choice])
        self.assertEqual(answer['text'],'Hold a safe position near the rail.')
        with self.assertRaises(ValueError):
            bridge.validate_decision(dict(choice_id='freight:rail',text='Press E.'),[self.choice])


class FakeProviders:
    def __init__(self):
        self.lock = threading.Lock(); self.last_decision=-99; self.calls=0
    def decide(self, _):
        return dict(choice_id='rail', text='Check the rail.')
    def audio(self, text):
        yield b'\0\0'*240


class PrivateTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=bridge.http.server.ThreadingHTTPServer(('127.0.0.1',0),bridge.Handler)
        cls.server.token='private-test-token';cls.server.providers=FakeProviders()
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.worker.start()
        cls.url='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.worker.join()
    def post(self, route, data=b'{}', token='private-test-token', origin=None):
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
        if origin:headers['Origin']=origin
        return urllib.request.urlopen(urllib.request.Request(self.url+route,data=data,headers=headers),timeout=2)
    def test_no_provider_secrets_in_health(self):
        with urllib.request.urlopen(self.url+'/health') as r:self.assertEqual(json.load(r),dict(ready=True))
    def test_requires_private_session_token(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('/decide',token='wrong')
        self.assertEqual(e.exception.code,403)
    def test_rejects_browser_origin_even_with_token(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post('/decide',origin='https://example.org')
        self.assertEqual(e.exception.code,403)
    def test_rejects_oversized_and_invalid_json(self):
        for data in (b'a'*16001,b'[1,2]',b'not json'):
            with self.assertRaises(urllib.error.HTTPError) as e:self.post('/decide',data=data)
            self.assertEqual(e.exception.code,400)
    def test_busy_provider_fails_fast(self):
        self.server.providers.lock.acquire()
        try:
            with self.assertRaises(urllib.error.HTTPError) as e:self.post('/decide')
            self.assertEqual(e.exception.code,429)
        finally:self.server.providers.lock.release()
    def test_streams_pcm_without_a_provider_key_in_response(self):
        with self.post('/voice',b'{"text":"Check the rail."}') as r:
            self.assertEqual(r.headers['Content-Type'],'application/octet-stream');self.assertEqual(len(r.read()),480)


if __name__=='__main__':unittest.main()
