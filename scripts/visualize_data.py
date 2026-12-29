"""Export the committed Excel snapshot and generate static, reproducible figures.
Run from any directory: python scripts/visualize_data.py
No network calls, interpolation, fabricated records, or changes to the source workbook.
"""
from pathlib import Path
from collections import defaultdict
import hashlib
import json
import math
import re
from urllib.parse import quote
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
FIG = ROOT / 'visualizations'
API_FIG = FIG / 'api'
POWER = ['total_generation_mw', 'hydro_mw', 'coal_mw', 'thermal_mw', 'solar_mw', 'wind_mw']
ENERGY = ['total_generation_mwh', 'generation_excluding_estimates_mwh', 'hydro_mwh', 'coal_mwh', 'thermal_mwh', 'solar_mwh', 'wind_mwh']
COLORS = ['#243b53', '#2879bb', '#6d597a', '#cc7c32', '#d3a800', '#168579']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.alpha': .18, 'savefig.dpi': 160})


def save(fig, name, caption):
    fig.text(.02, .012, caption, fontsize=8, color='#45556c', va='bottom', wrap=True)
    fig.tight_layout(rect=(0, .065, 1, .96))
    fig.savefig(FIG / name, facecolor='white')
    plt.close(fig)


def date_axis(ax):
    locator = mdates.AutoDateLocator(minticks=3, maxticks=7)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))


def daily_series(frame, field):
    values = frame.groupby('reporting_date')[field].mean()
    # Reindexing inserts NaN gaps; it never fills values or adds dataset records.
    return values.reindex(pd.date_range(values.index.min(), values.index.max(), freq='D'))


def local_time(value):
    t = pd.Timestamp(value)
    return t.tz_localize('Asia/Colombo') if t.tzinfo is None else t.tz_convert('Asia/Colombo')


def export_sources(sources, df):
    rows = []
    for path in sorted((ROOT / 'source_files').iterdir()):
        if not path.is_file():
            continue
        found = sources[sources.source_file.eq(path.name)]
        if len(found):
            item = found.iloc[0]
            url, status = item.source_url, item.status
        else:
            # The single metadata snapshot was fetched by the collector at this URL.
            url = df.metadata_source_url.dropna().iloc[0] if path.name == 'power-plants.json' else ''
            status = 'Metadata snapshot' if url else 'Unmapped source'
        subset = df[df.source_file.eq(path.name)]
        rows.append({'file': 'source_files/' + path.name, 'format': path.suffix[1:],
                     'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                     'source_url': url, 'extraction_status': status, 'dataset_records': len(subset),
                     'first_reporting_date': subset.reporting_date.min().date().isoformat() if len(subset) else '',
                     'last_reporting_date': subset.reporting_date.max().date().isoformat() if len(subset) else ''})
    manifest = pd.DataFrame(rows)
    manifest.to_csv(DATA / 'source_manifest.csv', index=False)
    lines = ['# Source file catalogue', '', 'Every downloaded file is listed below. Hashes, byte sizes, extraction status and exact dataset row counts are in [source_manifest.csv](../data/source_manifest.csv). Files without extracted records remain available for inspection.', '', '| File | Format | Extracted rows | Source |', '|---|---|---:|---|']
    for row in rows:
        name = Path(row['file']).name
        lines.append(f"| [{name}](../{quote(row['file'])}) | {row['format']} | {row['dataset_records']:,} | [Original URL]({row['source_url']}) |")
    (ROOT / 'docs/source_catalogue.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return manifest


def core_figures(df, manifest):
    fig, axes = plt.subplots(3, 1, figsize=(13, 8))
    for ax, kind in zip(axes, ['report_dispatch', 'daily_report', 'portal_dispatch']):
        sub = df[df.record_type.eq(kind)]
        counts = sub.groupby('reporting_date').size()
        counts = counts.reindex(pd.date_range(counts.index.min(), counts.index.max()), fill_value=0)
        ax.bar(counts.index, counts, width=.85, color='#2879bb')
        ax.set_title(kind.replace('_', ' ').title(), loc='left')
        ax.set_ylabel('Records/day')
        date_axis(ax)
    fig.suptitle('Collection coverage: historical reports and the separate portal sample', fontsize=15)
    save(fig, '01_coverage.png', 'Separate panels use their own date ranges. Missing days are zero counts, not zero electricity generation. Reporting date identifies the source day.')

    hist = df[df.record_type.eq('report_dispatch')]
    fig, axes = plt.subplots(3, 2, figsize=(13, 9))
    for ax, col, color in zip(axes.flat, POWER, COLORS):
        series = daily_series(hist, col)
        ax.plot(series.index, series, color=color, linewidth=1.15)
        ax.set_title(col.replace('_mw', '').replace('_', ' ').title(), loc='left')
        ax.set_ylabel('Daily mean MW')
        date_axis(ax)
    fig.suptitle('Historical 15-minute dispatch: mean of available observations by source day', fontsize=14)
    save(fig, '02_historical_power.png', 'Available interval observations only; no interpolation. Thermal means oil and excludes coal. These values are power, not daily energy or independently measured demand.')

    daily = df[df.record_type.eq('daily_report')]
    fig, axes = plt.subplots(4, 2, figsize=(13, 12))
    for ax, col in zip(axes.flat, ENERGY):
        series = daily_series(daily, col)
        ax.plot(series.index, series, linewidth=1.05, color='#168579')
        ax.set_title(col.replace('_mwh', '').replace('_', ' ').title(), loc='left')
        ax.set_ylabel('MWh/day')
        date_axis(ax)
    axes.flat[-1].axis('off')
    axes.flat[-1].text(0, .8, 'Series are shown independently.\nHydro energy: CEB only.\nSolar energy: bulk solar only.\nMissing values remain gaps.\nFuel series do not form a complete national mix.', va='top', fontsize=11)
    fig.suptitle('Daily report energy: totals and available fuel categories', fontsize=15)
    save(fig, '03_daily_energy.png', 'Including-estimates and excluding-estimates totals have different coverage. Hydro/solar subsets and missing fuels must not be added to infer an exact total.')

    fig, ax = plt.subplots(figsize=(13, 4))
    series = daily_series(daily, 'peak_demand_mw')
    ax.plot(series.index, series, linewidth=1.1, color='#9c3e58')
    ax.set(title='Reported daily peak demand', ylabel='Peak demand (MW)')
    date_axis(ax)
    save(fig, '04_peak_demand.png', 'Larger of the reported night/day maxima. Exact peak times are unavailable. Source excludes non-telemetered contributions; generation is not substituted for demand.')

    portal = df[df.record_type.eq('portal_dispatch')].copy()
    portal['local_time'] = portal.measurement_timestamp.map(local_time)
    portal = portal.sort_values('local_time')
    # This grid displays missing intervals as gaps; it is not written to the dataset.
    grid = pd.date_range(portal.local_time.min(), portal.local_time.max(), freq='15min')
    indexed = portal.set_index('local_time').reindex(grid)
    fig, axes = plt.subplots(3, 1, figsize=(13, 9), sharex=True)
    axes[0].plot(indexed.index, indexed.total_generation_mw, color=COLORS[0], linewidth=1)
    future = portal[portal.timestamp_after_collection.eq(True)]
    if len(future):
        axes[0].axvspan(future.local_time.min(), future.local_time.max()+pd.Timedelta(minutes=15), color='#bf2d30', alpha=.15, label='Timestamps after collection')
    axes[0].legend(loc='upper left', fontsize=8)
    axes[0].set(title='Sum of reported plant dispatch (blank when required plant values are missing)', ylabel='MW')
    for col, color in zip(POWER[1:], COLORS[1:]):
        axes[1].plot(indexed.index, indexed[col], label=col.replace('_mw', ''), linewidth=.9, color=color)
    axes[1].legend(ncols=5, fontsize=8)
    axes[1].set_ylabel('MW by fuel')
    axes[2].plot(indexed.index, indexed.reported_plant_count, color='#6d597a')
    axes[2].set_ylabel('Reported plants')
    date_axis(axes[2])
    fig.suptitle('Portal dispatch snapshot - Sri Lanka local time (UTC+05:30)', fontsize=15)
    save(fig, '05_portal_dispatch.png', 'This is a stored November 2026 snapshot, not a live feed. Missing values are gaps, not zero. Some timestamps exceeded the original collection clock; these are flagged, not verified real-time observations.')

    metrics = POWER + ['total_demand_mw', 'peak_demand_mw'] + ENERGY
    kinds = ['report_dispatch', 'daily_report', 'portal_dispatch']
    availability = np.array([[df.loc[df.record_type.eq(kind), field].notna().mean()*100 for field in metrics] for kind in kinds])
    fig, ax = plt.subplots(figsize=(15, 5))
    image = ax.imshow(availability, cmap='Blues', vmin=0, vmax=100, aspect='auto')
    ax.set_xticks(range(len(metrics)), metrics, rotation=55, ha='right')
    ax.set_yticks(range(3), kinds)
    for row in range(3):
        for col in range(len(metrics)):
            ax.text(col, row, f'{availability[row,col]:.0f}%', ha='center', va='center', color='white' if availability[row,col]>55 else '#243b53', fontsize=8)
    fig.colorbar(image, ax=ax, label='Records with a value (%)')
    ax.set_title('Which measurements are actually present in each record type?')
    save(fig, '06_measurement_availability.png', 'Percent of rows with a recorded value. Zero percent can mean not applicable or not reported. Total actual demand is entirely missing and is never inferred from generation.')

    summary = manifest.groupby('format').agg(files=('file', 'size'), bytes=('bytes', 'sum'))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    summary.files.plot.bar(ax=axes[0], color='#2879bb', rot=0)
    (summary.bytes/1e6).plot.bar(ax=axes[1], color='#168579', rot=0)
    axes[0].set(title='Downloaded source inventory', ylabel='Files', xlabel='Format')
    axes[1].set(title='Original source sizes', ylabel='MB (decimal)', xlabel='Format')
    save(fig, '07_source_inventory.png', 'Every raw file has an original URL and SHA-256 in data/source_manifest.csv. Unparsed reports remain in source_files/; they do not contribute invented dataset rows.')


def api_figures():
    spec = json.loads((ROOT/'api_docs/openapi.json').read_text(encoding='utf-8'))
    report = json.loads((ROOT/'api_docs/test_results.json').read_text(encoding='utf-8'))
    lines = ['# API snapshot visualizations', '', 'Every successful stored verification response has its own figure below, covering all documented endpoints and tested aggregation/window variants. These are stored test snapshots, not live API calls. Histograms show distributions of recorded scalar values by field; arrays and nested groups retain their path. Identifier/sort fields and booleans are omitted. No response windows or aggregation modes are pooled. Empty/null-only data is explicitly labeled. Invalid-input probes are error-handling evidence rather than electricity observations.', '', '| Endpoint / case | Tested query | Visualization |', '|---|---|---|']
    summaries = []
    for case in report['results']:
        if case['result']!='passed':
            continue
        path = case['path']
        body = json.loads((ROOT/'api_docs'/case['response_file']).read_text(encoding='utf-8'))
        values = defaultdict(list)
        def walk(value, name=''):
            if isinstance(value, dict):
                for key, item in value.items():
                    if re.search(r'(?:id|sort_?order)$', key, re.I) or key.lower()=='status':
                        continue
                    walk(item, name+'.'+key if name else key)
            elif isinstance(value, list):
                for item in value:
                    walk(item, name+'[]')
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                values[name].append(float(value))
        walk(body.get('data'), 'data')
        name = re.sub('[^a-zA-Z0-9]+', '_', path).strip('_')+'_'+Path(case['response_file']).stem+'.png'
        n = len(values)
        if n:
            cols = min(3, n)
            rows = math.ceil(n/cols)
            fig, axes = plt.subplots(rows, cols, figsize=(5*cols, 3.4*rows), squeeze=False)
            for ax, (field, points) in zip(axes.flat, sorted(values.items())):
                ax.hist(points, bins=min(28, max(1, len(set(points)))), color='#2879bb', edgecolor='white', linewidth=.3)
                ax.set_title(field.replace('data.', '').replace('data[]', '').strip('.'), fontsize=9, wrap=True)
                ax.set_ylabel('Observations')
                ax.ticklabel_format(axis='x', style='sci', scilimits=(-4, 6))
            for ax in list(axes.flat)[n:]:ax.axis('off')
        else:
            fig, ax = plt.subplots(figsize=(10, 3.4))
            ax.axis('off')
            data = body.get('data')
            message = 'The returned data array is empty.' if data==[] else 'No non-null numeric measurements were present.'
            ax.text(.03, .7, message+'\nThere are no measured values to plot.\nMissing values have not been replaced by zero.', fontsize=13, va='top')
        fig.suptitle(path+' ('+case['kind']+')', fontsize=11)
        fig.text(.02, .015, 'Stored primary API response; fields retain upstream names/units. Query: '+json.dumps(case['params'], sort_keys=True), fontsize=7, wrap=True)
        fig.tight_layout(rect=(0, .1, 1, .91))
        fig.savefig(API_FIG/name, facecolor='white')
        plt.close(fig)
        lines.append(f"| `{path}` / {case['kind']} | `{json.dumps(case['params'],sort_keys=True)}` | [View figure](../visualizations/api/{name}) |")
        summaries.append({'endpoint':path,'response_file':'api_docs/'+case['response_file'].replace('\\','/'),'figure':'visualizations/api/'+name,'numeric_fields':n,'numeric_values':sum(map(len,values.values()))})
    (ROOT/'docs/api_visualizations.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    pd.DataFrame(summaries).to_csv(DATA/'api_visualization_index.csv', index=False)
    return summaries


def main():
    for folder in (DATA, FIG, API_FIG):folder.mkdir(exist_ok=True, parents=True)
    workbook = pd.read_excel(ROOT/'sri_lanka_electricity_data.xlsx', sheet_name=None)
    original = workbook['electricity_data']
    assert not original.duplicated(['source_url','record_type','measurement_timestamp']).any(), 'Duplicate source observations'
    assert original.source_url.notna().all() and original.measurement_timestamp.notna().all()
    assert original.total_demand_mw.isna().all(), 'Review demand handling if source coverage changes'
    original.to_csv(DATA/'electricity_data.csv', index=False, date_format='%Y-%m-%d')
    workbook['sources'].to_csv(DATA/'collection_sources.csv', index=False)
    df = original.copy()
    df['reporting_date'] = pd.to_datetime(df.reporting_date)
    manifest = export_sources(workbook['sources'], df)
    core_figures(df, manifest)
    api = api_figures()
    counts = original.record_type.value_counts().to_dict()
    summary = {'records':len(original),'record_types':counts,'measurement_nonmissing':original[[c for c in original if c.endswith(('_mw','_mwh'))]].count().to_dict(),
               'source_files':len(manifest),'source_bytes':int(manifest.bytes.sum()),'source_formats':manifest.format.value_counts().to_dict(),
               'future_timestamp_flags':int(original.timestamp_after_collection.sum()),'collected_at':sorted(original.collected_at.dropna().unique().tolist()),
               'date_ranges':{kind:{'first':part.reporting_date.min().date().isoformat(),'last':part.reporting_date.max().date().isoformat()} for kind,part in df.groupby('record_type')},
               'api_visualizations':len(api),'api_endpoints':len({row['endpoint'] for row in api}),'core_visualizations':7}
    (DATA/'dataset_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    export = pd.read_csv(DATA/'electricity_data.csv', low_memory=False)
    assert len(export)==len(original) and export.columns.tolist()==original.columns.tolist()
    for field in original.select_dtypes(include='number'):
        assert np.allclose(original[field],export[field],equal_nan=True), field
    assert manifest.sha256.str.fullmatch('[0-9a-f]{64}').all()
    assert {row['endpoint'] for row in api}==set(json.loads((ROOT/'api_docs/openapi.json').read_text(encoding='utf-8'))['paths'])
    assert len(api)==sum(row['result']=='passed' for row in json.loads((ROOT/'api_docs/test_results.json').read_text(encoding='utf-8'))['results'])
    print(json.dumps(summary,indent=2))
    print('Validated CSV row/column/numeric round trip, provenance, duplicate keys, source hashes and complete endpoint figure coverage.')

if __name__=='__main__':main()
