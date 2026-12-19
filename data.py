from pathlib import Path
from io import BytesIO
import json
import zipfile
import pandas as pd
from shapely import intersects_xy
from shapely.geometry import shape

DIR = Path(__file__).resolve().parent / 'data'
ZIP_FILE = DIR / 'DL_FIRE_SV-C2_854510.zip'
BORNEO = shape(json.loads((DIR/'borneo.geojson').read_text(encoding='utf-8'))['geometry'])
LON_MIN, LON_MAX = 108.8, 119.3
LAT_MIN, LAT_MAX = -4.3, 7.1



def load_data(source=None):
    source = ZIP_FILE if source is None else BytesIO(source)
    with zipfile.ZipFile(source) as z:
        names = [n for n in z.namelist() if n.lower().endswith('.csv')]
        if not names or sum(z.getinfo(n).file_size for n in names) > 300_000_000:
            raise ValueError('ZIP harus berisi CSV dengan ukuran total maksimal 300 MB setelah ekstraksi.')
        groups = [[n for n in names if k in n.lower()] for k in ('archive','nrt')]
        if any(len(g)!=1 for g in groups):
            raise ValueError('ZIP harus memuat tepat satu CSV ARCHIVE dan satu CSV NRT.')
        frames=[]
        for group, label in zip(groups, ['ARCHIVE','NRT']):
            with z.open(group[0]) as f:
                part=pd.read_csv(f, dtype=str, encoding='utf-8-sig')
            part.columns=part.columns.str.strip().str.lower()
            if not {'latitude','longitude','acq_date'}.issubset(part.columns):
                raise ValueError('Kolom latitude, longitude, acq_date wajib ada pada kedua CSV.')
            part['source']=label
            frames.append(part)
    df=pd.concat(frames, ignore_index=True)
    raw=len(df)
    for col in ['latitude','longitude']:
        df[col]=pd.to_numeric(df[col], errors='coerce')
    df['date']=pd.to_datetime(df.acq_date, format='%Y-%m-%d', errors='coerce').dt.normalize()
    valid=df.latitude.between(-90,90)&df.longitude.between(-180,180)&df.date.notna()
    df=df.loc[valid].copy()
    invalid=raw-len(df)
    for col in ['acq_time','satellite']:
        if col in df:
            df[col]=df[col].str.strip().str.upper()
    if 'acq_time' in df:
        df['acq_time']=df.acq_time.str.zfill(4)
    if 'satellite' in df:
        df['satellite']=df.satellite.replace({'N':'SNPP','S-NPP':'SNPP','SUOMI NPP':'SNPP'})
    key=['latitude','longitude','date']+[c for c in ['acq_time','satellite'] if c in df]
    before=len(df)
    df=df.drop_duplicates(key).sort_values('date').reset_index(drop=True)
    return df, {'raw':raw,'invalid':invalid,'duplicates':before-len(df),'clean':len(df)}


def filter_data(df, start, end, land=True):
    mask=(df.latitude.between(LAT_MIN,LAT_MAX)&df.longitude.between(LON_MIN,LON_MAX)&
          df.date.between(pd.Timestamp(start),pd.Timestamp(end)))
    out=df.loc[mask].copy()
    if land:
        out=out.loc[intersects_xy(BORNEO,out.longitude.to_numpy(),out.latitude.to_numpy())]
    return out.reset_index(drop=True)


