from pathlib import Path
import time
import numpy as np
import matplotlib.pyplot as plt
from scipy.sparse import csr_matrix
from bb_code_visualizer import BBCodeStructure, PRESETS, rref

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
        if self.osd_sort == 'llr':
            order = np.argsort(llr, kind='stable') # np.argsort 回傳排序後的索引，kind='stable' 表示遇到相同值時，保留它們原本的先後順序
        elif self.osd_sort == 'abs':
            # 保留上傳版的 abs descending 作為對照，不是主要 OSD 策略。
            order = np.argsort(-np.abs(llr), kind='stable')
        else:
            raise ValueError('未知 OSD 排序')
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


def make_decoder(H, p, max_iter, mode, track=None):
    return BBCodeDampedBP(H, p, max_iter, mode['alpha'], mode['scale'], mode['adaptive'], track, mode.get('osd', False), mode.get('osd_sort', 'llr'))


def logical_failure(code, ex, ez, cx, cz):
    # 只在兩個 syndrome 都符合時呼叫。依賴完整且正確的 logical bases。
    rx, rz = (ex + cx) % 2, (ez + cz) % 2
    return bool(np.any(code.L_Z @ rx % 2) or np.any(code.L_X @ rz % 2))


def finish_plot(fig, path, show):
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches='tight')
    print(f'圖片已儲存至：{path}')
    if show:
        plt.show()
    plt.close(fig)


def run_method_1_trajectory_tracking(choice, p=0.09, max_iter=100, min_sign_changes=3, max_seeds=1000, out=None, show=True):
    print(f'\n=== 方法一：LLR 震盪軌跡追蹤 [p={p}] ===')
    code = BBCodeStructure(choice)
    selected = None
    # 每個 seed 先產生同一份 Pauli 樣本，再獨立檢查 X、Z。
    for seed in range(max_seeds):
        ex, ez, sx, sz = generate_error(code, p, np.random.default_rng(seed))
        
        # if sx.sum() + sz.sum() < 4: continue
        
        # 同一 seed 中 X 優先；只選標準 BP 失敗、優化 BP 成功的分量。
        for component, H, L, error, syndrome in (('X', code.H_Z, code.L_Z, ex, sx), ('Z', code.H_X, code.L_X, ez, sz)):
            if not syndrome.any(): continue
            std = make_decoder(H, p, max_iter, MODES[0])
            _, std_ok, _ = std.decode(syndrome, record_all=True)
            if std_ok: continue
            opt = make_decoder(H, p, max_iter, MODES[-1])
            correction, opt_ok, _ = opt.decode(syndrome)
            if not opt_ok: continue
            # 優化 BP 的此分量還必須沒有 logical error。
            if np.any(L @ ((error + correction) % 2) % 2): continue
            histories = np.asarray(std.posterior_history)
            for q in np.flatnonzero((error == 1) & (correction == 1)):
                history = histories[:, q]
                signs = np.sign(history)
                signs = signs[signs != 0]
                changes = np.count_nonzero(signs[1:] != signs[:-1])
                if changes >= min_sign_changes:
                    selected = (seed, component, H, syndrome.copy(), int(q), int(changes), error.copy(), L)
                    break
            if selected is not None: break
        if selected is not None: break
    if selected is None:
        msg = f'前 {max_seeds} 個 seed 無符合案例；可增加搜尋數或調整震盪門檻，不代表優化無效。'
        path = _create_output_path('method_1_llr_trajectory', 'md', out)
        path.write_text('# 方法一：LLR 震盪軌跡追蹤\n\n'+msg+'\n', encoding='utf-8')
        print(msg)
        return
    seed, component, H, syndrome, track, changes, error, L = selected
    print(f'seed={seed}, component={component}, qubit={track}, syndrome weight={syndrome.sum()}, sign changes={changes}')
    fig, ax = plt.subplots(figsize=(10, 6))
    for mode in MODES:
        decoder = make_decoder(H, p, max_iter, mode, track)
        correction, success, iters = decoder.decode(syndrome)
        status = ('Logical error' if np.any(L @ ((error+correction)%2) % 2) else 'Success') if success else 'Non-converged'
        x = np.arange(1, len(decoder.llr_history)+1)
        ax.plot(x, decoder.llr_history, label=f"{mode['name']} ({status}, {iters})", color=mode['color'], linestyle=mode['style'], linewidth=2)
        if len(x):
            ax.scatter(x[-1], decoder.llr_history[-1], color=mode['color'], s=20)
    ax.axhline(0, color='black', linewidth=1)
    ax.set(title=f'{component} component: Qubit {track} (p={p}, seed={seed})', xlabel='Iteration', ylabel='Posterior LLR')
    ax.grid(alpha=0.4); ax.legend()
    finish_plot(fig, _create_output_path('method_1_llr_trajectory', 'png', out), show)


def make_samples(code, p, num_trials, seed, filtered=False):
    if num_trials < 1 or (filtered and p == 0):
        raise ValueError('num_trials 必須為正；p=0 不可篩選非零 syndrome')
    rng = np.random.default_rng(seed)
    samples = []
    attempts = 0
    while len(samples) < num_trials:
        attempts += 1
        if attempts > max(10000, num_trials*1000):
            raise RuntimeError('有效樣本過少，請檢查 p 或篩選條件')
        sample = generate_error(code, p, rng)
        if filtered and not (sample[2].any() or sample[3].any()):
            continue
        samples.append(sample)
    return samples


def run_method_2_heatmap_scan(choice, p=0.09, num_trials=30, max_iter=100,
                              seed=2026, filtered=False, out=None, show=True):
    print(f'\n=== 方法二：參數熱力圖 [p={p}, N={num_trials}, seed={seed}, filtered={filtered}] ===')
    code = BBCodeStructure(choice)
    samples = make_samples(code, p, num_trials, seed, filtered)
    alpha_range = scale_range = np.round(np.linspace(0.6, 1.0, 5), 2)
    # X/Z 未收斂率與整體失敗率分開統計。
    rates = np.zeros((3, len(alpha_range), len(scale_range)))
    for i, alpha in enumerate(alpha_range):
        for j, scale in enumerate(scale_range):
            mode = dict(alpha=alpha, scale=scale, adaptive=True)
            dx = make_decoder(code.H_Z, p, max_iter, mode)
            dz = make_decoder(code.H_X, p, max_iter, mode)
            fx = fz = total_fail = 0
            for ex, ez, sx, sz in samples:
                cx, okx, _ = dx.decode(sx)
                cz, okz, _ = dz.decode(sz)
                fx += not okx; fz += not okz
                total_fail += (not (okx and okz)) or logical_failure(code, ex, ez, cx, cz)
            rates[:, i, j] = np.array([fx, fz, total_fail])/len(samples)
            print(f'alpha={alpha:.2f}, scale={scale:.2f}: X={fx/num_trials:.1%}, Z={fz/num_trials:.1%}, total={total_fail/num_trials:.1%}')
    best = np.unravel_index(np.argmin(rates[2]), rates[2].shape)
    print(f'整體失敗率最低（同分取第一格）：alpha={alpha_range[best[0]]}, scale={scale_range[best[1]]}, rate={rates[2][best]:.1%}')
    for component, values, label in zip(('x', 'z', 'total'), rates, ('X non-convergence rate', 'Z non-convergence rate', 'Total decoding failure rate')):
        fig, ax = plt.subplots(figsize=(8, 6))
        im = ax.imshow(values, origin='lower', cmap='viridis_r', aspect='auto', vmin=0, vmax=1)
        fig.colorbar(im, ax=ax, label=label)
        ax.set_xticks(np.arange(len(scale_range)), labels=scale_range)
        ax.set_yticks(np.arange(len(alpha_range)), labels=alpha_range)
        ax.set(title=f'{label} (p={p}, N={num_trials})', xlabel='Scaling factor', ylabel='Initial adaptive alpha')
        for i in range(len(alpha_range)):
            for j in range(len(scale_range)):
                ax.text(j, i, f'{values[i,j]:.2f}', ha='center', va='center', color='white' if values[i,j] > 0.5 else 'black')
        finish_plot(fig, _create_output_path(f'method_2_heatmap_{component}', 'png', out), show)
    print('\n=== 方法二：最佳 AD+SF 參數（最低總失敗率，同分取第一格） ===')
    print(f'ad_alpha = {alpha_range[best[0]]:.2f}')
    print(f'ad_scale = {scale_range[best[1]]:.2f}')
    print(f'ad_max_iter = {max_iter}')
    print(f'總失敗率 = {rates[2][best]:.2%}')
    print('請手動將以上參數填入 run_method_3_comparison()。')
    return float(alpha_range[best[0]]), float(scale_range[best[1]])


# 方法三：手動填入方法二與方法四選出的參數，不再自動調參。
def run_method_3_comparison(choice, p=0.09, num_trials=1000,
                            seed=2027, filtered=False, out=None):
    ad_alpha = 0.9       # 方法二選出的 alpha
    ad_scale = 0.9       # 方法二選出的 scaling factor
    ad_max_iter = 100    # 應與方法二的 max_iter 相同
    osd_max_iter = 50    # 方法四選出的 max_iter（目前只是預設值）
    modes = [
        dict(name='Scaling + Adaptive Damping', alpha=ad_alpha, scale=ad_scale,
             adaptive=True, osd=False, max_iter=ad_max_iter),
        dict(name='Standard BP + OSD-0', alpha=1.0, scale=1.0,
             adaptive=False, osd=True, max_iter=osd_max_iter),
    ]
    print('\n=== 方法三：固定參數 AD+SF vs BP+OSD-0 ===')
    return evaluate_modes(BBCodeStructure(choice), choice, p, num_trials,
                          seed, filtered, out, modes, 3)


# 方法四：同一批調參樣本，測試各種 BP 迭代上限。
def run_method_4_osd_scan(choice, p=0.09, num_trials=100,
                          seed=2026, filtered=False, out=None, show=True):
    iter_candidates = [10, 30, 50, 100]  # 可手動修改
    candidates = sorted(set(iter_candidates))
    if not candidates or min(candidates) < 1:
        raise ValueError('max_iter 候選值必須為正整數')
    modes = [dict(name=f'BP+OSD-0 (T={t})', alpha=1.0, scale=1.0,
                  adaptive=False, osd=True, max_iter=t) for t in candidates]
    print('\n=== 方法四：BP+OSD-0 max_iter 搜尋 ===')
    stats = evaluate_modes(BBCodeStructure(choice), choice, p, num_trials,
                           seed, filtered, out, modes, 4)
    ler = [stats[m['name']][1]/num_trials for m in modes]
    failure = [sum(stats[m['name']][:2])/num_trials for m in modes]
    latency = [1000*stats[m['name']][4]/num_trials for m in modes]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(candidates, np.array(ler)*100, 'o-', label='Logical error rate')
    ax.plot(candidates, np.array(failure)*100, 'x--', label='Total failure rate')
    ax.set(xlabel='BP max_iter', ylabel='Error rate (%)', xticks=candidates)
    ax.grid(alpha=0.3)
    ax2 = ax.twinx()
    ax2.plot(candidates, latency, 's-', color='tab:orange', label='Mean latency')
    ax2.set_ylabel('Mean decode latency (ms/sample)')
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [line.get_label() for line in lines])
    finish_plot(fig, _create_output_path('method_4_osd_scan', 'png', out), show)
    return stats


def evaluate_modes(code, choice, p, num_trials, seed, filtered, out, modes, method):
    samples = make_samples(code, p, num_trials, seed, filtered)
    stats = {}
    outcomes = {}
    for mode in modes:
        dx = make_decoder(code.H_Z, p, mode['max_iter'], mode)
        dz = make_decoder(code.H_X, p, mode['max_iter'], mode)
        nc = le = parallel = sequential = bp_fail = osd_calls = osd_samples = osd_rescued = 0
        elapsed = 0.0
        failed = []
        for i, (ex, ez, sx, sz) in enumerate(samples, 1):
            start = time.perf_counter()
            cx, okx, ix = dx.decode(sx)
            cz, okz, iz = dz.decode(sz)
            elapsed += time.perf_counter()-start
            parallel += max(ix, iz)
            sequential += ix + iz
            bp_fail += not (dx.bp_converged and dz.bp_converged)
            used = dx.osd_used or dz.osd_used
            osd_calls += int(dx.osd_used) + int(dz.osd_used)
            osd_samples += int(used)
            # syndrome 一致才可以用 logical operator 排除 trivial error。
            bad = True
            if not (okx and okz):
                nc += 1
            elif logical_failure(code, ex, ez, cx, cz):
                le += 1
            else:
                bad = False
                osd_rescued += int(used)
            failed.append(bad)
            if i % 25 == 0:
                print(f"{mode['name']}: {i}/{num_trials}")
        name = mode['name']
        outcomes[name] = np.array(failed, dtype=bool)
        stats[name] = (nc, le, parallel, sequential, elapsed, bp_fail, osd_calls, osd_samples, osd_rescued)
    # Markdown 報告：依照用途拆分表格，不儲存逐組調參紀錄。
    def table(headers, rows):
        return [
            '| ' + ' | '.join(headers) + ' |',
            '| ' + ' | '.join([':---'] + ['---:'] * (len(headers)-1)) + ' |',
            *['| ' + ' | '.join(map(str, row)) + ' |' for row in rows],
            '',
        ]

    title = 'AD+SF 與 BP+OSD-0 固定參數比較' if method == 3 else 'BP+OSD-0 max_iter 搜尋'
    report = [f'# 方法{method}：{title}', '', '## 1. 實驗設定', '']
    report += table(['項目', '設定值'], [
        ('BB code', choice), ('實體錯誤率 p', f'{p:.2%}'),
        ('正式測試樣本數' if method == 3 else '調參樣本數', num_trials),
        ('正式測試 seed' if method == 3 else '調參 seed', seed),
        ('樣本篩選', '至少一個非零 syndrome' if filtered else '不篩選'),
    ])
    report += ['## 2. 固定參數' if method == 3 else '## 2. 候選參數', '']
    report += table(['解碼方法', 'Max iter', '初始 alpha', 'Scale', 'AD', 'OSD-0'], [
        (m['name'], m['max_iter'], f"{m['alpha']:.2f}", f"{m['scale']:.2f}",
         '是' if m['adaptive'] else '否', '是' if m.get('osd', False) else '否') for m in modes
    ])
    report += ['## 3. 解碼準確率', '']
    report += table(['解碼方法', '未收斂率', 'Logical error rate', '總失敗率', '成功率'], [
        (name, f'{nc/num_trials:.2%}', f'{le/num_trials:.2%}',
         f'{(nc+le)/num_trials:.2%}', f'{(num_trials-nc-le)/num_trials:.2%}')
        for name, (nc, le, par, seq, elapsed, bp_fail, calls, used, rescued) in stats.items()
    ])
    report += ['## 4. 解碼效率', '']
    report += table(['解碼方法', '平均 Max iter (X/Z)', '平均 Sum iter (X+Z)', '平均 CPU 時間 (ms/樣本)'], [
        (name, f'{par/num_trials:.2f}', f'{seq/num_trials:.2f}', f'{1000*elapsed/num_trials:.3f}')
        for name, (nc, le, par, seq, elapsed, bp_fail, calls, used, rescued) in stats.items()
    ])
    if method in (3, 4):
        report += ['## 5. OSD 使用統計', '']
        report += table(['解碼方法', 'BP 未收斂率', 'OSD 呼叫次數', 'OSD 觸發樣本數', 'OSD 觸發後成功樣本數'], [
            (name, f'{bp_fail/num_trials:.2%}', calls, used, rescued)
            for name, (nc, le, par, seq, elapsed, bp_fail, calls, used, rescued) in stats.items()
        ])
    if method == 3:
        ad = outcomes['Scaling + Adaptive Damping']
        osd = outcomes['Standard BP + OSD-0']
        report += ['## 6. 相同樣本配對比較', '']
        report += table(['AD 結果', 'BP+OSD-0 結果', '樣本數', '占比'], [
            (a, b, count, f'{count/num_trials:.2%}') for a, b, count in [
                ('成功', '成功', np.count_nonzero(~ad & ~osd)),
                ('成功', '失敗', np.count_nonzero(~ad & osd)),
                ('失敗', '成功', np.count_nonzero(ad & ~osd)),
                ('失敗', '失敗', np.count_nonzero(ad & osd)),
            ]
        ])
        report += [f'**總失敗率差異（OSD − AD）：{100*(osd.mean()-ad.mean()):+.2f} 個百分點**', '',
                   '負值代表 BP+OSD-0 的總失敗率較低。', '']
    if method == 4:
        # 優先最低總失敗率（避免未收斂被誤認為低 LER），同分取最低實測延遲。
        best = min(modes, key=lambda m: (sum(stats[m['name']][:2]),
                                          stats[m['name']][4], m['max_iter']))
        nc, le, _, _, elapsed, *_ = stats[best['name']]
        report += ['## 6. 建議 max_iter', '',
                   f"**max_iter = {best['max_iter']}**", '',
                   f'- Logical error rate：{le/num_trials:.2%}',
                   f'- 總失敗率：{(nc+le)/num_trials:.2%}',
                   f'- 平均延遲：{1000*elapsed/num_trials:.3f} ms/樣本',
                   '- 選擇規則：最低總失敗率優先，同分取最低實測平均延遲，再取較小 max_iter。',
                   '- 請依表格權衡速度與錯誤率，再手動填入方法三。', '']
    report += [f'## 7. 指標說明' , '',
               '- 未收斂率：最終至少一個 X/Z syndrome 不一致的樣本比例。',
               '- Logical error rate：syndrome 一致但仍有 logical error 的樣本數除以全部測試樣本數。',
               '- 總失敗率 = 未收斂率 + Logical error rate。',
               '- 成功率 = 1 − 總失敗率。',
               '- Max iter：每個樣本 X/Z 迭代次數的最大值，再取平均；不代表實際平行執行時間。',
               '- Sum iter：每個樣本 X/Z 迭代次數的總和，再取平均。兩項迭代指標均不包含 OSD 消去運算。',
               '- CPU 時間：X/Z 依序解碼的平均時間，包含 OSD，不含 decoder 建構與 logical error 檢查。']
    if method in (3, 4):
        report += ['- BP 未收斂率：使用 OSD 前，至少一個 X/Z 分量的 BP 未收斂。',
                   '- OSD 呼叫次數：X/Z 分量分開計算，同一樣本最多呼叫兩次。',
                   '- OSD 觸發樣本數：至少一個分量使用 OSD 的樣本數。',
                   '- OSD 觸發後成功樣本數：使用 OSD 且最終兩個分量均成功、無 logical error 的樣本數。']
    text = '\n'.join(report)
    print(text)
    path = _create_output_path(f'method_{method}_{"osd_comparison" if method == 3 else "osd_scan"}_{"filtered" if filtered else "all"}', 'md', out)
    path.write_text(text+'\n', encoding='utf-8')
    print(f'Markdown 結果已儲存至：{path}')
    return stats


def main():
    # 共用實驗設定：直接修改程式，不需要命令列參數。
    p = 0.09
    filtered = False
    tune_seed = 2026
    test_seed = 2027
    if tune_seed == test_seed:
        raise ValueError('調參與正式測試 seed 必須不同')

    for key, preset in PRESETS.items():
        print(key, 'BB', preset[-1], 'l,m=', preset[:2])
    while True:
        choice = input('選擇 BB code：').strip()
        if choice in PRESETS:
            break
        print('無效 BB code 選項，請重新輸入。')
    while True:
        print('\n1. LLR 軌跡追蹤\n2. AD+SF 參數熱力圖\n3. AD+SF vs BP+OSD-0 正式比較\n4. BP+OSD-0 max_iter 搜尋\n5. 離開')
        method = input('選擇方法：').strip()
        if method == '1':
            run_method_1_trajectory_tracking(choice, p=p)
        elif method == '2':
            run_method_2_heatmap_scan(choice, p=p, seed=tune_seed, filtered=filtered)
        elif method == '3':
            run_method_3_comparison(choice, p=p, seed=test_seed, filtered=filtered)
        elif method == '4':
            run_method_4_osd_scan(choice, p=p, seed=tune_seed, filtered=filtered)
        elif method == '5':
            break
        else:
            print('輸入錯誤')


if __name__ == '__main__':
    main()
