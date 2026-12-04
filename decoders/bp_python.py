from pathlib import Path
import time
import numpy as np
import matplotlib.pyplot as plt
from scipy.sparse import csr_matrix
from bb_code_visualizer import rref
from .utils import get_osd_order

MODES = [
    dict(name='Standard BP', alpha=1.0, scale=1.0, adaptive=False, color='red', style='--'),
    dict(name='Scaling Only', alpha=1.0, scale=0.9, adaptive=False, color='orange', style='-.'),
    dict(name='Adaptive Damping Only', alpha=0.9, scale=1.0, adaptive=True, color='blue', style=':'),
    dict(name='Scaling + Adaptive Damping', alpha=0.9, scale=0.9, adaptive=True, color='green', style='-'),
]


def _create_output_path(method_name, extension, out=None):
    output_dir = Path(out) if out is not None else Path(__file__).resolve().parent / 'results_bb_code'
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / f'{method_name}.{extension}'


def generate_error(code, p, rng):
    # I=0, X=1, Z=2, Y=3；Y 同時含 X 與 Z 分量。
    if not 0 <= p <= 1:
        raise ValueError('p 必須介於 0 與 1')
    error = rng.choice([0, 1, 2, 3], size=code.n_qubits, p=[1-p, p/3, p/3, p/3])
    ex = ((error == 1) | (error == 3)).astype(int)
    ez = ((error == 2) | (error == 3)).astype(int)
    sx = np.asarray(code.H_Z @ ex % 2).ravel()
    sz = np.asarray(code.H_X @ ez % 2).ravel()
    return ex, ez, sx, sz


class BBCodeDampedBP:
    def __init__(self, H, error_rate, max_iter=100, damping_factor=1.0,
                 scaling_factor=1.0, adaptive_damping=False, track_qubit_idx=None, use_osd=False, osd_sort="llr"):
        self.H = csr_matrix(H, dtype=int)
        self.H.sum_duplicates()
        self.H.data %= 2
        self.H.eliminate_zeros()
        self.n_checks, self.n_bits = self.H.shape
        if not 0 <= error_rate <= 1 or max_iter < 1:
            raise ValueError('需要 0 <= p <= 1 且 max_iter >= 1')
        if not 0 < damping_factor <= 1 or scaling_factor <= 0:
            raise ValueError('alpha 必須在 (0,1]，scale 必須大於 0')
        if adaptive_damping and damping_factor < 0.5:
            raise ValueError('adaptive alpha 初始值不可低於下限 0.5')
        if track_qubit_idx is not None and not 0 <= track_qubit_idx < self.n_bits:
            raise ValueError('track_qubit_idx 超出範圍')
        self.p, self.max_iter = error_rate, max_iter
        self.base_alpha, self.scale = damping_factor, scaling_factor
        self.adaptive_damping = adaptive_damping
        self.track_qubit_idx = track_qubit_idx
        self.llr_history = []
        self.cn_neighbors = [self.H[i].indices for i in range(self.n_checks)]
        H_csc = self.H.tocsc()
        self.vn_neighbors = [H_csc[:, j].indices for j in range(self.n_bits)]
        self.prev_deltas, self.edge_alphas = {}, {}
        self.posterior_history = None
        self.use_osd = use_osd
        self.osd_sort = osd_sort
        self.osd_used = False
        self.bp_converged = False

    def osd0(self, syndrome, llr):
        """Syndrome OSD-0: 最可能出錯的獨立欄優先，非 pivot 欄設為零。"""
        llr = np.asarray(llr, dtype=float) # llr存成小數點陣列
        syndrome = np.asarray(syndrome, dtype=np.uint8)
        if llr.shape != (self.n_bits,) or not np.isfinite(llr).all():
            raise ValueError('OSD LLR 不合法')
        order = get_osd_order(llr, self.osd_sort)
        # 根據排序結果重新排列 H 的 columns
        H = self.H.toarray().astype(np.uint8)
        H_ordered = H[:, order] # H[:, order]：保留 H 的所有列，但依 order 指定的順序重排欄位
        
        # np.column_stack：沿著欄的方向合併。若 H 的形狀是 (檢查數, 位元數)，結果 aug 的形狀就是 (檢查數, 位元數 + 1)
        aug = np.column_stack((H_ordered, syndrome))
        R, pivots = rref(aug)
        # 5. 如果 syndrome 欄成為 pivot，代表方程式無解
        if self.n_bits in pivots:
            raise RuntimeError('OSD syndrome 無解')
        r = len(pivots)
        pivot_error = R[:r, -1]
        # 非 pivot 的自由變數保持為 0
        final_error = np.zeros(self.n_bits, dtype=int)
        final_error[order[pivots]] = pivot_error
        
        if not np.array_equal(self.H.dot(final_error) % 2, syndrome):
            raise RuntimeError('OSD 內部 syndrome 驗證失敗')
        return final_error

    def decode(self, syndrome, record_all=False):
        syndrome = np.asarray(syndrome)
        if syndrome.shape != (self.n_checks,) or not np.all(np.isin(syndrome, [0, 1])):
            raise ValueError('syndrome 必須是正確長度的一維 0/1 陣列')
        self.llr_history = []
        self.osd_used = False
        self.bp_converged = False
        self.posterior_history = [] if record_all else None
        self.prev_deltas, self.edge_alphas = {}, {}
        # 傳入的是實體錯誤率 p；只在這裡轉換一次。
        p_safe = np.clip(self.p * 2/3, 1e-10, 1-1e-10)
        channel_llr = np.log((1-p_safe)/p_safe)
        estimated_error = np.zeros(self.n_bits, dtype=int)
        # 明確採用零 syndrome 時回傳 identity correction 的政策。
        if not syndrome.any():
            self.bp_converged = True
            return estimated_error, True, 0
        msg_cv = {(i, j): 0.0 for i in range(self.n_checks) for j in self.cn_neighbors[i]}
        self.prev_deltas = dict.fromkeys(msg_cv, 0.0)
        self.edge_alphas = dict.fromkeys(msg_cv, self.base_alpha)
        for actual_iter in range(1, self.max_iter + 1):
            # 1. VN Update：排除目標 CN 的訊息。
            msg_vc = {}
            for j in range(self.n_bits):
                total = channel_llr + sum(msg_cv[i, j] for i in self.vn_neighbors[j])
                for i in self.vn_neighbors[j]:
                    msg_vc[j, i] = total - msg_cv[i, j]
            # 2. CN Update：保留乘積相除，接近零時改為直接排除目標項。
            msg_cv_new = {}
            for i, neighbors in enumerate(self.cn_neighbors):
                vals = [np.tanh(msg_vc[j, i]/2) for j in neighbors]
                sign = -1 if syndrome[i] else 1
                product = 1.0
                for val in vals:
                    product *= val
                for a, j in enumerate(neighbors):
                    if abs(vals[a]) >= 1e-9:
                        term = product / vals[a]
                    else:
                        term = 1.0
                        for b, val in enumerate(vals):
                            if a != b:
                                term *= val
                    term = np.clip(term, -0.999999, 0.999999)
                    msg_cv_new[i, j] = self.scale * sign * 2*np.arctanh(term)
            # 3. Adaptive Damping：保留原本的更新規則。
            for key in msg_cv:
                delta = msg_cv_new[key] - msg_cv[key]
                if self.adaptive_damping:
                    if self.prev_deltas[key]*delta < 0:
                        self.edge_alphas[key] = max(0.5, self.edge_alphas[key]*0.85)
                    elif self.prev_deltas[key]*delta > 0:
                        self.edge_alphas[key] = min(1.0, self.edge_alphas[key]*1.15)
                    self.prev_deltas[key] = delta
                alpha = self.edge_alphas[key]
                msg_cv[key] = alpha * msg_cv_new[key] + (1-alpha) * msg_cv[key]
            # 4. Decision：紀錄本輪更新後真正用於硬判決的 LLR。
            posterior = np.array([channel_llr + sum(msg_cv[i, j] for i in self.vn_neighbors[j])
                                  for j in range(self.n_bits)])
            if self.track_qubit_idx is not None:
                self.llr_history.append(posterior[self.track_qubit_idx])
            if record_all:
                self.posterior_history.append(posterior)
            estimated_error = (posterior < 0).astype(int)
            if np.array_equal(self.H.dot(estimated_error) % 2, syndrome):
                self.bp_converged = True
                return estimated_error, True, actual_iter
        if self.use_osd:
            self.osd_used = True
            correction = self.osd0(syndrome, posterior)
            if correction is not None:
                return correction, True, self.max_iter
        return estimated_error, False, self.max_iter


