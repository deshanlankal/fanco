"""Analyze every Zenodo CSV in bounded chunks and create static profiles/overviews.
Run: python zenodo_dataset/scripts/analyze_dataset.py --data-root "../dataset/data/data"
No meter-counter differencing, interpolation, unit conversion, joins or source rewrites.
"""
import argparse,json,re,math,sys
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'analysis';FIG=ROOT/'visualizations';PROFILE=FIG/'files'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.15,'savefig.dpi':140})
STEP=997

def identifier(name):return name.lower().endswith('_id') or name.lower().startswith('unnamed:')
def coerce_numeric(source, grouped_numbers=False):
 if grouped_numbers:
  text=source.astype('string');grouped=text.str.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',na=False)
  if grouped.any():
   normalized=source.astype('object').copy();normalized.loc[grouped]=text.loc[grouped].str.replace(',','',regex=False)
   return pd.to_numeric(normalized,errors='coerce')
 return pd.to_numeric(source,errors='coerce')

def clean_name(path):return re.sub('[^a-zA-Z0-9]+','_',str(path.with_suffix(''))).strip('_')
def dated(frame):
 frame=frame.copy();frame.index=pd.to_datetime(frame.index)
 return frame.reindex(pd.date_range(frame.index.min(),frame.index.max(),freq='D'))

def date_axis(ax):
 loc=mdates.AutoDateLocator(minticks=3,maxticks=7);ax.xaxis.set_major_locator(loc);ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
def finish(fig,path,note):
 fig.text(.015,.008,note,fontsize=7,color='#45556c',va='bottom',wrap=True);fig.tight_layout(rect=(0,.065,1,.94));fig.savefig(path,facecolor='white');plt.close(fig)

def profile_figure(relative,rows,missing,samples,categories,households,kind):
 columns=list(missing);height=max(6,.23*len(columns)+1)
 fig=plt.figure(figsize=(15,height));gs=fig.add_gridspec(2,3,width_ratios=[1.5,1,1])
 ax=fig.add_subplot(gs[:,0]);labels=[re.sub('_',' ',c) for c in columns]
 ax.barh(range(len(columns)),[missing[c]/rows*100 if rows else 0 for c in columns],color='#2879bb');ax.set_yticks(range(len(columns)),labels,fontsize=6);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('Missing values (%)');ax.set_title('Every column: missingness')
 fields=[c for c in columns if not identifier(c) and c not in ['timestamp','date','time','DATE','TIME','month']]
 if kind=='15min':fields=['avgimportkw(kw)','avgexportkw(kw)','importkwh(kwh)','exportkwh(kwh)']
 if kind=='6hour':fields=['TOTAL_IMPORT (kWh)','TOTAL_EXPORT (kWh)','PHASE_A_VOLTAGE (V)','FREQUENCY (Hz)']
 fields=[c for c in fields if c in samples or c in categories][:4]
 axes=[fig.add_subplot(gs[i//2,1+i%2]) for i in range(4)]
 for ax,field in zip(axes,fields):
  points=np.asarray(samples.get(field,[]),dtype=float);freq=categories.get(field)
  if len(points):
   if len(points)>5000:points=np.random.default_rng(15023048).choice(points,5000,replace=False)
   ax.hist(points,bins=min(35,max(1,len(np.unique(points)))),color='#168579',edgecolor='white',linewidth=.3);ax.set_ylabel('Sample observations');ax.ticklabel_format(axis='x',style='sci',scilimits=(-3,5))
  elif freq:
   top=freq.most_common(6);ax.barh(range(len(top)),[v for k,v in top],color='#168579');ax.set_yticks(range(len(top)),[str(k)[:28] for k,v in top],fontsize=6);ax.invert_yaxis();ax.set_xlabel('Records (full CSV)')
  else:ax.text(.1,.5,'No usable values',transform=ax.transAxes)
  ax.set_title(field.replace('_',' '),fontsize=8,wrap=True)
 for ax in axes[len(fields):]:ax.axis('off')
 fig.suptitle(f'{relative}\n{rows:,} rows | {households:,} distinct household IDs',fontsize=11)
 note='Missingness/statistics use all rows. Smart-meter histograms use every 997th source row; displayed numeric samples are capped at 5,000 with a fixed seed. No value filtering or category-code decoding.'
 finish(fig,PROFILE/(clean_name(relative)+'.png'),note)


def analyze_file(path,base,chunk_size):
 relative=path.relative_to(base);smart='smart_meter' in relative.parts
 kind='15min' if '15min_interval' in relative.parts else '6hour' if '6hour_interval' in relative.parts else 'monthly' if path.name=='monthly_consumption.csv' else 'survey' if 'survey_data' in relative.parts else 'documentation'
 header=pd.read_csv(path,nrows=0).columns.tolist();missing=Counter({c:0 for c in header});stats={};samples=defaultdict(list);categories=defaultdict(Counter);households=set();day_parts=[];hour_parts=[];rows=0;duplicate_rows=0;bad_dates=0;earliest=None;latest=None
 excluded={'household_ID','timestamp','date','time','DATE','TIME','obis','BRANCH','DEPOT','substation_ID','SUB_TYPE','E_BILLING','EXPORT'}
 for chunk in pd.read_csv(path,chunksize=chunk_size,low_memory=False):
  count=len(chunk);sample_mask=(np.arange(rows,rows+count)%STEP==0) if smart else np.ones(count,dtype=bool)
  for c in header:missing[c]+=int(chunk[c].isna().sum())
  if 'household_ID' in chunk:households.update(sys.intern(str(v)) for v in chunk.household_ID.dropna().unique())
  keys=['household_ID','date','time'] if kind=='15min' else ['household_ID','DATE','TIME'] if kind=='6hour' else ['household_ID','month'] if kind=='monthly' else header
  duplicate_rows+=int(chunk.duplicated(keys).sum())
  numeric={}
  for c in header:
   if identifier(c) or c in ['timestamp','date','time','DATE','TIME','month']:continue
   source=chunk[c];values=coerce_numeric(source,kind=='monthly' and c=='consumption')
   is_numeric=(smart and c not in excluded) or (not smart and not pd.api.types.is_bool_dtype(source) and values.notna().sum()>0 and values.notna().sum()>=.95*source.notna().sum())
   if is_numeric:
    numeric[c]=values
    valid=values.dropna();state=stats.setdefault(c,{'valid':0,'sum':0.,'min':float('inf'),'max':float('-inf'),'negative':0,'zero':0,'invalid_numeric':0})
    state['valid']+=len(valid);state['sum']+=float(valid.sum());state['negative']+=int((valid<0).sum());state['zero']+=int((valid==0).sum());state['invalid_numeric']+=int((source.notna()&values.isna()).sum())
    if len(valid):state['min']=min(state['min'],float(valid.min()));state['max']=max(state['max'],float(valid.max()))
    samples[c].extend(values.iloc[np.flatnonzero(sample_mask)].dropna().tolist())
   elif not smart or c in ['BRANCH','DEPOT','SUB_TYPE','E_BILLING','EXPORT','obis']:
    if not identifier(c):categories[c].update(source.dropna().astype(str).value_counts().to_dict())
  if smart:
   dc,tc=('date','time') if kind=='15min' else ('DATE','TIME')
   dates=pd.to_datetime(chunk[dc],format='%Y-%m-%d',errors='coerce');bad_dates+=int(dates.isna().sum())
   if dates.notna().any():
    mn,mx=dates.min(),dates.max();earliest=mn if earliest is None else min(earliest,mn);latest=mx if latest is None else max(latest,mx)
   daily_frame=pd.DataFrame(numeric);daily_frame['_date']=dates
   grouped=daily_frame.groupby('_date')[list(numeric)].agg(['sum','count'])
   for date,row in grouped.iterrows():
    for field in numeric:day_parts.append({'date':date.date().isoformat(),'field':field,'sum':row[(field,'sum')],'count':int(row[(field,'count')])})
   for date,n in dates.value_counts().items():day_parts.append({'date':date.date().isoformat(),'field':'__rows__','sum':int(n),'count':int(n)})
   if kind=='15min':
    hour=pd.to_numeric(chunk[tc].astype('string').str.slice(0,2),errors='coerce')
    for field in ['avgimportkw(kw)','avgexportkw(kw)']:
     grouped=pd.DataFrame({'hour':hour,'value':numeric[field]}).groupby('hour').value.agg(['sum','count'])
     for h,row in grouped.iterrows():hour_parts.append({'hour':int(h),'field':field,'sum':float(row['sum']),'count':int(row['count'])})
  rows+=count
  if smart and rows%(chunk_size*10)==0:print(relative.as_posix(),f'{rows:,} rows scanned',flush=True)
 if len(day_parts):
  day=pd.DataFrame(day_parts).groupby(['date','field'],as_index=False)[['sum','count']].sum();day['mean']=day['sum'].div(day['count'].where(day['count']>0));day['file']=relative.as_posix();day['kind']=kind
 else:day=pd.DataFrame()
 if len(hour_parts):
  hour=pd.DataFrame(hour_parts).groupby(['hour','field'],as_index=False)[['sum','count']].sum();hour['file']=relative.as_posix()
 else:hour=pd.DataFrame()
 numeric_rows=[]
 for field,state in stats.items():
  if not state['valid']:state['min']=None;state['max']=None
  numeric_rows.append({'file':relative.as_posix(),'field':field,**state,'mean':state['sum']/state['valid'] if state['valid'] else None})
 profile_figure(relative,rows,missing,samples,categories,len(households),kind)
 result={'file':relative.as_posix(),'kind':kind,'rows':rows,'columns':len(header),'households':len(households),'first_date':earliest.date().isoformat() if earliest is not None else '', 'last_date':latest.date().isoformat() if latest is not None else '', 'missing_cells':sum(missing.values()),'missing_percent':100*sum(missing.values())/(rows*len(header)) if rows else 0,'duplicate_rows_or_keys_within_chunks':duplicate_rows,'invalid_dates':bad_dates,'figure':'visualizations/files/'+clean_name(relative)+'.png'}
 cols=[{'file':relative.as_posix(),'column':c,'rows':rows,'missing':missing[c],'nonmissing':rows-missing[c],'missing_percent':missing[c]/rows*100 if rows else 0} for c in header]
 print('COMPLETE',relative.as_posix(),f'{rows:,} rows; {len(households):,} household IDs',flush=True)
 return result,cols,numeric_rows,day,hour,households


def overview(base,files,daily,hourly,cohorts):
 monthly=pd.read_csv(base/'consumption_data/non_smart_meter/monthly_consumption.csv');monthly['_month']=pd.to_datetime(monthly.month,format='%Y-%m-%d',errors='coerce');monthly_source=monthly.consumption.copy();monthly['consumption']=coerce_numeric(monthly_source,True)
 mg=monthly.groupby('_month').agg(rows=('household_ID','size'),households=('household_ID','nunique'),valid=('consumption','count'),mean=('consumption','mean'),median=('consumption','median'),q25=('consumption',lambda x:x.quantile(.25)),q75=('consumption',lambda x:x.quantile(.75)),reported_sum=('consumption','sum'))
 mg.to_csv(OUT/'monthly_summary.csv',index_label='month')
 fig,axes=plt.subplots(2,1,figsize=(12,6),sharex=True);axes[0].plot(mg.index,mg['median'],label='Median',color='#2879bb');axes[0].fill_between(mg.index,mg.q25,mg.q75,alpha=.2,label='Middle 50%');axes[0].legend();axes[0].set_ylabel('Consumption (source units)');axes[1].bar(mg.index,mg.households,width=20,color='#168579');axes[1].set_ylabel('Households');date_axis(axes[1]);fig.suptitle('Monthly household consumption and coverage');finish(fig,FIG/'01_monthly_consumption.png','All monthly rows used. Source describes energy units inconsistently as KW; no conversion to MW/kW/kWh is assumed. Quartiles describe reporting households, not national demand.')
 fig,axes=plt.subplots(3,1,figsize=(12,8));axes[0].bar(mg.index,mg.rows,width=20,color='#2879bb');axes[0].set_title('Monthly consumption table');axes[0].set_ylabel('Rows')
 for ax,kind in zip(axes[1:],['15min','6hour']):
  sub=daily[(daily.kind==kind)&(daily.field=='__rows__')].groupby('date')['sum'].sum();ax.plot(pd.to_datetime(sub.index),sub.values,color='#168579');ax.set_title(kind+' source files');ax.set_ylabel('Rows/day')
 for ax in axes:date_axis(ax)
 fig.suptitle('Observed consumption-data coverage');finish(fig,FIG/'02_coverage.png','All source rows are counted. The three panels use their own time ranges. A missing reading is not zero consumption; cumulative registers are not summed here.')
 fig,axes=plt.subplots(3,1,figsize=(12,9));
 for field,color in [('avgimportkw(kw)','#2879bb'),('avgexportkw(kw)','#cc7c32')]:
  sub=daily[(daily.kind=='15min')&(daily.field==field)].groupby('date')[['sum','count']].sum();sub=dated(sub);axes[0].plot(pd.to_datetime(sub.index),sub['sum']/sub['count'],label=field,color=color)
  h=hourly[hourly.field==field].groupby('hour')[['sum','count']].sum();axes[1].plot(h.index,h['sum']/h['count'],label=field,color=color)
 source_counts=daily[(daily.kind=='15min')&(daily.field=='__rows__')].groupby('date')['sum'].sum()
 axes[2].plot(pd.to_datetime(source_counts.index),source_counts.values,color='#6d597a');axes[2].set_yscale('log');axes[2].set_ylabel('Source rows/day (log scale)');date_axis(axes[2])
 axes[0].set_ylabel('Mean source power (kW)');axes[1].set(xlabel='Source-clock hour',ylabel='Mean source power (kW)');axes[0].legend();axes[1].legend();date_axis(axes[0]);fig.suptitle('15-minute meters: reported power and changing coverage');finish(fig,FIG/'03_smart_power.png','Means use all non-null readings; negative exports and sparse days are retained. Coverage can fall to very few readings, so spikes are not national peaks. Source timezone is not declared; date/time columns are used instead of rounded epoch timestamps. Not national demand.')
 fig,axes=plt.subplots(3,1,figsize=(12,8),sharex=True)
 for ax,fields,label in zip(axes,[['TOTAL_IMPORT (kWh)','TOTAL_EXPORT (kWh)'],['PHASE_A_VOLTAGE (V)'],['FREQUENCY (Hz)']],['Mean cumulative register (kWh)','Mean voltage (V)','Mean frequency (Hz)']):
  for field in fields:
   sub=daily[(daily.kind=='6hour')&(daily.field==field)].groupby('date')[['sum','count']].sum();sub=dated(sub);ax.plot(pd.to_datetime(sub.index),sub['sum']/sub['count'],label=field,linewidth=1)
  ax.set_ylabel(label);ax.legend(fontsize=8)
 date_axis(axes[-1]);fig.suptitle('6-hour source meters: cumulative registers and electrical measurements');finish(fig,FIG/'04_six_hour_measurements.png','Cumulative register levels are shown as levels, not as interval consumption. Changes may reflect resets, reporting gaps or cohort changes. No counter differencing or imputation was performed.')
 dates=pd.read_csv(base/'survey_data/survey_dates.csv');wave_rows=[]
 for wave,filename in [(1,'wave_1/w1_household_information_and_history.csv'),(2,'wave_2/w2_household_information.csv'),(3,'wave_3/w3_household_information.csv')]:
  d=pd.read_csv(base/'survey_data'/filename);t=pd.to_datetime(dates['wave'+str(wave)],format='%m/%d/%Y',errors='coerce');wave_rows.append({'wave':wave,'household_table_rows':len(d),'distinct_households':d.household_ID.nunique(),'dated_households':int(t.notna().sum()),'first_survey_date':t.min().date().isoformat() if t.notna().any() else '', 'last_survey_date':t.max().date().isoformat() if t.notna().any() else ''})
 ws=pd.DataFrame(wave_rows);ws.to_csv(OUT/'survey_wave_summary.csv',index=False)
 fig,axes=plt.subplots(1,2,figsize=(12,5));axes[0].bar(ws.wave.astype(str),ws.distinct_households,color='#2879bb');axes[0].set(xlabel='Survey wave',ylabel='Distinct household IDs',title='Household-information tables')
 survey=files[files.kind=='survey'].copy();survey['wave']=survey.file.str.extract(r'wave_(\d)')[0].fillna('dates');rosters=survey.groupby('wave').rows.sum();axes[1].bar(rosters.index,rosters.values,color='#168579');axes[1].set_title('Rows across survey tables, by wave');axes[1].set_xlabel('Survey wave / survey-dates table');axes[1].set_ylabel('Source rows (not unique households)');fig.suptitle('Survey coverage: households, members and appliance rosters are different units');finish(fig,FIG/'05_survey_coverage.png','Roster rows are not household counts. Wave differences show represented data, not a proven cause of attrition. Survey date strings use explicit month/day/year parsing. No household-level inference is made.')
 fig,ax=plt.subplots(figsize=(13,11));ordered=files.sort_values('missing_percent');ax.barh(range(len(ordered)),ordered.missing_percent,color='#2879bb');ax.set_yticks(range(len(ordered)),[Path(f).stem for f in ordered.file],fontsize=6);ax.set(xlim=(0,100),xlabel='Missing cells (%)',title='Missingness across every CSV (all rows and columns)');finish(fig,FIG/'06_missingness.png','Missingness includes structurally inapplicable survey questions and phase-specific meter fields. It is not automatically a data-error rate. No missing values were zero-filled.')
 link=[]
 names=list(cohorts)
 for a in names:
  for b in names:link.append({'left_group':a,'right_group':b,'shared_household_ids':len(cohorts[a]&cohorts[b])})
 if link:pd.DataFrame(link).to_csv(OUT/'household_overlap_counts.csv',index=False)
 return {'monthly_rows':len(monthly),'monthly_households':monthly.household_ID.nunique(),'monthly_periods':monthly.month.nunique(),'monthly_first':monthly.month.min(),'monthly_last':monthly.month.max(),'monthly_duplicate_keys':int(monthly.duplicated(['household_ID','month']).sum()),'monthly_missing_consumption':int(monthly_source.isna().sum()),'monthly_thousands_formatted_values':int(monthly_source.astype('string').str.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',na=False).sum()),'monthly_invalid_numeric_consumption':int((monthly_source.notna()&monthly.consumption.isna()).sum()),'monthly_negative_values':int((monthly.consumption<0).sum()),'survey_waves':wave_rows}


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-root',type=Path,default=ROOT/'raw/extracted/data');p.add_argument('--chunk-size',type=int,default=250000);args=p.parse_args();base=args.data_root.resolve()
 assert (base/'consumption_data').is_dir() and (base/'survey_data').is_dir(),'Pass the folder containing consumption_data and survey_data'
 for folder in (OUT,FIG,PROFILE):folder.mkdir(exist_ok=True,parents=True)
 files=[];columns=[];numbers=[];days=[];hours=[];cohorts=defaultdict(set)
 for path in sorted(base.rglob('*.csv')):
  row,cols,nums,day,hour,ids=analyze_file(path,base,args.chunk_size);files.append(row);columns.extend(cols);numbers.extend(nums)
  if len(day):days.append(day)
  if len(hour):hours.append(hour)
  if row['kind'] in ['15min','6hour','monthly']:cohorts[row['kind']].update(ids)
  if 'household_information' in path.name:cohorts[path.parent.name].update(ids)
 frame=pd.DataFrame(files);column=pd.DataFrame(columns);numeric=pd.DataFrame(numbers);daily=pd.concat(days,ignore_index=True);hourly=pd.concat(hours,ignore_index=True)
 for name,table in [('file_profiles',frame),('column_profiles',column),('numeric_profiles',numeric),('daily_meter_summary',daily),('hourly_power_summary',hourly)]:table.to_csv(OUT/(name+'.csv'),index=False)
 coverage=daily[daily.field.eq('__rows__')][['file','kind','date','count']].rename(columns={'count':'source_rows'})
 coverage['under_100_source_rows']=coverage.source_rows.lt(100)
 coverage.to_csv(OUT/'daily_coverage_flags.csv',index=False)
 summary=overview(base,frame,daily,hourly,cohorts)
 summary.update({'csv_files':len(frame),'rows_by_kind':frame.groupby('kind').rows.sum().to_dict(),'households_by_kind':{k:len(v) for k,v in cohorts.items()},'source_root_convention':'folder containing consumption_data and survey_data','chunk_size':args.chunk_size,'smart_distribution_sampling':'every 997th source row; plots cap at 5000 values using seed 15023048','overview_figures':6,'file_profile_figures':len(frame),'smart_duplicate_check_scope':'within each 250000-row chunk only; not a global uniqueness guarantee','invalid_dates':int(frame.invalid_dates.sum())})
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2,default=int),encoding='utf-8')
 assert (column.missing+column.nonmissing==column.rows).all()
 assert sum(frame.rows)==sum(summary['rows_by_kind'].values())
 assert ((numeric['min']<=numeric['mean']+1e-8)|(numeric['valid']==0)).all() and ((numeric['mean']<=numeric['max']+1e-8)|(numeric['valid']==0)).all()
 assert all((ROOT/row['figure']).is_file() for row in files)
 lines=['# All CSV visualizations','','Every source CSV was fully scanned in chunks. Each profile includes every column\'s exact missingness and selected distributions. Numeric samples are explicitly labeled; full-row numeric statistics and counts are exported in analysis/. No charts convert cumulative meter registers into interval consumption.','','| CSV | Rows | Household IDs | Figure |','|---|---:|---:|---|']
 for row in files:lines.append(f"| `{row['file']}` | {row['rows']:,} | {row['households']:,} | [View]({row['figure']}) |")
 (ROOT/'VISUALIZATION_INDEX.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print(json.dumps(summary,indent=2,default=int));print('Full-scan counts, missingness identities, numeric ranges and every CSV figure validated.')
if __name__=='__main__':main()
