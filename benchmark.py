from statistics import median
from time import perf_counter_ns
from math import cos,sin,pi
import argparse
import platform
import random
import pandas as pd
from algoritma import brute_force, quickhull, memori_puncak, proyeksi

ALGORITHMS = {'Brute Force': brute_force, 'QuickHull': quickhull}
MAX_COMPARE = 350


def sample_points(points, n, seed=42):
    points = sorted(set(points))
    if not 0 <= n <= len(points):
        raise ValueError('Jumlah sampel melebihi titik unik yang tersedia.')
    return random.Random(seed).sample(points,n)


def synthetic(n, scenario, seed=42):
    rng = random.Random(seed)
    if scenario == 'Acak seragam':
        return [(rng.uniform(-10,10),rng.uniform(-10,10)) for _ in range(n)]
    if scenario == 'Lingkaran':
        return [(10*cos(2*pi*i/n),10*sin(2*pi*i/n)) for i in range(n)]
    if scenario == 'Kolinear':
        return [(float(i),2.*i) for i in range(n)]
    raise ValueError('Skenario tidak dikenal.')


def compare(points, repeats=3):
    points = sorted(set(points))
    if len(points)>MAX_COMPARE:
        raise ValueError(f'Komparasi dibatasi {MAX_COMPARE} titik unik.')
    if not 1<=repeats<=10:
        raise ValueError('Pengulangan harus 1–10.')
    results = {name:fn(points) for name,fn in ALGORITHMS.items()}
    times = {name:[] for name in ALGORITHMS}
    for trial in range(repeats):
        order = list(ALGORITHMS.items())
        if trial % 2:
            order.reverse()
        for name,fn in order:
            t0 = perf_counter_ns()
            fn(points)
            times[name].append((perf_counter_ns()-t0)/1e6)
    rows=[]
    equal=set(results['Brute Force'].vertex)==set(results['QuickHull'].vertex)
    for name,fn in ALGORITHMS.items():
        result=results[name]
        rows.append({'Algoritma':name,'n':len(points),'Vertex':len(result.vertex),
                     'Luas (km²)':result.luas,'Perimeter (km)':result.perimeter,
                     'Waktu median (ms)':median(times[name]),'Waktu min (ms)':min(times[name]),
                     'Waktu max (ms)':max(times[name]),'Peak Python (KiB)':memori_puncak(fn,points),
                     'Cross product':result.operasi,'Pasangan BF':result.pasangan,
                     'Partisi QH':result.partisi,'Kedalaman QH':result.kedalaman,
                     'Hull identik':equal,'Ulangan':repeats})
    return pd.DataFrame(rows),results


def sweep(points, sizes, seed=42, repeats=3, progress=None):
    sizes=sorted(set(sizes))
    if not sizes:
        raise ValueError('Pilih minimal satu ukuran.')
    pool=sample_points(points,max(sizes),seed)
    frames=[]
    for i,n in enumerate(sizes):
        table,_=compare(pool[:n],repeats)
        frames.append(table)
        if progress:
            progress((i+1)/len(sizes))
    return pd.concat(frames,ignore_index=True)


def main():
    from data import load_data,filter_data
    parser=argparse.ArgumentParser(description='Benchmark FireHull pada periode default.')
    parser.add_argument('--sizes',nargs='+',type=int,default=[25,50,100,150,250,350])
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--output',default='hasil_benchmark.csv')
    args=parser.parse_args()
    df,audit=load_data()
    df=filter_data(df,df.date.min(),df.date.max(),True)
    points=proyeksi(df.longitude,df.latitude)
    result=sweep(points,args.sizes,args.seed,args.repeats)
    result.to_csv(args.output,index=False)
    print(f'{platform.python_version()} | {platform.platform()} | {len(df)} deteksi tersaring | seed {args.seed}')
    print(result.to_string(index=False))
    print('CSV:',args.output)


if __name__=='__main__':
    main()
