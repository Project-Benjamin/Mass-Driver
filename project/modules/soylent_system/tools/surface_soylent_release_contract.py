"""Require the reviewed final content after the frozen donor construction."""
from pathlib import Path
import hashlib
import json

from modules.soylent_system import base

PATH = Path(__file__).resolve().parents[1] / 'content/soylent_release_contract.json'
FORMAT = 'xenogears-soylent-release-contract-v1'


def identity(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def describe(fields, donors, title):
    rooms = {item.spec.identity.scene: item for item in fields}
    rooms.update({item.identity.scene: item for item in donors})
    return {'fields': {str(scene): {
        'components': [identity(data) for data in item.components],
        'header': identity(item.header), 'graphics': identity(item.graphics), 'bundle': identity(item.bundle),
    } for scene, item in sorted(rooms.items())},
    'title': {str(item.canonical_id): identity(item.data) for item in title}}


def assert_release(fields, donors, title, *, include_title):
    contract = json.loads(PATH.read_text(encoding='utf-8'))
    if contract.get('format') != FORMAT or contract.get('revision') != 241:
        raise base.SurfaceSoylentBuildError('Unknown canonical Soylent output contract')
    actual = describe(fields, donors, title)
    if actual['fields'] != contract['fields']:
        changed = [scene for scene in actual['fields'] if actual['fields'][scene] != contract['fields'].get(scene)]
        raise base.SurfaceSoylentBuildError(f'Canonical Soylent field output changed: {changed}')
    if include_title and actual['title'] != contract['title']:
        raise base.SurfaceSoylentBuildError('Canonical Soylent native title output changed')
    if not include_title and title:
        raise base.SurfaceSoylentBuildError('Content-only composition unexpectedly owns the title')
