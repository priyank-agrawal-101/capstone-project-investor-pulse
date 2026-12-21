# Weekly Pulse dashboard details

[Verification](verification.json) pins the published-data metrics and UI checks. [Layout checks](layout-checks.json) cover desktop, 320px and 200% CSS zoom across the six public screens and reviewer login. [Desktop dashboard](pulse-desktop.png) and [mobile dashboard](pulse-mobile.png) show the actual approved report.

Adapted M3’s coverage/stat/theme/trend hierarchy to this application’s existing brand. Overview uses published counts/quotes/actions, separate question origins/weeks and the current active library. Weekly report preserves the exact published summary and quotes. Trends show published weekly sample totals; one week has an honest insufficient-comparison state. Sentiment/rating/feature/journey analytics and comparable theme-change metadata are unavailable and not fabricated.

The original pulse projection/version remains unchanged. No private review text, quote context, draft or operation data is requested; dashboard navigation performs GETs only, with no generation or external effect. Initial build/test-startup failure is preserved in [earlier attempt](../pulse-dashboard-20261221/initial-attempt.json); the fixture type was corrected before the verified production run.

The user separately deferred broader source qualification/retrieval work to [PostDeployment Fixes](../../../docs/implementation-plan.md#postdeployment-fixes). Evaluation owns results and current coverage limitations.
