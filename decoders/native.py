import ctypes as ct
from pathlib import Path
import os
import numpy as np
from .bp_python import BBCodeDampedBP
from .utils import get_osd_order

def library():
    path=Path(__file__).with_name('osd_cpu.dll' if os.name=='nt' else 'osd_cpu.so')
    lib=ct.CDLL(str(path)); f=lib.osd
    u=np.ctypeslib.ndpointer(dtype=np.uint8,flags='C_CONTIGUOUS'); i=np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS')
    f.argtypes=[u,u,i,ct.c_int,ct.c_int,i]; f.restype=ct.c_int
    return f
class NativeBP(BBCodeDampedBP):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw); self.native=library()
        self.dense=np.ascontiguousarray(self.H.toarray(),dtype=np.uint8)
    def osd0(self,syndrome,llr):
        if np.shape(llr) != (self.n_bits,): raise ValueError('Invalid LLR shape')
        order=get_osd_order(llr,self.osd_sort)
        out=np.zeros(self.n_bits,np.int64)
        rc=self.native(self.dense,np.ascontiguousarray(syndrome,dtype=np.uint8),order,self.n_checks,self.n_bits,out)
        if rc or not np.array_equal(self.H@out%2,syndrome): raise RuntimeError(f'Native OSD failed: {rc}')
        return out

class C_BP(NativeBP):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        degrees=[len(x) for x in self.cn_neighbors]; vd=[len(x) for x in self.vn_neighbors]
        if len(set(degrees))!=1 or len(set(vd))!=1 or min(degrees)<=0 or min(vd)<=0:
            raise ValueError('Only regular nonempty BB graphs supported')
        d=degrees[0]; self.cn=np.arange(self.n_checks*d).reshape(self.n_checks,d)
        edge={(i,int(j)):int(self.cn[i,k]) for i,ns in enumerate(self.cn_neighbors) for k,j in enumerate(ns)}
        self.vn=np.array([[edge[int(i),j] for i in ns] for j,ns in enumerate(self.vn_neighbors)])
        path=Path(__file__).with_name('bp_cpu.dll' if os.name=='nt' else 'bp_cpu.so')
        self.bp_lib=ct.CDLL(str(path)); self.bp_func=self.bp_lib.bp
        u=np.ctypeslib.ndpointer(dtype=np.uint8,flags='C_CONTIGUOUS'); i=np.ctypeslib.ndpointer(dtype=np.int64,flags='C_CONTIGUOUS'); d=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        self.vn=np.ascontiguousarray(self.vn,dtype=np.int64)
        self.bp_func.argtypes=[u,i,*([ct.c_int]*4),ct.c_double,ct.c_int,ct.c_double,ct.c_double,ct.c_int,ct.c_int,i,d,d,ct.POINTER(ct.c_int)]; self.bp_func.restype=ct.c_int
    def decode(self,syndrome,record_all=False):
        s=np.asarray(syndrome)
        if s.shape!=(self.n_checks,) or not np.isin(s,[0,1]).all(): raise ValueError('Invalid syndrome')
        self.llr_history=[]; self.posterior_history=[] if record_all else None
        self.osd_used=False; self.bp_converged=False
        err=np.zeros(self.n_bits,np.int64)
        if not s.any(): self.bp_converged=True; return err,True,0
        p=np.clip(self.p*2/3,1e-10,1-1e-10); prior=np.log((1-p)/p)
        record=record_all or self.track_qubit_idx is not None
        post=np.empty(self.n_bits); hist=np.empty((self.max_iter if record else 0,self.n_bits)); t=ct.c_int()
        rc=self.bp_func(np.ascontiguousarray(s,dtype=np.uint8),self.vn,self.n_bits,self.n_checks,self.vn.shape[1],self.cn.shape[1],prior,self.max_iter,self.base_alpha,self.scale,self.adaptive_damping,record,err,post,hist,ct.byref(t))
        if rc<0: raise RuntimeError('C BP allocation failed')
        if record_all: self.posterior_history=list(hist[:t.value])
        if self.track_qubit_idx is not None: self.llr_history=list(hist[:t.value,self.track_qubit_idx])
        self.bp_converged=bool(rc)
        if not rc and self.use_osd: self.osd_used=True; return self.osd0(s,post),True,t.value
        return err,bool(rc),t.value
