# Machine learning for point defects in silicon

Code and processed data for **Accelerating prediction of extrinsic point defect energetics in silicon using machine learning** by Dominic J. Stead, Zarak Bhat, Ben D. Rowlinson and Themis Prodromakis.

We compare two ways to locate thermodynamic charge transition levels (CTLs) in silicon. One reconstructs a relative energy profile from predictions for individual charge states. The other predicts the principal component scores of the profile from composition, dopant properties and defect geometry. Both approaches use the same five outer folds, with all records for a dopant held out together.

![Study design and two modelling approaches](docs/workflow.png)

## Reproduce the results

Use Python 3.12 and run these commands in the folder containing this README. Start in a new virtual environment.

```bash
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Then run

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The script runs [CTL_study.ipynb](CTL_study.ipynb) in IPython, compares six output tables with the [benchmark](benchmark/) and independently matches the predicted and reference transitions. It requires no API key, additional data downloads or model training.

For interactive use, run `python -m jupyterlab`, open the notebook and run all cells with `MODE = "saved"`. Select the kernel for the environment above. Start a new run from the first cell to generate a fresh output directory.

Each run prints its location under `outputs/`. The default run produces 78 PDF figures, CSV tables, LaTeX fragments and `analysis.json`. The included inputs and previous runs are preserved.

| Output within a run | Contents |
| --- | --- |
| `tables/energy_metrics.csv` | Corrected energy errors for six regressors and the training-mean baseline |
| `tables/ctl_metrics.csv` and `tables/ctl_counts.csv` | Profile errors, matched CTLs, missing and additional transitions |
| `tables/common_ctl_mae.csv` and `tables/ctl_paired.csv` | The shared set of matched transitions and paired comparisons |
| `tables/ctl_reference_events.csv` | Individual reference events and the predicted positions for each method |
| `latex/figures/` | Parity plots, energy histograms, level distributions, workflow and 17 sets of four profile panels |
| `latex/` | Figure and table fragments. Copy the entire folder beside the manuscript source to preserve relative paths. |

Set `EXPORT_PNG = True` for raster copies or `EXPORT_ALL_CONFIGS = True` for all 165 profile comparisons.

## Results from the archived predictions

| Method | Mean profile RMSE (eV) | Matched CTLs | MAE on matches (eV) | MAE on 182 shared CTLs (eV) | Unmatched predictions |
| --- | ---: | ---: | ---: | ---: | ---: |
| LightGBM reconstruction | 0.292 | 222 / 281 | 0.206 | 0.215 | 56 |
| Hybrid regression | 0.205 | 221 / 281 | 0.161 | 0.166 | 87 |

LightGBM had the lowest pooled out-of-fold RMSE for corrected charge-state energies (1.043 eV). The profile metric averages the in-gap RMSE of each eligible configuration. A CTL match requires the same dopant, site and ordered charge pair, with **both** positions in the 0–1.12 eV interval. The matched subsets differ between methods. The shared comparison uses only the 182 reference CTLs that both recovered.

The notebook also reports a sensitivity analysis that allows predicted crossings outside the gap. That rule gives 241 LightGBM matches with a positional MAE of 0.231 eV. These values appear only in the fields marked `legacy` and in the corresponding sensitivity table.

Intervals use 2,000 bootstrap samples of whole dopant groups and fixed out-of-fold predictions. The random seed is 42. See [Methods and data](docs/methods.md) for the energy convention, model selection, feature definitions and limitations.

## Optional training

Install the fitting packages with `python -m pip install -r requirements-fit.txt`. In the first code cell, set `MODE` and run the notebook from a fresh kernel.

| Mode | Calculation |
| --- | --- |
| `saved` | Evaluate the supplied out-of-fold predictions. This is the default. |
| `fit_hybrid` | Reuse the supervised predictions and tune the hybrid regressors and component counts. |
| `fit_both` | Tune all six supervised families and repeat the hybrid optimisation. |

Each full search uses 150 Optuna trials per family per outer fold, or 4,500 trials per pipeline. Both fitting modes work from the included CSV files. New fits can produce different predictions. Use the archived predictions for comparison with the manuscript. The code evaluates generalisation across dopants and does not supply a trained deployment model.

## Data and citation

[Data](data/) contains the processed records, descriptor tables and fold-specific feature inventory. [Predictions](predictions/) contains out-of-fold estimates, the hybrid trial log and fold selections. The underlying calculations are from the Materials Project contribution **QuantumDefectSilicon**. The reference levels are reconstructed from corrected energies.

- Y. Xiong et al., [High-throughput identification of spin-photon interfaces in silicon](https://doi.org/10.1126/sciadv.adh8617), *Science Advances* **9**, eadh8617 (2023).
- Y. Xiong, [QuantumDefectSilicon](https://doi.org/10.5281/zenodo.8264818), Zenodo (2023).
- A. Jain et al., [The Materials Project](https://doi.org/10.1063/1.4812323), *APL Materials* **1**, 011002 (2013).

Please cite the accompanying study and credit the original data sources when using these materials. [Methods and data](docs/methods.md) describes the processing steps and additional software references.
