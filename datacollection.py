"""Public PUCSL electricity collector. Times: Asia/Colombo; daily rows use dates.
Install: pip install pandas requests beautifulsoup4 openpyxl pdfplumber xlrd
Run: python datacollection.py [--days 7] [--max-files 10]
Default: all files linked on the reports page, plus seven days of portal dispatch.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
import pandas as pd
import pdfplumber
import requests
from bs4 import BeautifulSoup

PAGE = 'https://www.pucsl.gov.lk/daily-generation-reports-2/'
PORTAL = 'https://gendata.pucsl.gov.lk'
LOCAL = timezone(timedelta(hours=5, minutes=30))
ROOT = Path(__file__).resolve().parent
FILES = ROOT / 'source_files'
METRICS = ['total_generation_mw', 'total_demand_mw', 'peak_demand_mw',
           'hydro_mw', 'coal_mw', 'thermal_mw', 'solar_mw', 'wind_mw']


def get(url):
    r = requests.get(url, headers={'User-Agent': 'SriLankaElectricityResearch/1.0'}, timeout=60)
    r.raise_for_status()
    return r


def number(v):
    return pd.to_numeric(str(v).replace(',', '').replace(' ', ''), errors='coerce')


def total(values):
    values = list(values)
    return pd.Series(values, dtype='float64').sum(min_count=len(values)) if values else float('nan')


def base(stamp, url, kind, precision='15min', **extra):
    return dict(measurement_timestamp=stamp, timezone='Asia/Colombo',
                timestamp_precision=precision, record_type=kind, source_url=url, **extra)


def discover():
    links = {}
    for page in (PAGE, PORTAL + '/home', PORTAL + '/generation-profile'):
        soup = BeautifulSoup(get(page).text, 'html.parser')
        for a in soup.select('a[href]'):
            url = urljoin(page, a['href'])
            if urlparse(url).hostname not in ('www.pucsl.gov.lk', 'pucsl.gov.lk', 'gendata.pucsl.gov.lk'):
                continue
            if Path(urlparse(url).path).suffix.lower() in ('.csv', '.xls', '.xlsx', '.pdf'):
                url = re.sub(r'^http:', 'https:', url)
                links[url] = a.get_text(' ', strip=True)
    return list(links.items())


def download(item):
    url, title = item
    name = unquote(Path(urlparse(url).path).name)
    path = FILES / (hashlib.sha256(url.encode()).hexdigest()[:8] + '_' + name)
    try:
        if not path.exists():
            r = get(url)
            if 'text/html' in r.headers.get('Content-Type', '').lower():
                raise ValueError('HTML returned instead of a report')
            path.write_bytes(r.content)
        return path, url, title, ''
    except (requests.RequestException, ValueError) as exc:
        return None, url, title, str(exc)


def read_dispatch(path, url):
    # PUCSL uses transposed tables: time columns and plant/fuel rows.
    tables = {'CSV': pd.read_csv(path, header=None)} if path.suffix.lower() == '.csv' else pd.read_excel(path, sheet_name=None, header=None)
    short_names = [re.fullmatch(r'(\d{1,2})\.(\d{1,2})', str(s).strip()) for s in tables]
    pairs = [tuple(map(int, m.groups())) for m in short_names if m]
    day_first = None
    if len({p[0] for p in pairs}) > 1 and len({p[1] for p in pairs}) == 1:
        day_first = True
    elif len({p[1] for p in pairs}) > 1 and len({p[0] for p in pairs}) == 1:
        day_first = False
    records = []
    for sheet, df in tables.items():
        if df.empty:
            continue
        labels = df.iloc[:, 0].fillna('').astype(str).str.strip().str.lower()
        times = df.loc[labels.eq('time')]
        if times.empty:
            continue
        stamp = pd.NaT
        # March 2025 contains copied header dates; use explicit daily sheet names.
        if re.fullmatch(r'\d{2}[-.]\d{2}[-.]\d{4}', str(sheet).strip()):
            stamp = pd.to_datetime(str(sheet).strip(), dayfirst=True, errors='coerce')
        short = re.fullmatch(r'(\d{1,2})\.(\d{1,2})', str(sheet).strip())
        year = re.search(r'20\d{2}', path.name)
        if short and year and day_first is not None:
            a, b = map(int, short.groups())
            day, month = (a, b) if day_first else (b, a)
            stamp = pd.to_datetime(f'{year[0]}-{month:02d}-{day:02d}', errors='coerce')
        header_dates = []
        for v in df.iloc[0]:
            if isinstance(v, datetime) or re.fullmatch(r'\d{1,2}[-/.]\d{1,2}[-/.]\d{4}', str(v)):
                header_dates.append(pd.to_datetime(v, dayfirst=True, errors='coerce'))
        if pd.isna(stamp) and header_dates:
            stamp = header_dates[0]
        if pd.isna(stamp):
            continue
        note = 'Telemetered dispatch. Thermal excludes coal. Demand not inferred from generation.'
        if header_dates and header_dates[0] != stamp:
            note += ' Header date conflicts with sheet name; sheet date used.'
        def values(pattern, col):
            return [number(v) for v in df.loc[labels.str.fullmatch(pattern), col]]
        for col in df.columns[1:]:
            match = re.fullmatch(r'(\d{1,2}):(\d{2})(?::\d{2})?', str(times.iloc[0][col]))
            if not match:
                continue
            hour, minute = map(int, match.groups())
            if hour > 24 or minute > 59 or (hour == 24 and minute):
                continue
            offset = 1440 if hour == minute == 0 else hour * 60 + minute
            t = stamp.normalize() + pd.Timedelta(minutes=offset)
            row = base(t.isoformat(), url, 'report_dispatch', source_file=path.name,
                       source_sheet=str(sheet), reporting_date=stamp.date().isoformat(), notes=note)
            row['total_generation_mw'] = total(values(r'total mw.*', col))
            row['coal_mw'] = total(values('coal', col))
            row['hydro_mw'] = total(values('major hydro|mini hydro', col))
            row['thermal_mw'] = total(values(r'oil.*owned', col))
            row['wind_mw'] = total(values('wind', col))
            row['solar_mw'] = total(values('solar', col))
            row['total_demand_mw'] = total(values('actual demand|total demand', col))
            if any(pd.notna(v) for k, v in row.items() if k.endswith('_mw')):
                records.append(row)
    return records


def pdf_energy(text):
    """Read only the daily MWh table, never cumulative GWh or plant capacities."""
    row = {}
    mix = text.split('Table 01', 1)[-1].split('Table 02', 1)[0].split('1.1', 1)[0]
    def energy(label):
        # PDF extraction sometimes inserts spaces within numbers (e.g. "6 2").
        m = re.search(r'^' + label + r'[ \t]+([\d][\d, .]*)[ \t]*$', mix, re.M | re.I)
        return number(m[1]) if m else float('nan')
    row['total_generation_mwh'] = energy(r'Total Generation \(Including estimated figures\)')
    row['generation_excluding_estimates_mwh'] = energy(r'Total Generation \(Excluding estimated figures\)')
    row['hydro_mwh'] = energy('CEB Hydro')
    row['coal_mwh'] = energy('CEB Coal')
    row['thermal_mwh'] = total([energy('CEB Thermal Oil'), energy('IPP Thermal Oil')])
    row['wind_mwh'] = total([energy('IPP Wind'), energy('CEB Wind')])
    row['solar_mwh'] = energy(r'IPP Solar \(Bulk\)')
    return row


def read_pdf(path, url):
    with pdfplumber.open(path) as pdf:
        cover = pdf.pages[0].extract_text() or ''
        match = re.search(r'([A-Z][a-z]+ \d{1,2}, \d{4})', cover)
        if not match:
            return []
        date = pd.to_datetime(match[1]).date().isoformat()
        # Daily mix and demand summary in the observed PUCSL report layout.
        sections = [pdf.pages[1].extract_text() or ''] if len(pdf.pages) > 1 else []
        for i in (4, 5, 6):
            if i < len(pdf.pages):
                section = pdf.pages[i].extract_text() or ''
                if 'Recorded Peak Demand' in section:
                    sections.append(section)
                    break
        text = '\n'.join(sections)
    row = base(date, url, 'daily_report', 'day', source_file=path.name, reporting_date=date,
               notes='Daily energy is MWh. Hydro energy: CEB only; solar energy: bulk only, excluding estimates. Peak excludes non-telemetered plants; exact time unavailable.')
    row.update(pdf_energy(text))
    peaks = []
    for label in (r'Night Peak\*?', 'Day Peak Maximum Demand'):
        m = re.search(r'^' + label + r'\s+([\d, .]+)\s*MW', text, re.M | re.I)
        if m:
            peaks.append(number(m[1]))
    if peaks:
        row['peak_demand_mw'] = max(peaks)
    return [row] if any(pd.notna(v) for k, v in row.items() if k.endswith(('_mw', '_mwh'))) else []


def dashboard(days, audit):
    # Website endpoints observed in the supplied HAR, verified without cookies/tokens.
    # HAR response payloads are NOT used as collected data.
    records = []
    metadata_url = PORTAL + '/api/metadata/power-plants'
    r = get(metadata_url)
    (FILES / 'power-plants.json').write_bytes(r.content)
    plants = {p['id']: p for p in r.json()['data']}
    def category(pid):
        slug = plants.get(pid, {}).get('powerPlantComplex', {}).get('energyTypeSlug', '')
        for token in ('hydro', 'coal', 'solar', 'wind'):
            if token in slug:
                return token
        return 'thermal' if 'oil' in slug else 'other'
    now = datetime.now(LOCAL)
    for offset in range(days - 1, -1, -1):
        start = (now - timedelta(days=offset)).replace(hour=0, minute=0, second=0, microsecond=0)
        print(f'Requesting portal dispatch for {start.date()}...', flush=True)
        end = start + timedelta(days=1) - timedelta(milliseconds=1)
        params = {'dateAggregation': '15min',
                  'from': start.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z'),
                  'to': end.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')}
        url = requests.Request('GET', PORTAL + '/api/actual-system-dispatch', params=params).prepare().url
        try:
            response = get(url)
            path = FILES / f'dispatch_{start.date()}.json'
            path.write_bytes(response.content)
            df = pd.DataFrame(response.json()['data'])
            if df.empty:
                audit.append(dict(source_url=url, status='No data returned', records=0))
                continue
            df = df.drop_duplicates(['reportTimestamp', 'powerPlantId'])
            df['value'] = pd.to_numeric(df['dispatchValueInMW'], errors='coerce')
            df['category'] = df['powerPlantId'].map(category)
            for timestamp, group in df.groupby('reportTimestamp'):
                local = pd.Timestamp(timestamp).tz_convert(LOCAL)
                row = base(local.isoformat(), url, 'portal_dispatch', source_file=path.name,
                           metadata_source_url=metadata_url, reporting_date=local.date().isoformat(),
                           notes='Sum of reported plant dispatch; source may include estimates. Demand/peak not inferred. Thermal excludes coal.')
                row['total_generation_mw'] = total(group['value'])
                row['reported_plant_count'] = len(group)
                for fuel in ('hydro', 'coal', 'thermal', 'solar', 'wind'):
                    row[fuel + '_mw'] = total(group.loc[group['category'].eq(fuel), 'value'])
                records.append(row)
            audit.append(dict(source_url=url, source_file=path.name, status='OK', records=df.reportTimestamp.nunique()))
        except (requests.RequestException, ValueError, KeyError) as exc:
            audit.append(dict(source_url=url, status=str(exc), records=0))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--days', type=int, default=7, help='Portal lookback including today')
    parser.add_argument('--max-files', type=int, default=None, help='Optional report limit; default: all')
    args = parser.parse_args()
    if args.days < 1 or (args.max_files is not None and args.max_files < 1):
        parser.error('Limits must be positive')
    FILES.mkdir(exist_ok=True)
    records, audit = [], []
    links = discover()
    print(f'Found {len(links)} linked reports.', flush=True)
    selected = links if args.max_files is None else links[:args.max_files]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for index, (path, url, title, error) in enumerate(pool.map(download, selected), 1):
            result = []
            if path:
                try:
                    result = read_pdf(path, url) if path.suffix.lower() == '.pdf' else read_dispatch(path, url)
                except Exception as exc:
                    error = f'Extraction failed: {exc}'
            records.extend(result)
            audit.append(dict(source_url=url, title=title, source_file=path.name if path else '',
                              status=error or ('OK' if result else 'Downloaded; layout not recognised'), records=len(result)))
            if index % 10 == 0 or index == len(selected):
                print(f'Processed {index}/{len(selected)} reports; {len(records)} records.', flush=True)
    try:
        records.extend(dashboard(args.days, audit))
    except (requests.RequestException, ValueError, KeyError) as exc:
        audit.append(dict(source_url=PORTAL, status=f'Portal unavailable: {exc}', records=0))
    df = pd.DataFrame(records)
    for col in ['measurement_timestamp', 'source_url', 'record_type'] + METRICS:
        if col not in df:
            df[col] = pd.Series(dtype='object' if col not in METRICS else 'float64')
    df = df.drop_duplicates(['source_url', 'record_type', 'measurement_timestamp']).sort_values('measurement_timestamp')
    collected_at = datetime.now(LOCAL)
    df['collected_at'] = collected_at.isoformat()
    # Preserve source timestamps but flag any that lie ahead of the collection clock.
    df['timestamp_after_collection'] = df.measurement_timestamp.map(
        lambda value: pd.Timestamp(value).tz_localize(LOCAL) > collected_at
        if pd.Timestamp(value).tzinfo is None else pd.Timestamp(value) > collected_at)
    notes = [
        'All timestamps use Asia/Colombo. Daily timestamps are dates only; no time is invented.',
        'Missing values remain blank. No interpolation. MW and MWh are separate columns.',
        'Generation is not assumed to equal demand. Portal totals sum available reported plants; full national coverage is not guaranteed.',
        'Thermal MW means oil generation, excluding coal. Report dispatch is telemetered; portal may include estimates.',
        'Peak demand is the larger reported night/day maximum, not a maximum calculated from generation.',
        'Report intervals use interval-end times; final 00:00 is the next day. reporting_date identifies the source day.',
        'Daily sheet dates override conflicting copied headers, with a note. Short dates use the filename year and day/month ordering established from the workbook sheet sequence.',
        'Daily hydro MWh is CEB hydro only; solar MWh is bulk solar only, excluding estimates.',
        f'Portal window: last {args.days} days including today; reports: {len(selected)} of {len(links)} links.',
        'Portal endpoints observed in the supplied HAR were requested live without authentication; HAR payloads are not collected data.',
        '15-minute resolution does not establish update frequency or guarantee a near-real-time feed.',
        'Source timestamps later than collection time are preserved and flagged in timestamp_after_collection; they must not be treated as verified real-time observations.',
        f'Collected at {datetime.now(LOCAL).isoformat()}',
    ]
    portal = df[df.record_type.eq('portal_dispatch')]
    if not portal.empty:
        notes.append('Latest portal measurement: ' + portal.measurement_timestamp.max())
    output = ROOT / 'sri_lanka_electricity_data.xlsx'
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='electricity_data', index=False)
        pd.DataFrame(audit).to_excel(writer, sheet_name='sources', index=False)
        pd.DataFrame({'notes': notes}).to_excel(writer, sheet_name='readme', index=False)
        for sheet in writer.book:
            sheet.freeze_panes = 'A2'
            sheet.auto_filter.ref = sheet.dimensions
    span = f'{df.measurement_timestamp.min()} to {df.measurement_timestamp.max()}' if len(df) else 'none'
    print(f'Collected {len(df):,} records. Date range: {span}')
    print(f'Wrote {output}')
    if not portal.empty:
        print('Latest portal measurement:', portal.measurement_timestamp.max())
    print(pd.DataFrame(audit)['status'].value_counts().to_string())


if __name__ == '__main__':
    main()
