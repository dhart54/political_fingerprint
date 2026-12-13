# Offline member-first selector check

From checkpoints/area-audit in the repository, run

```sh
PYTHONPATH=../../backend python -B -m unittest test_member_first test_selector_shadow
PYTHONPATH=../../backend python -B selector_shadow.py
```

The CLI constructs synthetic partitions in memory and prints the common trace after comparing exact serialized bytes alone, beside a shared case, and beside an unrelated replacement. It needs only the checkout and backend Python environment. The application never imports the shadow module.

## What runs

The adapter calls the existing selector's receipt consistency function and its native compiler accounting on separate synthetic congressional projections. It passes no proposed display findings. The tests also call the full public selector with inactive rows and empty review states to verify unchanged receipts-only fallback. No approvals are created or simulated. The experiment does not exercise active publication or infer how a private viewer chose its content.

“Before” means a structurally consistent receipt or separate role input. It does not mean approved for display. “After” means a disposition for the scoped question under synthetic review pins. No production scoring or interpretation is performed.

| Synthetic input | Before | Shadow disposition |
| --- | --- | --- |
| Two reviewed certification variants | Both consistent | One recurring group with both original variants |
| Passage with contextual review | Consistent | Context only |
| Same case directly reviewed in each partition | Consistent for each | Independently eligible in each |
| Nonempty swapped source or mismatched stage | Consistent in this isolated receipt check | Withheld |
| Missing or repeated receipt | Missing or inconsistent | Hold missing action or reject invalid batch |
| Sponsor, cosponsor or presentation | Separate role inputs | Only the exact reviewed capacity |
| Voice procedure | Separate procedural input | Context only, never an individual ballot |

The shadow checks pins from the sanitized excerpts. The fixture source references are deliberately minimal. They cannot certify a real owner's evidence. The next test requires a privately authorized, independently reviewed candidate inventory including omissions and original reasons, before display selection. Compare that inventory with the actual selected action IDs for each owner and flag unexplained inclusions or omissions without setting a target overlap.
