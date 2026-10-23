#!/usr/bin/env python3
"""Check NS pass attribution structure and pinned bytes, not editorial truth."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[4]
REL = Path('intake/openai-ns/diagnostic/pass2')
PLAN_SHA256 = 'f44be468d96e174d09f575577cb739144d0ca773aaadbf99d110002e08641062'
OUTCOMES = {'supported_in_scope', 'contradicted_in_scope', 'ambiguous', 'not_assessed'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def normalize(text):
    return ' '.join(text.split())


def validate_assessment(plan, assessment):
    claims = {c['id']: c for c in plan['claims']}
    if len(claims) != len(plan['claims']):
        raise ValueError('Duplicate frozen claim ID')
    rows = assessment['assessments']
    if len(rows) != len(claims) or {r['claim_id'] for r in rows} != set(claims):
        raise ValueError('Assessments must cover exactly the frozen claims')
    for row in rows:
        if row['outcome'] not in OUTCOMES or not row['coverage'] or not row['limitations']:
            raise ValueError('Missing bounded outcome or limitations')
        if row['interpretation_attributed_to_publisher'] is not False:
            raise ValueError('A reader interpretation cannot be promoted to a publisher quotation')
    comparisons = assessment['comparisons']
    if len(comparisons) != 2 or {row['id'] for row in comparisons} != {'M1', 'M2'}:
        raise ValueError('Comparisons must cover exactly the two selected cases M1 and M2')
    for comparison in comparisons:
        if not set(comparison['claims']).issubset(claims):
            raise ValueError('Comparison cites an unfrozen claim')
        for key in plan['comparison_dimensions']:
            if not comparison.get(key):
                raise ValueError('Missing comparison dimension: ' + key)


def verify(root):
    folder = root / REL
    data = (folder / 'plan.json').read_bytes()
    if sha(data) != PLAN_SHA256:
        raise ValueError('Frozen plan changed; create an explicit new plan version')
    plan = json.loads(data)
    assessment = json.loads((folder / 'assessment.json').read_text())
    if assessment['plan_sha256'] != PLAN_SHA256:
        raise ValueError('Assessment references a different plan')
    if sha((folder / 'SOURCE-REVIEW.md').read_bytes()) != assessment['source_review_sha256']:
        raise ValueError('Source review changed after the assessment')
    validate_assessment(plan, assessment)
    for row in assessment['assessments']:
        for rel in row['evidence']:
            if not (folder / rel).is_file():
                raise ValueError('Missing linked evidence: ' + rel)
    sources = json.loads((folder.parent / 'sources.json').read_text())
    archive_path = root / 'public-sources/upstream.tar.gz'
    if not archive_path.exists():
        archive_path = Path(sources['source_archive']['local_path'])
    if sha(archive_path.read_bytes()) != sources['source_archive']['sha256']:
        raise ValueError('Upstream archive hash mismatch')
    repo = root / 'intake/openai-ns/repo'
    # Compare snapshot bytes directly with the archived pin; enclosing git HEAD is irrelevant.
    checked = 0
    with tarfile.open(archive_path) as tf:
        for member in tf:
            parts = Path(member.name).parts[1:]
            if not member.isfile() or not parts or '..' in parts:
                continue
            rel = Path(*parts)
            if rel.suffix == '.lean' or str(rel) == 'README.md':
                if (repo / rel).read_bytes() != tf.extractfile(member).read():
                    raise ValueError('Snapshot differs from archived pin: ' + str(rel))
                checked += 1
    quote_sources = {'announcement': (folder / 'announcement-excerpt.txt').read_text(),
                     'repository': (repo / 'README.md').read_text()}
    critique_path = root / 'public-sources/critique-v1.html'
    if not critique_path.exists():
        critique_path = Path(sources['documents']['critique-v1.html']['path'])
    critique_data = critique_path.read_bytes()
    if sha(critique_data) != sources['documents']['critique-v1.html']['sha256']:
        raise ValueError('Critique version/hash mismatch')
    text = Text()
    text.feed(critique_data.decode())
    quote_sources['critique'] = ' '.join(text.parts)
    for claim in plan['claims']:
        if normalize(claim['quote']) not in normalize(quote_sources[claim['source_id']]):
            raise ValueError('Frozen quotation not found: ' + claim['id'])
    capture = json.loads((folder / 'announcement-capture.json').read_text())
    if sha((folder / 'announcement-excerpt.txt').read_bytes()) != capture['excerpt_sha256']:
        raise ValueError('Announcement transcription changed')
    paper_path = root / 'public-sources/navier-stokes.pdf'
    if not paper_path.exists():
        paper_path = Path(sources['documents']['navier-stokes.pdf']['path'])
    if sha(paper_path.read_bytes()) != sources['documents']['navier-stokes.pdf']['sha256']:
        raise ValueError('Manuscript version/hash mismatch')
    return {'schema_version': 1, 'plan_sha256': PLAN_SHA256,
            'snapshot_files_compared': checked, 'claim_records': len(plan['claims']),
            'comparison_records': len(assessment['comparisons']),
            'mechanical_checks': 'passed',
            'does_not_verify': ['truth of editorial judgments', 'faithfulness of mathematical readings',
                                'original announcement HTML', 'final theorem correctness']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(verify(args.root), indent=2))
