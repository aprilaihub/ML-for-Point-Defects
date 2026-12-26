# Methods and data

## Source and scope

The study uses the Materials Project **QuantumDefectSilicon** contribution records. The associated publication is [Xiong et al. (2023)](https://doi.org/10.1126/sciadv.adh8617). The [Zenodo archive](https://doi.org/10.5281/zenodo.8264818) describes the source dataset. Record identifiers refer to MPContribs. The bundled data are processed derivatives with study-specific energy corrections, descriptor calculations, fold assignments and predictions. The original structures and full database export are excluded.

There are 627 charge-state records across 56 dopants and 166 dopant–site combinations. Hexagonal interstitial iodine (`entry-5880`) has only a neutral record. It contributes to energy regression but cannot yield a transition profile. Of the remaining 165 configurations, 160 have at least one in-gap reference transition. The profile metric includes all 165.

## Input files

| Path | Contents |
| --- | --- |
| `data/records.csv` | Unique entry ID, dopant, geometry, charge, formula, zero-based outer fold and corrected energy in eV |
| `data/descriptors.csv` | 627 entries, each with 132 Magpie statistics, three density descriptors and 122 site statistics joined by ID |
| `data/dopants.csv` | Eleven elemental properties per dopant |
| `data/feature_inventory.csv` | Candidate order and variance-filter masks for each outer refit. Blank hybrid entries mean that the descriptor is excluded. Indices start at zero. |
| `predictions/energy_oof.csv` | Held-out predictions for six regressors plus the mean of each training fold |
| `predictions/profiles_oof.csv` | 165 × 130 rows. The Fermi energy, reference, predicted curves, mean training curve and projection are in eV. |
| `predictions/hybrid_selected_model_per_outer_fold.csv` | Winning family, number of components, parameters and score in each outer fold |
| `predictions/hybrid_architecture_benchmark_per_fold.csv` | Best inner score and parameters for each of the 30 family–fold combinations |
| `predictions/hybrid_optuna_trials.csv` | All 4,500 completed hybrid trials with parameters and inner scores |

The notebook joins features on record ID and element symbol. It creates three site indicators for substitutional, hexagonal interstitial and tetrahedral interstitial defects. The supervised input has 272 columns including charge. The 146 hybrid inputs consist of the 132 composition statistics, the 11 dopant properties and the three site indicators. Only composition features are averaged over the records of a configuration. Neither the structural descriptors nor the charge labels are passed to the hybrid regressor.

Median imputation and variance filtering are fitted within each training partition. The supervised outer refits retain 216, 217, 217, 217 and 212 descriptors. Each hybrid outer refit retains 113. The masks in the inventory are checks on the calculation. They are never used to select features inside an inner fold.

## Energy convention and transition extraction

For a record of charge $q$, the study uses the MPContribs field `energy|uncorrected` and defines an intercept in eV by

$$
A_{cq}=E_{cq}^{\mathrm{uncorrected}} + 5.40q + \kappa q^2,
\qquad
\kappa=\frac{2.8373\times14.3996}{2\times12.7\times16.4}.
$$

The 5.40 eV shift and quadratic correction are modelling assumptions. No atomic chemical potentials are subtracted. These values are corrected charge-state energies. A common offset cancels in a crossing for one composition, whereas charge-dependent corrections can change its position. The reference CTLs are reconstructed quantities and require independent validation for quantitative screening.

The lower envelope is the minimum of $A_{cq}+qE_F$ over available charges, taking the minimum intercept if a charge has multiple records. The 130-point grid spans −0.15 to 1.27 eV relative to the valence-band maximum. Each profile is shifted by its minimum on that grid. Errors are evaluated over points from 0 to 1.12 eV inclusive. The panels use a separate vertical shift for display.

The hybrid model fits centred PCA to training curves in eV. It predicts component scores and reconstructs profiles with no range normalisation. For transition detection, the notebook estimates local slopes, assigns non-increasing integer charges from the training fold using a penalty of 2 per change, merges segments shorter than three points and intersects fitted lines. A match requires the same configuration and ordered charge pair. Hits additionally require an absolute error of at most 0.10 eV. The separate PCA projection uses the held-out reference curve. The restricted-charge diagnostic uses the test configuration's recorded charge set. Neither diagnostic is a blind prediction.

## Selection and uncertainty

Each outer fold holds out entire dopant groups. The six supervised families are tuned separately on pooled inner energy RMSE. The main reconstruction uses LightGBM because it had the smallest pooled **outer** energy RMSE among these families. The hybrid selects a family, hyperparameters and 4, 6 or 8 principal components **within** each outer training set, minimising the mean of the per-configuration inner curve RMSEs.

The 95% intervals use percentile limits of 2,000 cluster bootstrap draws over 56 dopants. Every draw includes all records and transitions belonging to each sampled group. The paired comparisons use the same group counts for both methods. Intervals condition on the fitted predictions and the chosen folds.

The archived predictions reproduce the reported numbers. The original supervised trial histories and fitted estimator objects are unavailable in this release. New fits write their own logs. A check using the five saved hybrid winners and the archived features gave a mean profile RMSE of 0.20490 eV, compared with 0.20537 eV for the archived predictions. The individual predictions differed. Training from scratch can also change which models are selected.

## Optional descriptor checks

The standard analysis and both fitting modes start from processed CSVs. To recalculate chemical descriptors from the formulas and elemental symbols, run

```bash
python -m pip install -r requirements-features.txt
python featurise.py
```

The script compares its results with the archive and writes to a unique directory under `outputs/`. To check raw targets or recalculate the structural descriptors, supply local source files as applicable.

```bash
python featurise.py --contributions contributions.json --structures structures_cache.json
```

- `contributions.json` is a list of MPContribs records or a response with that list under `data`. Each record needs `identifier`, `formula`, `data.defect.type`, `data.charge.value` and `data["energy|uncorrected"].value`. Passing this file alone also checks the corrected targets.
- `structures_cache.json` maps the first associated structure ID of each record (`structures[0].id`) to a pymatgen structure dictionary. This follows the original structure-selection convention. The association alone does not establish relaxation status. The structural comparison requires both source files and can be slow.

The supplied descriptor cache was used for the study. The full raw exports are external inputs to the optional rebuilding step. A different source revision or featuriser version may change the results.

## Additional references

- [Materials Project](https://doi.org/10.1063/1.4812323)
- [Magpie composition descriptors](https://doi.org/10.1038/npjcompumats.2016.28)
- [matminer](https://doi.org/10.1016/j.commatsci.2018.05.018)
- [pymatgen](https://doi.org/10.1016/j.commatsci.2012.10.028)
- [Local structure order parameters and site fingerprints](https://doi.org/10.1039/C9RA07755C)
