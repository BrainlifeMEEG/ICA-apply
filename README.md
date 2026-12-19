<h1 align="center">Reject ICA components</h1>

<p align="center">
  Removes selected ICA components from continuous MEG/EEG with MNE-Python ICA.apply(), optionally auto-detecting EOG and ECG components, and outputs the cleaned raw data with an overlay plot and report.
</p>

<p align="center">
  <a href="https://github.com/brainlife/abcd-spec"><img src="https://img.shields.io/badge/ABCD_Spec-v1.1-green.svg" alt="ABCD Spec v1.1"></a>
  <a href="https://doi.org/10.25663/brainlife.app.679"><img src="https://img.shields.io/badge/Brainlife-brainlife.app.679-blue.svg" alt="Run on brainlife.io"></a>
  <a href="license.txt"><img src="https://img.shields.io/badge/License-AGPL--3.0-lightgrey.svg" alt="License"></a>
</p>

## At a glance

<!-- brainlife-app:begin (generated from the App manifest; edit the manifest, not this block) -->

> **Removes selected ICA components from continuous MEG/EEG with MNE-Python ICA.apply(), optionally auto-detecting EOG and ECG components, and outputs the cleaned raw data with an overlay plot and report.**

Reads a fitted ICA object (for example from ICA-fit) and the raw data, excludes the union of the components already marked in the ICA, those listed in `exclude` and, if enabled, those found by `find_bads_eog` / `find_bads_ecg`, then reconstructs the signal with `ICA.apply()`. Use it to remove ocular or cardiac artifacts after fitting ICA on the same data. A `product.json` reports the number of excluded components.

| | |
|---|---|
| **Inputs** | `neuro/meeg/mne/raw` · `neuro/meeg/mne/ica` |
| **Outputs** | `neuro/meeg/mne/raw` · `report/html` |
| **Container** | `brainlifemeeg/mne:1.12.1` |
| **Resources** | 1 CPU · 40 GB memory · 2 h walltime |
| **Run it** | [doi.org/10.25663/brainlife.app.679](https://doi.org/10.25663/brainlife.app.679) |

#### Inputs

| Input | Datatype | Required | Description |
|---|---|---|---|
| `mne` | `neuro/meeg/mne/raw` | yes | Continuous MEG/EEG data (MNE raw) to clean. |
| `ica` | `neuro/meeg/mne/ica` | yes | Fitted ICA decomposition of the same data (e.g. from ICA-fit). |

#### Outputs

| Output | Datatype | Description |
|---|---|---|
| `out_dir` | `neuro/meeg/mne/raw` | Raw data with the excluded ICA components removed (`raw.fif`). |
| `out_figs` | — | Overlay plot of the signal before and after ICA cleaning (`plot_overlay.png`); not archived, shown in `product.json`. |
| `out_report` | `report/html` | HTML QC report with the ICA decomposition and excluded components (`report.html`). |

<details>
<summary><b>Parameters</b> (9)</summary>

| Parameter | Type | Default | Description |
|---|---|---|---|
| `exclude` | string | `""` | Component indices to exclude, in addition to any already marked in the ICA object (`ica.exclude`); the union of the two is excluded. Separate indices with commas, spaces or semicolons (e.g. `0, 1, 13`). |
| `reject_EOG` | boolean | `false` | Automatically detect EOG-related components with `mne.preprocessing.ICA.find_bads_eog` (z-scored correlation) and exclude them. |
| `EOG_chan` | string | `""` | Name of the single EOG channel used for the automatic EOG detection. Give a channel name; a number (index) does not work. If empty, MNE uses the EOG-type channel(s) of the data, and raises an error (`No EOG channel(s) found`) if there are none. |
| `reject_ECG` | boolean | `false` | Automatically detect ECG-related components with `mne.preprocessing.ICA.find_bads_ecg` (cross-trial phase statistics) and exclude them. |
| `ECG_chan` | string | `""` | Name of the single ECG channel used for the automatic ECG detection. Give a channel name; a number (index) does not work. If empty, MNE uses the ECG-type channel if present, otherwise it reconstructs an ECG signal from the MEG channels; EEG-only data without an ECG channel raises an error. |
| `eog_threshold` | number | `3` | z-score threshold of the automatic EOG detection: components whose correlation with the EOG channel exceeds this z-score are flagged. |
| `n_max_eog` | integer | `""` (no limit) | Exclude at most this many EOG components, the highest-scoring first. Empty: every component above the threshold. |
| `ecg_threshold` | number or `auto` | `auto` | Threshold (0–1) of the automatic ECG detection, on the cross-trial phase statistic (Kuiper index). `auto` is MNE's value, which depends only on the sampling rate and is low at high rates (about 0.16 at 1100 Hz), so it can flag most components; a fixed value such as `0.8` is stricter. |
| `n_max_ecg` | integer | `""` (no limit) | Exclude at most this many ECG components, the highest-scoring first. Empty: every component above the threshold. |

</details>

<!-- brainlife-app:end -->

## Running the App

### On brainlife.io

Open the App at [doi.org/10.25663/brainlife.app.679](https://doi.org/10.25663/brainlife.app.679), select the raw data from your project as the `mne` input and the fitted ICA as the `ica` input, set the parameters and press **Execute**. The results are saved to your project as `neuro/meeg/mne/raw` (cleaned data) and `report/html` (QC report); the overlay plot is shown on the process page.

### Locally

You need [Singularity/Apptainer](https://apptainer.org/); the App runs in `brainlifemeeg/mne:1.12.1`.

1. Clone this repository with its `brainlife_utils` submodule:

   ```bash
   git clone --recurse-submodules --branch v1.0 https://github.com/BrainlifeMEEG/ICA-apply.git
   cd ICA-apply
   ```

2. Create `config.json` with the paths to your inputs and the parameters:

   ```json
   {
       "mne": "/path/to/sub-01_task-example_raw.fif",
       "ica": "/path/to/ica.fif",
       "exclude": "",
       "reject_EOG": false,
       "reject_ECG": false,
       "EOG_chan": "",
       "ECG_chan": ""
   }
   ```

3. Run `./main`. The outputs are written to `out_dir/`, `out_figs/` and `out_report/`, and `product.json` to the working directory.

## Configuration Parameters

| key | type | default | description |
|---|---|---|---|
| `exclude` | string | `""` | Component indices to exclude, in addition to any already marked in the ICA object (`ica.exclude`); the union of the two is excluded. Separate indices with commas, spaces or semicolons (e.g. `0, 1, 13`). |
| `reject_EOG` | boolean | `false` | Whether to automatically detect and exclude EOG artifact components using `mne.preprocessing.ICA.find_bads_eog`. |
| `EOG_chan` | string | `""` | Name of the single EOG channel for the automatic EOG detection (optional). Give a channel name; a number (index) does not work. If empty, MNE uses the EOG-type channel(s) of the data, and raises an error (`No EOG channel(s) found`) if there are none. |
| `reject_ECG` | boolean | `false` | Whether to automatically detect and exclude ECG artifact components using `mne.preprocessing.ICA.find_bads_ecg`. |
| `ECG_chan` | string | `""` | Name of the single ECG channel for the automatic ECG detection (optional). Give a channel name; a number (index) does not work. If empty, MNE uses the ECG-type channel if present, otherwise it reconstructs an ECG signal from the MEG channels; EEG-only data without an ECG channel raises an error. |
| `eog_threshold` | number | `3` | Z-score threshold of the automatic EOG detection: components whose correlation with the EOG channel exceeds this z-score are flagged. |
| `n_max_eog` | integer | `""` (no limit) | Exclude at most this many EOG components, the highest-scoring first. Empty: every component above the threshold. |
| `ecg_threshold` | number or `auto` | `auto` | Threshold (0–1) of the automatic ECG detection, on the cross-trial phase statistic (Kuiper index). `auto` is MNE's value, which depends only on the sampling rate and is low at high rates (about 0.16 at 1100 Hz), so it can flag most components; a fixed value such as `0.8` is stricter. |
| `n_max_ecg` | integer | `""` (no limit) | Exclude at most this many ECG components, the highest-scoring first. Empty: every component above the threshold. |

## Local Testing

```bash
# Edit config.json to point "mne" and "ica" at real files, then:
python main.py
```

## Technical Details

The app uses MNE-Python's ICA functionality to apply component exclusion to raw data. It supports:
- Manual component exclusion via index specification
- Automatic EOG artifact detection using correlation analysis (`find_bads_eog`: z-score threshold `eog_threshold`, default 3, 1-10 Hz band-pass; at most `n_max_eog` components)
- Automatic ECG artifact detection using cross-trial phase statistics (`find_bads_ecg`: method `ctps`, threshold `ecg_threshold`, default MNE's `auto`; at most `n_max_ecg` components). The statistic is computed on heartbeat-locked epochs (`create_ecg_epochs`, beats found on the 8-16 Hz band-passed ECG channel) that are baseline-corrected over the whole epoch: on data that were not high-passed, each epoch's offset would otherwise make nearly every component look phase-locked to the heartbeat.
- Memory: long recordings (e.g. several concatenated runs) are handled within about twice the size of the loaded data. The heartbeat epochs keep only the ICA's channels and the ECG channel and are decimated as far as the data's low-pass allows (new rate at least 5 times the low-pass); the overlay figure uses the first 3 s only; the ICA is applied in place, 60 s at a time (same result as in one go).
- Quality control visualization and reporting

## Citing

If you use this App, please cite it, the software it builds on and brainlife.io:

- Reject ICA components. brainlife.io App. [doi:10.25663/brainlife.app.679](https://doi.org/10.25663/brainlife.app.679)
- Gramfort A, et al. MEG and EEG data analysis with MNE-Python. Front Neurosci 7(267):1-13 (2013). [doi:10.3389/fnins.2013.00267](https://doi.org/10.3389/fnins.2013.00267)
- Hayashi S, Caron BA, Heinsfeld AS, et al. brainlife.io: a decentralized and open-source cloud platform to support neuroscience research. *Nature Methods* 21:809–813 (2024). [doi:10.1038/s41592-024-02237-2](https://doi.org/10.1038/s41592-024-02237-2)
- Avesani P, McPherson B, Hayashi S, et al. The open diffusion data derivatives, brain data upcycling via integrated publishing of derivatives and reproducible open cloud services. *Scientific Data* 6:69 (2019). [doi:10.1038/s41597-019-0073-y](https://doi.org/10.1038/s41597-019-0073-y)

## Authors

- Saeed Zahran (https://github.com/zahransa)
- Maximilien Chaumon (https://github.com/dnacombo)

## Funding

[![Wellcome-226486/Z/22/Z](https://img.shields.io/badge/Wellcome-226486%2FZ%2F22%2FZ-purple.svg)](https://wellcome.org/)
[![NIH-NINDS-U24NS140384](https://img.shields.io/badge/NIH_NINDS-U24NS140384-green.svg)](https://reporter.nih.gov/project-details/11261037)
[![NIH-NINDS-UM1NS132207](https://img.shields.io/badge/NIH_NINDS-UM1NS132207-green.svg)](https://reporter.nih.gov/project-details/11411328)
[![NIH-NIBIB-R01EB029272](https://img.shields.io/badge/NIH_NIBIB-R01EB029272-green.svg)](https://reporter.nih.gov/project-details/10262925)
[![NIH-NIBIB-R01EB030896](https://img.shields.io/badge/NIH_NIBIB-R01EB030896-green.svg)](https://reporter.nih.gov/project-details/10428625)
[![NIH-NIMH-R01MH126699](https://img.shields.io/badge/NIH_NIMH-R01MH126699-green.svg)](https://reporter.nih.gov/project-details/10460628)
[![NIH-NIDCD-R01DC020088](https://img.shields.io/badge/NIH_NIDCD-R01DC020088-green.svg)](https://reporter.nih.gov/project-details/11140284)
[![NSF-BCS-1734853](https://img.shields.io/badge/NSF_BCS-1734853-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1734853)
[![NSF-BCS-2203524](https://img.shields.io/badge/NSF_BCS-2203524-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2203524)
[![NSF-IIS-1636893](https://img.shields.io/badge/NSF_IIS-1636893-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1636893)
[![NSF-OAC-2148729](https://img.shields.io/badge/NSF_OAC-2148729-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148729)
[![NSF-IIS-1912270](https://img.shields.io/badge/NSF_IIS-1912270-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1912270)
[![NSF-IIS-2148700](https://img.shields.io/badge/NSF_IIS-2148700-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148700)
[![NSF-OAC-1916518](https://img.shields.io/badge/NSF_OAC-1916518-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1916518)
[![ANR-20-NEUC-0004](https://img.shields.io/badge/ANR-20--NEUC--0004-orange.svg)](https://anr.fr/Project-ANR-20-NEUC-0004/)

<sub>brainlife.io, which runs this App, is publicly funded by Wellcome, the U.S. National Institutes of Health and the U.S. National Science Foundation; acknowledging that support helps keep it running. These Apps were also supported by the French Agence Nationale de la Recherche (ANR-20-NEUC-0004).</sub>

## License

Copyright (c) 2026 MEEG Brainlife team. Licensed under AGPL-3.0, see [license.txt](license.txt).
