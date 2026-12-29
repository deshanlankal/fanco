"""Create Git LFS archive parts while retaining the original verified ZIP intact."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,default=ROOT/'raw/data.zip');args=p.parse_args()
verification=json.loads((ROOT/'metadata/archive_verification.json').read_text(encoding='utf-8'))
folder=ROOT/'raw/archive_parts';folder.mkdir(exist_ok=True,parents=True)
parts=[];whole=hashlib.sha256()
with args.archive.open('rb') as source:
 index=0
 while True:
  block=source.read((128 if index<3 else 32)*1024*1024)
  if not block:break
  index+=1;name=f'data.zip.{index:03d}.part';(folder/name).write_bytes(block);whole.update(block)
  parts.append({'file':'raw/archive_parts/'+name,'bytes':len(block),'sha256':hashlib.sha256(block).hexdigest()})
assert whole.hexdigest()==verification['archive_sha256']
assert sum(p['bytes'] for p in parts)==verification['archive_bytes']
(ROOT/'metadata/archive_parts.json').write_text(json.dumps({'archive':'data.zip','archive_bytes':verification['archive_bytes'],'archive_sha256':whole.hexdigest(),'initial_part_bytes':128*1024*1024,'remaining_part_bytes':32*1024*1024,'parts':parts},indent=2),encoding='utf-8')
print('Prepared',len(parts),'verified parts; original archive unchanged.')
