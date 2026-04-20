# Executive Summary

## Overall Performance

- Users simulated: 5,000
- Activation rate: 33.1%
- Week 1 retention: 24.0%
- Paid conversion: 7.2%
- Observed LTV: $8.29

## Funnel Drop-Off

The largest relative drop-off happened at `became_paid`, where 70.1% of users failed to progress from the previous step.

## Onboarding Experiment

The guided onboarding treatment changed activation by 7.5% versus control with p-value 0.0000.

## Acquisition Quality

Best LTV-to-cost channel: `organic_search` with observed LTV $8.22, signup cost $1.80, and LTV/cost ratio 4.57.

Best segment by observed LTV: `enterprise` at $18.80 per user.

## Output Files

- Raw users: `data/raw/users.csv`
- Raw events: `data/raw/events.csv`
- Daily event index: `data/processed/daily_event_index.csv`
- User lifecycle table: `data/processed/user_lifecycle.csv`
- Cohort retention: `outputs/cohort_retention.csv`
- Funnel drop-offs: `outputs/funnel_dropoffs.csv`
- Onboarding A/B test: `outputs/onboarding_ab_test.csv`
- Channel unit economics: `outputs/channel_unit_economics.csv`
- Retention heatmap: `reports/cohort_retention_heatmap.png`
- Funnel plot: `reports/funnel_dropoffs.png`
- Channel LTV/CAC plot: `reports/channel_ltv_cac.png`
