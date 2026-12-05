# QEC Decoder — 原始 LLR CPU 版本

保留使用者提供的 `bb_code_visualizer.py`（原檔逐位元複製），支援 [[36,4,4]]、[[72,12,6]]、[[144,12,12]]。不含 GPU 或 Numba。原始 Python BP 的數學規則、OSD-0 增廣矩陣、Pauli 樣本與 logical error 判斷均保留。

## Backend

修改 `main.py` 的 `BACKEND`（預設 `native`）：

| Backend | BP                     | OSD-0                    |
| ------- | ---------------------- | ------------------------ |
| python  | 原始 Python              | NumPy RREF               |
| native  | 原始 Python（繼承同一 decode） | C uint64 bit-packed RREF |
| c       | C float64              | C uint64 bit-packed RREF |

`native` 不再使用 Numba，因此 BP 不會有先前 JIT 的加速幅度；它只加速 OSD，且保留 Python BP 的原始 LLR。`c` 最適合追求速度，但跨語言 tanh/atanh 等可能引起極小浮點差異；原始排序下仍可能得到不同 logical correction。刪除 GPU/Numba 並不消除 C 與 Python 的差異。不要把 C 的 LER 自動視為 Python 的 LER。

三者共用 `decoders/utils.py` 的 `get_osd_order`，預設 `np.argsort(llr, kind='stable')`，不做 rounding、容差合併或量化。只有完全相等的 LLR 才依原索引順序保留。`abs` 模式留作舊有對照。`baseline/` 為未修改的歷史版本，不是第四種 backend。

## 安裝與執行

在專案根目錄：

```bash
python -m pip install -r requirements.txt
make native
make test
python main.py
make bench
```

Windows 使用 GCC/MinGW-w64，若無 make：

```bash
gcc -O3 -ffp-contract=off -shared decoders/osd_cpu.c -o decoders/osd_cpu.dll
gcc -O3 -ffp-contract=off -shared decoders/bp_cpu.c -o decoders/bp_cpu.dll -lm
python -m pytest -q
python -m benchmarks.compare
```

純 Python backend 不需編譯 DLL。C 版本禁止 fast-math 並關閉浮點乘加融合，但仍不保證逐位元相同。

## BB code 局部連接圖

`bb_local_graph.py` 支援 choice 1／2／3（36／72／144 qubits），可調整中心 qubit、鄰域深度與顯示的 X/Z checks。例如輸出 choice 1 中心 qubit 0 的局部連接圖：

```powershell
python bb_local_graph.py --n 36 --center 0 --depth 2 --channel both --output bb_code_36_local_graph.png --no-show
```

`--n` 接受 `36`、`72` 或 `144`；若省略 `--output`，只顯示圖而不儲存。

## 實驗操作

選擇 BB code，再選 1 LLR 軌跡、2 AD+SF 參數熱力圖、3 固定參數正式比較、4 OSD max_iter 搜尋、5 離開。方法二使用 `tune_seed` 起始的五個連續 seed，各自輸出帶有 `_<seed>` 後綴的熱力圖，並產生五 seed 總失敗率彙整 Markdown。彙整條件門檻可在 `main.py` 的 `METHOD_2_MAX_TOTAL_FAILURE_RATE` 修改（預設 40%，需每個 seed 都嚴格低於門檻）；總失敗率包含未收斂及 syndrome 收斂後的 logical error。方法二也會印出最佳 alpha/scale；方法四印出候選結果與推薦 max_iter；手動將它們填入 `run_method_3_comparison()`。方法三使用相同 1000 組樣本，各跑一次。方法二、三、四預設不篩選 syndrome。方法三、四輸出 Markdown 至 `results_bb_code/<backend>/`，方法二的五 seed 彙整也輸出在該 backend 目錄；逐組調參進度留在終端。時間為 X/Z 循序解碼的平均時間（包含 OSD）。

## 測試與研究可靠性

`make test` 測試三種 BB code、AD+SF 和 BP+OSD，以及原始 LLR 排序。Python/native 必須 correction、狀態、迭代及 LLR 完全一致；C 必須狀態、迭代一致、LLR 在測試容差內、成功時 syndrome 正確，且給定同一 LLR 時兩種 OSD 必須完全一致。若 C correction 不同，必須證明其 OSD 排序不同並印出 warning（含 logical difference）；此測試不是宣稱 C 完全等價。

若要求 C correction 也完全一致，啟用嚴格模式：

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

`make bench` 對三種碼各測 100 個相同的單分量樣本，印出延遲、加速倍率、LER、未收斂率、correction 差異及 logical difference。正式研究仍應使用更多樣本及多組 seed，並比較原始排序下的跨 backend LER。測試容差只用於測試 LLR 數值，不用於實際解碼或排序。

GitHub Actions 在 Linux 上編譯並測試。Windows 尚需實機驗證。
