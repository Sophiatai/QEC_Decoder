# QEC Decoder — BB code BP / OSD 實驗程式

此專案用於 BB quantum LDPC code 的錯誤樣本產生、belief propagation (BP) 解碼、OSD-0 後處理與方法比較。主要互動入口是 `main.py`，支援三種 code：

| Choice | Qubits | Code |
| --- | ---: | --- |
| 1 | 36 | `[[36,4,4]]` |
| 2 | 72 | `[[72,12,6]]` |
| 3 | 144 | `[[144,12,12]]` |

`bb_code_visualizer.py` 提供 code 矩陣、logical basis 與 preset 定義。`decoders/` 提供 Python、native OSD 與 C BP 解碼器。沒有 GPU 或 Numba backend。

## 安裝與執行

在專案根目錄安裝依賴、編譯 native library、執行測試或啟動互動程式：

```bash
python -m pip install -r requirements.txt
make native
make test
python main.py
```

使用 Windows GCC/MinGW-w64 且沒有 `make` 時，可手動編譯：

```powershell
gcc -O3 -ffp-contract=off -shared decoders/osd_cpu.c -o decoders/osd_cpu.dll
gcc -O3 -ffp-contract=off -shared decoders/bp_cpu.c -o decoders/bp_cpu.dll -lm
python -m pytest -q
```

純 Python backend 不需要編譯 DLL。執行 `python main.py` 後，先輸入 BB code choice，再選擇實驗方法。

## `main.py` 的全域設定

啟動流程中的共用設定位於 `main()`：

| 設定 | 目前值 | 用途 |
| --- | --- | --- |
| `p` | `0.09` | 每個物理 qubit 的 depolarizing error rate |
| `filtered` | `False` | 是否只保留符合 syndrome 權重條件的樣本 |
| `tune_seed` | `2026` | 方法二、方法四的 seed 起點 |
| `method_3_tune_seed` | `2016` | 方法三的 seed 起點 |

若設 `filtered = True`，樣本必須同時符合：

- X syndrome 至少有 3 個 `1`。
- Z syndrome 至少有 3 個 `1`。

此處的 syndrome 是 X/Z 分量的 check 向量。方法二、四在超過抽樣上限後會明確報錯；方法三會持續重抽直到每個 seed 收足指定數量，篩選率低時每 100,000 次嘗試印出進度。

錯誤樣本依 `I/X/Z/Y` 機率 `[1-p, p/3, p/3, p/3]` 產生；Y error 同時包含 X 與 Z 分量。每個樣本會計算對應的 X、Z syndrome。

## Backend

在 `main.py` 修改 `BACKEND`（目前預設為 `c`）：

| Backend | BP | OSD-0 |
| --- | --- | --- |
| `python` | Python BP | NumPy RREF |
| `native` | Python BP | C uint64 bit-packed RREF |
| `c` | C float64 BP | C uint64 bit-packed RREF |

`native` 保留 Python BP 的原始 LLR，只加速 OSD。`c` 通常較快，但 C/Python 的浮點運算可能有極小差異，原始 LLR 排序下可能造成不同 correction 或 logical outcome；不要假設不同 backend 的 LER 完全相同。

三種 backend 共用 `decoders/utils.py` 的 OSD 排序，預設使用 `np.argsort(llr, kind='stable')`，不做 rounding、容差合併或量化；完全相同的 LLR 才依原索引排序。`abs` 排序模式保留作舊有對照。`baseline/` 是歷史版本，不是額外的 backend。

## 互動方法

啟動後的選單：

1. LLR 軌跡追蹤
2. AD+SF 參數熱力圖
3. AD+SF、Standard BP、BP+OSD-0 固定參數比較
4. BP+OSD-0 `max_iter` 搜尋
5. 離開

所有預設輸出存放於 `results_bb_code/<backend>/`；圖表以 300 DPI 儲存。可直接呼叫各個 `run_method_*` 函式並傳入 `out`，將輸出改存至指定目錄。

### 方法一：LLR 軌跡追蹤

方法一搜尋最多 1,000 個 seed，對每個錯誤樣本分別檢查 X/Z 分量。案例需符合：

- Standard BP 未收斂。
- Scaling + Adaptive Damping 成功收斂且沒有 logical error。
- 存在被錯誤及 correction 同時翻轉的 qubit，其 posterior LLR 符號至少改變 3 次。

找到案例後，繪出四種 BP 模式在該 qubit 上的 posterior LLR 軌跡，標示每種方法的狀態及迭代數。找不到案例時會輸出說明 Markdown。

四種模式及預設參數列於 `MODES`：

| 模式 | Initial alpha | Scale | Adaptive damping |
| --- | ---: | ---: | --- |
| Standard BP | 1.0 | 1.0 | 否 |
| Scaling Only | 1.0 | 0.9 | 否 |
| Adaptive Damping Only | 0.8 | 1.0 | 是 |
| Scaling + Adaptive Damping | 0.9 | 0.9 | 是 |

主要輸出為 `method_1_llr_trajectory.png`；無符合案例時輸出 `method_1_llr_trajectory.md`。

### 方法二：AD+SF 參數熱力圖

此方法以相同樣本掃描 `alpha` 與 `scale` 各五個值：`0.6, 0.7, 0.8, 0.9, 1.0`。掃描使用 adaptive damping，預設每個 seed 1,000 個樣本、`max_iter=100`。`main()` 會使用 seed `2026` 至 `2030`。

每個參數組合分別計算：

- X syndrome 未收斂率。
- Z syndrome 未收斂率。
- 總失敗率：未收斂，或 syndrome 收斂但有 logical error。

每個 seed 會輸出 X、Z、total 三張熱力圖，檔名包含 seed，例如 `method_2_heatmap_total_2026.png`。全部 seed 完成後，產生 `method_2_five_seed_total_failure_choice_<choice>_<all|filtered>.md`，列出所有 seed 的總失敗率都嚴格低於門檻的參數組合。門檻由 `METHOD_2_MAX_TOTAL_FAILURE_RATE` 控制，目前為 `0.26`（26%）。終端也會列印總失敗率最低的參數組合；同分時取掃描順序中第一組。

### 方法三：十個 seed 正式比較

方法三使用相同 seed、相同錯誤樣本，比較以下三種 decoder：

1. **Scaling + Adaptive Damping**：AD+SF，`scale=1.0`、`max_iter=100`。
2. **Standard BP**：`alpha=1.0`、`scale=1.0`、`max_iter=100`。
3. **Standard BP + OSD-0**：`alpha=1.0`、`scale=1.0`，使用 choice 對應的 OSD `max_iter`。

AD alpha 與 OSD `max_iter` 目前依 BB code choice 自動設定：

| Choice | AD `alpha` | BP+OSD-0 `max_iter` |
| --- | ---: | ---: |
| 1 | 0.6 | 2 |
| 2 | 0.7 | 3 |
| 3 | 0.8 | 5 |

`main()` 會執行 seed `2016` 至 `2025`，每個 seed 預設產生 10,000 筆有效樣本；因此預設總計 100,000 筆樣本。可透過 `run_method_3_comparison(..., num_trials=...)` 調整每個 seed 的樣本數。開啟篩選後，程式會重抽不符合條件的樣本，直到收滿數量；三種 decoder 共用同一批樣本。

每個 seed 的結果包含未收斂率、logical error rate、總失敗率、成功率、平均迭代數、CPU 時間、OSD 使用統計及配對結果。個別 seed Markdown 輸出目前已停用；全部 seed 完成後只產生統整報告：

- 不篩選：`method_3_osd_comparison_all_ten_seeds_2016_2025.md`
- 開啟篩選：`method_3_osd_comparison_filtered_ten_seeds_2016_2025.md`

統整報告列出每個 seed 的總失敗率、十個 seed 的平均準確率與效率，以及三種 decoder 間的總失敗率差異。

### 方法四：BP+OSD-0 `max_iter` 搜尋

方法四使用同一批樣本測試 `max_iter = 5, 10, ..., 100`（每 5 增加一次）。`main()` 預設使用 seed `2026`、1,000 個樣本。報告會列出每個候選值的準確率、迭代數、延遲與 OSD 統計；並以**最低總失敗率優先、同分取最低平均延遲、再取較小 `max_iter`**的規則推薦參數。

輸出：

- `method_4_osd_scan.png`：logical error rate、總失敗率及平均延遲曲線。
- `method_4_osd_scan_all.md` 或 `method_4_osd_scan_filtered.md`：候選值統計與建議。

## 指標定義

- **未收斂**：至少一個 X/Z syndrome 最終不符合。
- **Logical error**：兩個 syndrome 都符合，但 correction 後仍有 logical error。
- **總失敗率**：未收斂樣本數與 logical error 樣本數總和，除以全部樣本數。
- **成功率**：`1 − 總失敗率`。
- **BP 未收斂率**：在使用 OSD 前，至少一個 X/Z 分量的 BP 未收斂。
- **OSD 呼叫次數**：分 X/Z 計數，同一樣本最多呼叫兩次。
- **OSD 觸發樣本數**：至少一個分量呼叫 OSD 的樣本數。
- **OSD 觸發後成功樣本數**：有使用 OSD 且最終兩個分量都成功、沒有 logical error 的樣本數。
- **平均 Max iter (X/Z)**：每個樣本 X/Z 迭代次數的最大值再取平均；不等於平行執行時間。
- **平均 Sum iter (X+Z)**：每個樣本 X/Z 迭代次數總和再取平均。
- **CPU 時間**：X/Z 循序解碼平均時間，包含 OSD，不含 decoder 建構與 logical error 檢查。

## BB code 局部連接圖

`bb_local_graph.py` 可視覺化 choice 1／2／3 的局部連接圖，並設定中心 qubit、鄰域深度與 X/Z checks。以下範例輸出 choice 1、中心 qubit 0、深度 2 的圖：

```powershell
python bb_local_graph.py --n 36 --center 0 --depth 2 --channel both --output bb_code_36_local_graph.png --no-show
```

`--n` 接受 `36`、`72` 或 `144`。省略 `--output` 時只顯示圖，不儲存。

## 測試與研究可靠性

`make test` 測試三種 BB code、decoder consistency、OSD 排序、方法二報告與方法三 seed/參數設定。Python/native 必須 correction、狀態、迭代與 LLR 完全一致；C 必須狀態、迭代一致、LLR 在測試容差內、成功時 syndrome 正確，且給定同一 LLR 時兩種 OSD 必須完全一致。若 C correction 不同，測試會確認其 OSD 排序不同並印出 warning（含 logical difference）；這不是宣稱 C 完全等價。

若要求 C correction 也完全一致，可啟用嚴格模式：

```bash
# Linux/macOS
STRICT_C=1 python -m pytest -q
```

```powershell
# Windows PowerShell
$env:STRICT_C='1'
python -m pytest -q
Remove-Item Env:STRICT_C
```

`make bench` 會對三種碼各測 100 個相同的單分量樣本，列印延遲、加速倍率、LER、未收斂率、correction 差異及 logical difference。正式研究應使用更多樣本與多組 seed，並比較原始排序下的跨 backend LER。測試容差只用於比較 LLR 數值，不用於實際解碼或排序。

GitHub Actions 在 Linux 上編譯並測試；Windows 仍需實機驗證。
