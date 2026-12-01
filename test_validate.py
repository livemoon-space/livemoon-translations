import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from validate import validate


class TranslationDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='livemoon-translation-data-')
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.source = {'version': 1, 'source_language': 'en', 'languages': ['zh-Hans', 'fr', 'es', 'ja', 'de'],
            'tables': {'Localizable': {
                'format': {'source': {'value': '%@ · %lld'}, 'translate': True},
                'brand': {'source': {'value': 'LiveMoon'}, 'translate': False},
                'angle': {'source': {'value': '315° azimuth / 45° altitude'}, 'translate': True},
                'density': {'source': {'value': 'Density per 10⁶ km²'}, 'translate': True},
                'events': {'source': {'one': '%lld event', 'other': '%lld events'}, 'translate': True}}}}
        self.save(self.directory / 'source.json', self.source)
        digest = hashlib.sha256(json.dumps(self.source, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        for language in self.source['languages']:
            forms = ['other'] if language in ['zh-Hans', 'ja'] else ['one', 'many', 'other'] if language in ['fr', 'es'] else ['one', 'other']
            self.save(self.directory / 'locales' / f'{language}.json', {
                'locale': language, 'source_sha256': digest, 'tables': {'Localizable': {
                    'format': {'value': '%2$lld · %1$@'}, 'brand': {'value': 'LiveMoon'},
                    'angle': {'value': '315° azimuth / 45° altitude'}, 'density': {'value': 'Density per 10⁶ km²'},
                    'events': {form: '%lld events' for form in forms}}}})

    def save(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def edit(self, transform):
        path = self.directory / 'locales/fr.json'
        value = json.loads(path.read_text())
        transform(value)
        self.save(path, value)

    def test_accepts_reordered_arguments_and_locale_specific_plurals(self):
        self.assertEqual(validate(self.directory), [])

    def test_rejects_missing_wrong_type_and_extra_arguments(self):
        for text in ['%lld', '%2$@ · %1$lld', '%2$lld · %1$@ %@']:
            with self.subTest(text=text):
                self.edit(lambda value: value['tables']['Localizable']['format'].update(value=text))
                self.assertTrue(any('arguments' in error for error in validate(self.directory)))

    def test_rejects_missing_keys_and_changed_source_hash(self):
        self.edit(lambda value: value.update(source_sha256='0' * 64))
        self.assertTrue(any('hash' in error for error in validate(self.directory)))

    def test_rejects_changed_canonical_values(self):
        self.edit(lambda value: value['tables']['Localizable']['brand'].update(value='A different app'))
        self.assertTrue(any('canonical' in error for error in validate(self.directory)))

    def test_rejects_injected_links_and_hidden_direction_controls(self):
        for text in ['%@ %lld https://example.com', '%@ %lld\u202Ehidden', '%@ %lld <script>code</script>']:
            with self.subTest(text=text):
                self.edit(lambda value: value['tables']['Localizable']['format'].update(value=text))
                self.assertTrue(validate(self.directory))

    def test_rejects_duplicate_json_keys(self):
        path = self.directory / 'locales/fr.json'
        path.write_text('{"locale":"fr","locale":"de"}')
        self.assertTrue(any('Duplicate' in error for error in validate(self.directory)))

    def test_rejects_incomplete_plural_variants(self):
        self.edit(lambda value: value['tables']['Localizable']['events'].pop('many'))
        self.assertTrue(any('plural forms' in error for error in validate(self.directory)))

    def test_rejects_lost_digits_in_angles_and_exponents(self):
        self.edit(lambda value: value['tables']['Localizable']['angle'].update(value='方位31度 / 高度45度'))
        self.edit(lambda value: value['tables']['Localizable']['density'].update(value='Density per 106 km²'))
        errors = validate(self.directory)
        self.assertTrue(any('literal angle' in error for error in errors))
        self.assertTrue(any('exponent' in error for error in errors))


if __name__ == '__main__':
    unittest.main()
