# PIE2E datasets

This repository accompanies *Physics-Coupled End-to-End Differentiable Hybrid Decision-Making for Safe Operation of Active Distribution Networks*.

## Data availability

| Dataset | Coverage | Resolution | Use in the paper |
| --- | --- | --- | --- |
| [ELDataset](ELDataset/) | 150 days | 3 minutes | Public benchmark for the cross-dataset evaluation in Section V-E |
| [Private 33-bus sample](Private_Dataset/case33_dataset.csv) | 10 consecutive days | 5 minutes | Example profiles for the modified IEEE 33-bus feeder in Section V-A |

**Only a 10-day sample of the 179-day private dataset is included.** To request the full dataset or the 123-bus profiles, please contact the corresponding author, **Xiaodong Yang**, at [yang_xd90@163.com](mailto:yang_xd90@163.com).

## ELDataset

ELDataset provides synchronized time series of electricity demand and photovoltaic (PV) generation. The daily patterns of demand and solar generation differ from those in the private dataset. Section V-E uses these profiles to examine how well the decision policies maintain bus voltages and limit power losses under different operating conditions. Table XI reports the results, and Figure 14 shows voltage and loss trajectories.

The [ELDataset folder](ELDataset/) contains three workbooks. Each has one worksheet with 72,001 numeric rows. Row 1 contains the first observation. The same row number refers to the same instant in all three files. At three-minute resolution, each day contains 480 samples. The 72,001 rows cover 150 complete blocks of 480 samples plus one sample.

| Workbook | Worksheet | Quantity | Columns | Unit |
| --- | --- | --- | ---: | --- |
| [load_active_150days.xlsx](ELDataset/load_active_150days.xlsx) | `load_active` | Active power demand | 32 | MW |
| [load_reactive_150days.xlsx](ELDataset/load_reactive_150days.xlsx) | `load_reactive` | Reactive power demand | 32 | MVAr |
| [pv_active_150days.xlsx](ELDataset/pv_active_150days.xlsx) | `pv_active` | PV active power | 6 | MW |

In the 33-bus study, columns A–AF in each load workbook correspond to buses 2–33. Bus 1 is the slack bus and has no load column. In the PV workbook, columns A–E correspond to buses 7, 10, 18, 24 and 27, respectively. Column F is an additional PV series outside the five-unit configuration.

For example, to inspect bus 18 at the same instant across all three files, read column Q in both load workbooks and column C in the PV workbook. The public benchmark uses a separate five-day test window of 2,400 intervals for the results in Table XI.

The public benchmark is described by J. Wang, W. Xu, Y. Gu, W. Song and T. C. Green in [*Multi-Agent Reinforcement Learning for Active Voltage Control on Power Distribution Networks*](https://papers.neurips.cc/paper_files/paper/2021/hash/1a6727711b84fd1efbb87fc565199d13-Abstract.html), NeurIPS 2021. The authors provide the [MAPDN environment and original data links](https://github.com/Future-Power-Networks/MAPDN).

## Private 33-bus sample

Each row in [case33_dataset.csv](Private_Dataset/case33_dataset.csv) represents one five-minute interval. The file contains 2,880 intervals, with 288 per day. Both load series include the slack bus (bus 1), whose demand is zero. The sample illustrates the input variables for the 33-bus study. Its five PV channels share a common generation profile, so units with the same capacity have identical outputs. The paper reports results for a separate five-day test window.

| CSV field | Meaning | Unit or range |
| --- | --- | --- |
| `day` | Relative day in the sample | 1–10 |
| `time` | Start of the interval within the day | 00:00–23:55 |
| `seasonal_factor` | Seasonal coefficient for the hour | Dimensionless |
| `p_bus01_mw` through `p_bus33_mw` | Active demand before subtracting PV | MW |
| `q_bus01_mvar` through `q_bus33_mvar` | Reactive demand | MVAr |
| `pv_busNN_mw` | Active generation at the five PV buses listed below | MW |

### PV capacities and output

Table II of the paper gives the installed capacities in kWp. The CSV reports active power in MW. The following active-power limits apply to the private 33-bus sample.

| PV unit | Bus | CSV field | Capacity (kWp) | Share | Output limit (MW) |
| --- | ---: | --- | ---: | ---: | ---: |
| PV1 | 7 | `pv_bus07_mw` | 600 | 12% | 0.6 |
| PV2 | 10 | `pv_bus10_mw` | 1,400 | 28% | 1.4 |
| PV3 | 18 | `pv_bus18_mw` | 600 | 12% | 0.6 |
| PV4 | 24 | `pv_bus24_mw` | 1,000 | 20% | 1.0 |
| PV5 | 27 | `pv_bus27_mw` | 1,400 | 28% | 1.4 |
| **Total** | | | **5,000** | **100%** | **5.0** |

The five units generate **256.775 MWh** over ten days. Their combined output reaches **5.0 MW** in 11 five-minute intervals, first on day 2 at 10:35.

## Run the 33-bus demo

Run [demo.py](demo.py) from the repository root with Python 3.10 or later. The console demo uses only the standard library and reports daily energy, peak PV generation and peak reactive demand.

```bash
python demo.py
```

Use the following example to inspect the first interval of maximum combined PV output.

```python
from demo import PV_BUSES, load_profiles

rows = load_profiles()
peak = max(rows, key=lambda row: sum(row.pv))
print(peak.day, peak.time, round(sum(peak.pv), 4))  # 2 10:35 5.0
for bus, power in zip(PV_BUSES, peak.pv):
    print(f"Bus {bus:2}  {power:.5f} MW")
```
