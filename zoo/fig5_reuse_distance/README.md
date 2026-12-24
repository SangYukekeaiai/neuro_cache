# Figure 5: reuse distance of weight lines

This task makes Figure 5 of the paper. For VGG16 on the loas architecture
(T=4), it shows the share of weight accesses at each LRU reuse distance. The
reuse distance of an access is the number of distinct 64-byte weight lines
touched since the same line was last accessed. The figure draws three layers
(conv 1, conv 5 and conv 9), each as the mean over 10 input samples.

| File | What it is |
|---|---|
| `run.py` | Measures one weight trace and writes one CSV file of reuse-distance counts |
| `plot.py` | Draws the figure from the CSV files in `results/` and prints the caption's numbers |
| `results/` | The 130 CSV files and the figure (`fig_reuse_pdf.pdf`, `fig_reuse_pdf.png`) |

## How to run

`run.py` measures one weight trace per call and writes one CSV file:

```
python zoo/fig5_reuse_distance/run.py TRACE.wcts LAYER SAMPLE OUT.csv
```

It needs only the Python standard library. `TRACE.wcts` is a WCTS weight
stream with 1 byte per weight (see `src/lays/formats/tracer_to_cache_weight_stream.py`).
`LAYER` and `SAMPLE` are copied into the output rows. The output has the
columns `layer,sample,kind,bin_lo,count`: one `cold` row (`bin_lo` -1, first
access to a line) and one `reuse` row per distance bin (`bin_lo` 0 for
distance 0, then powers of two, each bin holding distances from `bin_lo` up
to, but not including, twice `bin_lo`).

`plot.py` takes no arguments and needs `matplotlib` and `numpy` (both in the
root `requirements.txt`):

```
python zoo/fig5_reuse_distance/plot.py
```

It reads every CSV file in `results/`, prints per layer the mean accesses per
sample, the cold lines and the share of accesses at distance 0, and stops
unless `results/` holds one CSV file for every pair of layer and sample.

## Where the results land

- `results/sample_<SSS>_layer_<LL>_<name>.csv`: 130 files, 13 layers by 10
  samples (samples 000 to 009), written by `run.py`.
- `results/fig_reuse_pdf.pdf` and `results/fig_reuse_pdf.png`: the figure.
  `plot.py` overwrites both.

## What this task does not record

`run.py` handles one trace per call. No tracked script records the loop that
ran it over the 130 traces, and the traces are not in the repo, so the 130
CSV files cannot be remade from this folder alone.

`plot.py` uses the first installed font among Gill Sans, Gill Sans MT, Lato,
Source Sans Pro and DejaVu Sans, and prints which one it used. On a machine
without the font of the tracked figure, the redrawn figure has the same data
and different letter shapes.
