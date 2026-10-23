#!/usr/bin/env python3
"""Reproduce source observations; this does not execute Lean or certify a proof.

Usage: python3 intake/openai-ns/diagnostic/inspect_sources.py --repo PATH --output PATH
The repo must contain the public f9e8bc5 snapshot from the intake pin.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(repo):
    intake = Path(__file__).resolve().parents[1]
    pin = json.loads((intake / 'PIN.json').read_text())
    prior = json.loads((intake / 'RESULTS.json').read_text())
    expected = pin['expected']['statement_file']
    statement = repo / expected['path']
    if sha(statement) != expected['sha256']:
        raise ValueError('Challenge bytes differ from the September pin')
    # These are source locations, not a parser-derived or kernel-derived dependency graph.
    anchors = {
        'inverse-input-order': ('NavierStokes/SmoothFamilyTorusInverse.lean',
                                'SmoothFourierData.xJet (w.length + 5)'),
        'inverse-full-jet-order': ('NavierStokes/SmoothFamilyTorusInverse.lean',
                                   'JetBound f S (n + 5) C'),
        'downstream-six-orders': ('NavierStokes/GaugeAliasDecay.lean',
                                   'FiniteJetBound (m + 6 * p) f'),
        'pressure-theorem': ('NavierStokes/R3/PressureFlux.lean',
                              'theorem exists_uniform_actual_pressure_flux_bound'),
        'pressure-gradient-term': ('NavierStokes/R3/PressureFlux.lean',
                                    '(dissipationRoot (ComparisonCutoffs.cutoff R) (u - v) t / R + 1 / R ^ 2)'),
        'pressure-call': ('NavierStokes/R3/WholeSpaceUniqueness.lean',
                           'PressureFlux.exists_uniform_actual_pressure_flux_bound'),
        'closure-call': ('NavierStokes/R3/WholeSpaceUniqueness.lean',
                          'apply WholeSpaceComparisonClosure.eq_of_pressure_flux_bound'),
        'pressure-envelope': ('NavierStokes/R3/WholeSpaceComparisonClosure.lean',
                                'def pressureEnvelope (R A B : ℝ)'),
        'flux-absorption': ('NavierStokes/R3/ComparisonRateBound.lean',
                             'theorem exists_uniform_rate_bound'),
        'candidate-exclusion': ('NavierStokes/R3/CandidateBreakdown.lean',
                                 '(WholeSpaceUniqueness.candidate_global_agrees_before_one h v)'),
        'final-R3-adapter': ('NavierStokes/ComparatorSolution.lean',
                              'exact ComparatorBridge.navier_stokes_breakdown_R3 nu hnu'),
    }
    observations = {}
    for key, (rel, needle) in anchors.items():
        path = repo / rel
        hits = [i for i, line in enumerate(path.read_text().splitlines(), 1) if needle in line]
        if not hits:
            raise ValueError(f'Missing source anchor: {key}')
        observations[key] = {'path': rel, 'lines': hits, 'sha256': sha(path),
                             'url': f"{pin['repo']}/blob/{pin['commit']}/{rel}#L{hits[0]}"}
    evidence = {}
    for name, record in prior['evidence_cids'].items():
        path = intake / name
        actual = sha(path) if path.is_file() else None
        evidence[name] = {'expected_sha256': record['sha256'], 'actual_sha256': actual,
                          'historical_cid': record['cid'],
                          'observation': 'not_present_locally' if actual is None else
                          'matches' if actual == record['sha256'] else 'MISMATCH'}
    if any(row['observation'] == 'MISMATCH' for row in evidence.values()):
        raise ValueError('Historical evidence file differs from its recorded hash')
    modules = set((intake / 'evidence/checker-modules.txt').read_text().splitlines())
    return {'schema_version': 1, 'kind': 'source_inspection_not_kernel_replay',
            'upstream_commit': pin['commit'],
            'challenge_sha256': sha(statement),
            'historical_results_sha256': sha(intake / 'RESULTS.json'),
            'source_observations': observations,
            'historical_evidence': evidence,
            'historical_replay_module_list_contains': {
                module: module in modules for module in (
                    'NavierStokes.SmoothFamilyTorusInverse', 'NavierStokes.GaugeAliasDecay',
                    'NavierStokes.R3.PressureFlux', 'NavierStokes.R3.WholeSpaceUniqueness')},
            'limits': ['No Lean compilation or independent kernel replay in this inspection.',
                       'Textual calls do not establish the elaborated proof-term dependency graph.',
                       'A challenge hash is not a complete source-tree hash; per-file hashes are recorded.',
                       'Not-present local historical files are not inferred corrupt or nonexistent.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = inspect(args.repo)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print('Source anchors and available historical hashes checked; no kernel replay performed.')


if __name__ == '__main__':
    main()
