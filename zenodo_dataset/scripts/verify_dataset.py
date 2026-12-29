"""Verify the user-provided Zenodo archive and its extracted files without extraction.
Run: python zenodo_dataset/scripts/verify_dataset.py --dataset-dir "C:/.../dataset"
"""
import argparse,hashlib,json,zipfile,zlib
from pathlib import Path,PurePosixPath
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset-dir',type=Path,required=True);args=p.parse_args()
 archive=args.dataset_dir/'data.zip';extracted=args.dataset_dir/'data'/'data'
 record=json.loads((ROOT/'metadata/zenodo_record_15023048.json').read_text(encoding='utf-8'))
 entry=next(f for f in record['files'] if f['key']=='data.zip')
 hashes={k:hashlib.new(k) for k in ['md5','sha256']}
 with archive.open('rb') as f:
  for block in iter(lambda:f.read(8*1024*1024),b''):
   for h in hashes.values():h.update(block)
 assert archive.stat().st_size==entry['size'],'Archive size mismatch'
 assert 'md5:'+hashes['md5'].hexdigest()==entry['checksum'],'Published archive checksum mismatch'
 print('Original archive matches published size and MD5.',flush=True)
 rows=[]
 with zipfile.ZipFile(archive) as z:
  for i,member in enumerate(x for x in z.infolist() if not x.is_dir()):
   relative=PurePosixPath(member.filename).relative_to('data');path=extracted.joinpath(*relative.parts)
   assert path.is_file() and path.stat().st_size==member.file_size,str(path)
   crc=0;sha=hashlib.sha256()
   with path.open('rb') as f:
    for block in iter(lambda:f.read(8*1024*1024),b''):
     crc=zlib.crc32(block,crc);sha.update(block)
   assert crc==member.CRC,'Extracted file CRC mismatch: '+str(relative)
   rows.append({'archive_member':member.filename,'relative_path':str(relative),'bytes':member.file_size,'sha256':sha.hexdigest(),'zip_crc32':f'{member.CRC:08x}','format':path.suffix.lower().lstrip('.')})
   if (i+1)%10==0:print('Verified extracted files:',i+1,flush=True)
 manifest=pd.DataFrame(rows);manifest.to_csv(ROOT/'metadata/source_manifest.csv',index=False)
 result={'archive_name':'data.zip','archive_bytes':archive.stat().st_size,'published_checksum':entry['checksum'],'archive_md5':hashes['md5'].hexdigest(),'archive_sha256':hashes['sha256'].hexdigest(),'extracted_files':len(rows),'extracted_bytes':int(manifest.bytes.sum()),'all_extracted_sizes_and_crcs_match':True,'source':'https://zenodo.org/records/15023048','license':record['metadata'].get('license')}
 (ROOT/'metadata/archive_verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
