"""
Apply ICA components to raw MEG/EEG data.

This app reads an ICA object, excludes identified bad components (automatically
detected for EOG/ECG artifacts or manually specified), and reconstructs the raw data
before saving it.

Inputs:
    - mne: Path to MNE raw .fif file
    - ica: Path to ICA decomposition file
    - exclude: Optional comma-separated list of component indices to exclude
    - reject_EOG: Boolean to automatically detect and exclude EOG artifacts
    - reject_ECG: Boolean to automatically detect and exclude ECG artifacts
    - EOG_chan: Optional EOG channel name or index
    - ECG_chan: Optional ECG channel name or index
    - eog_threshold: z-score threshold of the EOG detection (default 3)
    - ecg_threshold: CTPS threshold of the ECG detection, 0-1 or 'auto' (default 'auto')
    - n_max_eog / n_max_ecg: at most this many detected components are excluded (default: all)

Outputs:
    - out_dir/raw.fif: Raw data with ICA components applied
    - out_figs/plot_overlay.png: Visualization of ICA overlay before application
    - out_report/report.html: QC report with ICA information
    - product.json: Metadata about applied ICA
"""

# Copyright (c) 2026 brainlife.io
#
# This app applies ICA decomposition to MNE raw data
#
# Authors:
# - Maximilien Chaumon (https://github.com/dnacombo)

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'brainlife_utils'))

# Standard imports
import re
import mne
import matplotlib.pyplot as plt

# Import shared utilities
from brainlife_utils import (
    load_config,
    setup_matplotlib_backend,
    ensure_output_dirs,
    create_product_json,
    add_info_to_product,
    add_raw_info_to_product,
    add_image_to_product,
    require_config_keys,
    exit_with_error
)

# Set up matplotlib for headless execution
setup_matplotlib_backend()

# Ensure output directories exist
ensure_output_dirs('out_dir', 'out_figs', 'out_report')

# Load configuration
config = load_config()
require_config_keys(config, ['mne', 'ica'])

# == LOAD DATA ==
data_file = config['mne']
raw = mne.io.read_raw_fif(data_file, preload=True)

# Load ICA object
fname = config['ica']
ica = mne.preprocessing.read_ica(fname)

# == PARSE EXCLUDE COMPONENTS ==
# Turn config['exclude'] into a list of integers, parsing the separated string to a list
if config.get('exclude') and config['exclude'] != 'None':
    config['exclude'] = [int(x) for x in re.split("\\W+", config['exclude'])]
else:
    config['exclude'] = []

# Set excluded components
ica.exclude.extend(config['exclude'])

# == PARSE EOG/ECG CHANNELS ==
eog_ch = None
if config.get('EOG_chan') and config['EOG_chan'] != 'None':
    eog_ch = config['EOG_chan']
    try:
        # Try to convert to int if it's a number
        eog_ch = int(eog_ch)
    except (ValueError, TypeError):
        # Keep as string (channel name)
        pass

ecg_ch = None
if config.get('ECG_chan') and config['ECG_chan'] != 'None':
    ecg_ch = config['ECG_chan']
    try:
        # Try to convert to int if it's a number
        ecg_ch = int(ecg_ch)
    except (ValueError, TypeError):
        # Keep as string (channel name)
        pass
    
product_items = []


# == DETECTION PARAMETERS ==
def _blank(value):
    return value is None or str(value).strip() in ('', 'None')


def _positive_number(key, default, upper=None):
    """A number > 0 (and <= upper if given); blank -> default."""
    value = config.get(key)
    if _blank(value):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = None
    if number is None or number <= 0 or (upper is not None and number > upper):
        limit = f' and at most {upper}' if upper is not None else ''
        exit_with_error(product_items, f"Invalid '{key}' value {value!r}: give a number above 0{limit}, "
                                       f"or leave it empty for the default ({default}).")
    return number


def _max_components(key):
    """Maximum number of components to exclude; blank -> no limit (None)."""
    value = config.get(key)
    if _blank(value):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = None
    if number is None or not number.is_integer() or number < 1:
        exit_with_error(product_items, f"Invalid '{key}' value {value!r}: give a whole number of at least 1, "
                                       f"or leave it empty to exclude every component above the threshold.")
    return int(number)


# EOG: z-scored correlation with the EOG channel. ECG: cross-trial phase statistics (CTPS),
# whose score is a Kuiper index between 0 and 1. MNE's 'auto' CTPS threshold depends only on
# the sampling rate and is low at high rates, so it can flag most components; a fixed
# threshold (e.g. 0.8) together with a maximum number of components is stricter.
eog_threshold = _positive_number('eog_threshold', 3.0)
ecg_threshold = config.get('ecg_threshold')
ecg_threshold = 'auto' if _blank(ecg_threshold) or str(ecg_threshold).strip() == 'auto' \
    else _positive_number('ecg_threshold', 'auto', upper=1)
n_max_eog = _max_components('n_max_eog')
n_max_ecg = _max_components('n_max_ecg')


def _exclude(kind, idx, scores, n_max):
    """Exclude the n_max best-scoring detected components (MNE returns them sorted by score)."""
    idx = [int(i) for i in idx]
    kept = idx if n_max is None else idx[:n_max]
    new = [i for i in kept if i not in ica.exclude]
    ica.exclude.extend(new)
    msg = f'{kind}: {len(idx)} component(s) above threshold'
    if n_max is not None and len(idx) > n_max:
        msg += f', the {n_max} highest-scoring kept'
    msg += f'; excluded {kept}'
    if len(kept) > len(new):
        msg += f' ({len(kept) - len(new)} already excluded)'
    add_info_to_product(product_items, msg)
    print(msg, flush=True)


# == DETECT BAD COMPONENTS ==
if config.get('reject_EOG', False):
    eog_idx, eog_scores = ica.find_bads_eog(raw, ch_name=eog_ch, threshold=eog_threshold,
                                            start=None, stop=None, l_freq=1, h_freq=10,
                                            reject_by_annotation=True, measure='zscore', verbose=None)
    _exclude(f'EOG (z-score threshold {eog_threshold})', eog_idx, eog_scores, n_max_eog)

if config.get('reject_ECG', False):
    # CTPS on heartbeat-locked epochs that are baseline-corrected over the whole epoch.
    # create_ecg_epochs band-passes (8-16 Hz) only the ECG channel to find the beats; the
    # epochs themselves are not filtered. If the data were not high-passed, each epoch keeps
    # its own offset, which dominates the phase of every component: CTPS then scores nearly
    # all components as phase-locked to the heartbeat. Removing the per-epoch mean avoids it.
    # Only the ICA's channels (and the ECG channels) are kept, and the epochs are
    # decimated as far as the data's low-pass allows without aliasing (new rate
    # >= 5 x low-pass): on long recordings, full-rate epochs of every channel
    # take several times the memory of the raw data. CTPS only needs the phase
    # of the components around each beat.
    ecg_picks = list(ica.ch_names) + [raw.ch_names[i] for i in mne.pick_types(raw.info, ecg=True)
                                      if raw.ch_names[i] not in ica.ch_names]
    if ecg_ch and ecg_ch not in ecg_picks:
        ecg_picks.append(ecg_ch)
    ecg_decim = max(1, int(raw.info['sfreq'] // (5 * raw.info['lowpass'])))
    ecg_epochs = mne.preprocessing.create_ecg_epochs(raw, ch_name=ecg_ch, l_freq=8, h_freq=16,
                                                     reject_by_annotation=True, picks=ecg_picks,
                                                     decim=ecg_decim, preload=True)
    if len(ecg_epochs) == 0:
        exit_with_error(product_items, 'reject_ECG: no heartbeat found on the ECG channel '
                                       f'({ecg_ch or "automatic"}); check ECG_chan or turn reject_ECG off.')
    ecg_epochs.apply_baseline((None, None))
    ecg_idx, ecg_scores = ica.find_bads_ecg(ecg_epochs, ch_name=ecg_ch, threshold=ecg_threshold,
                                            method='ctps', measure='zscore', verbose=None)
    add_info_to_product(product_items, f'ECG: CTPS on {len(ecg_epochs)} heartbeat epochs '
                                       f'(baseline-corrected over the whole epoch, '
                                       f'{ecg_epochs.info["sfreq"]:g} Hz)')
    del ecg_epochs
    _exclude(f'ECG (CTPS threshold {ecg_threshold})', ecg_idx, ecg_scores, n_max_ecg)

# == CREATE OVERLAY VISUALIZATION ==
# plot_overlay shows the first 3 s; it cleans a copy of the data it is given, so
# give it only those seconds (re-read from disk) instead of a copy of everything.
overlay_raw = mne.io.read_raw_fif(data_file, preload=False, verbose=False)
overlay_raw.crop(0, min(3., overlay_raw.times[-1])).load_data()
plt.figure(figsize=(12, 6))
ica.plot_overlay(overlay_raw, show=False)
del overlay_raw
overlay_fig_path = os.path.join('out_figs', 'plot_overlay.png')
plt.savefig(overlay_fig_path, dpi=150)
plt.close()

# == CREATE REPORT ==
# verbose=False at construction (not just on save() below), matching
# ICA-fit/epoch's own established convention -- report.save()'s own
# verbose=False only quiets that one call; add_ica() has no verbose
# parameter of its own to pass it to directly, so it inherits whatever
# level the Report object itself was built with. Without this, add_ica()
# runs at MNE's default log level and clogs the cluster log with its own
# chatty per-figure/per-asset progress lines (e.g. "Embedding: ...js").
report = mne.Report(title='ICA Application Report', verbose=False)
report.add_ica(ica, 'ICA Components', inst=raw)

# Add overlay information
report_text = f'<p><b>Total Components:</b> {ica.n_components_}</p>'
report_text += f'<p><b>Excluded Components:</b> {len(ica.exclude)}</p>'
if ica.exclude:
    report_text += f'<p><b>Excluded Indices:</b> {sorted(ica.exclude)}</p>'
report.save(os.path.join('out_report', 'report.html'), overwrite=True, verbose=False, open_browser=False)

# == APPLY ICA ==
# In place, 60 s at a time: applying to the whole recording at once needs about
# twice its size again in temporary arrays.
chunk = int(60 * raw.info['sfreq'])
for start in range(0, raw.n_times, chunk):
    ica.apply(raw, start=start, stop=min(start + chunk, raw.n_times))

# Save processed raw data
raw.save(os.path.join('out_dir', 'raw.fif'), overwrite=True)

# == CREATE PRODUCT.JSON ==
add_raw_info_to_product(product_items, raw)
add_image_to_product(product_items, 'ICA Overlay', filepath=overlay_fig_path)
add_info_to_product(product_items, f'Applied ICA with {len(ica.exclude)} excluded components', 'success')
create_product_json(product_items)

