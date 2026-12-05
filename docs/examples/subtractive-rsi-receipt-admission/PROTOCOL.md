# Receipt-waiver rule admission, version 0.1.0

## Question

Can a retail decision desk reject a shortcut that overlooks a decisive fact, admit the same shortcut when policy makes that fact irrelevant, and withdraw approval when the requirement returns? This is a synthetic development pilot, specified and run by the same team in one session.

## Design

Use all eight distinct returns formed by crossing days since purchase (10 or 40), receipt (absent or present), and channel (shop or web). The return window is 30 days. Test all eight subsets of these three fields as proposed ways of grouping records, including the empty key. Evaluate candidates against three successive policies, each with a fresh set of decisions. First require a receipt, then waive the receipt, then reinstate the requirement. An overdue return is outside the window under all three policies. An in-window return without a required receipt needs a receipt. Every other in-window return is eligible.

A rule is valid on this finite domain precisely when all records with the same proposed key have the same correct desk decision. Every candidate receives a new verdict each epoch. Only a supported admission may authorize reuse. A rejection must carry a pair of record IDs with equal proposed keys and different current decisions. Defer a consistent candidate when declared combinations are missing. A real conflict is enough for rejection even if evidence is incomplete. Check the supplied rows' coverage once per epoch, before evaluating proposed rules. This coverage condition uses explicit finite input values and is specific to this pilot.

## Measurements and controls

1. Evaluate all 24 rule and epoch combinations on complete fixtures. Compare admissions and rejections against a separately written decision table and an exhaustive pairwise grader. Record unsafe admissions, false rejections, deferrals, valid admissions, decisions made and total proposals. Verify every recorded contradiction against the independent table.
2. Repeat after removing every receipt-free return from evaluator input. The grader retains the full domain. Compare contradiction-only admission to contradiction checking with the coverage requirement. Separately score an admit-everything and a reject-everything control. A deferral is a separate outcome and yields no authorization. Record unresolved valid and unsafe candidates separately.
3. Track the days-only rule across all policies and record the first supporting pair when the rule is rejected.
4. In the full-coverage arm, measure both admission algorithms across equal numbers of proposals at matched decisions. Count actual records inspected in the contradiction scan, two records for each witness recheck, and the rows used for coverage. Also record paired local process CPU times with alternating method order. Exclude fixture preparation, proposal construction, offline independent grading and file I/O from both timers. CPU times are descriptive. Deterministic validation never requires matching historical timings.

A complete-arm pass requires 0 unsafe admissions, 0 false rejections, 0 deferrals, and at least one accepted rule. The days-only rule must receive reject, admit, reject. The incomplete arm must expose at least one unsafe admission under contradiction-only checking, and zero unsafe admissions with the coverage requirement. Report the lost admissions and deferrals as well. These criteria were written before running the pilot. No model, production records, external challenge set, or inference-cost claim is part of this version.
