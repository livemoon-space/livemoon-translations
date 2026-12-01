#!/usr/bin/env python3
"""Validate translation data without loading app code, secrets or third-party packages."""
import hashlib
import json
import collections
from pathlib import Path
import re
import sys

FORMAT = re.compile(r'%(?:(?P<index>\d+)\$)?[-+ #0]*(?:\d+|(?P<width>\*)(?:(?P<width_index>\d+)\$)?)?(?:\.(?:\d+|(?P<precision>\*)(?:(?P<precision_index>\d+)\$)?))?(?P<length>hh|ll|[hljztL])?(?P<kind>[diuoxXfFeEgGaAcCsSp@%])')
URL = re.compile(r'https?://[^\s<>"\)]+')
ANGLE = re.compile(r'(?<![A-Za-z0-9_%])([+−-]?\d+(?:[.,]\d+)?)\s*(?:°|度|degrees?|degrés?|grados?|Grad(?:en|e)?)', re.I)


def arguments(text):
    text = re.sub(r'(\d+(?:[.,]\d+)?\s*(?:wt\s*)?)%(?!%)(?=\s|[.!,:;)\]°…]|$)', r'\1', text)
    result, position = [], 1
    for match in FORMAT.finditer(text):
        fields = match.groupdict()
        if fields['kind'] == '%':
            continue
        for role in ['width', 'precision']:
            if fields[role]:
                result.append((int(fields[role + '_index']) if fields[role + '_index'] else position, 'int'))
                position += 1
        result.append((int(fields['index']) if fields['index'] else position, (fields['length'] or '') + fields['kind']))
        position += 1
    return sorted(result)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16_000_000:
        raise ValueError(f'Expected a regular JSON file smaller than 16 MB: {path.name}')
    return json.loads(path.read_text(), object_pairs_hook=unique_object)


def validate(directory):
    errors = []
    try:
        source = read(directory / 'source.json')
        source_hash = hashlib.sha256(json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        if source['version'] != 1 or source['source_language'] != 'en' or source['languages'] != ['zh-Hans', 'fr', 'es', 'ja', 'de']:
            raise ValueError('Unsupported source catalogue version or language')
        expected_files = {f'{locale}.json' for locale in source['languages']}
        if {p.name for p in (directory / 'locales').iterdir()} != expected_files:
            raise ValueError('Locale files must match the languages declared in source.json')
        for language in source['languages']:
            locale = read(directory / 'locales' / f'{language}.json')
            if set(locale) != {'locale', 'source_sha256', 'tables'} or locale['locale'] != language or locale['source_sha256'] != source_hash:
                raise ValueError(f'{language}: locale identity or English source hash mismatch')
            if set(locale['tables']) != set(source['tables']):
                raise ValueError(f'{language}: catalogue tables differ')
            for table, entries in source['tables'].items():
                if set(locale['tables'][table]) != set(entries):
                    raise ValueError(f'{language}/{table}: missing or unexpected message keys')
                for key, row in entries.items():
                    values = locale['tables'][table][key]
                    plural = 'value' not in row['source']
                    forms = ({'other'} if language in ['zh-Hans', 'ja'] else {'one', 'many', 'other'} if language in ['fr', 'es'] else {'one', 'other'}) if plural else {'value'}
                    if not isinstance(values, dict) or set(values) != forms:
                        errors.append(f'{language}/{table}/{key}: incorrect string or plural forms')
                        continue
                    for form, value in values.items():
                        original = row['source'].get(form, row['source'].get('other'))
                        label = f'{language}/{table}/{key}/{form}'
                        if not isinstance(value, str) or (original.strip() and not value.strip()):
                            errors.append(f'{label}: translation is empty or is not text')
                            continue
                        if not row['translate'] and value != original:
                            errors.append(f'{label}: canonical value changed')
                        if arguments(value) != arguments(original) or value.count('%%') != original.count('%%'):
                            errors.append(f'{label}: printf arguments or escaped percent signs changed')
                        if len(value) > max(500, len(original) * 6):
                            errors.append(f'{label}: translation exceeds the review size limit')
                        if any((ord(c) < 32 and c not in '\n\t') or 0x202A <= ord(c) <= 0x202E or 0x2066 <= ord(c) <= 0x2069 for c in value):
                            errors.append(f'{label}: hidden control or direction override character')
                        if set(URL.findall(value)) != set(URL.findall(original)) or re.search(r'<\s*/?\s*(script|iframe|style)\b|javascript:', value, re.I):
                            errors.append(f'{label}: unexpected URL or active markup')
                        if re.search(r'⟦(?:LM|PF)\d+⟧', value):
                            errors.append(f'{label}: unresolved authoring placeholder')
                        angles = lambda text: collections.Counter(float(n.replace(',', '.').replace('−', '-')) for n in ANGLE.findall(FORMAT.sub('', text)))
                        if angles(original) - angles(value):
                            errors.append(f'{label}: a literal angle changed')
                        exponents = lambda text: collections.Counter(re.findall(r'\d+[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+', text))
                        if exponents(original) != exponents(value):
                            errors.append(f'{label}: scientific exponent notation changed')
    except (ValueError, KeyError, TypeError, OSError) as error:
        errors.append(str(error))
    return errors


if __name__ == '__main__':
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    errors = validate(directory)
    if errors:
        print('\n'.join(errors[:60]))
        sys.exit(1)
    print('All five locale files have complete keys, valid plurals and matching format arguments.')
