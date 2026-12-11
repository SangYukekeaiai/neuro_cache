# lays.parser: the YAML readers the modules share

The parser turns the hand-written YAML inputs into Python objects: the layer (`SNNProb`), the
hardware (`SNNArch`, `SNNBitwidths`) and the node mapspace (`SNNDataflow`). It has no command of
its own. The scheduler, the tracer, the NoC simulator and `lays.formats` import it.

## Example

From the repo folder, with `src` on `PYTHONPATH`:

```python
from lays.parser import SNNProb, SNNArch, SNNBitwidths, SNNDataflow

prob = SNNProb("examples/workloads/sample_snn_layer.yaml")
arch = SNNArch("examples/arch/loas_inst16_node32kb.yaml")
bits = SNNBitwidths("examples/arch/loas_inst16_node32kb.yaml")
flow = SNNDataflow("examples/node_mapspace/loas.yaml")
flow.validate_for_arch(arch)
print(prob.prob_bound, prob.prob_factors)
print(arch.mem_name, arch.mem_instances, arch.has_local_buffer, arch.has_noc_buffer)
print(bits.bw_weight, bits.bw_psum, bits.bw_vmem, bits.dram_latency)
print(flow.node_dim_capacity)
```

The first line printed is the layer's seven bounds in the order `KH, KW, CIN, COUT, HO, WO, T` and
the prime factors of each bound, which the scheduler assigns to loop levels.

## What it reads

| Input | Example | Read by |
|---|---|---|
| layer YAML: key `problem` with `KH, KW, CIN, COUT, HO, WO, T` | `examples/workloads/sample_snn_layer.yaml` | `parse_snn_layer`, `SNNProb` in `layer.py` |
| arch YAML: key `arch.storage` with the levels `NodeLevel`, `NoCLevel`, `OffChip` | `examples/arch/` | `parse_snn_arch`, `SNNArch` in `arch.py` |
| arch YAML: key `arch.bitwidths` (`BW_WEIGHT`, `BW_PSUM`, `BW_VMEM`, `DRAM_LATENCY`) | the same files | `parse_snn_bitwidths`, `SNNBitwidths` in `bitwidths.py` |
| node mapspace YAML: key `dataflow.node_dim_capacity` | `examples/node_mapspace/` | `parse_snn_dataflow`, `SNNDataflow` in `node_mapspace.py` |

The docstring at the top of each file gives the YAML layout it accepts and which keys are optional.

## Outputs

None: the parser writes no file. Each class holds the parsed values as attributes. The formats the
modules pass to one another are defined under `src/lays/formats/`, not here.

## Files

| File | What it holds |
|---|---|
| `layer.py` | The seven dimension indices (`DIM_KH` ... `DIM_T`), `SNN_REDUCTION_DIMS` (`KH`, `KW`, `CIN`), `parse_snn_layer` and `SNNProb` (`prob_bound`, `prob_factors`). |
| `arch.py` | `parse_snn_arch` and `SNNArch`: the three memory levels (`MEM_NODE`, `MEM_NOC`, `MEM_OFFCHIP`), their instance counts, the PEs per node and the optional byte capacities of the node buffer and the NoC-level buffer (`has_local_buffer`, `has_noc_buffer`). |
| `bitwidths.py` | `parse_snn_bitwidths` and `SNNBitwidths`: bits per weight, partial-sum and membrane-potential element, and the DRAM latency factor, each with a default when the key is absent. |
| `node_mapspace.py` | `parse_snn_dataflow` and `SNNDataflow`: what each dimension may do inside one node (`full`, a positive temporal cap, or `{spatial: N}` for PE-parallel fanout); `validate_for_arch` checks the spatial product against the PEs per node. |

## Known limits

- `SNNArch` accepts exactly the three levels `NodeLevel`, `NoCLevel`, `OffChip`, innermost first, and
  stops on any other list.
- A node mapspace that leaves a dimension out bars it from the node; a dimension name outside the seven
  stops the parse.
- `SNNProb` skips an unknown key under `problem` with a warning and stops on a missing dimension.
- A missing `arch.bitwidths` key takes its default (`BW_WEIGHT` 8, `BW_PSUM` 32, `BW_VMEM` 32,
  `DRAM_LATENCY` 0.25), so a misspelt key is not an error.

## Tests

No test file covers the parser alone. These tests parse the example files through it:
`tests/test_nocsim_dram_bytes.py`, `tests/test_nocsim_weight_dependencies.py`,
`tests/test_nocsim_weight_resend.py`, `tests/test_tracer_bridge_offsets.py`, `tests/test_tracer_cli.py`.
