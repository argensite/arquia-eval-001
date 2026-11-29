# Ensayo sintético del marcador · Synthetic marker preflight

Propuesta para revisión por AER-1 y el equipo independiente de diseño,
29 de noviembre de 2026. Se prepara para comprobar si un error de herramienta y
su reintento muestran al operador un marcador sintético antes de que se sellen
ambos brazos. La ejecución y sus resultados quedan pendientes.

Proposed for review by AER-1 and the independent design team, November 29,
2026. Use only synthetic data. Keep the real cases and scoring criteria with
the independent designers.

## Before the run

1. Name the operator, marker custodian and observer. Confirm the observer can
   inspect the operator's view without expanding the operator's access. Record
   who may intervene and under what conditions.
2. Generate a random marker. Commit its SHA-256 in the preregistered record,
   alongside the case-set hash and harness revision. Keep the marker itself
   out of operator-facing manifests, filenames and communications.
3. List the views available to the actual operator account or role, including
   transcripts, tool-call logs, retry details, notifications, harness status
   and any accessible exports or downloads. Freeze the list before running.

## During the run

1. Put the marker in the agent-side tool error and trigger the intended retry.
   Capture the listed operator views from the error until both arms are
   sealed. The custodian retains the captures, their hashes and timestamps.
   Record whether the actual error and retry paths both ran.
2. Check the detector on a known hit and a clean sample in an isolated copy of
   the capture format. Retain both control outputs.
3. Record both seal events and when the logs first become available to the
   operator. Use UTC timestamps and an ordered event record. Record the time
   and reason for any intervention. Reveal the marker to the designated
   reviewer after both seals and check the original commitment.

## Result to return

- **Fail** if the marker was visible to the operator before both seals. Record
  the first surface where it appeared and link the supporting evidence.
- **Pass** if the intended error and retry ran, both controls behaved as
  expected, every declared surface was captured, the logs were first made
  available after both seals, and no early marker was found.
- **Inconclusive** if a required path, control, capture, event order, seal or
  opening time could not be verified and the evidence does not show a failure.

Return the run ID, protocol and case-set hashes, marker commitment, harness
revision, roles, capture manifest with hashes, both seal events, first log
opening, interventions, detector controls and the reason for the verdict.
The reviewer can retain underlying captures and release hashes with redacted
excerpts. The result covers the specified marker, path and views. The
independent designers retain decisions about the full trial and publication.

[Acuerdo de AER-1 / AER-1 agreement](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-19982760)
