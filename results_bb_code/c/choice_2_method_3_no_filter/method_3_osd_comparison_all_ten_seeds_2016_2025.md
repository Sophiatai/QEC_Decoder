# 方法三：十個 seed 統整比較

## 1. 實驗設定

| 項目          | 設定值                                                        |
|:----------- | ----------------------------------------------------------:|
| BB code     | (72, 12, 6)                                                |
| Backend     | c                                                          |
| 實體錯誤率 p     | 9.00%                                                      |
| 每個 seed 樣本數 | 1000                                                       |
| Seed 範圍     | 2016-2025                                                  |
| Seed 列表     | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025 |
| 樣本篩選        | 不篩選                                                        |
| OSD 排序      | 原始 LLR，stable，不做四捨五入                                       |

## 2. 固定參數

| 解碼方法                       | Max iter | 初始 alpha | Scale | AD  | OSD-0 |
|:-------------------------- | --------:| --------:| -----:| ---:| -----:|
| Scaling + Adaptive Damping | 100      | 0.70     | 1.00  | 是   | 否     |
| Standard BP                | 100      | 1.00     | 1.00  | 否   | 否     |
| Standard BP + OSD-0        | 3        | 1.00     | 1.00  | 否   | 是     |

## 3. 十個 seed 總失敗率

| Seed | Scaling + Adaptive Damping | Standard BP | Standard BP + OSD-0 |
|:---- | --------------------------:| -----------:| -------------------:|
| 2016 | 39.80%                     | 42.20%      | 37.60%              |
| 2017 | 44.20%                     | 45.50%      | 41.20%              |
| 2018 | 44.50%                     | 45.10%      | 42.30%              |
| 2019 | 44.90%                     | 45.60%      | 41.80%              |
| 2020 | 42.90%                     | 44.50%      | 41.60%              |
| 2021 | 43.00%                     | 45.10%      | 40.80%              |
| 2022 | 41.80%                     | 43.90%      | 41.10%              |
| 2023 | 39.40%                     | 41.00%      | 38.00%              |
| 2024 | 41.40%                     | 42.30%      | 39.50%              |
| 2025 | 40.00%                     | 41.30%      | 38.00%              |

## 4. 十個 seed 平均準確率與效率

| 解碼方法                       | 平均未收斂率 | 平均 Logical error rate | 平均總失敗率 | 平均成功率  |
|:-------------------------- | ------:| ---------------------:| ------:| ------:|
| Scaling + Adaptive Damping | 20.58% | 21.61%                | 42.19% | 57.81% |
| Standard BP                | 24.02% | 19.63%                | 43.65% | 56.35% |
| Standard BP + OSD-0        | 0.00%  | 40.19%                | 40.19% | 59.81% |

### 平均解碼效率

| 解碼方法                       | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
|:-------------------------- | -----------------:| -----------------:| -----------------:|
| Scaling + Adaptive Damping | 26.08             | 32.34             | 0.439             |
| Standard BP                | 29.63             | 36.32             | 0.405             |
| Standard BP + OSD-0        | 2.62              | 4.55              | 0.264             |

### 平均 OSD 使用統計

| 解碼方法                       | BP 未收斂率 | 每樣本 OSD 呼叫次數 | 每樣本 OSD 觸發數 | 每樣本 OSD 成功救援數 |
|:-------------------------- | -------:| ------------:| -----------:| -------------:|
| Scaling + Adaptive Damping | 20.58%  | 0.00         | 0.00        | 0.00          |
| Standard BP                | 24.02%  | 0.00         | 0.00        | 0.00          |
| Standard BP + OSD-0        | 56.03%  | 0.77         | 0.56        | 0.18          |

## 5. 三種方法的總失敗率差異

| 比較                                               | 平均差異 (百分點) | 最小差異  | 最大差異  |
|:------------------------------------------------ | ----------:| -----:| -----:|
| Standard BP − Scaling + Adaptive Damping         | +1.46      | +0.60 | +2.40 |
| Standard BP + OSD-0 − Scaling + Adaptive Damping | -2.00      | -3.10 | -0.70 |
| Standard BP + OSD-0 − Standard BP                | -3.46      | -4.60 | -2.80 |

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
