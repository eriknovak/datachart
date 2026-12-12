---
status: accepted
---

# A critical difference diagram is a bare figure drawn from a public statistics result

A critical difference diagram (issue #396) compares models benchmarked on
many datasets: each model's average rank (1 = best) on one axis, and a bar
joining every tie group of models whose differences are not statistically
significant. Users drew it with `hfawaz/cd-diagram` or the Julia
`CriticalDifferenceDiagrams.jl`, outside the datachart theme and `Grid`, and
recomputed the ranks to report them in a table.

## Commitments

- **The statistics are a public function, the chart only draws.** A function
  in `datachart.utils.stats` takes long records `{label, dataset, value}`
  and returns average ranks, the Friedman result, pairwise p-values, the
  tie groups and, for Nemenyi, the critical distance. The chart front calls it
  at build time and hands the result to its layer, so the numbers a paper
  reports are the numbers the figure shows, and no test runs at draw time.
- **Wilcoxon-Holm by default, Nemenyi as an option.** The default post-hoc
  test is the two-sided Wilcoxon signed-rank test (Pratt zero handling) per
  pair with Holm's step-down adjustment, as both reference packages use; it
  keeps more power than Nemenyi when datasets are many. `test="nemenyi"`
  uses Demšar's (2006) critical distance and draws it as a bar above the
  axis. No other adjustment (Bonferroni) is offered.
- **The Friedman test gates, but never blocks.** When it is not significant
  the result holds one tie group of all models and a warning names the
  p-value. The ranks stay visible for exploratory use, and the single bar
  tells the reader none differ.
- **Tie groups are maximal cliques of non-significant pairs, marked per
  member.** Wilcoxon-Holm non-significance is not transitive and need not
  follow rank order, so a tie group can skip a model ranked between its
  members. Each bar spans its best to worst member with a dot at every
  member, so a skipped model reads as outside. Tie groups of one are dropped.
  The search is a small Bron–Kerbosch routine, not a `networkx` dependency.
- **Complete blocks only.** Both tests need every model scored on every
  dataset; a dataset missing any score is dropped with one warning naming
  it. Fewer than three models or two complete datasets is an error, since
  the Friedman test needs three. Higher scores are better unless
  `higher_is_better=False`.
- **Classic layout.** A horizontal rank axis, best on the left, titled
  "average rank (1 = best)"; names on elbow lines, better half left, rest
  right, each with its average rank; tie group bars packed greedily into the
  fewest non-overlapping lanes under the axis, names below the last lane.
  Two bars share a lane only when a member dot fits between them. The
  layout is in points: rows sit 1.5 name sizes apart and spare height stays
  below the diagram. Margins follow the longest measured name until the
  axis would drop under 30% of the width; then the names shrink, to 7
  points at the least, and past that a warning asks for a larger `figsize`.
  The fit runs at every draw, except on an axes the user has zoomed.
- **A bare figure.** One `ChartKind` row (ADR 0065) whose layer owns its
  axes with the axis off, like the Sankey (ADR 0026): no panel furniture,
  scales, limits or emphasis. It nests in a `Grid` cell and `Panel`
  rejects it as not overlayable.
- **Own style family.** `plot_cd_*` theme keys for the axis, names, elbow
  lines, tie group bars, member dots and the CD bar (ADR 0071 naming).

## Considered options

- **A rank dot plot** — one row per model, tie group brackets beside the names.
  The mockup review found it easier for reading ties, and it scales past 15
  models. Rejected as the default because readers of ML papers expect the
  classic layout; not offered as an option, since a second drawing path
  doubles the tests.
- **Tie groups as runs of neighbouring ranks**, as Demšar draws Nemenyi. Rejected:
  correct for Nemenyi, whose ties are interval-shaped, but it misdraws
  Wilcoxon-Holm ties that skip a model.
- **Raising when Friedman is not significant**, as `hfawaz/cd-diagram` does.
  Rejected: it blocks exploratory use, and the single tie group already says
  nothing differs.
- **Statistics kept internal.** Rejected: users would recompute ranks and
  p-values for their tables, and could get different numbers.
