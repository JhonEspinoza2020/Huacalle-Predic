"""Benchmark real del artefacto operativo, usando observaciones del dataset privado."""
import argparse
import ctypes
import io
import json
from pathlib import Path
import platform
import socket
import sys
import time
import statistics

import joblib
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend-sidecar'))
from siagie import v3
from ml_models.optimize_delivery import load,eligible,matrix


def summarize(values):
    return {'mean_ms':statistics.mean(values)*1000,'median_ms':statistics.median(values)*1000,'max_ms':max(values)*1000}


def memory():
    if platform.system()!='Windows': return None
    class Counters(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong),*[(k,ctypes.c_size_t) for k in
                    ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
                     'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage']]]
    c=Counters();c.cb=ctypes.sizeof(c)
    ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
    api=ctypes.windll.psapi.GetProcessMemoryInfo
    api.argtypes=[ctypes.c_void_p,ctypes.POINTER(Counters),ctypes.c_ulong]
    if not api(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(c),c.cb):
        return {'unavailable':'GetProcessMemoryInfo no disponible en este entorno'}
    return {'working_set_mib':c.WorkingSetSize/1024**2,'peak_working_set_mib':c.PeakWorkingSetSize/1024**2,
            'scope':'Proceso benchmark; no suma el proceso worker Flask.'}


def run(source,out,repeats=5):
    def blocked(*args,**kwargs):raise RuntimeError('Red deshabilitada por la prueba')
    socket.socket.connect=blocked;socket.create_connection=blocked
    rows,_=eligible(load(source)); data=Path(source).read_bytes();times={k:[] for k in ['load_model','preprocess_excel','inference_one','inference_batch','subprocess_batch','csv_report']}
    model_path=ROOT/'backend-sidecar/private/v3/model.joblib'
    X,_=matrix(rows)
    for _ in range(repeats):
        t=time.perf_counter();bundle=joblib.load(model_path);times['load_model'].append(time.perf_counter()-t)
        t=time.perf_counter();v3.validate(v3.read_excel(data));times['preprocess_excel'].append(time.perf_counter()-t)
        t=time.perf_counter();bundle['pipeline'].predict_proba(X[:1]);times['inference_one'].append(time.perf_counter()-t)
        t=time.perf_counter();bundle['pipeline'].predict_proba(X);times['inference_batch'].append(time.perf_counter()-t)
        t=time.perf_counter();scores=v3.predict(rows);times['subprocess_batch'].append(time.perf_counter()-t)
        import csv
        t=time.perf_counter();buf=io.StringIO();writer=csv.writer(buf);writer.writerow(['codigo','score'])
        writer.writerows((r['id_estudiante'],s) for r,s in zip(rows,scores));times['csv_report'].append(time.perf_counter()-t)
    report={'hardware':{'cpu':platform.processor(),'logical_cpus':__import__('os').cpu_count(),'os':platform.platform(),'architecture':platform.machine()},
            'records_B1':len(rows),'repetitions':repeats,'offline_sockets_blocked':True,
            'timings':{k:summarize(v) for k,v in times.items()},'memory':memory(),
            'note':'CSV: serialización en memoria; no incluye escritura de disco ni exportación HTTP. Carga fría de intérprete incluida solo en subprocess_batch.'}
    Path(out).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--repeats',type=int,default=5)
    a=p.parse_args();run(a.data,a.out,a.repeats)
