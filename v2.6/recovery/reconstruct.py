"""Reconstruct the exact standalone v2.6 ZIP from v2.5 and checked-in patch chunks."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, urllib.request, zlib, zipfile

HERE = Path(__file__).resolve().parent
M = json.loads((HERE / 'manifest.json').read_text())
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=Path('Aracaju_Ultimate_Living_Traffic_v2.5.zip'))
    parser.add_argument('--output-dir', type=Path, default=Path('.'))
    parser.add_argument('--download-base', action='store_true', help='Download v2.5 from the official project release if absent.')
    parser.add_argument('--extract-previews', action='store_true')
    args = parser.parse_args()
    base = args.base.resolve()
    outdir = args.output_dir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / M['output_name']
    if not base.exists() and args.download_base:
        base.parent.mkdir(parents=True, exist_ok=True)
        tmp = base.with_name(base.name + '.part')
        print('Downloading v2.5 (1.56 GB)...', flush=True)
        with urllib.request.urlopen(M['base_url'], timeout=120) as r, tmp.open('wb') as f:
            shutil.copyfileobj(r, f, length=4*1024*1024)
        if sha(tmp) != M['base_sha256']:
            raise ValueError('Downloaded v2.5 SHA-256 mismatch; .part retained for inspection.')
        tmp.replace(base)
    if not base.is_file() or sha(base) != M['base_sha256']:
        raise ValueError('Missing or incorrect base ZIP. Use the exact v2.5 GitHub release or --download-base.')
    pieces = []
    for part in M['parts']:
        p = HERE / part['name']
        if p.stat().st_size != part['size'] or sha(p) != part['sha256']:
            raise ValueError(f'Corrupt patch chunk: {p.name}')
        pieces.append(p.read_bytes())
    literal = zlib.decompress(b''.join(pieces))
    if len(literal) != M['patch_raw_size']:
        raise ValueError('Patch length mismatch')
    if outfile.exists():
        if sha(outfile) != M['output_sha256']:
            raise FileExistsError(f'Output already exists with different checksum: {outfile}')
        print('Exact verified archive already exists:', outfile)
    else:
        temp = outdir / (M['output_name'] + '.part')
        print('Reconstructing v2.6...', flush=True)
        with base.open('rb') as f, temp.open('wb') as g:
            for src, start, length in M['recipe']:
                if src == 'patch':
                    g.write(literal[start:start+length])
                elif src == 'base':
                    f.seek(start)
                    while length:
                        data = f.read(min(length, 4*1024*1024))
                        if not data:
                            raise ValueError('Unexpected base ZIP end')
                        g.write(data)
                        length -= len(data)
                else:
                    raise ValueError('Unknown patch source')
        if temp.stat().st_size != M['output_size'] or sha(temp) != M['output_sha256']:
            raise ValueError('Reconstruction SHA-256 mismatch')
        with zipfile.ZipFile(temp) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(f'Corrupt reconstructed ZIP entry: {bad}')
        temp.replace(outfile)
        print('Exact verified standalone archive:', outfile, flush=True)
    if args.extract_previews:
        with zipfile.ZipFile(outfile) as z:
            for filename in ['Aracaju_v2.6_city_network.png','Aracaju_v2.6_icone_street.png']:
                (outdir/filename).write_bytes(z.read('previews/'+filename))
    print('SHA-256:', M['output_sha256'])

if __name__ == '__main__':
    main()
