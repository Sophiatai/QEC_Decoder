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
| 樣本篩選        | 不篩選                                                        |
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
| 2016 | 40.60%                     | 42.20%      | 28.40%              |
| 2017 | 38.10%                     | 39.80%      | 28.80%              |
| 2018 | 39.50%                     | 42.10%      | 29.10%              |
| 2019 | 40.40%                     | 42.10%      | 31.60%              |
| 2020 | 41.70%                     | 44.20%      | 31.50%              |
| 2021 | 38.00%                     | 41.10%      | 27.80%              |
| 2022 | 39.50%                     | 41.60%      | 28.60%              |
| 2023 | 36.90%                     | 38.30%      | 27.10%              |
| 2024 | 37.80%                     | 40.00%      | 28.90%              |
| 2025 | 37.50%                     | 39.30%      | 26.20%              |

## 4. 十個 seed 平均準確率與效率

| 解碼方法                       | 平均未收斂率 | 平均 Logical error rate | 平均總失敗率 | 平均成功率  |
|:-------------------------- | ------:| ---------------------:| ------:| ------:|
| Scaling + Adaptive Damping | 33.53% | 5.47%                 | 39.00% | 61.00% |
| Standard BP                | 38.21% | 2.86%                 | 41.07% | 58.93% |
| Standard BP + OSD-0        | 0.00%  | 28.80%                | 28.80% | 71.20% |

### 平均解碼效率

| 解碼方法                       | 平均 Max iter (X/Z) | 平均 Sum iter (X+Z) | 平均 CPU 時間 (ms/樣本) |
|:-------------------------- | -----------------:| -----------------:| -----------------:|
| Scaling + Adaptive Damping | 38.55             | 50.07             | 0.369             |
| Standard BP                | 40.75             | 52.78             | 0.339             |
| Standard BP + OSD-0        | 1.68              | 2.87              | 0.217             |

### 平均 OSD 使用統計

| 解碼方法                       | BP 未收斂率 | 每樣本 OSD 呼叫次數 | 每樣本 OSD 觸發數 | 每樣本 OSD 成功救援數 |
|:-------------------------- | -------:| ------------:| -----------:| -------------:|
| Scaling + Adaptive Damping | 33.53%  | 0.00         | 0.00        | 0.00          |
| Standard BP                | 38.21%  | 0.00         | 0.00        | 0.00          |
| Standard BP + OSD-0        | 60.38%  | 0.85         | 0.60        | 0.32          |

## 5. 三種方法的總失敗率差異

| 比較                                               | 平均差異 (百分點) | 最小差異   | 最大差異   |
|:------------------------------------------------ | ----------:| ------:| ------:|
| Standard BP − Scaling + Adaptive Damping         | +2.07      | +1.40  | +3.10  |
| Standard BP + OSD-0 − Scaling + Adaptive Damping | -10.20     | -12.20 | -8.80  |
| Standard BP + OSD-0 − Standard BP                | -12.27     | -13.80 | -10.50 |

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
