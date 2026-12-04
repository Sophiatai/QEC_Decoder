import os
import warnings
import numpy as np
import pytest
from bb_code_visualizer import BBCodeStructure, PRESETS
from decoders.bp_python import BBCodeDampedBP
from decoders.native import NativeBP, C_BP
from decoders.utils import get_osd_order


def test_raw_order():
    x=np.array([1., np.nextafter(1.,0.), 1., -2.])
    assert get_osd_order(x).tolist()==[3,1,0,2]
    assert get_osd_order(x,'abs').tolist()==[3,0,2,1]


@pytest.mark.parametrize('choice',list(PRESETS))
@pytest.mark.parametrize('adaptive,osd',[(True,False),(False,True)])
def test_consistency(choice,adaptive,osd):
    c=BBCodeStructure(choice); rng=np.random.default_rng(42)
    for H,L in ((c.H_X,c.L_X),(c.H_Z,c.L_Z)):
        args=(H,.09,5,.9 if adaptive else 1.,.9 if adaptive else 1.,adaptive,None,osd)
        ref=BBCodeDampedBP(*args); native=NativeBP(*args); cpu=C_BP(*args)
        for j in range(8):
            e=(rng.random(c.n_qubits)<.09).astype(int) if j else np.zeros(c.n_qubits,int)
            s=H@e%2
            a,ok,t=ref.decode(s,True)
            b,bok,bt=native.decode(s,True)
            assert (ok,t,ref.osd_used)==(bok,bt,native.osd_used)
            np.testing.assert_array_equal(a,b)
            np.testing.assert_array_equal(ref.posterior_history,native.posterior_history)
            b,bok,bt=cpu.decode(s,True)
            assert (ok,t,ref.osd_used)==(bok,bt,cpu.osd_used)
            np.testing.assert_allclose(ref.posterior_history,cpu.posterior_history,atol=1e-10,rtol=1e-10)
            if bok: np.testing.assert_array_equal(H@b%2,s)
            if ref.osd_used:
                la,lb=ref.posterior_history[-1],cpu.posterior_history[-1]
                # Isolate OSD from floating-point differences in BP, both directions.
                np.testing.assert_array_equal(ref.osd0(s,la),cpu.osd0(s,la))
                np.testing.assert_array_equal(ref.osd0(s,lb),cpu.osd0(s,lb))
            if not np.array_equal(a,b):
                assert ref.osd_used and cpu.osd_used
                assert not np.array_equal(get_osd_order(la),get_osd_order(lb))
                msg=(f'Raw LLR C/Python mismatch: code={choice}, sample={j}, '
                     f'max LLR diff={np.max(np.abs(la-lb)):.3g}, '
                     f'logical difference={(L@((a+b)%2)%2).tolist()}')
                if os.environ.get('STRICT_C')=='1': pytest.fail(msg)
                warnings.warn(msg, RuntimeWarning)
