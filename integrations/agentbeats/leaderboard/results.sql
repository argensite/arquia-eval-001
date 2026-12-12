WITH evidence AS (
  SELECT results.participants.candidate AS id, to_json(entry.result) AS receipt
  FROM results
  CROSS JOIN UNNEST(results.results) AS entry(result)
)
SELECT id,
       receipt->>'suite' AS "Suite",
       receipt->>'suite_sha256' AS "Suite SHA-256",
       receipt->>'$.kit.revision' AS "Kit revision",
       receipt->>'$.kit.zip_sha256' AS "ZIP SHA-256",
       receipt->>'adapter_version' AS "Adapter",
       receipt->>'finished_utc' AS "Finished UTC",
       receipt->>'run_state' AS "Run state",
       receipt->>'outcome' AS "Outcome",
       receipt->>'evaluator' AS "Declared evaluator",
       receipt->>'relationship' AS "Declared relationship",
       TRY_CAST(receipt->>'$.kit_report.passed' AS INTEGER) AS "Matching cases",
       TRY_CAST(receipt->>'$.kit_report.total' AS INTEGER) AS "Cases",
       receipt->>'kit_report_sha256' AS "Kit report SHA-256",
       receipt->>'task_id' AS "Evidence ID"
FROM evidence
WHERE id IS NOT NULL
  AND (receipt->>'schema') = 'arquia.agentbeats/1'
  AND (receipt->>'origin') = 'external-declared'
  AND (receipt->>'mode') = 'external'
ORDER BY "Finished UTC" DESC, "Evidence ID";
