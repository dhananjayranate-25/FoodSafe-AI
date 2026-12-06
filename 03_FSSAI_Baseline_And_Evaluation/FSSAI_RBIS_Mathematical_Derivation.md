# Statutory FSSAI RBIS Mathematical Derivation & Parameter Analysis

The most important conclusion is that what we should call the FSSAI baseline is not a single “FSSAI ML algorithm.” It is a rule-based inspection-prioritization framework with three connected layers:

FSSAI RBIS
                   │
        ┌──────────┴──────────┐
        │                     │
  Risk Grade / N        Inspection Process
        │                     │
        ↓                     ↓
  Scheduling &           Checklist / Grid
  Frequency              + Compliance Score
        │                     │
        └──────────┬──────────┘
                   ↓
            Inspection Action

The core mathematical part is the Risk Grade N, while the checklist is important because its inspection/compliance result feeds the compliance-profile factor M. The 2022 order then provides the operational inspection-frequency/exemption/exception layer.

Below is the version to use as our authoritative understanding of the FSSAI baseline for this project.

──────────────────────────────────────────────────────────────────────

# 1. First: What exactly is FSSAI RBIS trying to solve?

The FSSAI manual explicitly says the RBIS is intended to move from a product-based/ad-hoc approach toward a risk-based process and to focus scarce government inspection resources on businesses/products with greater risk. It has two main components:

scheduling regular inspections according to risk classification;

conducting the inspections using risk-based process-control approaches and appropriate inspection grids.

That distinction is extremely important for our project.

Our project is primarily attacking component 1:

Who should be inspected first when resources are limited?

The actual FSSAI inspection itself is then a separate checklist/compliance process.

So our final comparison should primarily be:

FSSAI RBIS risk-based prioritization
                 VS
Our ML-based predictive prioritization

not:

Our ML
VS
FSSAI checklist

The checklist is part of the mechanism that helps generate the compliance-profile input to RBIS.

──────────────────────────────────────────────────────────────────────

# 2. The actual core FSSAI equation

The heart of the RBIS is:

\[

\boxed{N = Ri \times Pri \times V \times M}

\]

where N is the risk grade / Inspection Priority Score. The manual defines these factors as:

| Factor | Meaning |
| :--- | :--- |
| **Ri** | Theoretical risk based on establishment type |
| **Pri** | Product Risk Rank |
| **V** | Production volume / licensing level |
| **M** | Compliance profile based on the last inspection report |

This is explicitly stated in the FSSAI manual.

This is the core equation that we should implement as our FSSAI baseline engine.

──────────────────────────────────────────────────────────────────────

# 3. Factor 1 — Ri: Theoretical Risk of Establishment

FSSAI says theoretical risk depends on:

- kind of food facility
- food type handled or processed
The manual proposes two Ri categories.

### Ri = 1

For:

establishments handling only food of plant origin / retail

### Ri = 4

For establishments processing food of animal origin such as:

milk and dairy products, meat, fish, poultry, eggs, plus central catering services.

The exact categories and rationale are shown in the manual's RBIS section.

So conceptually:

Establishment type / activity
            ↓
       Determine Ri
        /       \
      1           4
   lower        higher
 theoretical    theoretical
    risk          risk

──────────────────────────────────────────────────────────────────────

# 4. Factor 2 — Pri: Product Risk

This is one of the most concrete parts of the algorithm.

FSSAI defines three product-risk levels:

Low Risk      → Pri = 0.10
Medium Risk   → Pri = 0.25
High Risk    → Pri = 0.75

The manual then maps food/product categories to these values. For example, dairy products, meat, fish, eggs and several prepared-food categories are classified as high-risk, while categories such as fats/oils, edible ices, fruits/vegetables and bakery products appear as low-risk in the provided table.

The source itself uses the product-category table rather than asking the inspector to invent a product-risk value.

So our baseline needs a lookup table:

product_category → Pri

Example:

Dairy                  → 0.75
Meat                   → 0.75
Fish                   → 0.75
Eggs                   → 0.75
Prepared Foods         → 0.75
Some medium categories → 0.25
Some low categories    → 0.10

### Do not replace these with our own ML-derived values.

──────────────────────────────────────────────────────────────────────

# 5. Factor 3 — V: Production Volume / Licensing Level

This factor is especially interesting.

The manual defines:

V = 1 → Registration
V = 2 → State License
V = 3 → Central License

So this factor is not literally measuring tonnes/litres/items produced. It is using the licensing level as the volume/risk proxy in the RBIS formula.

Thus:

Registration → 1
State        → 2
Central      → 3

This is something we need to preserve exactly in our FSSAI baseline where the data permits it.

──────────────────────────────────────────────────────────────────────

# 6. Factor 4 — M: Compliance Profile

This is the most important dynamic factor.

FSSAI defines:

M = compliance profile = score of the last inspection report

The manual states:

- M = 1 in the initial phase
- M = 2 or 3 based on the score of the last inspection report.
This means the baseline is not completely static.

It works roughly like:

Initial establishment
       ↓
      M=1
       ↓
Calculate N
       ↓
Inspection occurs
       ↓
Compliance score obtained
       ↓
Update M
       ↓
Next N changes

This is one of the strongest conceptual differences between a purely static risk-category system and the FSSAI RBIS.

### Important limitation

The uploaded Chapter 6 material clearly states that M becomes 1, 2, or 3, but the exact numerical mapping from every possible checklist percentage/grade to M=2 versus M=3 is not explicitly exposed in the pages we have here.

So we should not invent that mapping.

For our implementation, we should make it configurable:

calculate_compliance_profile(last_inspection)

and document exactly which mapping we are able to substantiate from the source.

This is much safer academically than pretending we discovered a rule that is not actually stated in the supplied document.

──────────────────────────────────────────────────────────────────────

# 7. The numerical structure of the RBIS

The manual provides a table showing possible values of N during the initial phase when M = 1.

Given:

Ri ∈ {1,4}
Pri ∈ {0.10,0.25,0.75}
V ∈ {1,2,3}
M = 1

the possible values range from:

0.10

through:

9

The actual table gives combinations such as:

Ri × Pri = 1 × 0.10 = 0.10
V = 1 → N = 0.10

Ri × Pri = 4 × 0.75 = 3
V = 3 → N = 9

The manual's table explicitly lists these combinations.

So our implementation should literally be:

N = Ri * Pri * V * M

not:

N = some_custom_weighted_sum

and definitely not:

N = machine_learning_prediction

The entire purpose of the baseline is to keep it rule-based and deterministic.

──────────────────────────────────────────────────────────────────────

# 8. What does N actually do?

The manual says the risk grade N is used to:

- define risk categories
- establish low-to-top inspection priority
- adapt inspection frequency.
For the initial-phase table, the suggested categories are:

| Risk Category | N |
| :--- | :--- |
| I | 0.1–2.25 |
| II | 3–6 |
| III | 9 |

The suggested inspection periodicity in that table is:

- Category I → State discretion
- Category II → 1 inspection/year
- Category III → 1 inspection/year.
Notice something important:

N is not originally designed as a modern continuous 0–100 risk probability.

It is a rule-based inspection priority/risk grade.

That is exactly why our comparison becomes interesting.

──────────────────────────────────────────────────────────────────────

# 9. Then what is the 2022 FSSAI order doing?

The 2022 RBIS order is best understood as the operational scheduling layer on top of risk-based inspection.

The order says an inspection plan has been framed based on risk associated with food businesses, particularly to ensure mandatory inspection of high-risk food categories, and that the plan can be revised as needed. It also says the plan is to be incorporated into FoSCoS for systematic allocation of inspections.

The order also explicitly states that:

all inspections should use FoSCoRIS, with inspection reports uploaded to FoSCoS when the app cannot be used, and inspections should generally be accompanied by sampling unless a written reason is recorded.

──────────────────────────────────────────────────────────────────────

# 10. FSSAI's high-risk product categories

The 2022 order explicitly identifies these as high-risk categories:

01 – Dairy products and analogues
08 – Meat and meat products including poultry
09 – Fish and fish products
10 – Eggs and egg products
13 – Foodstuffs intended for particular nutritional uses
16 – Prepared Foods
18.1 – Indian Sweets
99.5 – Nutrients / fortified rice kernels

The order states these are high-risk categories.

This is useful for our baseline because it confirms that product category is not merely a cosmetic attribute. It is a direct component of FSSAI's risk-based inspection logic.

──────────────────────────────────────────────────────────────────────

# 11. FSSAI inspection frequency is not only a mathematical ranking

The 2022 order gives a minimum/suggested schedule by business/product combination.

The table shown in the uploaded document includes examples such as:

| Kind of business | Product category | Frequency |
| :--- | :--- | :--- |
| Manufacturer/Processor | Certain high-risk categories / FRK | Once a year |
| Manufacturer/Processor | Other listed categories | Once every two years |
| Food Service Establishments | Licensed FBOs | Once every two years |
| Certain storage businesses | Relevant high-risk foods | Once every two years |
| Certain refrigerated/frozen transport | Relevant categories | Once every two years |
| Other KOBs | Sampling-based selection | Once a year |

The order also notes that states may adjust inspection planning based on business counts, number of officers, availability of resources and similar operational factors.

This is useful for our project because it tells us:

FSSAI combines risk classification with an inspection-frequency policy.

Our AI, in contrast, will primarily produce a predictive priority ranking.

──────────────────────────────────────────────────────────────────────

# 12. Exceptions are part of the FSSAI system

This is very important.

FSSAI does not mean:

Calculate N once
        ↓
inspect only according to N forever

The 2022 order has additional inspection triggers.

For example:

### Follow-up inspection

Where follow-up is needed to verify corrective action.

### Complaint-driven inspection

The order includes inspections triggered by complaints, irrespective of food-product category. The inspection is to be done as soon as possible, with a specified outer timeframe in the order.

### Food-safety emergencies

Emergency investigation/inspection is separately triggered and should happen at the earliest.

### Major non-conformity from third-party audit / hygiene rating

The order calls for inspection after receipt of information about a major non-conformity.

### Expired licenses

The order also specifies inspection/action rules around expired licenses.

This gives us a very important understanding:

RBIS is a scheduled risk-based system plus exceptional event-driven inspection rules.

──────────────────────────────────────────────────────────────────────

# 13. FoSCoRIS is NOT the RBIS algorithm

This distinction should be very clear in your viva.

FoSCoRIS is the technology/platform used to execute and monitor inspections.

The manual describes it as a web-based real-time inspection platform for Food Safety Officers, including geo-tagging, time-stamping, real-time data collection and multiple levels of verification.

So:

RBIS
= risk/scheduling logic

FoSCoRIS
= digital inspection execution + monitoring platform

Don't compare our ML model against FoSCoRIS itself.

──────────────────────────────────────────────────────────────────────

# 14. Now the inspection checklist layer

This is where all the uploaded:

- General Manufacturing
- Catering
- Retail
- Storage & Warehouses
- Transport
- Milk
- Meat
- Slaughter House
documents become relevant.

These are sector-specific inspection checklists.

The corrigendum explicitly explains that the revised inspection checklists are divided by business type and use compliance markings such as:

C  = Compliance
NC = Non-compliance
PC = Partial Compliance
NA = Not Applicable / Not Observed

and the Food Safety Officer awards marks according to these findings.

──────────────────────────────────────────────────────────────────────

# 15. The checklist scoring system

The core marking logic in the corrigendum is:

| Finding | Normal question | Asterisk (*) question |
| :--- | :--- | :--- |
| Compliance | **2** | **4** |
| Non-compliance | **0** | **0** |
| Partial compliance | **1** | **0** |
| Not applicable / not observed | **2** | **0** |

The corrigendum also explains that asterisk-marked questions are considered especially important to food safety, and failure in an asterisk item leads to non-compliance.

This is hugely important for understanding the FSSAI mechanism.

The checklist is weighted.

It is not simply:

number of good answers / total questions

Instead, some questions carry 4 points, particularly critical/asterisk requirements.

──────────────────────────────────────────────────────────────────────

# 16. Five major checklist dimensions

Across the sector-specific checklists, the major sections repeatedly appear as:

1. Design & Facilities
2. Control of Operation
3. Maintenance & Sanitation
4. Personal Hygiene
5. Training & Records / Complaint Handling

──────────────────────────────────────────────────────────────────────

# 17. Different businesses have different checklist totals

This is another important point.

There is not one universal checklist score out of 100.

For example, the provided documents show:

General Manufacturing → /90
Milk Processing       → /110
Catering              → /114
Retail                → /68
Storage/Warehouse     → /74
Transport              → /56
Meat Processing       → /100
Slaughter House       → /90

and each has its own grading thresholds. For example, the transport checklist has total 56 with A'/A/B/no-grade thresholds, while retail has a total of 68 with different thresholds.

This means:

We must never invent one universal FSSAI checklist threshold and call it the FSSAI algorithm.

The checklist is KOB-specific.

──────────────────────────────────────────────────────────────────────

# 18. The Milk guidance document is different

Your large Milk guidance PDF is useful, but it is not itself the RBIS formula.

It is a GMP/GHP/FSMS guidance document, containing implementation guidance and an inspection checklist for the relevant sector. It explicitly says its fourth section provides an inspection checklist and indicative scoring.

So for our project taxonomy:

Chapter 6 RBIS section
        ↓
CORE RISK ALGORITHM

Sector checklists / corrigendum
        ↓
COMPLIANCE MEASUREMENT

2022 RBIS order
        ↓
CURRENT OPERATIONAL SCHEDULING/POLICY

FoSCoRIS
        ↓
DIGITAL EXECUTION / MONITORING

──────────────────────────────────────────────────────────────────────

# 19. The most important FSSAI baseline we should actually implement

Now let's convert everything above into software requirements.

We should build a dedicated Python module:

fssai_baseline/
│
├── risk_factors.py
├── product_risk.py
├── compliance_profile.py
├── risk_grade.py
├── categorization.py
├── scheduling.py
└── ranking.py

──────────────────────────────────────────────────────────────────────

# 20. FSSAI baseline — Step 1

Input:

Establishment

We need to determine:

Ri
Pri
V
M

Then:

N = Ri * Pri * V * M

──────────────────────────────────────────────────────────────────────

# 21. FSSAI baseline — Step 2: Ri engine

Create:

def get_Ri(establishment):
    ...

Conceptually:

if plant-origin/retail:
    Ri = 1
elif animal-origin processing / dairy / meat / fish / poultry / eggs
     / central catering:
    Ri = 4

But because our actual training dataset is expected to be Chicago, there is a major issue:

### Chicago is not an Indian FSSAI-licensed environment.

Therefore, we cannot pretend the Chicago records literally contain:

FSSAI establishment category

We will need a transparent mapping layer.

For example:

Chicago establishment type
        ↓
Mapped to FSSAI-like business/product category
        ↓
Ri / Pri / V

But every mapping must be documented.

──────────────────────────────────────────────────────────────────────

# 22. FSSAI baseline — Step 3: Pri engine

Create a lookup table:

FSSAI_PRODUCT_RISK
------------------
category
risk_level
Pri
source

Example:

High → 0.75
Medium → 0.25
Low → 0.10

This part is comparatively straightforward because the manual directly provides the product-risk categories and values.

──────────────────────────────────────────────────────────────────────

# 23. FSSAI baseline — Step 4: V engine

Create:

def get_V(license_category):
    ...

Rules:

Registration → 1
State        → 2
Central      → 3

But again, Chicago doesn't have Indian FSSAI license classes.

Therefore:

### We should NOT fake this.

We have two academically defensible choices:

### Option A — Use an explicitly defined proxy mapping

Document:

“Because the external dataset does not contain FSSAI licensing classes, a transparent proxy is used to approximate this factor.”

or

### Option B — Hold V constant

This can be cleaner for a fair comparison if license level cannot be reconstructed.

The second option deserves serious consideration because otherwise we risk turning the FSSAI baseline into our own invented FSSAI model.

I prefer constant V / neutral treatment unless we find a defensible mapping.

──────────────────────────────────────────────────────────────────────

# 24. FSSAI baseline — Step 5: M engine

For establishments with prior inspection history:

last inspection
       ↓
compliance outcome / score
       ↓
M

For first-time/initial cases:

M = 1

The source explicitly says M starts at 1 and becomes 2 or 3 based on the previous inspection report.

But because our Chicago data does not contain FSSAI checklist-level score percentages, we need to define how we translate the available historical inspection result into the compliance-profile concept.

Again:

### Do not silently invent a mapping.

We can create a documented compliance_profile_mapper and report exactly what proxy is being used.

──────────────────────────────────────────────────────────────────────

# 25. FSSAI baseline — Step 6: Calculate N

Once we have:

Ri
Pri
V
M

we calculate:

\[

N = Ri \times Pri \times V \times M

\]

Example only:

Ri  = 4
Pri = 0.75
V   = 2
M   = 2

N = 4 × 0.75 × 2 × 2
  = 12

### This is only an illustration of the formula, not an example official threshold.

──────────────────────────────────────────────────────────────────────

# 26. FSSAI baseline — Step 7: Convert N into priority

For our research experiment, we need something very important.

FSSAI uses N to classify inspection priority/frequency, but our experiment asks:

Given capacity K, which K establishments should be inspected first?

Therefore we need an evaluation adaptation:

FSSAI N score
      ↓
sort descending
      ↓
FSSAI priority ranking
      ↓
Top-K

This is something we are adding for fair experimental comparison.

We should write this clearly in the report:

“The original RBIS uses its risk grade to classify risk and determine inspection frequency. For comparative evaluation under a fixed inspection capacity K, establishments are additionally ranked by the resulting RBIS risk grade N and the top K are selected.”

That prevents us from falsely saying:

“FSSAI officially selects exactly the top K by N.”

It doesn't.

──────────────────────────────────────────────────────────────────────

# 27. FSSAI baseline should therefore have TWO outputs

### Original-policy output

N
Risk Category
Suggested Inspection Frequency

### Experimental output

FSSAI Priority Rank
Top-K FSSAI Queue

This is excellent because we preserve the real methodology while making the comparison possible.

──────────────────────────────────────────────────────────────────────

# 28. Our proposed AI system

Now compare that with our model.

Historical features
      ↓
ML model
      ↓
Probability of future high-risk outcome
      ↓
Calibration
      ↓
0–100 risk score
      ↓
Top-K ranking

Our model learns from historical outcomes.

FSSAI baseline uses predefined rules.

──────────────────────────────────────────────────────────────────────

# 29. The fundamental difference

This is the central research story of the entire project.

### FSSAI RBIS

Predefined domain rules
        +
Establishment risk
        +
Product risk
        +
License/volume factor
        +
Previous compliance
        ↓
Fixed risk grade N
        ↓
Inspection category/frequency

### Our AI

Historical inspection outcomes
        +
Historical violations
        +
Temporal patterns
        +
Establishment attributes
        +
Location
        +
Available complaint/context information
        ↓
Machine Learning
        ↓
Probability of future serious non-compliance
        ↓
Calibrated risk score
        ↓
Top-K inspection queue

This is not “AI replaces FSSAI.”

It is:

A predictive decision-support system compared against an existing rule-based risk-prioritization baseline.

──────────────────────────────────────────────────────────────────────

# 30. What information should go into our FSSAI baseline database?

We should maintain a separate table:

fssai_baseline_assessment

with:

establishment_id

ri
ri_reason

pri
pri_category
pri_reason

v
v_reason

m
m_reason

risk_grade_n
risk_category
inspection_frequency

fssai_priority_rank
prediction_date

This is very useful because during the viva we can open:

Restaurant A

and show:

FSSAI Baseline
-------------------------
Ri = 1
Pri = 0.75
V = 2
M = 2
N = 3.0
Priority = #18

and beside it:

Our AI
-------------------------
Probability = 0.87
Risk Score = 87
Priority = #4

Then we compare what actually happened.

──────────────────────────────────────────────────────────────────────

# 31. The comparison experiment

This should become our main experimental setup.

Suppose:

1,000 establishments
Inspection capacity = 100

We generate two queues:

1,000 establishments
                           │
              ┌────────────┴────────────┐
              ↓                         ↓
       FSSAI RBIS                  Our ML Model
              ↓                         ↓
        N / ranking               risk score
              ↓                         ↓
          Top 100                    Top 100
              │                         │
              └────────────┬────────────┘
                           ↓
                  Actual future outcomes
                           ↓
                Compare performance

Then calculate:

Recall@100
Precision@100
False Negative Rate
PR-AUC
Ranking quality
Calibration (for our probabilistic model)

The most intuitive viva question becomes:

“If the authority can inspect only 100 establishments, which method captures more establishments that actually turn out to have serious non-compliance?”

──────────────────────────────────────────────────────────────────────

# 32. One VERY important fairness rule

We need to make the comparison as fair as possible.

We should use:

Only information available before the prediction/inspection decision.

For both FSSAI baseline and our AI:

2024 prediction
    ↓
Only information known before 2024

No future violations.

No future inspection score.

No future result.

This prevents leakage and makes the comparison meaningful.

──────────────────────────────────────────────────────────────────────

# 33. What from FSSAI goes into our ML?

This is another important distinction.

We should not simply copy the FSSAI factors into our ML model and call that AI.

The FSSAI factors can appear as:

### A. Baseline features

For example:

FSSAI_Ri
FSSAI_Pri
FSSAI_V
FSSAI_previous_compliance

We can optionally include these in the ML feature set later.

But the main model should have its broader historical/temporal feature set.

──────────────────────────────────────────────────────────────────────

# 34. Our final architecture now becomes clearer

HISTORICAL DATA
                           │
              ┌────────────┴────────────┐
              │                         │
              ↓                         ↓
       FSSAI BASELINE             OUR AI SYSTEM
              │                         │
     Ri / Pri / V / M             Feature Engineering
              │                         │
              ↓                         ↓
          N score                    ML Model
              │                         │
              ↓                         ↓
        Risk category            Probability
              │                         │
              ↓                    Calibration
       Frequency / rank                 │
              │                         ↓
              │                    Risk 0–100
              │                         │
              └────────────┬────────────┘
                           ↓
                    FIXED CAPACITY K
                           ↓
                    Compare Top-K
                           ↓
                  Actual Inspection
                     Outcomes
                           ↓
                    Evaluation

──────────────────────────────────────────────────────────────────────

# 35. What NOT to implement from these documents

This will save us a huge amount of unnecessary work.

We do not need to implement all of FSSAI operational infrastructure.

We do not need to reproduce:

- FoSCoRIS mobile application
- FoSCoS portal
- officer device specifications
- e-inspection mechanisms
- full laboratory workflows
- every sector-specific checklist
- every FSSAI regulatory provision
- the complete Indian licensing ecosystem
The Chapter 6 material clearly covers much more than RBIS, including inspection procedure, documentation, FoSCoRIS infrastructure and hardware/connectivity.

For our project, the minimum FSSAI reproduction is:

Ri
+
Pri
+
V
+
M
↓
N
↓
Risk Category
↓
FSSAI Priority/Inspection Policy

with the checklist/compliance mechanism represented where the data permits.

──────────────────────────────────────────────────────────────────────

# 36. What I would call the FSSAI module in our project

Don't name the code:

fssai_algorithm.py

as if FSSAI has one monolithic algorithm.

Use:

fssai_rbis/
│
├── risk_factors.py
├── product_risk.py
├── compliance_profile.py
├── risk_grade.py
├── risk_category.py
├── scheduling_policy.py
├── priority_ranking.py
└── README.md

And inside the README:

Implementation of a research baseline based on FSSAI's documented Risk-Based Inspection System (RBIS), adapted to the available external dataset.

That wording is academically much safer.

──────────────────────────────────────────────────────────────────────

# 37. The biggest issue we need to solve before coding the FSSAI baseline

There is one thing we must not gloss over:

Our likely primary dataset is Chicago Food Inspections, whereas FSSAI's RBIS was designed around India's licensing/registration and product/business classifications.

Therefore the data fields:

Ri
Pri
V
M

will not map perfectly to Chicago.

So before coding the baseline, we should create a FSSAI-to-Chicago mapping document:

| FSSAI variable | Required information | Chicago equivalent | Mapping status |
| :--- | :--- | :--- | :--- |
| Ri | Establishment/activity type | Chicago facility type | Possible proxy |
| Pri | FSSAI product category | Food/business category | May be partial |
| V | Registration/state/central license | Not directly available | ⚠️ |
| M | Previous FSSAI checklist compliance score | Historical inspection result/score | Proxy |
| N | Calculated risk grade | Calculated | Yes |

This table should be in our methodology.

And where a factor genuinely cannot be obtained:

we document the limitation rather than inventing data.

That is probably the single most important methodological decision for our FSSAI comparison.

──────────────────────────────────────────────────────────────────────

# 38. The FSSAI knowledge we should retain as our "goldmine"

For this project, remember these 10 facts:

### FSSAI-RBIS Core

1. RBIS exists to allocate scarce inspection resources toward greater-risk food businesses.

2. The core score is:

\[

\boxed{N = Ri \times Pri \times V \times M}

\]

3. Ri = theoretical establishment risk.

4. Pri = product risk, with documented values 0.10 / 0.25 / 0.75.

5. V = licensing/production-volume proxy 1 / 2 / 3 for Registration / State / Central License.

6. M = previous compliance profile, starting at 1 and becoming 2 or 3 based on the last inspection report.

7. N determines risk category, inspection priority and inspection frequency.

8. FSSAI also has sector-specific inspection checklists, where individual findings receive weighted marks and critical asterisk questions have special treatment.

9. FSSAI's current operational inspection plan contains additional rules for routine inspections, follow-up, complaints, emergencies, major non-conformities, expired licenses and other triggers.

10. FoSCoRIS is the digital inspection/sampling execution and monitoring platform, not the RBIS scoring formula itself.

──────────────────────────────────────────────────────────────────────

# 39. Therefore, our actual final comparison is

This is the one sentence I want you to remember:

FSSAI baseline = documented rule-based RBIS risk grade and scheduling logic; Proposed system = data-driven ML prediction of future serious non-compliance followed by risk scoring and Top-K prioritization.

Then:

SAME TEST ESTABLISHMENTS
                         │
              ┌──────────┴──────────┐
              ↓                     ↓
        FSSAI-RBIS              OUR AI MODEL
              ↓                     ↓
        N / policy              probability
              ↓                     ↓
       FSSAI ranking           risk score
              ↓                     ↓
            Top-K                Top-K
              └──────────┬──────────┘
                         ↓
                  ACTUAL OUTCOME
                         ↓
                Recall@K / Precision@K
                PR-AUC / FNR / etc.

This gives us a clean, defensible, research-grade comparison.

And one final caution: we should not claim that our future result will be “better than FSSAI.” Our research question is whether, under a controlled historical evaluation and common inspection capacity, the proposed ML prioritization experimentally outperforms or complements the FSSAI-style rule-based baseline. That is the correct scientific framing.
