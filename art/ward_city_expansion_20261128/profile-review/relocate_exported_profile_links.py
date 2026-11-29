"""Create a strict portable derivative using an owner's verified export index.

No harness imports, package reads, payload rehashing or historical identity edits.
Only sample frameFile/evidenceFiles/identityEvidenceFiles and availability keys
are relocated. All other original values must survive an exact inverse audit.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--expected-original-sha256', required=True)
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source, index, out = (p.resolve() for p in (args.manifest, args.index, args.out))
    audit_path = out.with_name(out.stem+'-relocation-audit.json')
    if out.exists() or audit_path.exists() or out == source:
        raise ValueError('derivative and audit must be new paths')
    original_bytes, index_bytes = source.read_bytes(), index.read_bytes()
    if digest(original_bytes) != args.expected_original_sha256:
        raise ValueError('original manifest identity differs')
    original, exported = json.loads(original_bytes), json.loads(index_bytes)
    entries = {row['source']: row for row in exported['files']}
    if len(entries) != len(exported['files']):
        raise ValueError('ambiguous duplicate source in export index')
    result = copy.deepcopy(original)
    changes = []
    used = {}

    def relocate(value, location):
        if value not in entries:
            raise ValueError('missing indexed byte-identical export: '+value)
        row = entries[value]
        target = (index.parent/row['exported']).resolve()
        if not target.is_relative_to(index.parent):
            raise ValueError('export path escapes index directory')
        if not target.is_file() or target.stat().st_size != row['bytes']:
            raise ValueError('indexed copy missing or size differs: '+str(target))
        if len(row['sha256']) != 64:
            raise ValueError('invalid indexed SHA256')
        relative = os.path.relpath(target, out.parent)
        changes.append({'location': location, 'before': value, 'after': relative})
        used[value] = dict(row, derivativeLink=relative)
        return relative

    for i, sample in enumerate(result['samples']):
        root = ['samples', i]
        sample['frameFile'] = relocate(sample['frameFile'], root+['frameFile'])
        for key in ('evidenceFiles',):
            if key in sample:
                sample[key] = [relocate(v, root+[key, j]) for j, v in enumerate(sample[key])]
        identity = sample.get('declaredIdentity', {})
        if 'identityEvidenceFiles' in identity:
            key = 'identityEvidenceFiles'
            identity[key] = [relocate(v, root+['declaredIdentity', key, j])
                             for j, v in enumerate(identity[key])]
        if 'evidenceAvailability' in sample:
            old = sample['evidenceAvailability']
            new = {relocate(k, root+['evidenceAvailability', '<key>', k]): v
                   for k, v in old.items()}
            if len(new) != len(old):
                raise ValueError('availability key relocation collision')
            sample['evidenceAvailability'] = new

    # Invert exactly the authorized field changes, then require full equality.
    inverse = copy.deepcopy(result)
    for i, sample in enumerate(inverse['samples']):
        prior = original['samples'][i]
        sample['frameFile'] = prior['frameFile']
        for key in ('evidenceFiles', 'evidenceAvailability'):
            if key in prior:
                sample[key] = copy.deepcopy(prior[key])
        if 'identityEvidenceFiles' in prior.get('declaredIdentity', {}):
            sample['declaredIdentity']['identityEvidenceFiles'] = copy.deepcopy(
                prior['declaredIdentity']['identityEvidenceFiles'])
    if inverse != original:
        raise ValueError('non-link historical data changed')

    provenance = {
        'createdUtc': datetime.now(timezone.utc).isoformat(),
        'originalManifest': os.path.relpath(source, out.parent),
        'originalManifestSha256': digest(original_bytes),
        'exportIndex': os.path.relpath(index, out.parent),
        'exportIndexSha256': digest(index_bytes),
        'indexCopyShaVerification': 'Owner supplied verified-copy index; reviewer checks paths/sizes and trusts indexed SHA, no heavy payload rehash.',
        'onlyAuthorizedLinkFieldsChanged': True,
        'historicalLaunchSettingsClockAndDefinitionsUnchanged': True,
        'plannedPathsAndSourceHashKeysRemainHistorical': True,
        'samples': len(result['samples']),
        'comparisons': len(result.get('comparisons', [])),
        'relocatedFieldOccurrences': len(changes),
        'uniqueIndexedFiles': len(used),
        'generatorSha256': digest(Path(__file__).read_bytes()),
    }
    result['portableDerivative'] = provenance
    encoded = (json.dumps(result, indent=2, allow_nan=False)+'\n').encode()
    audit = dict(provenance, derivativeManifest=out.name,
                 derivativeManifestSha256=digest(encoded),
                 changes=changes, indexedFiles=list(used.values()))
    out.write_bytes(encoded)
    audit_path.write_text(json.dumps(audit, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'manifest': str(out), 'sha256': digest(encoded),
                      'audit': str(audit_path), **{k: provenance[k] for k in
                      ('samples', 'comparisons', 'uniqueIndexedFiles', 'relocatedFieldOccurrences')}}))


if __name__ == '__main__':
    main()
