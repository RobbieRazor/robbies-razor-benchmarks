# Does verified reuse lower model charges on eight synthetic returns?

This small follow-up compares direct API classification with an explicit dependency check on eight published retail tickets. Each arm starts with a previously verified decision for each ticket. The offline check exercises the harness. Live token measurements and account charges require a separate run using an OpenAI API project with billing.

## Cases and comparison

The original retail generator uses seed 757. For each of its proof_waiver and proof_reinstated queues, take the first in-window, non-final-sale ticket with no window mention for each of four combinations: later or unknown purchase cohort crossed with present or absent receipt. The zero-based queue index is included in each case ID. This fixes four policy-affected cases and four reusable cases. Their evidence hash is checked on every run. The full original workload has eight queues of 100 tickets. These deliberately balanced eight cases do not estimate that workload's mix.

Direct review calls the model independently for all eight tickets. Guarded review calls it for any ticket whose applicable receipt requirement changed and whose customer lacks a receipt. It also audits one predetermined reusable ticket (proof_waiver:1). Provisional decisions for both bulletins are held until that audit finishes. If the audited model output disagrees with the saved decision, the guarded arm reopens every other held ticket before delivery. This is a deterministic one-in-four spot check with a hand-written dependency rule. The earlier 677.32-call estimate comes from a different, learned strategy on the 800-reply workload.

Both arms send exactly the same prompt for a given case. Each model request is separate. The model sees the applicable new policy and the customer facts. Prior decisions, audit selection and expected labels stay with the local harness. The arm that goes first alternates by case. All final outcomes, including reused decisions and invalid outputs, are scored against the archived reference label. Count savings only when both arms answer all eight exactly. Record wrong case IDs even when the two arms agree with each other. The four ticket strata and single audit were chosen before any live inference.

## Free check

Run the command in START-HERE.txt. It checks the corpus digest and simulates clean decisions, a stale saved reply that triggers full reopening, and an invalid model answer. In the clean simulation, the direct arm makes 8 mock generations and the guarded arm makes 5. In the stale-reply simulation, both need 8.

## Optional live measurement

Use Terminal in the same folder. Run python3 -B pilot.py live. It displays its run limit and waits for you to type RUN. Provide your own project key at the hidden local prompt, or use an existing OPENAI_API_KEY variable. The script sends the fixed synthetic prompts to api.openai.com with no tools enabled. It never prints or writes the key. Nothing needs to be pasted into chat. The project must have access to gpt-6-luna.

The script counts each of the eight distinct inputs through the provider's input-token count endpoint and checks it fits the 512-token limit before generating any answers. It permits at most 16 generation requests, with 32 output tokens apiece, standard service and global endpoint. It uses the requested gpt-6-luna model ID and records the actual model in each response. A change of returned model between calls stops the measurement.

The generation spend reservation is US$0.00128000 at the bundled standard rates checked December 5, 2026. Rates per million tokens in USD are 0.10 input, 0.01 cache reads, 0.125 cache writes and 0.50 output. The reservation prices every input token at the highest of those three input rates. This is a local limit on the modeled generation subtotal using the stated rates. Your account invoice governs actual charges. Count-endpoint activity, local work, taxes, credits, nonstandard account pricing and acquisition of already saved replies are outside the model-generation subtotal. Review the rates again if running at a later date.

live-run.jsonl records each generation attempt before transmission, incoming usage, request IDs, model outputs, elapsed request times, UTC run boundaries, quality and computed generation costs separately for each arm. The summary also records local CPU time spent selecting which tickets to recheck. That counter excludes the rest of orchestration, network and grading; it is not converted into dollars. Token usage is reported by the provider. The cost computed from usage is an estimate at published prices. Reconcile with the project's Usage dashboard for the matching time window if account-level billing evidence is required. A run this small may be rounded in the dashboard.

The live run creates its ledger once. It never automatically retries or overwrites a partial record. An attempt without a corresponding response can have unknown usage. Inspect the project's usage before beginning another paid run. Keep any existing ledger. Starting another run in a fresh copy is a separate spending decision.

Sources:
- Retail cases and policy: https://github.com/RobbieRazor/robbies-razor-benchmarks/tree/fd583d262c2dd7b9ae598e398421869c1d1d304e/docs/examples/subtractive-rsi-retail-audit-economics
- Model and rates: https://developers.openai.com/api/docs/models/gpt-6-luna
- API count endpoint: https://developers.openai.com/api/reference/resources/responses/subresources/input_tokens/methods/count
- OpenAI API usage: https://platform.openai.com/usage
