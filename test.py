import unittest
from math import isclose
from pathlib import Path
import pandas as pd
from algoritma import brute_force,quickhull,proyeksi,geografis,cross
from benchmark import compare,sweep,sample_points,synthetic
from data import load_data,filter_data
from visual import map_figure,planar,benchmark_chart


def reference_hull(points):
    p=sorted(set(points))
    if len(p)<=2: return p
    def half(seq):
        h=[]
        for x in seq:
            while len(h)>=2 and cross(h[-2],h[-1],x)<=1e-9: h.pop()
            h.append(x)
        return h
    return half(p)[:-1]+half(reversed(p))[:-1]


class GeometryTests(unittest.TestCase):
    def verify(self,p):
        bf=brute_force(p);qh=quickhull(p)
        self.assertEqual(set(bf.vertex),set(qh.vertex))
        self.assertEqual(set(qh.vertex),set(reference_hull(p)))
        self.assertTrue(isclose(bf.luas,qh.luas,abs_tol=1e-8))
        self.assertTrue(isclose(bf.perimeter,qh.perimeter,abs_tol=1e-8))
        return bf,qh

    def test_degenerate(self):
        for p in [[],[(0,0)],[(0,0),(1,1)],[(0,0),(1,1),(2,2),(1,1)],[(0,0)]*5]:
            b,q=self.verify(p);self.assertEqual(q.luas,0);self.assertEqual(q.perimeter,0)

    def test_square(self):
        p=[(0,0),(0,2),(2,2),(2,0),(1,1),(1,0),(2,1),(0,0)]
        b,q=self.verify(p);self.assertEqual(q.luas,4);self.assertEqual(q.perimeter,8)
        self.assertEqual(len(q.vertex),4)

    def test_synthetic(self):
        for kind in ['Acak seragam','Lingkaran','Kolinear']:
            for seed in range(8): self.verify(synthetic(40,kind,seed))

    def test_trace(self):
        p=synthetic(12,'Acak seragam')
        for fn in [brute_force,quickhull]:
            events=[];r=fn(p,events)
            self.assertEqual(r.vertex,fn(p).vertex)
            self.assertEqual(r.operasi,fn(p).operasi)
            self.assertEqual(events[-1]['ops'],r.operasi)
            self.assertTrue(planar(p,event=events[0]).to_json())

    def test_projection(self):
        pts=[(114,-2),(117,4)]
        back=geografis(proyeksi([p[0] for p in pts],[p[1] for p in pts]))
        for p,q in zip(pts,back):
            self.assertAlmostEqual(p[0],q[0],places=6);self.assertAlmostEqual(p[1],q[1],places=6)

    def test_benchmark(self):
        p=synthetic(30,'Acak seragam')
        t,_=compare(p,2);self.assertTrue(t['Hull identik'].all());self.assertTrue((t['Waktu median (ms)']>0).all())
        self.assertTrue((t['Peak Python (KiB)']>0).all())
        self.assertEqual(len(sweep(p,[10,20],42,1)),4)
        self.assertTrue(benchmark_chart(t,'Waktu median (ms)').to_json())

    def test_real_data(self):
        df,audit=load_data();f=filter_data(df,df.date.min(),df.date.max(),True)
        self.assertEqual(audit['raw'],321611)
        self.assertEqual(len(f),317645)
        p=proyeksi(f.longitude,f.latitude)
        for seed in range(3): self.verify(sample_points(p,100,seed))
        q=quickhull(p)
        self.assertEqual(set(q.vertex),set(reference_hull(p)))
        self.assertTrue(map_figure(f.head(100),{'QuickHull':q.vertex}).to_json())
        self.assertTrue(map_figure(f.head(100),{'QuickHull':q.vertex},True).to_json())
        print(f'\nDataset: {audit}; tersaring={len(f)}; koordinat unik={len(set(p))}; hull penuh={len(q.vertex)} vertex; area={q.luas:.3f}; perimeter={q.perimeter:.3f}')


if __name__=='__main__': unittest.main(verbosity=2)
