# 方法三：十個 seed 統整比較

## 1. 實驗設定

| 項目          | 設定值                                                        |
|:----------- | ----------------------------------------------------------:|
| BB code     | (144, 12, 12)                                              |
| Backend     | c                                                          |
| 實體錯誤率 p     | 9.00%                                                      |
| 每個 seed 樣本數 | 1000                                                       |
| Seed 範圍     | 2016-2025                                                  |
| Seed 列表     | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025 |
| 樣本篩選        | X、Z syndrome 各至少 3 個 1                                     |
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
| 2016 | 21.30%                     | 23.40%      | 20.10%              |
| 2017 | 24.00%                     | 25.80%      | 23.00%              |
| 2018 | 22.60%                     | 24.50%      | 21.10%              |
| 2019 | 22.80%                     | 24.80%      | 21.80%              |
| 2020 | 22.30%                     | 24.80%      | 21.00%              |
| 2021 | 21.30%                     | 24.00%      | 20.80%              |
| 2022 | 21.60%                     | 24.30%      | 19.40%              |
| 2023 | 20.20%                     | 22.60%      | 19.10%              |
| 2024 | 21.30%                     | 23.80%      | 21.30%              |
| 2025 | 21.50%                     | 23.60%      | 19.80%              |

## 4. 十個 seed 平均準確率與效率

| 解碼方法                       | 平均未收斂率 | 平均 Logical error rate | 平均總失敗率 | 平均成功率  |
|:-------------------------- | ------:| ---------------------:| ------:| ------:|
| Scaling + Adaptive Damping | 19.75% | 2.14%                 | 21.89% | 78.11% |
| Standard BP                | 22.29% | 1.87%                 | 24.16% | 75.84% |
| Standard BP + OSD-0        | 0.00%  | 20.74%                | 20.74% | 79.26% |

### 平均解碼效率

| 解碼方法                       | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
|:-------------------------- | -----------------:| -----------------:| -----------------:|
| Scaling + Adaptive Damping | 26.06             | 33.42             | 0.703             |
| Standard BP                | 30.23             | 38.31             | 0.651             |
| Standard BP + OSD-0        | 4.39              | 7.68              | 0.347             |

### 平均 OSD 使用統計

| 解碼方法                       | BP 未收斂率 | 每樣本 OSD 呼叫次數 | 每樣本 OSD 觸發數 | 每樣本 OSD 成功救援數 |
|:-------------------------- | -------:| ------------:| -----------:| -------------:|
| Scaling + Adaptive Damping | 19.75%  | 0.00         | 0.00        | 0.00          |
| Standard BP                | 22.29%  | 0.00         | 0.00        | 0.00          |
| Standard BP + OSD-0        | 58.25%  | 0.79         | 0.58        | 0.38          |

## 5. 三種方法的總失敗率差異

| 比較                                               | 平均差異 (百分點) | 最小差異  | 最大差異  |
|:------------------------------------------------ | ----------:| -----:| -----:|
| Standard BP − Scaling + Adaptive Damping         | +2.27      | +1.80 | +2.70 |
| Standard BP + OSD-0 − Scaling + Adaptive Damping | -1.15      | -2.20 | +0.00 |
| Standard BP + OSD-0 − Standard BP                | -3.42      | -4.90 | -2.50 |

負值代表後者的總失敗率較低。

## 6. 個別 seed 報告

- seed 2016：`method_3_osd_comparison_filtered_seed_2016.md`
- seed 2017：`method_3_osd_comparison_filtered_seed_2017.md`
- seed 2018：`method_3_osd_comparison_filtered_seed_2018.md`
- seed 2019：`method_3_osd_comparison_filtered_seed_2019.md`
- seed 2020：`method_3_osd_comparison_filtered_seed_2020.md`
- seed 2021：`method_3_osd_comparison_filtered_seed_2021.md`
- seed 2022：`method_3_osd_comparison_filtered_seed_2022.md`
- seed 2023：`method_3_osd_comparison_filtered_seed_2023.md`
- seed 2024：`method_3_osd_comparison_filtered_seed_2024.md`
- seed 2025：`method_3_osd_comparison_filtered_seed_2025.md`
