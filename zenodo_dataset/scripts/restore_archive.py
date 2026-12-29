"""Restore the exact Zenodo ZIP from Git LFS parts, verify SHA-256, optionally extract.
Run: python zenodo_dataset/scripts/restore_archive.py [--extract]
"""
import argparse,hashlib,json,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
 return h.hexdigest()

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--extract',action='store_true');parser.add_argument('--output',type=Path,help='Optional reconstructed ZIP destination');args=parser.parse_args()
 manifest=json.loads((ROOT/'metadata/archive_parts.json').read_text(encoding='utf-8'))
 archive=args.output if args.output is not None else ROOT/'raw/data.zip'
 archive.parent.mkdir(exist_ok=True,parents=True)
 if archive.exists() and archive.stat().st_size==manifest['archive_bytes'] and digest(archive)==manifest['archive_sha256']:
  print('Existing ZIP checksum is correct:',archive)
 else:
  tmp=archive.with_suffix('.zip.partial');whole=hashlib.sha256()
  try:
   with tmp.open('wb') as output:
    for info in manifest['parts']:
     part=ROOT/info['file']
     if not part.exists() or part.stat().st_size!=info['bytes']:
      raise RuntimeError('Archive part missing or still an LFS pointer. Run git lfs pull --include="zenodo_dataset/raw/archive_parts/*"')
     current=hashlib.sha256()
     with part.open('rb') as source:
      for block in iter(lambda:source.read(8*1024*1024),b''):
       current.update(block);whole.update(block);output.write(block)
     if current.hexdigest()!=info['sha256']:raise RuntimeError('Part checksum mismatch: '+info['file'])
   if whole.hexdigest()!=manifest['archive_sha256'] or tmp.stat().st_size!=manifest['archive_bytes']:raise RuntimeError('Reconstructed ZIP checksum/size mismatch')
   tmp.replace(archive)
  except Exception:
   tmp.unlink(missing_ok=True)
   raise
  print('Restored original ZIP and verified SHA-256:',archive)
 if args.extract:
  target=ROOT/'raw/extracted';target.mkdir(exist_ok=True,parents=True)
  with zipfile.ZipFile(archive) as z:
   for member in z.infolist():
    name=PurePosixPath(member.filename)
    if name.is_absolute() or '..' in name.parts or not name.parts or name.parts[0]!='data':raise RuntimeError('Unexpected archive member: '+member.filename)
   z.extractall(target)
  print('Extracted data root:',target/'data')
if __name__=='__main__':main()
