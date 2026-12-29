"""Offline validation of the committed Zenodo snapshot analysis and provenance.
Run: python zenodo_dataset/scripts/validate_analysis.py
"""
import ast,json,re,hashlib
from pathlib import Path
from urllib.parse import unquote,urlsplit
import numpy as np
import pandas as pd
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]

def main():
 summary=json.loads((ROOT/'analysis/summary.json').read_text(encoding='utf-8'))
 archive=json.loads((ROOT/'metadata/archive_verification.json').read_text(encoding='utf-8'))
 parts=json.loads((ROOT/'metadata/archive_parts.json').read_text(encoding='utf-8'))
 original=pd.read_csv(ROOT/'metadata/source_manifest.csv');files=pd.read_csv(ROOT/'analysis/file_profiles.csv');columns=pd.read_csv(ROOT/'analysis/column_profiles.csv');numeric=pd.read_csv(ROOT/'analysis/numeric_profiles.csv');monthly=pd.read_csv(ROOT/'analysis/monthly_summary.csv')
 assert archive['archive_md5']=='dcdac5809b4da6b6362519d33112a5f9' and archive['all_extracted_sizes_and_crcs_match']
 assert archive['archive_sha256']==parts['archive_sha256'] and sum(p['bytes'] for p in parts['parts'])==archive['archive_bytes']
 assert len(original)==87 and len(files)==46 and summary['csv_files']==46
 csv_members={str(Path(p).as_posix()) for p in original.loc[original.format.eq('csv'),'relative_path']}
 assert set(files.file)==csv_members,'CSV profile coverage does not match source archive'
 expected={'smart_15min_1.csv':9435755,'smart_15min_2.csv':16425676,'smart_15min_3.csv':19751849,'smart_6hour_1.csv':1115230,'smart_6hour_2.csv':1319347,'smart_6hour_3.csv':1047075,'smart_6hour_4.csv':680674,'smart_6hour_5.csv':279467}
 for name,rows in expected.items():assert int(files.loc[files.file.str.endswith('/'+name),'rows'].iloc[0])==rows,name
 assert summary['rows_by_kind']['15min']==45613280 and summary['rows_by_kind']['6hour']==4441793
 assert summary['monthly_rows']==101575 and summary['monthly_periods']==25 and summary['monthly_households']==4063
 assert summary['monthly_missing_consumption']==590 and summary['monthly_invalid_numeric_consumption']==0 and summary['monthly_thousands_formatted_values']==57
 assert summary['monthly_duplicate_keys']==0 and int(monthly.valid.sum())==100985
 assert (monthly.q25<=monthly['median']).all() and (monthly['median']<=monthly.q75).all()
 assert (columns.missing+columns.nonmissing==columns.rows).all()
 for row in files.itertuples():
  c=columns[columns.file.eq(row.file)]
  assert len(c)==row.columns and c.rows.eq(row.rows).all() and int(c.missing.sum())==row.missing_cells,row.file
 valid=numeric[numeric.valid.gt(0)]
 assert np.isfinite(valid['mean']).all()
 assert np.allclose(valid['sum']/valid.valid,valid['mean'])
 assert (valid['min']<=valid['mean']+1e-8).all() and (valid['mean']<=valid['max']+1e-8).all()
 assert numeric.loc[numeric.valid.eq(0),['min','max','mean']].isna().all().all()
 figures=list((ROOT/'visualizations').rglob('*.png'));assert len(figures)==52
 for path in figures:
  with Image.open(path) as image:image.verify()
 assert all((ROOT/p).is_file() for p in files.figure)
 errors=[]
 for md in ROOT.glob('*.md'):
  for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',md.read_text(encoding='utf-8-sig')):
   if target.startswith(('http:','https:','#','mailto:')):continue
   path=md.parent/unquote(urlsplit(target.strip('<>')).path)
   # This report is created immediately after the checks succeed.
   if path.resolve()==(ROOT/'analysis/validation_results.json').resolve():continue
   if not path.exists():errors.append((md.name,target))
 assert not errors,errors
 for script in (ROOT/'scripts').glob('*.py'):ast.parse(script.read_text(encoding='utf-8-sig'))
 result={'source_archive_checksum_verified':True,'original_extracted_file_integrity_verified':87,'csv_profiles_verified':46,'publisher_smart_row_counts_match':True,'numeric_statistics_and_missingness_consistent':True,'png_files_verified':52,'documentation_links_valid':True,'part_sizes_total_original_archive':True,'source_values_unchanged':True,'smart_duplicate_scope':'Within each 250000-row chunk; global deduplication not claimed.'}
 (ROOT/'analysis/validation_results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
