from pathlib import Path
import time
import numpy as np
import matplotlib.pyplot as plt
from scipy.sparse import csr_matrix
from bb_code_visualizer import BBCodeStructure, PRESETS, rref

MODES = [
    dict(name='Standard BP', alpha=1.0, scale=1.0, adaptive=False, color='red', style='--'),
    dict(name='Scaling Only', alpha=1.0, scale=0.9, adaptive=False, color='orange', style='-.'),
    dict(name='Adaptive Damping Only', alpha=0.8, scale=1.0, adaptive=True, color='blue', style=':'),
    dict(name='Scaling + Adaptive Damping', alpha=0.9, scale=0.9, adaptive=True, color='green', style='-'),
]
METHOD_2_SEED_COUNT = 5
METHOD_2_MAX_TOTAL_FAILURE_RATE = 0.26
METHOD_3_SEED_COUNT = 10


def _create_output_path(method_name, extension, out=None):
    output_dir = Path(out) if out is not None else Path(__file__).resolve().parent / 'results_bb_code' / BACKEND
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


# 修改此處即可切換解碼核心，不新增互動選項。
BACKEND = 'c'  # python / native / c (native 保留原始 Python BP LLR)
from decoders.bp_python import BBCodeDampedBP

def make_decoder(H, p, max_iter, mode, track=None):
    cls = BBCodeDampedBP
    if BACKEND == 'native':
        from decoders.native import NativeBP as cls
    elif BACKEND == 'c':
        from decoders.native import C_BP as cls
    elif BACKEND != 'python':
        raise ValueError('Unknown backend')
    return cls(H, p, max_iter, mode['alpha'], mode['scale'], mode['adaptive'], track, mode.get('osd', False), mode.get('osd_sort', 'llr'))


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


def make_samples(code, p, num_trials, seed, filtered=False, unlimited_attempts=False):
    if num_trials < 1 or (filtered and p == 0):
        raise ValueError('num_trials 必須為正；p=0 不可篩選 syndrome weight >= 3')
    if filtered and (code.H_X.shape[0] < 3 or code.H_Z.shape[0] < 3):
        raise ValueError('X、Z syndrome 的長度都必須至少為 3 才能使用此篩選條件')
    rng = np.random.default_rng(seed)
    samples = []
    attempts = 0
    while len(samples) < num_trials:
        attempts += 1
        if not unlimited_attempts and attempts > max(10000, num_trials*1000):
            raise RuntimeError('有效樣本過少，請檢查 p 或篩選條件')
        sample = generate_error(code, p, rng)
        if filtered and (sample[2].sum() < 3 or sample[3].sum() < 3):
            if unlimited_attempts and attempts % 100000 == 0:
                print(f'篩選中：已嘗試 {attempts} 次，取得 {len(samples)}/{num_trials} 筆有效樣本')
            continue
        samples.append(sample)
    return samples


def _find_method_2_qualifying_parameters(seed_failure_rates, alpha_range, scale_range,
                                         max_total_failure_rate):
    if not 0 <= max_total_failure_rate <= 1:
        raise ValueError('總失敗率門檻必須介於 0 與 1')
    if len(seed_failure_rates) != METHOD_2_SEED_COUNT:
        raise ValueError(f'方法二報告必須包含 {METHOD_2_SEED_COUNT} 個 seed')

    expected_shape = (len(alpha_range), len(scale_range))
    for seed, values in seed_failure_rates.items():
        if np.shape(values) != expected_shape:
            raise ValueError(f'seed={seed} 的總失敗率矩陣形狀錯誤')

    qualifying = []
    for i, alpha in enumerate(alpha_range):
        for j, scale in enumerate(scale_range):
            rates = [float(seed_failure_rates[seed][i, j]) for seed in sorted(seed_failure_rates)]
            if all(rate < max_total_failure_rate for rate in rates):
                qualifying.append((float(alpha), float(scale), rates))
    return qualifying


def write_method_2_seed_failure_report(choice, p, num_trials, max_iter,
                                       seed_failure_rates, filtered=False, out=None):
    alpha_range = np.round(np.linspace(0.6, 1.0, 5), 2)
    scale_range = np.round(np.linspace(0.6, 1.0, 5), 2)
    qualifying = _find_method_2_qualifying_parameters(
        seed_failure_rates, alpha_range, scale_range, METHOD_2_MAX_TOTAL_FAILURE_RATE)
    seeds = sorted(seed_failure_rates)
    report = [
        '# 方法二：五種 seed 的低總失敗率參數組合',
        '',
        '## 實驗設定',
        '',
        f'- BB code：{choice}（{BBCodeStructure(choice).parameters}）',
        f'- Backend：{BACKEND}',
        f'- 實體錯誤率：{p:.2%}',
        f'- 每個 seed 樣本數：{num_trials}',
        f'- Max iter：{max_iter}',
        f'- Seed：{", ".join(map(str, seeds))}',
        f'- 樣本篩選：{"X、Z syndrome 各至少 3 個 1" if filtered else "不篩選"}',
        f'- 總失敗率門檻：< {METHOD_2_MAX_TOTAL_FAILURE_RATE:.2%}',
        '',
        '總失敗率 = 未收斂樣本數 + syndrome 收斂但有 logical error 的樣本數，再除以全部樣本數。',
        '',
        '## 符合條件的 alpha、scale 組合',
        '',
    ]
    if qualifying:
        headers = ['Alpha', 'Scale'] + [f'總失敗率 seed {seed}' for seed in seeds]
        report.extend([
            '| ' + ' | '.join(headers) + ' |',
            '| ' + ' | '.join(['---:'] * len(headers)) + ' |',
        ])
        for alpha, scale, rates in qualifying:
            row = [f'{alpha:.2f}', f'{scale:.2f}'] + [f'{rate:.2%}' for rate in rates]
            report.append('| ' + ' | '.join(row) + ' |')
    else:
        report.append('沒有任何參數組合在全部五個 seed 中都低於門檻。')
    report.append('')

    path = _create_output_path(
        f'method_2_five_seed_total_failure_choice_{choice}_{"filtered" if filtered else "all"}',
        'md', out)
    path.write_text('\n'.join(report), encoding='utf-8')
    print(f'五 seed 總失敗率報告已儲存至：{path}')
    return path


def run_method_2_heatmap_scan(choice, p=0.09, num_trials=1000, max_iter=100,
                              seed=2026, filtered=False, out=None, show=True,
                              return_failure_rates=False):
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
                has_logical_error = (okx and okz) and logical_failure(code, ex, ez, cx, cz)
                total_fail += (not (okx and okz)) or has_logical_error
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
        finish_plot(fig, _create_output_path(f'method_2_heatmap_{component}_{seed}', 'png', out), show)
    print('\n=== 方法二：最佳 AD+SF 參數（最低總失敗率，同分取第一格） ===')
    print(f'ad_alpha = {alpha_range[best[0]]:.2f}')
    print(f'ad_scale = {scale_range[best[1]]:.2f}')
    print(f'ad_max_iter = {max_iter}')
    print(f'總失敗率 = {rates[2][best]:.2%}')
    print('請手動將以上參數填入 run_method_3_comparison()。')
    result = (float(alpha_range[best[0]]), float(scale_range[best[1]]))
    return (*result, rates[2]) if return_failure_rates else result


# 方法三：手動填入方法二與方法四選出的參數，不再自動調參。
def run_method_3_comparison(choice, p=0.09, num_trials=10000,
                            tune_seed=2016, filtered=False, out=None, seed=None):
    if seed is not None:
        tune_seed = seed
    choice_parameters = {
        '1': (0.6, 2),
        '2': (0.7, 3),
        '3': (0.8, 5),
    }
    if choice not in choice_parameters:
        raise ValueError(f'無效的 BB code choice：{choice}')
    ad_alpha, osd_max_iter = choice_parameters[choice]
    ad_scale = 1.0       # 方法二選出的 scaling factor
    ad_max_iter = 100    # 應與方法二的 max_iter 相同
    standard_bp_max_iter = ad_max_iter  # 可改為獨立的標準 BP 迭代上限
    modes = [
        dict(name='Scaling + Adaptive Damping', alpha=ad_alpha, scale=ad_scale,
             adaptive=True, osd=False, max_iter=ad_max_iter),
        dict(name='Standard BP', alpha=1.0, scale=1.0,
             adaptive=False, osd=False, max_iter=standard_bp_max_iter),
        dict(name='Standard BP + OSD-0', alpha=1.0, scale=1.0,
             adaptive=False, osd=True, max_iter=osd_max_iter),
    ]
    code = BBCodeStructure(choice)
    seed_stats = {}
    print(f'\n=== 方法三：固定參數 AD+SF vs Standard BP vs BP+OSD-0 '
          f'[10 seeds: {tune_seed}-{tune_seed + METHOD_3_SEED_COUNT - 1}] ===')
    for i in range(METHOD_3_SEED_COUNT):
        seed = tune_seed + i
        print(f'\n--- 方法三 seed={seed} ({i + 1}/{METHOD_3_SEED_COUNT}) ---')
        samples = make_samples(code, p, num_trials, seed, filtered,
                               unlimited_attempts=True)
        if len(samples) != num_trials:
            raise RuntimeError(
                f'seed={seed} 有效樣本數錯誤：預期 {num_trials}，實際 {len(samples)}')
        seed_stats[seed] = evaluate_modes(code, choice, p, num_trials,
                                          seed, filtered, out, modes, 3,
                                          samples=samples)
    write_method_3_seed_summary(code, choice, p, num_trials, tune_seed,
                                filtered, out, modes, seed_stats)
    return seed_stats


def write_method_3_seed_summary(code, choice, p, num_trials, tune_seed,
                                filtered, out, modes, seed_stats):
    seeds = sorted(seed_stats)

    def table(headers, rows):
        return [
            '| ' + ' | '.join(headers) + ' |',
            '| ' + ' | '.join([':---'] + ['---:'] * (len(headers)-1)) + ' |',
            *['| ' + ' | '.join(map(str, row)) + ' |' for row in rows],
            '',
        ]

    report = [
        '# 方法三：十個 seed 統整比較',
        '',
        '## 1. 實驗設定',
        '',
    ]
    report += table(['項目', '設定值'], [
        ('BB code', str(code.parameters)),
        ('Backend', BACKEND),
        ('實體錯誤率 p', f'{p:.2%}'),
        ('每個 seed 樣本數', num_trials),
        ('Seed 範圍', f'{tune_seed}-{tune_seed + METHOD_3_SEED_COUNT - 1}'),
        ('Seed 列表', ', '.join(map(str, seeds))),
        ('樣本篩選', 'X、Z syndrome 各至少 3 個 1' if filtered else '不篩選'),
        ('OSD 排序', '原始 LLR，stable，不做四捨五入'),
    ])
    report += ['## 2. 固定參數', '']
    report += table(['解碼方法', 'Max iter', '初始 alpha', 'Scale', 'AD', 'OSD-0'], [
        (m['name'], m['max_iter'], f"{m['alpha']:.2f}", f"{m['scale']:.2f}",
         '是' if m['adaptive'] else '否', '是' if m.get('osd', False) else '否')
        for m in modes
    ])

    report += ['## 3. 十個 seed 總失敗率', '']
    headers = ['Seed'] + [m['name'] for m in modes]
    rows = []
    for seed in seeds:
        values = []
        for mode in modes:
            nc, le, *_ = seed_stats[seed][mode['name']]
            values.append(f'{(nc + le) / num_trials:.2%}')
        rows.append([seed, *values])
    report += table(headers, rows)

    report += ['## 4. 十個 seed 平均準確率與效率', '']
    accuracy_rows = []
    efficiency_rows = []
    osd_rows = []
    for mode in modes:
        name = mode['name']
        nc_rates = []
        le_rates = []
        total_rates = []
        success_rates = []
        par_iters = []
        seq_iters = []
        elapsed_rates = []
        bp_fail_rates = []
        osd_calls = []
        osd_samples = []
        osd_rescued = []
        for seed in seeds:
            nc, le, par, seq, elapsed, bp_fail, calls, used, rescued = seed_stats[seed][name]
            nc_rates.append(nc / num_trials)
            le_rates.append(le / num_trials)
            total_rates.append((nc + le) / num_trials)
            success_rates.append((num_trials - nc - le) / num_trials)
            par_iters.append(par / num_trials)
            seq_iters.append(seq / num_trials)
            elapsed_rates.append(1000 * elapsed / num_trials)
            bp_fail_rates.append(bp_fail / num_trials)
            osd_calls.append(calls / num_trials)
            osd_samples.append(used / num_trials)
            osd_rescued.append(rescued / num_trials)
        accuracy_rows.append([
            name,
            f'{np.mean(nc_rates):.2%}',
            f'{np.mean(le_rates):.2%}',
            f'{np.mean(total_rates):.2%}',
            f'{np.mean(success_rates):.2%}',
        ])
        efficiency_rows.append([
            name,
            f'{np.mean(par_iters):.2f}',
            f'{np.mean(seq_iters):.2f}',
            f'{np.mean(elapsed_rates):.3f}',
        ])
        osd_rows.append([
            name,
            f'{np.mean(bp_fail_rates):.2%}',
            f'{np.mean(osd_calls):.2f}',
            f'{np.mean(osd_samples):.2f}',
            f'{np.mean(osd_rescued):.2f}',
        ])
    report += table(
        ['解碼方法', '平均未收斂率', '平均 Logical error rate',
         '平均總失敗率', '平均成功率'],
        accuracy_rows)
    report += ['### 平均解碼效率', '']
    report += table(
        ['解碼方法', '平均 Max iter (X/Z)', '平均 Sum iter (X+Z)',
         '平均 CPU 時間 (ms/樣本)'],
        efficiency_rows)
    report += ['### 平均 OSD 使用統計', '']
    report += table(
        ['解碼方法', 'BP 未收斂率', '每樣本 OSD 呼叫次數',
         '每樣本 OSD 觸發數', '每樣本 OSD 成功救援數'],
        osd_rows)

    report += ['## 5. 三種方法的總失敗率差異', '']
    difference_rows = []
    pairs = (
        ('Standard BP', 'Scaling + Adaptive Damping'),
        ('Standard BP + OSD-0', 'Scaling + Adaptive Damping'),
        ('Standard BP + OSD-0', 'Standard BP'),
    )
    for second_name, first_name in pairs:
        differences = []
        for seed in seeds:
            nc1, le1, *_ = seed_stats[seed][first_name]
            nc2, le2, *_ = seed_stats[seed][second_name]
            differences.append(((nc2 + le2) - (nc1 + le1)) / num_trials)
        difference_rows.append([
            f'{second_name} − {first_name}',
            f'{np.mean(differences) * 100:+.2f}',
            f'{np.min(differences) * 100:+.2f}',
            f'{np.max(differences) * 100:+.2f}',
        ])
    report += table(['比較', '平均差異 (百分點)', '最小差異', '最大差異'],
                    difference_rows)
    report += [
        '',
        '負值代表後者的總失敗率較低。',
        '',
        '## 6. 個別 seed 報告',
        '',
    ]
    for seed in seeds:
        report.append(
            f'- seed {seed}：'
            f'`method_3_osd_comparison_{"filtered" if filtered else "all"}_seed_{seed}.md`')
    text = '\n'.join(report)
    path = _create_output_path(
        f'method_3_osd_comparison_{"filtered" if filtered else "all"}'
        f'_ten_seeds_{tune_seed}_{tune_seed + METHOD_3_SEED_COUNT - 1}',
        'md', out)
    path.write_text(text + '\n', encoding='utf-8')
    print(f'十 seed 統整 Markdown 結果已儲存至：{path}')
    return path


# 方法四：同一批調參樣本，測試各種 BP 迭代上限。
def run_method_4_osd_scan(choice, p=0.09, num_trials=1000,
                          seed=2026, filtered=False, out=None, show=True):
    iter_candidates = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100]  # 可手動修改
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


def evaluate_modes(code, choice, p, num_trials, seed, filtered, out, modes, method,
                   samples=None):
    if samples is None:
        samples = make_samples(code, p, num_trials, seed, filtered)
    if len(samples) != num_trials:
        raise RuntimeError(
            f'評估樣本數錯誤：預期 {num_trials}，實際 {len(samples)}')
    stats = {}
    outcomes = {}
    for mode in modes:
        dx = make_decoder(code.H_Z, p, mode['max_iter'], mode)
        dz = make_decoder(code.H_X, p, mode['max_iter'], mode)
        nc = le = parallel = sequential = bp_fail = osd_calls = osd_samples = osd_rescued = 0
        elapsed = 0.0
        failed = []
        # Warm up decoders outside timing; use same input but discard output.
        dx.decode(dx.H.toarray()[:, 0]); dz.decode(dz.H.toarray()[:, 0])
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

    title = 'AD+SF、Standard BP 與 BP+OSD-0 固定參數比較' if method == 3 else 'BP+OSD-0 max_iter 搜尋'
    report = [f'# 方法{method}：{title}', '', '## 1. 實驗設定', '']
    report += table(['項目', '設定值'], [
        ('BB code', str(code.parameters)), ('Backend', BACKEND), ('OSD 排序', '原始 LLR，stable，不做四捨五入'), ('實體錯誤率 p', f'{p:.2%}'),
        ('正式測試樣本數' if method == 3 else '調參樣本數', num_trials),
        ('正式測試 seed' if method == 3 else '調參 seed', seed),
        ('樣本篩選', 'X、Z syndrome 各至少 3 個 1' if filtered else '不篩選'),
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
        standard_bp = outcomes['Standard BP']
        osd = outcomes['Standard BP + OSD-0']
        report += ['## 6. 相同樣本配對比較', '']
        for first_name, first, second_name, second in (
            ('AD+SF', ad, 'Standard BP', standard_bp),
            ('AD+SF', ad, 'Standard BP+OSD-0', osd),
            ('Standard BP', standard_bp, 'Standard BP+OSD-0', osd),
        ):
            report += [f'### {first_name} vs {second_name}', '']
            report += table([f'{first_name} 結果', f'{second_name} 結果', '樣本數', '占比'], [
                (a, b, count, f'{count/num_trials:.2%}') for a, b, count in [
                    ('成功', '成功', np.count_nonzero(~first & ~second)),
                    ('成功', '失敗', np.count_nonzero(~first & second)),
                    ('失敗', '成功', np.count_nonzero(first & ~second)),
                    ('失敗', '失敗', np.count_nonzero(first & second)),
                ]
            ])
        report += [f'**總失敗率差異（Standard BP − AD+SF）：{100*(standard_bp.mean()-ad.mean()):+.2f} 個百分點**',
                   f'**總失敗率差異（BP+OSD-0 − AD+SF）：{100*(osd.mean()-ad.mean()):+.2f} 個百分點**',
                   f'**總失敗率差異（BP+OSD-0 − Standard BP）：{100*(osd.mean()-standard_bp.mean()):+.2f} 個百分點**', '',
                   '負值代表後者的總失敗率較低。', '']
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
    suffix = f'_seed_{seed}' if method == 3 else ''
    path = _create_output_path(
        f'method_{method}_{"osd_comparison" if method == 3 else "osd_scan"}'
        f'_{"filtered" if filtered else "all"}{suffix}',
        'md', out)
    # 方法三每個 seed 不再個別生成 MD；十 seed 結果統一由統整報告寫出。
    if method != 3:
        path.write_text(text+'\n', encoding='utf-8')
        print(f'Markdown 結果已儲存至：{path}')
    return stats


def main():
    # 共用實驗設定：直接修改程式，不需要命令列參數。
    p = 0.09
    filtered = False
    tune_seed = 2026
    method_3_tune_seed = 2016

    for key, preset in PRESETS.items():
        print(key, 'BB', preset[-1], 'l,m=', preset[:2])
    while True:
        choice = input('選擇 BB code：').strip()
        if choice in PRESETS:
            break
        print('無效 BB code 選項，請重新輸入。')
    while True:
        print('\n1. LLR 軌跡追蹤\n2. AD+SF 參數熱力圖\n3. AD+SF vs Standard BP vs BP+OSD-0 正式比較\n4. BP+OSD-0 max_iter 搜尋\n5. 離開')
        method = input('選擇方法：').strip()
        if method == '1':
            run_method_1_trajectory_tracking(choice, p=p)
        elif method == '2':
            seed_failure_rates = {}
            method_2_num_trials = 1000
            method_2_max_iter = 100
            for i in range(METHOD_2_SEED_COUNT):
                seed = tune_seed + i
                _, _, seed_failure_rates[seed] = run_method_2_heatmap_scan(
                    choice, p=p, num_trials=method_2_num_trials,
                    max_iter=method_2_max_iter, seed=seed, filtered=filtered,
                    return_failure_rates=True)
            write_method_2_seed_failure_report(
                choice, p, method_2_num_trials, method_2_max_iter,
                seed_failure_rates, filtered=filtered)
        elif method == '3':
            run_method_3_comparison(choice, p=p, tune_seed=method_3_tune_seed,
                                    filtered=filtered)
        elif method == '4':
            run_method_4_osd_scan(choice, p=p, seed=tune_seed, filtered=filtered)
        elif method == '5':
            break
        else:
            print('輸入錯誤')


if __name__ == '__main__':
    main()
