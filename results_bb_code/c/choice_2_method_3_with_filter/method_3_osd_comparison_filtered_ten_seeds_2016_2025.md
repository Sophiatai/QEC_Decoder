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
| 樣本篩選        | X、Z syndrome 各至少 3 個 1                                     |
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
| 2016 | 40.50%                     | 42.70%      | 38.30%              |
| 2017 | 45.30%                     | 46.70%      | 42.20%              |
| 2018 | 45.20%                     | 45.80%      | 43.00%              |
| 2019 | 45.70%                     | 46.50%      | 42.70%              |
| 2020 | 43.60%                     | 45.30%      | 42.20%              |
| 2021 | 44.30%                     | 46.30%      | 41.90%              |
| 2022 | 42.50%                     | 44.70%      | 41.90%              |
| 2023 | 39.80%                     | 41.60%      | 38.40%              |
| 2024 | 42.70%                     | 43.50%      | 40.50%              |
| 2025 | 41.10%                     | 42.30%      | 38.90%              |

## 4. 十個 seed 平均準確率與效率

| 解碼方法                       | 平均未收斂率 | 平均 Logical error rate | 平均總失敗率 | 平均成功率  |
|:-------------------------- | ------:| ---------------------:| ------:| ------:|
| Scaling + Adaptive Damping | 21.07% | 22.00%                | 43.07% | 56.93% |
| Standard BP                | 24.58% | 19.96%                | 44.54% | 55.46% |
| Standard BP + OSD-0        | 0.00%  | 41.00%                | 41.00% | 59.00% |

### 平均解碼效率

| 解碼方法                       | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
|:-------------------------- | -----------------:| -----------------:| -----------------:|
| Scaling + Adaptive Damping | 26.62             | 33.04             | 0.439             |
| Standard BP                | 30.25             | 37.13             | 0.431             |
| Standard BP + OSD-0        | 2.64              | 4.62              | 0.250             |

### 平均 OSD 使用統計

| 解碼方法                       | BP 未收斂率 | 每樣本 OSD 呼叫次數 | 每樣本 OSD 觸發數 | 每樣本 OSD 成功救援數 |
|:-------------------------- | -------:| ------------:| -----------:| -------------:|
| Scaling + Adaptive Damping | 21.07%  | 0.00         | 0.00        | 0.00          |
| Standard BP                | 24.58%  | 0.00         | 0.00        | 0.00          |
| Standard BP + OSD-0        | 57.05%  | 0.78         | 0.57        | 0.18          |

## 5. 三種方法的總失敗率差異

| 比較                                               | 平均差異 (百分點) | 最小差異  | 最大差異  |
|:------------------------------------------------ | ----------:| -----:| -----:|
| Standard BP − Scaling + Adaptive Damping         | +1.47      | +0.60 | +2.20 |
| Standard BP + OSD-0 − Scaling + Adaptive Damping | -2.07      | -3.10 | -0.60 |
| Standard BP + OSD-0 − Standard BP                | -3.54      | -4.50 | -2.80 |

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
