# Customer Behavior Analytics & Experimentation Pipeline

This project simulates a product event stream and turns it into customer lifecycle analytics:

- onboarding, activation, usage, and monetization event generation
- time-indexed daily event datasets
- user lifecycle tables with drop-off fields
- cohort-based retention analysis
- onboarding A/B experiment measurement
- acquisition channel CAC vs. LTV evaluation
- CSV outputs, plots, and an executive summary report

## What This Demonstrates

The code is organized as a small analytics production pipeline rather than a single notebook. Each layer has one job:

- simulation creates a reproducible event stream with configurable customer mix and channel quality
- transformation builds daily event indexes and per-user lifecycle milestones
- analytics calculates retention, funnel drop-offs, segment summaries, and acquisition unit economics
- experimentation runs two-proportion tests on onboarding variants
- reporting writes reproducible CSVs, charts, metadata, and an executive summary

## Project Structure

```text
customer_behavior_pipeline/
  analytics.py      # cohort retention, funnel, acquisition economics
  cli.py            # command line runner
  config.py         # simulation and channel configuration
  constants.py      # event names, metrics, and lifecycle vocabulary
  experiments.py    # two-proportion tests for onboarding variants
  pipeline.py       # event stream transformations
  reporting.py      # CSV, plot, and markdown report generation
  simulation.py     # synthetic event stream simulator
  validation.py     # shared DataFrame input checks
tests/
  conftest.py
  test_cli.py
  test_config.py
  test_experiments.py
  test_pipeline.py
  test_transforms_exact.py
  test_validation.py
```

## Quick Start

```bash
python3 -m pytest
python3 -m customer_behavior_pipeline --users 5000 --seed 42
```

Or with `make`:

```bash
make test
make run
```

The runner writes:

- raw simulated data to `data/raw/`
- processed lifecycle and daily datasets to `data/processed/`
- analysis CSVs and plots to `outputs/`
- an executive markdown summary to `reports/executive_summary.md`

## Example CLI Options

```bash
python3 -m customer_behavior_pipeline \
  --users 8000 \
  --start-date 2024-08-01 \
  --sim-days 120 \
  --seed 7 \
  --max-retention-week 8
```

## Analysis Questions Covered

1. Where do customers drop off between signup, onboarding, activation, retention, and payment?
2. Which signup cohorts retain best over time?
3. Did the guided onboarding variant improve activation or retention?
4. Which acquisition channels produce the best LTV/CAC trade-off?

## Test Coverage

The test suite includes both simulation-level checks and exact tests built from a small hand-authored dataset.
The exact tests verify:

- daily event aggregation
- cohort and week-number assignment
- lifecycle milestone flags
- cohort retention rates
- funnel conversion and drop-off math
- CAC, LTV, ROI, and channel ranking
- onboarding experiment lift and p-values
- CLI output generation into isolated temporary directories
