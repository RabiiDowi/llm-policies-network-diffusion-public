# Boundary-variance p-value correction: original vs corrected significance

Post-analysis correction (not part of the preregistered execution). For the contrasts whose policy-variance estimate is at the zero boundary (family H only), p-values are recomputed from the same conservative bootstrap draws that define the reported interval; all other p-values are unchanged. Holm (primary), BH and BY are re-applied within the original families, per outcome. Source: `paper/scripts/boundary_correction.py` (validated against the committed outputs).

## primary

| Outcome | Family | n | boundary | Holm orig → corr | BH orig → corr | BY orig → corr |
|---|---|---|---|---|---|---|
| cascade_size | A_legacy_pooled | 108 | 0 | 59 → 59 | 73 → 73 | 59 → 59 |
| cascade_size | E_conventional | 432 | 0 | 233 → 233 | 289 → 289 | 259 → 259 |
| cascade_size | H_heterogeneity | 216 | 71 | 124 → 123 | 143 → 140 | 135 → 134 |
| cascade_size | M_models | 216 | 0 | 140 → 140 | 157 → 157 | 147 → 147 |
| cascade_size | P_prompts | 108 | 0 | 55 → 55 | 61 → 61 | 55 → 55 |
| cascade_size | R_relevance | 216 | 0 | 125 → 125 | 207 → 207 | 157 → 157 |
| cascade_size | T_template_plus_context | 108 | 0 | 85 → 85 | 105 → 105 | 95 → 95 |
| reach | A_legacy_pooled | 108 | 0 | 70 → 70 | 79 → 79 | 74 → 74 |
| reach | E_conventional | 432 | 0 | 244 → 244 | 296 → 296 | 268 → 268 |
| reach | H_heterogeneity | 216 | 54 | 137 → 136 | 145 → 143 | 139 → 138 |
| reach | M_models | 216 | 0 | 130 → 130 | 160 → 160 | 147 → 147 |
| reach | P_prompts | 108 | 0 | 54 → 54 | 62 → 62 | 58 → 58 |
| reach | R_relevance | 216 | 0 | 88 → 88 | 196 → 196 | 117 → 117 |
| reach | T_template_plus_context | 108 | 0 | 84 → 84 | 103 → 103 | 93 → 93 |
| cascade_size | **all** | 1404 | 71 | 821 → 820 | 1035 → 1032 | 907 → 906 |
| reach | **all** | 1404 | 54 | 807 → 806 | 1041 → 1039 | 896 → 895 |

| H by placement | Outcome | Holm orig → corr | BH orig → corr | BY orig → corr |
|---|---|---|---|---|
| random | cascade_size | 1/72 → 1/72 | 5 → 2 | 1 → 1 |
| sharer_hub | cascade_size | 61/72 → 61/72 | 68 → 68 | 64 → 64 |
| sharer_periphery | cascade_size | 62/72 → 61/72 | 70 → 70 | 70 → 69 |
| random | reach | 0/72 → 0/72 | 2 → 0 | 0 → 0 |
| sharer_hub | reach | 65/72 → 65/72 | 71 → 71 | 67 → 67 |
| sharer_periphery | reach | 72/72 → 71/72 | 72 → 72 | 72 → 71 |

## topic_cluster

| Outcome | Family | n | boundary | Holm orig → corr | BH orig → corr | BY orig → corr |
|---|---|---|---|---|---|---|
| cascade_size | A_legacy_pooled | 108 | 0 | 56 → 56 | 79 → 79 | 57 → 57 |
| cascade_size | E_conventional | 432 | 0 | 230 → 230 | 294 → 294 | 255 → 255 |
| cascade_size | H_heterogeneity | 216 | 70 | 121 → 120 | 142 → 140 | 134 → 133 |
| cascade_size | M_models | 216 | 0 | 131 → 131 | 154 → 154 | 137 → 137 |
| cascade_size | P_prompts | 108 | 0 | 55 → 55 | 61 → 61 | 55 → 55 |
| cascade_size | R_relevance | 216 | 0 | 123 → 123 | 206 → 206 | 170 → 170 |
| cascade_size | T_template_plus_context | 108 | 0 | 96 → 96 | 103 → 103 | 99 → 99 |
| reach | A_legacy_pooled | 108 | 0 | 67 → 67 | 82 → 82 | 74 → 74 |
| reach | E_conventional | 432 | 0 | 240 → 240 | 299 → 299 | 273 → 273 |
| reach | H_heterogeneity | 216 | 60 | 136 → 135 | 145 → 143 | 139 → 138 |
| reach | M_models | 216 | 0 | 128 → 128 | 158 → 158 | 133 → 133 |
| reach | P_prompts | 108 | 0 | 54 → 54 | 62 → 62 | 59 → 59 |
| reach | R_relevance | 216 | 0 | 95 → 95 | 193 → 193 | 143 → 143 |
| reach | T_template_plus_context | 108 | 0 | 87 → 87 | 100 → 100 | 96 → 96 |
| cascade_size | **all** | 1404 | 70 | 812 → 811 | 1039 → 1037 | 907 → 906 |
| reach | **all** | 1404 | 60 | 807 → 806 | 1039 → 1037 | 917 → 916 |

| H by placement | Outcome | Holm orig → corr | BH orig → corr | BY orig → corr |
|---|---|---|---|---|
| random | cascade_size | 0/72 → 0/72 | 4 → 2 | 1 → 1 |
| sharer_hub | cascade_size | 59/72 → 59/72 | 68 → 68 | 64 → 64 |
| sharer_periphery | cascade_size | 62/72 → 61/72 | 70 → 70 | 69 → 68 |
| random | reach | 0/72 → 0/72 | 2 → 0 | 0 → 0 |
| sharer_hub | reach | 65/72 → 65/72 | 71 → 71 | 67 → 67 |
| sharer_periphery | reach | 71/72 → 70/72 | 72 → 72 | 72 → 71 |

## Every contrast whose significance changed under any procedure

| Source | Outcome | Family | arm_a | Topology | N | Placement | Δ (pp of N) | reported 95% interval (pp) | p orig | p corr | Holm | BH | BY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| primary | cascade_size | H_heterogeneity | per_agent:llama:detailed | ba | 1000 | random | -0.12 | [-0.77, 0.10] | 0.01370 | 0.13030 | ns | sig→ns | ns |
| primary | cascade_size | H_heterogeneity | per_agent:llama:concise | er | 200 | random | +0.58 | [-0.20, 1.49] | 0.00850 | 0.14510 | ns | sig→ns | ns |
| primary | cascade_size | H_heterogeneity | per_agent:mistral:concise | ws | 1000 | random | -0.04 | [-0.36, 0.02] | 0.00650 | 0.08390 | ns | sig→ns | ns |
| primary | cascade_size | H_heterogeneity | per_agent:qwen:detailed | ws | 200 | sharer_periphery | -1.24 | [-2.25, -0.24] | 0.00005 | 0.01080 | sig→ns | sig | sig→ns |
| primary | reach | H_heterogeneity | per_agent:llama:concise | er | 200 | random | +2.19 | [-1.06, 5.51] | 0.02790 | 0.17880 | ns | sig→ns | ns |
| primary | reach | H_heterogeneity | per_agent:mistral:concise | ws | 1000 | random | -0.12 | [-1.10, 0.11] | 0.00700 | 0.13140 | ns | sig→ns | ns |
| primary | reach | H_heterogeneity | per_agent:mistral:concise | ws | 200 | sharer_periphery | -1.60 | [-2.63, -0.45] | 0.00010 | 0.00560 | sig→ns | sig | sig→ns |
| topic_cluster | cascade_size | H_heterogeneity | per_agent:llama:concise | er | 200 | random | +0.58 | [-0.19, 1.58] | 0.00670 | 0.13870 | ns | sig→ns | ns |
| topic_cluster | cascade_size | H_heterogeneity | per_agent:mistral:concise | ws | 1000 | random | -0.04 | [-0.36, 0.03] | 0.01020 | 0.11490 | ns | sig→ns | ns |
| topic_cluster | cascade_size | H_heterogeneity | per_agent:qwen:detailed | ws | 200 | sharer_periphery | -1.24 | [-2.20, -0.26] | 0.00005 | 0.01070 | sig→ns | sig | sig→ns |
| topic_cluster | reach | H_heterogeneity | per_agent:llama:concise | er | 200 | random | +2.19 | [-1.05, 5.73] | 0.02210 | 0.17560 | ns | sig→ns | ns |
| topic_cluster | reach | H_heterogeneity | per_agent:mistral:concise | ws | 1000 | random | -0.12 | [-1.10, 0.13] | 0.00940 | 0.13960 | ns | sig→ns | ns |
| topic_cluster | reach | H_heterogeneity | per_agent:mistral:concise | ws | 200 | sharer_periphery | -1.60 | [-2.54, -0.41] | 0.00030 | 0.00660 | sig→ns | sig | sig→ns |
