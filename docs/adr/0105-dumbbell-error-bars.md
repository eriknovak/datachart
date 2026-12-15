---
status: accepted
---

# Dumbbell endpoints carry error bars on the row's own line

A dumbbell chart (ADR 0050) compares a before and an after value per row. When
both are estimates, the reader needs each one's interval to judge whether the
change is larger than the noise (#403). ADR 0057 kept error bars to the
scatter chart; this record widens them to the dumbbell.

## Commitments

- **Errors read as on scatter.** `start_err` and `end_err` are distances from
  the endpoint, a number or a `[low, high]` pair. Both charts draw them
  through one function, so a bar's gap, cap, colour and muting stay the same.
- **Both bars sit on the row's line.** When the two intervals overlap they
  share that line, and the coloured caps say where each one stops.
- **Coincident endpoints keep both bars.** They draw one dot, but each error
  is its own fact about the data.
- **Endpoint labels clear both bars.** A label sits past the farthest bar end
  on its side, not just past its dot as ADR 0050 had it. It returns to the dot
  when that bar is shorter than the marker or ends outside the axes.
- **Own style keys.** `plot_dumbbell_error_*` starts from the scatter values,
  as the rest of the dumbbell family stands apart from scatter.

## Considered options

**Shifting the bars off the line**, start above and end below, was rejected.
Overlaps read a little more clearly, but a bar no longer passes through its
dot, the rows grow taller, and the start bar takes the place of the direction
arrow.
