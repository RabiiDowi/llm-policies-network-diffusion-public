# Related work: draft section for the journal paper

Status: draft for the 10 December submission. It needs no new data or simulations. Every empirical statement about our own study is taken from `reports/stage2_v2_results.md` (commit `7e45955`).

Bibliographic details marked **[verify]** were found through a literature search but not checked against the publisher's record. Confirm them before submission. Align the reference style with the target journal; JASSS uses author–year.

---

## 2. Related work

### 2.1 Simple and complex contagion models

Our comparators come from two classical families of diffusion models.

**Independent Cascade (IC).** IC originated in marketing research (Goldenberg et al., 2001) and was formalised for influence maximisation by Kempe et al. (2003). Each newly active node gets one independent chance to activate each inactive neighbour, with probability *p*.

**Linear Threshold (LT).** LT descends from Granovetter's (1978) threshold models. A node activates once the weighted fraction of its active neighbours exceeds a personal threshold θ.

**General frameworks.** Kempe et al. (2003) also defined the general threshold and general cascade models. Dodds and Watts (2004) proposed a generalised contagion model with memory of past exposures. Both frameworks contain IC and LT as special cases. They also allow activation probabilities that depend on the number of exposures and differ between individuals.

**Complex contagion.** Centola and Macy (2007) argued that behaviours requiring social reinforcement spread differently from information. Under complex contagion, clustered networks with redundant ties can outperform random networks with long ties. Experimental evidence came from Centola (2010). Romero et al. (2011) measured exposure-response curves on Twitter and showed that the curve's shape depends on topic. Ugander et al. (2012) found that the number of distinct social contexts among a user's contacts predicts adoption.

**Where our engine sits.** Our Stage 2 engine is a simple-contagion process. Each node decides once, at first exposure, using an action probability estimated from LLM decisions. If it reshares, all its neighbours are exposed. Later exposures have no effect.

This is closer to **site percolation** than to IC. IC is equivalent to bond percolation: transmission is decided per edge (Newman, 2002). Here, transmission is decided per node, and every outgoing edge of a resharing node transmits (Callaway et al., 2000). We use this mapping for positioning only; we did not test it formally.

The mapping explains two features of our results.

1. **The random-placement null.** When roles are assigned independently of degree, each node's chance of resharing has the same marginal value q̄ whatever its role. A randomly mixed heterogeneous population is therefore distributionally almost identical to a homogeneous population with the same q̄. Accordingly, 0 of 72 random-placement heterogeneity contrasts were significant (estimates between −0.7 and +0.6 pp at N = 1,000). This is a property of the design, confirmed numerically, not an empirical discovery.
2. **The gap between IC and the LLM policies at the same raw rate.** IC at p = 0.218 reaches more nodes than the homogeneous LLM policy with the same RESHARE rate; on ER, 93.6% versus 61.7%. In IC, a node exposed by several active neighbours gets several attempts. The difference in mechanism is consistent with this gap, but we did not isolate its contribution experimentally.

We therefore use IC and LT as **established reference points, not as accuracy benchmarks**. Our study predicts no real cascades. The family-E contrasts are descriptive by design and imply no claim that either approach is superior. Both comparators are highly sensitive to their parameters; on ER with N = 1,000, IC reach rises from 21% to 99% as *p* goes from 0.02 to 0.30. This is why the preregistered comparator is reach-matched.

### 2.2 Heterogeneous spreaders and their position in the network

**Hubs.** On heterogeneous networks, the epidemic threshold vanishes as the degree distribution broadens, because highly connected nodes dominate spreading (Pastor-Satorras & Vespignani, 2001).

**Spreader location.** Kitsak et al. (2010) showed that a spreader's position in the network, measured by k-shell, can predict its influence better than its degree.

**Percolation with degree-dependent occupation.** Callaway et al. (2000) analysed occupation probabilities that depend on degree. This is the formal counterpart of placing behaviour types by degree.

**Heterogeneous update rules.** Pinheiro and Vasconcelos (2025) studied populations mixing simple and threshold spreaders, including how those rules are placed relative to node degree. Their work motivated our degree-based placement factor.

Our study does not replicate or validate theirs. The mechanisms differ: we use independent single-exposure action probabilities estimated from LLM outputs, while they use heterogeneity in update rules. Networks, seeding and stopping rules also differ.

**Our contribution here.** Within this literature, our contribution is a controlled measurement, not a new mechanism. We hold the population mean q̄ fixed and vary only where empirically derived role policies sit. Placing sharers on hubs or on the periphery changes reach by up to +27.7 pp and −41.5 pp respectively on BA/ER. The median absolute placement effect, 17.8 pp, is about twice the median absolute difference between LLMs, 8.7 pp. We present this as a conditional claim: *if* behavioural roles correlate with degree, where they sit matters more than which LLM produced them. The hub and periphery placements are imposed counterfactual extremes, not observed correlations.

### 2.3 LLM-based social simulation

**Agents that run their LLM throughout.** Generative agents showed that LLM-driven agents can produce believable individual and social behaviour (Park et al., 2023). Simulation systems followed:
- S3 simulates emotion, attitude and interaction in social networks (Gao et al., 2023);
- Törnberg et al. (2023) use LLM-based users to compare news-feed algorithms;
- Chuang et al. (2024) build opinion dynamics on networks of LLM agents;
- OASIS scales to around one million agents on X- and Reddit-like platforms with recommender systems (Yang et al., 2024).

These systems call the LLM inside the simulation loop. Agent behaviour is therefore implicit in model outputs, expensive at scale, and hard to separate from the simulation design.

**Hybrid designs.** HiSim drives "core" users with LLMs and the much larger set of ordinary users with conventional agent-based rules (Mou et al., 2024). Li et al. (2025) [verify authors] couple a subset of LLM agents with a data-driven diffusion model for the remaining users. In both, the motivation is partly cost, and evaluation is against real social-media data.

**LLM agents and complex contagion.** Feng et al. (2025) [verify authors] replayed human choice experiments with LLM agents. They found that the agents needed fewer exposures to adopt than humans did, and that a modest share of such agents amplified adoption in simulation. This bears directly on future work. An exposure-sensitive policy derived from LLMs might differ from human exposure-response curves, so it would need validation against human data.

**Validity of LLM respondents.** The "silicon sample" literature (Argyle et al., 2023) asks under what conditions LLM outputs can stand in for human responses. Our design avoids this claim: all conclusions concern simulated reach under LLM-derived policies, not human behaviour.

**Reviews.** A recent review surveys LLMs for spreading dynamics in complex systems (arXiv:2602.08085 [verify authors and venue]).

### 2.4 Positioning

| Approach | Behaviour source | Behaviour explicit and frozen? | Multiple-exposure effects | Uncertainty from behaviour carried into outcomes | Role attribution |
|---|---|---|---|---|---|
| IC / LT (Kempe et al., 2003) | Assumed parameters | Yes | LT: yes; IC: repeated attempts | Not applicable | No |
| Complex/generalised contagion (Centola & Macy, 2007; Dodds & Watts, 2004) | Assumed or fitted dose-response | Yes | Yes | Usually not | No |
| LLM agents in the loop (Park et al., 2023; Gao et al., 2023; Yang et al., 2024) | LLM at run time | No | Implicit | Rarely | No |
| Hybrid LLM + ABM (Mou et al., 2024; Li et al., 2025) | LLM core + rules / learned model | Partly | Model-dependent | Rarely | No |
| **This study** | LLM decisions measured once (Stage 1) | **Yes** (12 policies + pooled) | **No: single exposure (limitation)** | **Yes** (two-layer bootstrap incl. Stage 1 post clusters) | **Yes** (exact Shapley over 2⁴ role coalitions) |

The cells for other approaches summarise typical designs, not every paper. Check them against the final reference list before submission.

What we claim as our contribution:
- a preregistered pipeline that turns LLM decisions into explicit, frozen diffusion policies;
- uncertainty from those decisions carried into every diffusion contrast;
- a controlled test of role placement with q̄ held fixed;
- exact, reference-dependent Shapley attribution of reach to behavioural roles.

What we do **not** claim:
- a new contagion mechanism;
- predictive accuracy relative to IC or LT;
- validity for human behaviour;
- that the random-placement null is an empirical finding.

Our literature search was not systematic. We describe the combination above as uncommon "to our knowledge", not as unprecedented.

### 2.5 Future work this positioning motivates

An exposure-sensitive extension would let P(RESHARE) depend on the number of resharing neighbours, together with relevance and role. Such a model would be a parameterised instance of the general threshold and generalised contagion frameworks (Kempe et al., 2003; Dodds & Watts, 2004). Its possible contribution would lie in estimating the exposure-response curve from LLM decisions, not in the mechanism itself.

Our Stage 1 data contain only single-exposure decisions, so the curve cannot be estimated from them. Assuming a functional form would introduce an unsupported behavioural assumption. A proper test would require:
1. new, separately authorised LLM decisions with the exposure count varied experimentally;
2. a preregistered comparison against IC, LT and generalised contagion baselines, plus ablations that remove exposure dependence, relevance and role heterogeneity;
3. where human-validity claims are intended, comparison with human exposure-response data (e.g., Romero et al., 2011; Feng et al., 2025).

---

## References (for this section)

- Argyle, L. P., Busby, E. C., Fulda, N., Gubler, J. R., Rytting, C., & Wingate, D. (2023). Out of one, many: Using language models to simulate human samples. *Political Analysis*, 31(3), 337–351.
- Callaway, D. S., Newman, M. E. J., Strogatz, S. H., & Watts, D. J. (2000). Network robustness and fragility: Percolation on random graphs. *Physical Review Letters*, 85(25), 5468–5471.
- Centola, D. (2010). The spread of behavior in an online social network experiment. *Science*, 329(5996), 1194–1197.
- Centola, D., & Macy, M. (2007). Complex contagions and the weakness of long ties. *American Journal of Sociology*, 113(3), 702–734.
- Chuang, Y.-S., et al. (2024). Simulating opinion dynamics with networks of LLM-based agents. *Findings of NAACL 2024*. [verify author list and pages]
- Dodds, P. S., & Watts, D. J. (2004). Universal behavior in a generalized model of contagion. *Physical Review Letters*, 92(21), 218701.
- Feng, et al. (2025). The amplifier effect of artificial agents in social contagion. arXiv:2502.21037. [verify authors]
- Gao, C., et al. (2023). S³: Social-network simulation system with large language model-empowered agents. arXiv:2307.14984. [verify author list]
- Goldenberg, J., Libai, B., & Muller, E. (2001). Talk of the network: A complex systems look at the underlying process of word-of-mouth. *Marketing Letters*, 12(3), 211–223.
- Granovetter, M. (1978). Threshold models of collective behavior. *American Journal of Sociology*, 83(6), 1420–1443.
- Kempe, D., Kleinberg, J., & Tardos, É. (2003). Maximizing the spread of influence through a social network. *Proceedings of KDD '03*, 137–146.
- Kitsak, M., Gallos, L. K., Havlin, S., Liljeros, F., Muchnik, L., Stanley, H. E., & Makse, H. A. (2010). Identification of influential spreaders in complex networks. *Nature Physics*, 6, 888–893.
- Li, et al. (2025). Integrating LLM and diffusion-based agents for social simulation. arXiv:2510.16366. [verify authors]
- Mou, X., Wei, Z., & Huang, X. (2024). Unveiling the truth and facilitating change: Towards agent-based large-scale social movement simulation. *Findings of ACL 2024*, 4789–4809.
- Newman, M. E. J. (2002). Spread of epidemic disease on networks. *Physical Review E*, 66, 016128.
- Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., & Bernstein, M. S. (2023). Generative agents: Interactive simulacra of human behavior. *Proceedings of UIST '23*.
- Pastor-Satorras, R., & Vespignani, A. (2001). Epidemic spreading in scale-free networks. *Physical Review Letters*, 86(14), 3200–3203.
- Pinheiro, & Vasconcelos (2025). *Scientific Reports*, 15, 13999. [complete from the proposal's reference list]
- Romero, D. M., Meeder, B., & Kleinberg, J. (2011). Differences in the mechanics of information diffusion across topics: Idioms, political hashtags, and complex contagion on Twitter. *Proceedings of WWW '11*, 695–704.
- Shapley, L. S. (1953). A value for n-person games. In H. W. Kuhn & A. W. Tucker (Eds.), *Contributions to the Theory of Games II* (pp. 307–317). Princeton University Press.
- Törnberg, P., Valeeva, D., Uitermark, J., & Bail, C. (2023). Simulating social media using large language models to evaluate alternative news feed algorithms. arXiv:2310.05984.
- Ugander, J., Backstrom, L., Marlow, C., & Kleinberg, J. (2012). Structural diversity in social contagion. *PNAS*, 109(16), 5962–5966.
- Yang, Z., et al. (2024). OASIS: Open agent social interaction simulations with one million agents. arXiv:2411.11581. [verify author list]
