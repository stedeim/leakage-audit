# How Savings is Calculated

## Overview

LeakageAudit calculates savings based on findings that are verified and approved by authorized users. This document explains the methodology, formulas, and principles behind our savings calculations.

## Core Principles

1. **Conservative Estimates** - We always use conservative assumptions to ensure credibility
2. **Evidence-Based** - Every dollar of savings must have supporting evidence
3. **Client-Controlled** - Only findings approved by authorized users count as verified savings
4. **Auditable** - Complete trail of how each savings figure was calculated
5. **Transparent** - No black-box calculations

## Finding Types and Calculation Methods

### 1. Rate Mismatch (Overcharge)

**Calculation:**
```
Expected Charge = Quantity × Contract Rate
Actual Charge = Quantity × Billed Rate
Savings = Actual Charge - Expected Charge
```

**Example:**
- Contract rate: $250 per visit
- Billed rate: $275 per visit
- Quantity: 4 visits
- Expected: 4 × $250 = $1,000
- Actual: 4 × $275 = $1,100
- **Savings: $100**

**Annualization:**
If this service is monthly: $100 × 12 = $1,200/year

### 2. Unauthorized Escalation

**Calculation:**
```
Allowed Annual Increase = Previous Year Average × (Contract Escalation %)
Actual Annual Increase = Current Year Average - Previous Year Average
Excess Increase = Actual Increase - Allowed Increase
Monthly Savings = Excess Increase
Annual Savings = Monthly Savings × 12
```

**Example:**
- Previous year average: $1,000/month
- Contract allows: 3% annual increase = $30
- Actual increase: $80/month
- Excess increase: $80 - $30 = $50
- **Monthly Savings: $50**
- **Annual Savings: $600**

### 3. Duplicate Charges

**Calculation:**
```
Savings = Full Amount of Duplicate Invoice
```

**Example:**
- Invoice #1001: $2,322 (original)
- Invoice #1001-DUP: $2,322 (duplicate)
- **Savings: $2,322** (one-time)

**Note:** This is a one-time savings, not annualized.

### 4. Frequency Non-Compliance (Under-Service)

**Calculation:**
```
Required Visits = Contract Frequency × Service Period
Provided Visits = Visits Claimed on Invoice
Missed Visits = Required - Provided
Value Per Visit = Total Charge ÷ Provided Visits
Savings = Missed Visits × Value Per Visit
```

**Example:**
- Contract: 2 visits/week
- Service period: 4 weeks = 8 required visits
- Invoice claims: 6 visits at $250/visit = $1,500
- Missed visits: 8 - 6 = 2
- Value per visit: $1,500 ÷ 6 = $250
- **Savings: 2 × $250 = $500**

**Annualization:**
If this pattern repeats monthly: $500 × 12 = $6,000/year

### 5. Emergency Misclassification

**Calculation:**
```
Emergency Rate = Rate Charged
Regular Rate = Contract Regular Rate
Overcharge Per Unit = Emergency Rate - Regular Rate
Savings = Overcharge Per Unit × Quantity
```

**Example:**
- Charged at emergency rate: $127.50/hour
- Contract regular rate: $85/hour
- Hours billed: 5
- Overcharge: ($127.50 - $85) × 5 = $212.50
- **Savings: $212.50** (one-time)

**Note:** Only flagged if work order/timestamp shows it wasn't truly an emergency.

### 6. Renewal Risk

**Calculation:**
This is not a savings finding but an alert. No savings amount calculated.

## Annualization Rules

### When to Annualize

We annualize savings when:
1. The issue is recurring (happens regularly)
2. The contract covers a future period
3. The pattern is documented over multiple invoices

### Annualization Formulas

**Monthly Pattern:**
```
Annual Savings = Monthly Savings × 12
```

**Weekly Pattern:**
```
Annual Savings = Weekly Savings × 52
```

**Quarterly Pattern:**
```
Annual Savings = Quarterly Savings × 4
```

**One-Time Only:**
Some findings are not annualized:
- Duplicate invoices (already paid once)
- One-time overcharges without recurring pattern
- Historical issues that have been corrected

### Conservative Approach

When uncertain about frequency:
- Use the **lower** estimate
- Document assumptions clearly
- Allow client to adjust if they have better data

## Verification Workflow

### Status Progression

1. **New** - Finding created by audit engine
   - Not counted in savings yet
   - Needs review

2. **Under Review** - Being examined by user
   - Not counted in savings yet
   - Evidence being validated

3. **Client Approved** - User verifies finding is valid
   - **NOW COUNTED IN VERIFIED SAVINGS**
   - Used for billing calculations
   - Included in reports

4. **Client Rejected** - User determines finding is invalid
   - Not counted in savings
   - Reason documented

5. **Disputed** - Sent to vendor for resolution
   - Still counted in savings until resolved
   - May be adjusted after vendor response

6. **Resolved** - Final outcome determined
   - Amount may be adjusted based on vendor credit
   - Actual recovered amount tracked

## Confidence Scores

Each finding includes a confidence score (0-100%) that reflects:

- **90-100%**: High confidence
  - Exact rate match to contract
  - Clear contract violation
  - Duplicate with exact match

- **70-89%**: Medium-high confidence
  - Good evidence but needs verification
  - Fuzzy matching used
  - Estimates involved

- **50-69%**: Medium confidence
  - Requires additional evidence
  - Manual verification needed
  - Assumptions made

- **Below 50%**: Low confidence
  - Flagged for review
  - Insufficient evidence
  - Needs client input

Lower confidence findings should receive extra scrutiny before approval.

## Billing Calculation

LeakageAudit billing is based on verified savings:

```
Monthly Base Fee = $500 (default, configurable)

Monthly Savings Fee = (Total Verified Annual Savings × Savings Share %) ÷ 12

Total Monthly Bill = Base Fee + Savings Fee
```

**Example:**
- Verified annual savings: $120,000
- Savings share: 25%
- Savings fee: ($120,000 × 0.25) ÷ 12 = $2,500
- Base fee: $500
- **Total monthly bill: $3,000**

### Key Points

1. **Only verified (approved) savings count** toward billing
2. Base fee applies even if no savings found
3. Savings share is calculated annually then divided by 12
4. Client always controls what becomes "verified"

## Assumptions and Documentation

Every finding includes a `calculationDetails` JSON object that shows:

```json
{
  "contractRate": 250.00,
  "billedRate": 275.00,
  "quantity": 4,
  "expected": 1000.00,
  "actual": 1100.00,
  "variance": 100.00,
  "variancePercent": 10.00,
  "assumptions": [
    "Monthly recurring service",
    "12-month contract period remaining"
  ]
}
```

This transparency allows:
- Clients to verify calculations
- Auditors to trace every number
- Disputes to be resolved with evidence
- Trust in the platform

## Example Scenarios

### Scenario 1: Simple Overcharge

**Finding:** Landscaping charged $275/visit instead of contract $250
- Frequency: Weekly (4x/month)
- One-time savings: $25 × 4 = $100
- Annual savings: $100 × 12 = $1,200
- Status: Client Approved
- **Result: Counts toward verified savings**

### Scenario 2: Duplicate Invoice

**Finding:** Same invoice submitted twice
- Amount: $5,000
- Frequency: One-time
- Annual savings: $0 (one-time event)
- Status: Client Approved
- **Result: $5,000 one-time savings**

### Scenario 3: Escalation Overage

**Finding:** 8% increase vs 3% allowed
- Monthly impact: $200
- Period remaining: 8 months on contract
- Conservative annualization: $200 × 12 = $2,400
- Status: Client Approved
- **Result: $2,400 annual savings**

### Scenario 4: Under-Service

**Finding:** 6 visits provided vs 8 required
- Missing value: $500/month
- Frequency: Recurring monthly
- Annual impact: $500 × 12 = $6,000
- Status: Under Review (awaiting service logs)
- **Result: Not yet counted (pending approval)**

## Best Practices

1. **Always approve findings individually** - Don't batch approve without review
2. **Document approval reasoning** - Add notes explaining why you verified
3. **Request supporting documentation** - Get service logs, work orders, etc.
4. **Conservative annualization** - When in doubt, use lower estimate
5. **Track actual recoveries** - Update findings when vendor issues credit
6. **Review periodically** - Quarterly review of all approved findings

## Questions?

For questions about how a specific finding was calculated, check:
1. The finding's calculation details panel
2. The referenced contract clauses
3. The invoice line items
4. The audit logs for that finding

Every calculation is transparent and explainable.
