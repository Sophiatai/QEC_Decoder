# 方法3：AD+SF、Standard BP 與 BP+OSD-0 固定參數比較

## 1. 實驗設定

| 項目 | 設定值 |
| :--- | ---: |
| BB code | (36, 4, 4) |
| Backend | c |
| OSD 排序 | 原始 LLR，stable，不做四捨五入 |
| 實體錯誤率 p | 9.00% |
| 正式測試樣本數 | 1000 |
| 正式測試 seed | 2025 |
| 樣本篩選 | 不篩選 |

## 2. 固定參數

| 解碼方法 | Max iter | 初始 alpha | Scale | AD | OSD-0 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Scaling + Adaptive Damping | 100 | 0.60 | 1.00 | 是 | 否 |
| Standard BP | 100 | 1.00 | 1.00 | 否 | 否 |
| Standard BP + OSD-0 | 2 | 1.00 | 1.00 | 否 | 是 |

## 3. 解碼準確率

| 解碼方法 | 未收斂率 | Logical error rate | 總失敗率 | 成功率 |
| :--- | ---: | ---: | ---: | ---: |
| Scaling + Adaptive Damping | 32.90% | 4.60% | 37.50% | 62.50% |
| Standard BP | 36.80% | 2.50% | 39.30% | 60.70% |
| Standard BP + OSD-0 | 0.00% | 26.20% | 26.20% | 73.80% |

## 4. 解碼效率

| 解碼方法 | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
| :--- | ---: | ---: | ---: |
| Scaling + Adaptive Damping | 37.84 | 48.11 | 0.350 |
| Standard BP | 39.27 | 50.20 | 0.332 |
| Standard BP + OSD-0 | 1.67 | 2.84 | 0.215 |

## 5. OSD 使用統計

| 解碼方法 | BP 未收斂率 | OSD 呼叫次數 | OSD 觸發樣本數 | OSD 觸發後成功樣本數 |
| :--- | ---: | ---: | ---: | ---: |
| Scaling + Adaptive Damping | 32.90% | 0 | 0 | 0 |
| Standard BP | 36.80% | 0 | 0 | 0 |
| Standard BP + OSD-0 | 59.20% | 841 | 592 | 337 |

## 6. 相同樣本配對比較

### AD+SF vs Standard BP

| AD+SF 結果 | Standard BP 結果 | 樣本數 | 占比 |
| :--- | ---: | ---: | ---: |
| 成功 | 成功 | 601 | 60.10% |
| 成功 | 失敗 | 24 | 2.40% |
| 失敗 | 成功 | 6 | 0.60% |
| 失敗 | 失敗 | 369 | 36.90% |

### AD+SF vs Standard BP+OSD-0

| AD+SF 結果 | Standard BP+OSD-0 結果 | 樣本數 | 占比 |
| :--- | ---: | ---: | ---: |
| 成功 | 成功 | 617 | 61.70% |
| 成功 | 失敗 | 8 | 0.80% |
| 失敗 | 成功 | 121 | 12.10% |
| 失敗 | 失敗 | 254 | 25.40% |

### Standard BP vs Standard BP+OSD-0

| Standard BP 結果 | Standard BP+OSD-0 結果 | 樣本數 | 占比 |
| :--- | ---: | ---: | ---: |
| 成功 | 成功 | 607 | 60.70% |
| 成功 | 失敗 | 0 | 0.00% |
| 失敗 | 成功 | 131 | 13.10% |
| 失敗 | 失敗 | 262 | 26.20% |

**總失敗率差異（Standard BP − AD+SF）：+1.80 個百分點**
**總失敗率差異（BP+OSD-0 − AD+SF）：-11.30 個百分點**
**總失敗率差異（BP+OSD-0 − Standard BP）：-13.10 個百分點**

負值代表後者的總失敗率較低。

## 7. 指標說明

- 未收斂率：最終至少一個 X/Z syndrome 不一致的樣本比例。
- Logical error rate：syndrome 一致但仍有 logical error 的樣本數除以全部測試樣本數。
- 總失敗率 = 未收斂率 + Logical error rate。
- 成功率 = 1 − 總失敗率。
- Max iter：每個樣本 X/Z 迭代次數的最大值，再取平均；不代表實際平行執行時間。
- Sum iter：每個樣本 X/Z 迭代次數的總和，再取平均。兩項迭代指標均不包含 OSD 消去運算。
- CPU 時間：X/Z 依序解碼的平均時間，包含 OSD，不含 decoder 建構與 logical error 檢查。
- BP 未收斂率：使用 OSD 前，至少一個 X/Z 分量的 BP 未收斂。
- OSD 呼叫次數：X/Z 分量分開計算，同一樣本最多呼叫兩次。
- OSD 觸發樣本數：至少一個分量使用 OSD 的樣本數。
- OSD 觸發後成功樣本數：使用 OSD 且最終兩個分量均成功、無 logical error 的樣本數。
