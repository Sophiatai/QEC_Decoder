# 方法三：十個 seed 統整比較

## 1. 實驗設定

| 項目          | 設定值                                                        |
|:----------- | ----------------------------------------------------------:|
| BB code     | (36, 4, 4)                                                 |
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
| Scaling + Adaptive Damping | 100      | 0.60     | 1.00  | 是   | 否     |
| Standard BP                | 100      | 1.00     | 1.00  | 否   | 否     |
| Standard BP + OSD-0        | 2        | 1.00     | 1.00  | 否   | 是     |

## 3. 十個 seed 總失敗率

| Seed | Scaling + Adaptive Damping | Standard BP | Standard BP + OSD-0 |
|:---- | --------------------------:| -----------:| -------------------:|
| 2016 | 46.30%                     | 47.90%      | 32.80%              |
| 2017 | 43.40%                     | 45.90%      | 33.50%              |
| 2018 | 44.20%                     | 47.30%      | 33.00%              |
| 2019 | 46.00%                     | 48.60%      | 36.20%              |
| 2020 | 47.90%                     | 51.00%      | 36.50%              |
| 2021 | 44.10%                     | 47.00%      | 31.90%              |
| 2022 | 46.00%                     | 48.10%      | 33.70%              |
| 2023 | 42.10%                     | 43.80%      | 31.30%              |
| 2024 | 43.70%                     | 46.40%      | 33.10%              |
| 2025 | 44.60%                     | 46.40%      | 31.80%              |

## 4. 十個 seed 平均準確率與效率

| 解碼方法                       | 平均未收斂率 | 平均 Logical error rate | 平均總失敗率 | 平均成功率  |
|:-------------------------- | ------:| ---------------------:| ------:| ------:|
| Scaling + Adaptive Damping | 38.60% | 6.23%                 | 44.83% | 55.17% |
| Standard BP                | 43.94% | 3.30%                 | 47.24% | 52.76% |
| Standard BP + OSD-0        | 0.00%  | 33.38%                | 33.38% | 66.62% |

### 平均解碼效率

| 解碼方法                       | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
|:-------------------------- | -----------------:| -----------------:| -----------------:|
| Scaling + Adaptive Damping | 44.17             | 57.73             | 0.417             |
| Standard BP                | 46.75             | 60.92             | 0.368             |
| Standard BP + OSD-0        | 1.81              | 3.24              | 0.234             |

### 平均 OSD 使用統計

| 解碼方法                       | BP 未收斂率 | 每樣本 OSD 呼叫次數 | 每樣本 OSD 觸發數 | 每樣本 OSD 成功救援數 |
|:-------------------------- | -------:| ------------:| -----------:| -------------:|
| Scaling + Adaptive Damping | 38.60%  | 0.00         | 0.00        | 0.00          |
| Standard BP                | 43.94%  | 0.00         | 0.00        | 0.00          |
| Standard BP + OSD-0        | 68.67%  | 0.98         | 0.69        | 0.36          |

## 5. 三種方法的總失敗率差異

| 比較                                               | 平均差異 (百分點) | 最小差異   | 最大差異   |
|:------------------------------------------------ | ----------:| ------:| ------:|
| Standard BP − Scaling + Adaptive Damping         | +2.41      | +1.60  | +3.10  |
| Standard BP + OSD-0 − Scaling + Adaptive Damping | -11.45     | -13.50 | -9.80  |
| Standard BP + OSD-0 − Standard BP                | -13.86     | -15.10 | -12.40 |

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
