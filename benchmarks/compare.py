import time
import numpy as np
from bb_code_visualizer import BBCodeStructure
from decoders.bp_python import BBCodeDampedBP
from decoders.native import NativeBP, C_BP
# C_BP加速最多

def main():
    for choice in ('1','2','3'):
        code=BBCodeStructure(choice); H,L=code.H_X,code.L_X
        rng=np.random.default_rng(2027)
        errors=(rng.random((100,H.shape[1]))<.06).astype(int)
        ss=errors@H.T%2
        reference=None
        print('\nBB',code.parameters)
        for cls in (BBCodeDampedBP,NativeBP,C_BP):
            d=cls(H,.09,10,use_osd=True); d.decode(ss[0])
            start=time.perf_counter(); results=[d.decode(s) for s in ss]; elapsed=time.perf_counter()-start
            corr=np.array([r[0] for r in results]); ok=np.array([r[1] for r in results])
            logical=np.any(((errors+corr)%2)@L.T%2,axis=1)&ok
            if reference is None: reference=corr.copy(); base=elapsed
            different=np.any(corr!=reference,axis=1)
            logical_diff=np.any(((corr+reference)%2)@L.T%2,axis=1)
            print(f'{cls.__name__}: {elapsed*1000/len(ss):.4f} ms/component, {base/elapsed:.2f}x, LER={logical.mean():.2%}, nonconv={(~ok).mean():.2%}, correction mismatch={different.sum()}, logical difference={logical_diff.sum()}')
if __name__=='__main__': main()
