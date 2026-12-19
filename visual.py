import plotly.graph_objects as go
import plotly.express as px
from data import BORNEO,LON_MIN,LON_MAX,LAT_MIN,LAT_MAX
from algoritma import geografis

PALETTE={'fire':'#B42335','gold':'#B68B00','wine':'#862B51','amber':'#C26A1A'}
COLORS={'Brute Force':PALETTE['wine'],'QuickHull':PALETTE['amber'],'Hull deteksi historis':PALETTE['fire']}
FIRE=PALETTE['fire']
WINE=PALETTE['wine']
GOLD=PALETTE['gold']

def style_figure(fig):
    fig.update_layout(paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
                      margin=dict(l=22,r=22,t=65,b=35),legend_title_text='',
                      font=dict(family='Arial, sans-serif',size=15),title_font_size=19,
                      legend=dict(font=dict(size=14)),hoverlabel=dict(font_size=14))
    fig.update_xaxes(automargin=True,tickfont_size=14,title_font_size=15,gridcolor='rgba(180,35,53,.13)')
    fig.update_yaxes(automargin=True,tickfont_size=14,title_font_size=15,gridcolor='rgba(180,35,53,.13)')
    return fig

def style(fig,height=420):
    fig.update_layout(height=height)
    return style_figure(fig)


def map_figure(frame,hulls=None,topo=False,title='Distribusi hotspot'):
    fig=go.Figure()
    def trace(lon,lat,name,color,mode='markers',size=5,dash=None):
        args=dict(name=name,mode=mode)
        if 'markers' in mode: args['marker']=dict(size=size,color=color,opacity=.78)
        if 'lines' in mode:
            args['line']=dict(color=color,width=2)
            if dash and not topo: args['line']['dash']=dash
        if topo:
            return go.Scattermap(lon=list(lon),lat=list(lat),**args)
        return go.Scattergl(x=list(lon),y=list(lat),**args)
    geoms=list(BORNEO.geoms) if BORNEO.geom_type=='MultiPolygon' else [BORNEO]
    for i,g in enumerate(geoms):
        lon,lat=g.exterior.xy
        t=trace(lon,lat,'Batas Borneo',WINE,'lines');t.showlegend=i==0;fig.add_trace(t)
    if len(frame):
        fig.add_trace(trace(frame.longitude,frame.latitude,'Deteksi hotspot',FIRE,size=5))
    for name,points in (hulls or {}).items():
        coords=geografis(points)
        if not coords: continue
        path=coords+([coords[0]] if len(coords)>=3 else [])
        fig.add_trace(trace([p[0] for p in path],[p[1] for p in path],name,COLORS.get(name,GOLD),'lines+markers' if len(path)>1 else 'markers',8,'dash' if name=='Brute Force' else None))
    if topo:
        fig.update_layout(map=dict(style='white-bg',center=dict(lat=1.3,lon=114),zoom=4.4,
            layers=[dict(below='traces',sourcetype='raster',source=['https://a.tile.opentopomap.org/{z}/{x}/{y}.png'],
                         sourceattribution='© OpenStreetMap contributors, SRTM; © OpenTopoMap (CC BY-SA 3.0)')]))
    else:
        fig.update_xaxes(title='Longitude (°)',range=[LON_MIN-.3,LON_MAX+.3])
        fig.update_yaxes(title='Latitude (°)',range=[LAT_MIN-.3,LAT_MAX+.3],scaleanchor='x',scaleratio=1)
    return style(fig.update_layout(title=title,legend=dict(orientation='h',y=1.04)),560)


def planar(points,hulls=None,event=None,labels=False):
    fig=go.Figure()
    def add(ps,name,color,mode='markers',size=8,dash='solid',text=None):
        if not ps:return
        fig.add_scatter(x=[p[0] for p in ps],y=[p[1] for p in ps],name=name,mode=mode,
                        marker=dict(color=color,size=size),line=dict(color=color,width=3,dash=dash),
                        text=text,textposition='top center')
    points=sorted(set(points))
    add(points,'Titik input',WINE,'markers+text' if labels else 'markers',7,text=[f'P{i+1}' for i in range(len(points))] if labels else None)
    for name,vertex in (hulls or {}).items():
        add(vertex+([vertex[0]] if len(vertex)>=3 else []),name,COLORS.get(name,GOLD),'lines+markers',7,'dash' if name=='Brute Force' else 'solid')
    if event:
        a,b,c=event['a'],event['b'],event.get('c')
        add([a,b],'Ruas AB',FIRE,'lines+markers',11)
        if 'depth' in event:
            add(event.get('left',[]),'Kandidat kiri AC / AB',GOLD,size=10)
            add(event.get('right',[]),'Kandidat kanan CB / AB',PALETTE['amber'],size=10)
            add(event.get('discarded',[]),'Dieliminasi',WINE,size=10)
            if c is not None:
                add([a,c,b],'Partisi AC dan CB',GOLD,'lines+markers',12,'dash')
        else:
            add([p for p,d in event.get('checked',[]) if d>1e-9],'Cross positif',GOLD,size=10)
            add([p for p,d in event.get('checked',[]) if d< -1e-9],'Cross negatif',PALETTE['amber'],size=10)
        if c is not None: add([c],'Titik C',FIRE,size=15)
        add(event['hull'],'Vertex ditemukan',GOLD,size=11)
    fig.update_xaxes(title='X (km)',constrain='domain')
    fig.update_yaxes(title='Y (km)',scaleanchor='x',scaleratio=1)
    return style(fig,500)


def benchmark_chart(table,metric,log=False):
    fig=px.line(table,x='n',y=metric,color='Algoritma',markers=True,color_discrete_map=COLORS)
    fig.update_traces(line_width=3,marker_size=8)
    fig.update_xaxes(title='Jumlah titik unik (n)')
    if log: fig.update_yaxes(type='log')
    return style(fig)
