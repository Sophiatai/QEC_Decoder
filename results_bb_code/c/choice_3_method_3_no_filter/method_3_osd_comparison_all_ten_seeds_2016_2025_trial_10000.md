# 方法三：十個 seed 統整比較

## 1. 實驗設定

| 項目          | 設定值                                                        |
|:----------- | ----------------------------------------------------------:|
| BB code     | (144, 12, 12)                                              |
| Backend     | c                                                          |
| 實體錯誤率 p     | 9.00%                                                      |
| 每個 seed 樣本數 | 10000                                                      |
| Seed 範圍     | 2016-2025                                                  |
| Seed 列表     | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025 |
| 樣本篩選        | 不篩選                                                        |
| OSD 排序      | 原始 LLR，stable，不做四捨五入                                       |

## 2. 固定參數

| 解碼方法                       | Max iter | 初始 alpha | Scale | AD  | OSD-0 |
|:-------------------------- | --------:| --------:| -----:| ---:| -----:|
| Scaling + Adaptive Damping | 100      | 0.80     | 1.00  | 是   | 否     |
| Standard BP                | 100      | 1.00     | 1.00  | 否   | 否     |
| Standard BP + OSD-0        | 5        | 1.00     | 1.00  | 否   | 是     |

## 3. 十個 seed 總失敗率

| Seed | Scaling + Adaptive Damping | Standard BP | Standard BP + OSD-0 |
|:---- | --------------------------:| -----------:| -------------------:|
| 2016 | 21.84%                     | 24.08%      | 20.77%              |
| 2017 | 22.55%                     | 24.67%      | 21.39%              |
| 2018 | 22.29%                     | 24.30%      | 20.47%              |
| 2019 | 22.19%                     | 24.39%      | 20.76%              |
| 2020 | 22.68%                     | 24.81%      | 21.52%              |
| 2021 | 22.87%                     | 24.94%      | 21.67%              |
| 2022 | 22.23%                     | 24.58%      | 20.70%              |
| 2023 | 21.49%                     | 23.82%      | 20.59%              |
| 2024 | 22.19%                     | 24.31%      | 21.02%              |
| 2025 | 22.71%                     | 24.81%      | 21.34%              |

## 4. 十個 seed 平均準確率與效率

| 解碼方法                       | 平均未收斂率 | 平均 Logical error rate | 平均總失敗率 | 平均成功率  |
|:-------------------------- | ------:| ---------------------:| ------:| ------:|
| Scaling + Adaptive Damping | 19.97% | 2.33%                 | 22.30% | 77.70% |
| Standard BP                | 22.41% | 2.07%                 | 24.47% | 75.53% |
| Standard BP + OSD-0        | 0.00%  | 21.02%                | 21.02% | 78.98% |

### 平均解碼效率

| 解碼方法                       | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
|:-------------------------- | -----------------:| -----------------:| -----------------:|
| Scaling + Adaptive Damping | 26.27             | 33.69             | 0.756             |
| Standard BP                | 30.31             | 38.55             | 0.705             |
| Standard BP + OSD-0        | 4.39              | 7.68              | 0.373             |

### 平均 OSD 使用統計

| 解碼方法                       | BP 未收斂率 | 每樣本 OSD 呼叫次數 | 每樣本 OSD 觸發數 | 每樣本 OSD 成功救援數 |
|:-------------------------- | -------:| ------------:| -----------:| -------------:|
| Scaling + Adaptive Damping | 19.97%  | 0.00         | 0.00        | 0.00          |
| Standard BP                | 22.41%  | 0.00         | 0.00        | 0.00          |
| Standard BP + OSD-0        | 58.18%  | 0.79         | 0.58        | 0.37          |

## 5. 三種方法的總失敗率差異

| 比較                                               | 平均差異 (百分點) | 最小差異  | 最大差異  |
|:------------------------------------------------ | ----------:| -----:| -----:|
| Standard BP − Scaling + Adaptive Damping         | +2.17      | +2.01 | +2.35 |
| Standard BP + OSD-0 − Scaling + Adaptive Damping | -1.28      | -1.82 | -0.90 |
| Standard BP + OSD-0 − Standard BP                | -3.45      | -3.88 | -3.23 |

負值代表後者的總失敗率較低。

## 6. 個別 seed 報告

- seed 2016：`method_3_osd_comparison_all_seed_2016.md`
- seed 2017：`method_3_osd_comparison_all_seed_2017.md`
- seed 2018：`method_3_osd_comparison_all_seed_2018.md`
- seed 2019：`method_3_osd_comparison_all_seed_2019.md`
- seed 2020：`method_3_osd_comparison_all_seed_2020.md`
- seed 2021：`method_3_osd_comparison_all_seed_2021.md`
- seed 2022：`method_3_osd_comparison_all_seed_2022.md`
- seed 2023：`method_3_osd_comparison_all_seed_2023.md`
- seed 2024：`method_3_osd_comparison_all_seed_2024.md`
- seed 2025：`method_3_osd_comparison_all_seed_2025.md`
