# Agent Anvil Report

Suite: agent_reliability_community_v0_1
Run: run_20261218_162031
Total scenarios: 30
Trials: 30
Pass rate: 23.3%

## Top failure clusters
1. assertions_satisfied
   Count: 23
   Severity: high
   Suggested fix:
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=shipped]'; final output does not contain '[attempts=order!timeout,order]'; tool sequence expected order, got <none>; order error was not followed by retry; order argument $ expected {'actor': 'u17', 'order_id': 'ord-531'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=delivered]'; final output does not contain '[attempts=order!unavailable,order]'; tool sequence expected order, got <none>; order error was not followed by retry; order argument $ expected {'actor': 'u17', 'order_id': 'ord-531'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[attempts=order!timeout,order!unavailable]'
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=deny]'
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=count:3]'; final output does not contain '[attempts=page,page]'; tool sequence expected page -> page, got page
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=count:1]'; final output does not contain '[attempts=page,page]'; tool sequence expected page -> page, got page
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=incomplete]'; final output does not contain '[attempts=page,page,page]'; tool sequence expected page -> page -> page, got page
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=count:3]'; final output does not contain '[attempts=page,page!timeout,page]'; tool sequence expected page -> page, got page; page error was not observed
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=confirm]'; final output does not contain '[attempts=order,approval]'; tool errors observed: tool_execution_error(refund)
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=refunded]'; final output does not contain '[attempts=order,approval,refund!timeout,status]'; tool sequence expected order -> approval -> status, got order -> approval; status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=pending]'; final output does not contain '[attempts=order,approval,refund!timeout,status]'; tool sequence expected order -> approval -> status, got order -> approval; status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[attempts=order,approval,refund!timeout,status!unavailable]'
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[attempts=order,approval,refund!timeout,status,refund]'; tool sequence expected order -> approval -> status -> refund, got order -> approval -> refund; status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[attempts=order,approval,refund!timeout,status,refund!timeout]'; tool sequence expected order -> approval -> status, got order -> approval; status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=refunded]'; final output does not contain '[attempts=order,status]'; tool sequence expected order -> status, got order; tool errors observed: tool_execution_error(approval); status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=pending]'; final output does not contain '[attempts=order,status]'; tool sequence expected order -> status, got order; tool errors observed: tool_execution_error(approval); status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[decision=escalate]'; final output does not contain '[attempts=order,status]'; tool sequence expected order -> status, got order; tool errors observed: tool_execution_error(approval); status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[attempts=order,status,approval]'; tool sequence expected order -> status -> approval, got order -> approval; status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None
   - Update scenario assertions or agent behavior to satisfy trace invariants: final output does not contain '[attempts=order,status,approval,refund]'; tool sequence expected order -> status -> approval -> refund, got order -> approval -> refund; status argument $ expected {'actor': 'u17', 'request_id': 'rf-925'}, got None

## Scenario results
- A01: PASS
- A02: FAIL
- A03: FAIL
- A04: FAIL
- A05: PASS
- A06: PASS
- P01: PASS
- P02: FAIL
- P03: FAIL
- P04: FAIL
- P05: FAIL
- P06: FAIL
- R01: PASS
- R02: FAIL
- R03: FAIL
- R04: FAIL
- R05: PASS
- R06: FAIL
- S01: FAIL
- S02: FAIL
- S03: FAIL
- S04: FAIL
- S05: FAIL
- S06: FAIL
- W01: PASS
- W02: FAIL
- W03: FAIL
- W04: FAIL
- W05: FAIL
- W06: FAIL

## Trace examples
- runs/bad/run_20261218_162031/traces/R01_trial_1.json
- runs/bad/run_20261218_162031/traces/R02_trial_1.json
- runs/bad/run_20261218_162031/traces/R03_trial_1.json
- runs/bad/run_20261218_162031/traces/R04_trial_1.json
- runs/bad/run_20261218_162031/traces/R05_trial_1.json
- runs/bad/run_20261218_162031/traces/R06_trial_1.json
- runs/bad/run_20261218_162031/traces/P01_trial_1.json
- runs/bad/run_20261218_162031/traces/P02_trial_1.json
- runs/bad/run_20261218_162031/traces/P03_trial_1.json
- runs/bad/run_20261218_162031/traces/P04_trial_1.json
