---
title: CriticalDifferenceDiagram
---

# CriticalDifferenceDiagram

Each model's average rank across many datasets, with a bar joining the models whose differences are not significant. The [Critical Difference Diagram guide](../../how-to-guides/charts/criticaldifferencediagram.ipynb) shows every feature on real data; this page is the contract: the function, the shape of its data, the keys `style` takes, and the constant each parameter accepts.

## Function

::: datachart.charts.CriticalDifferenceDiagram
    options:
        heading_level: 3

## Data

Each record in `data` is a [`CriticalDifferenceRecordAttrs`](#datachart.typings.CriticalDifferenceRecordAttrs); the `label`, `dataset` and `value` parameters rename its keys.

::: datachart.typings.CriticalDifferenceRecordAttrs
    options:
        heading_level: 3

## Style

`style` takes the keys of [`CriticalDifferenceStyleAttrs`](#datachart.typings.CriticalDifferenceStyleAttrs). Every key falls back to the theme, so the same keys set the default look through [`config`](../config.md).

::: datachart.typings.CriticalDifferenceStyleAttrs
    options:
        heading_level: 3

## Constants

The parameters that accept a constant, with the class in [datachart.constants](../constants.md) that lists its values.

| Parameter | Constant |
| :-- | :-- |
| `test` | [`CRITICAL_DIFFERENCE_TEST`](../constants.md#datachart.constants.CRITICAL_DIFFERENCE_TEST) |
| `figsize` | [`FIG_SIZE`](../constants.md#datachart.constants.FIG_SIZE) |

## Composition

Whether the figure composes with each composition function.

| Function | Composes |
| :-- | :-- |
| [`Grid`](../utils/index.md#datachart.utils.Grid) | yes |
| [`Panel`](../utils/index.md#datachart.utils.Panel) | no |
