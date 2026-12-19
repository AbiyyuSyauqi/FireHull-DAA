import hashlib
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st
from data import load_data,filter_data
from algoritma import proyeksi,geografis,quickhull,brute_force,cross
from benchmark import compare,sweep,sample_points,synthetic,ALGORITHMS,MAX_COMPARE
from visual import style,map_figure,planar,benchmark_chart,FIRE,COLORS

st.set_page_config(page_title='FireHull-DAA',layout='wide',initial_sidebar_state='expanded')
st.markdown("""<style>
.block-container {max-width:1480px;padding-top:2.8rem;padding-bottom:3rem;}
.firehull-header {display:flex;align-items:center;justify-content:space-between;gap:1.5rem;flex-wrap:wrap;border-bottom:2px solid #B42335;padding:0 0 1.25rem;margin:0 0 .45rem;}
.firehull-header h1.firehull-wordmark {font-family:Georgia,'Times New Roman',serif;font-weight:700;font-size:clamp(2.6rem,5vw,4.1rem);letter-spacing:-.075em;line-height:1.1;margin:0;padding:0;color:inherit;}
.firehull-wordmark em {color:#B42335;font-weight:700;}
.firehull-wordmark .ml {font-family:Arial,sans-serif;font-style:normal;font-size:.35em;letter-spacing:.045em;font-weight:700;margin-left:.65rem;vertical-align:middle;border:1px solid currentColor;border-radius:4px;padding:.22em .38em;}
.firehull-subtitle {font-size:1.13rem;font-weight:500;margin:.5rem 0 0;line-height:1.5;}
.firehull-credit {font-size:.98rem;line-height:1.7;text-align:right;border-left:2px solid #B42335;padding-left:1.1rem;}
.firehull-credit strong {font-size:1.12rem;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, [data-testid="stCaptionContainer"] span {color:inherit!important;opacity:1!important;font-size:.94rem;line-height:1.55;}
[data-testid="stMetric"] {border:1px solid rgba(180,35,53,.32);border-top:3px solid #B42335;border-radius:9px;padding:1rem 1.1rem;min-height:110px;}
[data-testid="stMetricLabel"] p {font-size:.98rem;font-weight:550;color:inherit;}
[data-testid="stMetricValue"] {font-size:clamp(1.45rem,2.1vw,2rem);font-weight:650;letter-spacing:-.035em;}
[data-testid="stSidebar"] {border-right:1px solid rgba(180,35,53,.24);}
[data-testid="stSidebar"] h2 {font-size:1.4rem;letter-spacing:-.035em;}
[data-testid="stSidebar"] h3 {font-size:1.12rem;}
[data-testid="stWidgetLabel"] p {font-size:1rem;font-weight:500;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.75rem;}
.stTabs [data-baseweb="tab-list"] {gap:.5rem;border-bottom:1px solid rgba(180,35,53,.25);}
.stTabs [data-baseweb="tab"] {font-size:.98rem;font-weight:600;padding:.75rem .8rem;height:auto;color:inherit;}
.stTabs [data-baseweb="tab"][aria-selected="true"] {font-weight:700;background:rgba(180,35,53,.09);border-radius:6px 6px 0 0;}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button,[data-testid="stFormSubmitButton"] button {font-weight:600;border-radius:7px;min-height:2.65rem;}
[data-testid="stExpander"] summary {font-weight:600;}
[data-testid="stPlotlyChart"] {border:1px solid rgba(180,35,53,.19);border-radius:9px;padding:.35rem;}
@media (prefers-color-scheme:dark) {.firehull-wordmark em {color:#F17B88;}}
@media (max-width:700px) {.block-container {padding-left:1rem;padding-right:1rem;}.firehull-credit {text-align:left;}.firehull-header {gap:.8rem;}.firehull-subtitle {font-size:1rem;}.stTabs [data-baseweb="tab"] {padding:.65rem .55rem;}}
</style>""",unsafe_allow_html=True)
st.markdown("""<div class="firehull-header"><div><h1 class="firehull-wordmark">Fire<em>Hull</em><span class="ml">DAA</span></h1><p class="firehull-subtitle">Analisis spasial dan Convex Hull hotspot Borneo</p></div><div class="firehull-credit"><strong>NASA FIRMS VIIRS</strong><br>Brute Force &amp; QuickHull</div></div>""",unsafe_allow_html=True)

PAGES=['Dashboard','Dataset & Preprocessing','Peta Convex Hull','Simulasi Algoritma','Komparasi Algoritma','Analisis Kompleksitas','Benchmark Performa','Metodologi']

@st.cache_data(max_entries=2,show_spinner='Membaca dan membersihkan dataset FIRMS...')
def get_data(source):
    return load_data(source)

@st.cache_data(max_entries=3,show_spinner=False)
def get_filtered(source,start,end,land):
    df,_=get_data(source)
    return filter_data(df,start,end,land)

@st.cache_data(max_entries=4,show_spinner=False)
def get_points(source,start,end,land):
    df=get_filtered(source,start,end,land)
    return sorted(set(proyeksi(df.longitude,df.latitude)))


@st.cache_data(max_entries=4,show_spinner=False)
def get_hull(source,start,end,land):
    return quickhull(get_points(source,start,end,land))


def csv_button(label,df,name):
    st.download_button(label,df.to_csv(index=False).encode('utf-8'),name,'text/csv',on_click='ignore',key='csv_'+name)


def cards(items):
    for col,(label,value) in zip(st.columns(len(items)),items): col.metric(label,value)


def subset_map(frame):
    if len(frame)>12000:
        st.caption(f'Peta menampilkan sampel 12.000 dari {len(frame):,} deteksi untuk menjaga responsivitas. Hull tetap dihitung dari semua titik pada cakupan analisis.')
        return frame.sample(12000,random_state=42)
    return frame

with st.sidebar:
    st.header('Pengaturan analisis')
    st.subheader('Sumber data')
    upload=st.file_uploader('Dataset ZIP opsional (ARCHIVE + NRT)',type=['zip'])
    source=upload.getvalue() if upload is not None else None
    try:
        raw,audit=get_data(source)
        if raw.empty: raise ValueError('Tidak ada deteksi valid.')
    except Exception as e:
        st.error(f'Dataset gagal dibaca: {e}');st.stop()
    earliest,latest=raw.date.min().date(),raw.date.max().date()
    source_id=hashlib.sha256(source).hexdigest() if source is not None else 'default'
    st.caption(f'Data tersedia: {earliest:%d/%m/%Y} – {latest:%d/%m/%Y}')
    period=st.date_input('Periode pengamatan',(earliest,latest),min_value=earliest,max_value=latest,format='DD/MM/YYYY',key='period_'+source_id)
    if not isinstance(period,(tuple,list)) or len(period)!=2:
        st.warning('Pilih tanggal mulai dan selesai.');st.stop()
    start,end=period
    land=st.checkbox('Batasi ke daratan utama Borneo',value=True,help='Jika nonaktif, koordinat dibatasi oleh kotak geografis yang mencakup Borneo.')
    topo=st.radio('Peta',['Planar (offline)','OpenTopoMap (online)'])=='OpenTopoMap (online)'
    st.divider()
    st.subheader('Konfigurasi eksperimen')
    default_seed=st.number_input('Random seed',0,999999,42,key='global_seed')
    default_repeats=st.slider('Ulangan waktu',1,5,3,key='global_repeats')
    st.caption('Konfigurasi jumlah titik dan skenario tersedia pada tab simulasi, komparasi, dan benchmark.')
    st.caption('Tema: Settings → Theme. OpenTopoMap memerlukan koneksi internet.')

filtered=get_filtered(source,start,end,land)
context=(source_id,start,end,land)
cards([('Rekaman mentah',f"{audit['raw']:,}"),('Deteksi tersaring',f'{len(filtered):,}'),('Hari pengamatan',filtered.date.nunique()),('Algoritma',2)])
st.caption(f'Periode aktif: {start:%d/%m/%Y} – {end:%d/%m/%Y} | '+('Daratan utama Borneo' if land else 'Kotak geografis Borneo'))


def data_scope(key):
    scope=st.radio('Cakupan titik',['Seluruh periode aktif','Satu tanggal'],horizontal=True,key=key+'_scope')
    if scope=='Satu tanggal':
        available=sorted(filtered.date.dt.date.unique(),reverse=True)
        if not available:
            st.warning('Tidak ada tanggal dengan deteksi.');return start,end
        day=st.date_input('Tanggal deteksi',available[0],min_value=start,max_value=end,format='DD/MM/YYYY',key=key+'_day_'+str(context))
        return day,day
    return start,end


def comparison_source(key):
    kind=st.selectbox('Sumber titik',['NASA FIRMS','Acak seragam','Lingkaran','Kolinear'],key=key+'_kind')
    if kind=='NASA FIRMS':
        a,b=data_scope(key)
        points=get_points(source,a,b,land)
        st.caption(f'{len(points):,} titik koordinat unik tersedia dalam cakupan.')
        return kind,points,(a,b)
    return kind,None,None


def table_format(df):
    return df.style.format({c:'{:,.4f}' for c in df.select_dtypes(include='float').columns})

def dashboard():
    st.subheader('Ringkasan pengamatan')
    counts=filtered.groupby('date').size()
    cards([('Puncak harian',f'{counts.max():,}' if len(counts) else '0'),('Hari dengan deteksi',f'{len(counts):,}'),('Periode data',f'{(end-start).days+1:,} hari')])
    if filtered.empty: st.warning('Tidak ada data pada periode tersebut.')
    else:
        c1,c2=st.columns([1.6,1])
        with c1:
            st.plotly_chart(map_figure(subset_map(filtered),topo=topo),width='stretch',key='dashboard_chart_1')
        with c2:
            monthly=filtered.groupby(filtered.date.dt.to_period('M')).size().rename('Deteksi').reset_index()
            monthly['Bulan']=monthly.date.astype(str)
            fig=px.bar(monthly,x='Bulan',y='Deteksi',title='Distribusi bulanan',color_discrete_sequence=[FIRE])
            st.plotly_chart(style(fig,420),width='stretch',key='dashboard_chart_2')
            st.markdown(f"**Puncak deteksi:** {counts.idxmax():%d %B %Y} ({counts.max():,} rekaman).")
            st.caption('Sumber: deteksi anomali termal satelit VIIRS, bukan jumlah kejadian kebakaran unik.')
        daily=counts.rename('Deteksi').reset_index()
        st.plotly_chart(style(px.line(daily,x='date',y='Deteksi',title='Tren deteksi harian',color_discrete_sequence=[FIRE])),width='stretch',key='dashboard_chart_3')
    st.subheader('Dua pendekatan, satu tujuan')
    l,r=st.columns(2)
    l.warning('**Brute Force** — menguji setiap pasangan titik sebagai calon sisi dan memeriksa orientasi titik lain. Exhaustive Search.')
    r.warning('**QuickHull** — memilih titik ekstrem dan pivot terjauh, lalu membagi himpunan kandidat. Divide and Conquer.')


def dataset():
    st.subheader('Audit dataset dan pembersihan')
    cards([('Mentah',f"{audit['raw']:,}"),('Tidak valid',f"{audit['invalid']:,}"),('Duplikat rekaman',f"{audit['duplicates']:,}"),('Bersih',f"{audit['clean']:,}")])
    points=get_points(source,start,end,land)
    st.markdown(f'**Setelah filter wilayah dan tanggal:** {len(filtered):,} rekaman; **{len(points):,} koordinat unik** untuk algoritma.')
    audit_table=pd.DataFrame([('Penggabungan ARCHIVE dan NRT',audit['raw']),('Validasi koordinat dan tanggal',audit['raw']-audit['invalid']),('Deduplikasi rekaman',audit['clean']),('Filter spasial dan temporal',len(filtered)),('Koordinat unik setelah proyeksi',len(points))],columns=['Tahapan','Jumlah'])
    st.dataframe(audit_table,hide_index=True,width='stretch')
    st.caption('Deduplikasi rekaman menggunakan latitude, longitude, tanggal, serta waktu akuisisi dan satelit jika tersedia. Untuk hull, koordinat yang berulang pada waktu berbeda digabung menjadi satu titik.')
    if len(filtered):
        st.dataframe(filtered.head(500),hide_index=True,width='stretch')
        st.caption('Pratinjau 500 baris pertama. Unduh CSV untuk seluruh data tersaring.')
        csv_button('Unduh data tersaring',filtered,'firms_filtered.csv')
        st.subheader('Proyeksi koordinat')
        st.write('WGS84 longitude/latitude → Lambert Azimuthal Equal Area (LAEA), pusat 1° LU, 114° BT → kilometer. Perhitungan luas dan jarak menggunakan koordinat planar.')
        st.dataframe(pd.DataFrame(points[:100],columns=['x_km','y_km']),hide_index=True,width='stretch')


def peta():
    st.subheader('Batas terluar sebaran hotspot')
    a,b=data_scope('map')
    df=get_filtered(source,a,b,land)
    points=get_points(source,a,b,land)
    if not points: st.warning('Tidak ada titik dalam cakupan.');return
    h=get_hull(source,a,b,land)
    cards([('Deteksi',f'{len(df):,}'),('Titik unik',f'{len(points):,}'),('Vertex',len(h.vertex)),('Luas hull (km²)',f'{h.luas:,.2f}'),('Perimeter (km)',f'{h.perimeter:,.2f}')])
    st.plotly_chart(map_figure(subset_map(df),{'Hull deteksi historis':h.vertex},topo,'Convex Hull · seluruh titik unik dalam cakupan'),width='stretch',key='peta_chart_1')
    st.caption(f'QuickHull: {h.operasi:,} cross product. Luas LAEA; perimeter adalah panjang poligon planar (pendekatan, bukan jarak geodesik). Untuk <3 vertex, luas dan perimeter poligon didefinisikan 0.')
    coords=pd.DataFrame([(*p,*geo) for p,geo in zip(h.vertex,geografis(h.vertex))],columns=['x_km','y_km','longitude','latitude'])
    coords.insert(0,'vertex',range(1,len(coords)+1))
    st.dataframe(coords,hide_index=True,width='stretch')
    csv_button('Unduh vertex hull',coords,'hull_vertices.csv')
    st.warning('Gunakan menu Komparasi Algoritma untuk membandingkan Brute Force dan QuickHull pada subset titik yang identik. Peta ini menggunakan semua titik unik, tanpa batas komparasi.')


def simulasi():
    st.subheader('Laboratorium langkah demi langkah')
    kind,points,scope=comparison_source('sim')
    if points is not None and len(points)<3: st.warning('Minimal 3 titik unik.');return
    max_n=min(18,len(points)) if points is not None else 18
    n=3 if max_n==3 else st.slider('Jumlah titik simulasi',3,max_n,min(9,max_n))
    seed=default_seed
    points=sample_points(points,n,seed) if points is not None else synthetic(n,kind,seed)
    name=st.radio('Algoritma',list(ALGORITHMS),horizontal=True)
    events=[];result=ALGORITHMS[name](points,events)
    idx=st.slider('Langkah (0 = awal, terakhir = hull final)',0,len(events)+1,0,key='sim_step_'+str((context,scope,kind,n,seed,name)))
    event=events[idx-1] if 1<=idx<=len(events) else None
    st.plotly_chart(planar(points,{name:result.vertex} if idx==len(events)+1 else None,event,labels=True),width='stretch',key='simulasi_chart_1')
    if event:
        st.markdown('**'+event['text']+'**')
        cards([('Langkah',f'{idx}/{len(events)}'),('Cross product kumulatif',event['ops']),('Vertex ditemukan',len(event['hull']))])
        a,b=event['a'],event['b']
        st.write(f'A = ({a[0]:.4f}, {a[1]:.4f}) · B = ({b[0]:.4f}, {b[1]:.4f})')
        if name=='Brute Force':
            st.dataframe(pd.DataFrame([(p[0],p[1],d) for p,d in event['checked']],columns=['C_x','C_y','Cross(A,B,C)']),hide_index=True,width='stretch')
        elif event['c'] is not None:
            c=event['c'];value=cross(a,b,c)
            st.write(f'Pivot C = ({c[0]:.4f}, {c[1]:.4f}); cross = {value:.6f}; jarak ke garis = {abs(value)/np.hypot(b[0]-a[0],b[1]-a[1]):.6f} km; kedalaman = {event["depth"]}.')
    elif idx==0: st.warning('Geser langkah untuk melihat proses pemilihan sisi atau pivot.')
    else: cards([('Vertex akhir',len(result.vertex)),('Cross product total',result.operasi),('Luas (km²)',f'{result.luas:,.3f}')])
    st.caption('Jejak berasal dari algoritma yang sama dengan komparasi, tetapi pencatatan langkah dinonaktifkan saat benchmark.')


def komparasi():
    st.subheader('Eksperimen input identik')
    kind,points,scope=comparison_source('cmp')
    limit=min(MAX_COMPARE,len(points)) if points is not None else MAX_COMPARE
    if limit<3: st.warning('Minimal 3 titik unik.');return
    n=3 if limit==3 else st.number_input('Jumlah titik unik',3,limit,min(100,limit),step=1,key='cmp_n')
    seed=default_seed
    repeats=default_repeats
    key=(context,kind,scope,n,seed,repeats)
    if st.button('Jalankan komparasi',type='primary'):
        st.session_state.pop('cmp_result',None)
        with st.spinner('Mengukur kedua algoritma pada titik yang sama...'):
            selected=sample_points(points,n,seed) if points is not None else synthetic(n,kind,seed)
            table,results=compare(selected,repeats)
            st.session_state.cmp_result=(key,selected,table,results)
    current=st.session_state.get('cmp_result')
    if current is None or current[0]!=key: st.warning('Jalankan komparasi untuk konfigurasi aktif.');return
    _,selected,table,results=current
    bf,qh=table.iloc[0],table.iloc[1]
    cards([('Hull identik','YA' if bf['Hull identik'] else 'TIDAK'),('Speedup BF/QH',f"{bf['Waktu median (ms)']/qh['Waktu median (ms)']:.2f}×"),('Selisih luas (km²)',f"{abs(bf['Luas (km²)']-qh['Luas (km²)']):.6f}"),('Cross product BF',f"{bf['Cross product']:,}"),('Cross product QH',f"{qh['Cross product']:,}")])
    if not bf['Hull identik']: st.error('Hasil vertex tidak identik; periksa toleransi numerik dan geometri masukan.')
    st.dataframe(table_format(table),hide_index=True,width='stretch')
    l,r=st.columns(2)
    for col,name in zip((l,r),ALGORITHMS):
        with col:
            st.subheader(name)
            st.plotly_chart(planar(selected,{name:results[name].vertex}),width='stretch',key='cmp_'+name)
    if st.checkbox('Tampilkan overlay kedua hull',True):
        if kind=='NASA FIRMS':
            coords=geografis(selected)
            map_df=pd.DataFrame(coords,columns=['longitude','latitude'])
            fig=map_figure(map_df,{name:r.vertex for name,r in results.items()},topo,'Overlay pada input sampel identik')
        else:
            fig=planar(selected,{name:r.vertex for name,r in results.items()})
        st.plotly_chart(fig,width='stretch',key='cmp_overlay')
        st.caption('Jika hasil sama, garis kedua hull saling menutupi.')
    st.caption('Kesetaraan diuji berdasarkan himpunan koordinat vertex pada input yang sama, bukan berdasarkan ground truth area terbakar. Waktu adalah median pengulangan tanpa tracemalloc; memori diukur terpisah.')
    csv_button('Unduh komparasi (CSV)',table,'komparasi.csv')
    csv_button('Unduh input identik (CSV)',pd.DataFrame(selected,columns=['x_km','y_km']),'titik_input.csv')


def kompleksitas():
    st.subheader('Kompleksitas waktu dan ruang')
    st.table(pd.DataFrame([['Paradigma','Exhaustive Search','Divide and Conquer'],['Best-case waktu','O(n²)','O(n log n) dengan sorting; partisi dapat linear'],['Rata-rata / tipikal','Bergantung distribusi dan early exit; O(n³) batas atas','O(n log n) pada pembagian cukup seimbang'],['Worst-case waktu','O(n³)','O(n²)'],['Ruang tambahan (implementasi)','O(n)','O(n) untuk stack kandidat dan hull']],columns=['Aspek','Brute Force','QuickHull']))
    st.subheader('Brute Force: jumlah pasangan dan batas pemeriksaan')
    st.latex(r'P(n)=\binom{n}{2}=\frac{n(n-1)}{2}')
    st.latex(r'C_{max}(n)=\binom{n}{2}(n-2)=O(n^3)')
    st.write('Setiap pasangan memeriksa paling banyak n−2 titik. Program dapat berhenti lebih awal jika menemukan titik pada kedua sisi atau titik kolinear di luar ruas.')
    st.subheader('QuickHull: pembagian kandidat')
    st.latex(r'T(n)=T(k_1)+T(k_2)+O(n),\quad k_1+k_2\leq n-1')
    st.write('Pada partisi seimbang, kerja tiap tingkat linear dan kedalaman logaritmik; partisi sangat timpang dapat menghasilkan O(n²). Implementasi memakai stack eksplisit agar tidak dibatasi recursion limit Python. Sorting dan deduplikasi masuk pengukuran waktu.')
    n=st.slider('Jumlah titik (teori)',10,1000,100,10)
    cards([('Pasangan BF',f'{n*(n-1)//2:,}'),('Batas cross BF',f'{n*(n-1)*(n-2)//2:,}'),('n log₂ n (ilustrasi)',f'{n*np.log2(n):,.0f}')])
    ns=np.arange(10,n+1, max(1,n//100))
    theory=pd.DataFrame({'n':ns,'n²':ns.astype(float)**2,'n log₂ n':ns*np.log2(ns),'n³':ns.astype(float)**3})
    fig=px.line(theory,x='n',y=['n log₂ n','n²','n³'],log_y=True,color_discrete_sequence=['#B68B00','#862B51','#B42335'],title='Kurva pertumbuhan asimtotik (teoretis, bukan waktu aktual)')
    st.plotly_chart(style(fig),width='stretch',key='kompleksitas_chart_1')
    st.caption('Notasi Big-O tidak memprediksi nilai milidetik. Grafik empiris tersedia pada Benchmark Performa. Ruang O(n) merujuk struktur Python di dalam algoritma, tidak termasuk dataset, peta, atau jejak simulasi.')


def benchmark_page():
    st.subheader('Skalabilitas berdasarkan pengukuran aktual')
    kind,points,scope=comparison_source('bench')
    limit=min(MAX_COMPARE,len(points)) if points is not None else MAX_COMPARE
    if limit<3: st.warning('Minimal 3 titik unik.');return
    options=sorted(set([x for x in [10,25,50,75,100,150,200,250,300,350] if x<=limit]+[limit]))
    sizes=st.multiselect('Ukuran input (n)',options,default=[x for x in [25,50,100,150,250,350] if x in options] or [limit])
    seed=default_seed
    repeats=default_repeats
    key=(context,kind,scope,tuple(sorted(sizes)),seed,repeats)
    st.caption('Sampel bertingkat: ukuran n yang lebih kecil merupakan prefix dari satu sampel maksimum. Kedua algoritma memakai titik identik pada setiap ukuran.')
    if st.button('Jalankan benchmark',type='primary',disabled=not sizes):
        st.session_state.pop('bench_result',None)
        bar=st.progress(0,text='Mengukur performa...')
        pool=points if points is not None else synthetic(limit,kind,seed)
        table=sweep(pool,sizes,seed,repeats,progress=lambda f:bar.progress(f,text=f'Benchmark {f:.0%}'))
        bar.empty();st.session_state.bench_result=(key,table)
    current=st.session_state.get('bench_result')
    if current is None or current[0]!=key: st.warning('Pilih ukuran dan jalankan benchmark.');return
    table=current[1]
    log=st.checkbox('Skala logaritmik pada sumbu Y',False)
    l,r=st.columns(2)
    with l: st.plotly_chart(benchmark_chart(table,'Waktu median (ms)',log),width='stretch',key='benchmark_page_chart_1')
    with r: st.plotly_chart(benchmark_chart(table,'Peak Python (KiB)',log),width='stretch',key='benchmark_page_chart_2')
    st.plotly_chart(benchmark_chart(table,'Cross product',log),width='stretch',key='benchmark_page_chart_3')
    pivot=table.pivot(index='n',columns='Algoritma',values='Waktu median (ms)')
    speed=(pivot['Brute Force']/pivot['QuickHull']).rename('Speedup BF/QH').reset_index()
    mem=table.pivot(index='n',columns='Algoritma',values='Peak Python (KiB)')
    speed['Reduksi peak QH (%)']=((mem['Brute Force']-mem['QuickHull'])/mem['Brute Force']*100).values
    st.dataframe(table_format(speed),hide_index=True,width='stretch')
    st.dataframe(table_format(table),hide_index=True,width='stretch')
    st.caption('Peak Python adalah puncak alokasi yang terlacak tracemalloc (KiB), bukan RAM total proses. Reduksi negatif berarti QuickHull menggunakan lebih banyak peak memory. Nilai berubah menurut perangkat, input, dan beban sistem.')
    csv_button('Unduh hasil benchmark',table,'benchmark.csv')
    csv_button('Unduh speedup dan reduksi memori',speed,'speedup.csv')


def metodologi():
    st.subheader('Metodologi dan rumus')
    st.markdown('**Pipeline:** FIRMS ARCHIVE + NRT → validasi dan deduplikasi → filter geografis dan tanggal → proyeksi LAEA → koordinat unik → Brute Force / QuickHull → vertex → luas, perimeter, dan benchmark.')
    st.subheader('Orientasi dan jarak')
    st.latex(r'cross(A,B,C)=(B_x-A_x)(C_y-A_y)-(B_y-A_y)(C_x-A_x)')
    st.write('Cross positif: C di kiri AB; negatif: kanan; mendekati nol: kolinear. EPS = 10⁻⁹ pada nilai cross dalam km².')
    st.latex(r'd(C,AB)=\frac{|cross(A,B,C)|}{\sqrt{(B_x-A_x)^2+(B_y-A_y)^2}}')
    st.write('Karena penyebut tetap untuk satu ruas, QuickHull memilih kandidat dengan cross positif terbesar tanpa menghitung akar.')
    st.subheader('Pseudocode')
    l,r=st.columns(2)
    with l:
        st.markdown('**Brute Force**')
        st.code('FOR setiap pasangan A,B:\n    Periksa orientasi semua C lainnya\n    IF C di kedua sisi AB:\n        Tolak pasangan\n    ELSE IF ada C kolinear di luar AB:\n        Tolak pasangan\n    ELSE:\n        Simpan A dan B\nRETURN vertex terurut',language='text')
    with r:
        st.markdown('**QuickHull**')
        st.code('Pilih A dan B ekstrem\nBagi titik kiri dan kanan\nWHILE stack tidak kosong:\n    Ambil ruas AB dan kandidat\n    IF kandidat kosong: lanjut\n    Pilih C paling jauh dari AB\n    Simpan C\n    Partisi kandidat ke AC dan CB\n    Masukkan submasalah ke stack\nRETURN vertex terurut',language='text')
    st.subheader('Geometri dan evaluasi')
    st.latex(r'A=\frac{1}{2}\left|\sum_{i=1}^{h}(x_i y_{i+1}-x_{i+1}y_i)\right|')
    st.latex(r'P=\sum_{i=1}^{h}\sqrt{(x_{i+1}-x_i)^2+(y_{i+1}-y_i)^2}')
    st.latex(r'Speedup=\frac{t_{BF}}{t_{QH}},\qquad Reduksi=\frac{M_{BF}-M_{QH}}{M_{BF}}\times100\%')
    st.write('h adalah jumlah vertex, indeks setelah vertex terakhir kembali ke awal. Waktu dilaporkan sebagai median, memori dalam KiB. Kasus 0–2 vertex bukan poligon; luas dan perimeter dilaporkan nol.')
    st.warning('Batas interpretasi: hull dapat meliputi wilayah tanpa hotspot di antara titik ekstrem. Deteksi FIRMS adalah anomali termal; hull bukan estimasi luas terbakar. Proyeksi equal-area menjaga luas secara planar, tetapi perimeter tetap pendekatan. Tidak ada klasifikasi atau prediksi kebakaran.')
    st.markdown('**Sumber:** NASA FIRMS VIIRS · GSHHS (lisensi dalam data/) · OpenTopoMap / OpenStreetMap / SRTM.')

tabs=st.tabs(PAGES)
for tab,render in zip(tabs,(dashboard,dataset,peta,simulasi,komparasi,kompleksitas,benchmark_page,metodologi)):
    with tab:
        render()
