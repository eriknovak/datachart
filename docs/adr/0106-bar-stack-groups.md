---
status: accepted
---

# A stack group stacks bar series in one slot, and every bar stack splits by sign

A bar chart groups, stacks or overlays its series, one choice for the whole
chart. Issue #401 needs both at once: bars side by side per category, one of
them split into parts. `BarChart(stack_group=...)` names the series that
stack together inside a grouped chart.

## Commitments

- **A stack group is a property of the bar layer, and the panel slots by
  it.** In group mode each stack group takes one bar slot and every other
  series its own. A slot sits where its first series comes. `bar_mode` keeps
  its three values.
- **Stack groups survive composition and join by name.** Two figures that
  name the same stack group stack together in a `Panel`.
- **A stack group is one slot per value axis.** This amends ADR 0080, which
  said grouped bars do not stack. The slots still divide one width over the
  whole panel, and a name used on both axes takes a slot on each, so the two
  stacks never draw over each other.
- **Stack groups take only the group mode.** `BarChart` and `Panel` raise a
  `ValueError` under "stack" and "overlay", and the lollipop mark rejects
  them for the reason it rejects the stack mode (ADR 0097).
- **Every bar stack splits by sign.** Positive bars rise from zero and
  negative ones fall from it, in stack groups and in `bar_mode="stack"`.
  One running total drew a negative bar back over the positive one below it.
  Rounded corners go to the outermost bar on each side of zero, which amends
  ADR 0101: it rounded only the last bar of the whole stack.

## Considered options

- *A fourth `bar_mode`.* Rejected: the mode would still need a way to say
  which series stack, and that name alone is enough.
- *Let a panel's "stack" or "overlay" mode drop the stack groups.* Rejected:
  the caller's grouping would vanish without notice.
- *Split only stack groups by sign.* Rejected: the same data would draw
  differently in the two modes, through two stacking paths.
