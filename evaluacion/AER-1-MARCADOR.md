# Ensayo sintético del marcador · Synthetic marker preflight

Propuesta para revisión por AER-1 y el equipo independiente de diseño,
29 de noviembre de 2026. Se prepara para comprobar si un error de herramienta y
su reintento muestran al operador un marcador sintético antes de que se sellen
ambos brazos. La ejecución y sus resultados quedan pendientes.

Durante la corrida se capturan las vistas del operador. La transcripción
privada del agente se habilita fuera del proceso protegido después de ambos
sellos. El registro indica cuándo quedó disponible por primera vez y para
qué rol.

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
3. Freeze the list of live views for the actual operator role. Include the
   operator console, tool-call log, retry view, notifications, harness status
   and any exports or downloads that role can reach. Keep the private agent
   transcript inside the protected process until both arms are sealed.

## During the run

1. Put the marker in the agent-side tool error and trigger the intended retry.
   Capture the listed operator views from the error until both arms are
   sealed. The custodian retains the captures, their hashes and timestamps.
   Record whether the actual error and retry paths both ran.
2. Check the detector on a known hit and a clean sample in an isolated copy of
   the capture format. Retain both control outputs.
3. Record both seals and the first availability of the private agent
   transcript outside the protected process. For that first availability,
   identify the role that gained access. Record UTC timestamps and event order
   so a reviewer can confirm that transcript availability followed both seals
   even when timestamps share the same second. Record the time and reason for
   any intervention. Reveal the marker to the designated reviewer after both
   seals and after recording the capture manifests, then check the original
   commitment.

## Result to return

- **Fail** if the marker was visible to the operator before both seals. Record
  the first surface where it appeared and link the supporting evidence.
- **Pass** if the intended error and retry ran, both controls behaved as
  expected, every declared operator surface was captured, first availability
  of the private agent transcript was verified after both seals, and no early
  marker was found.
- **Inconclusive** if the conditions for a pass cannot be established and the
  evidence does not show a failure. This includes missing evidence of the
  order of the seals and transcript availability, its timestamp or the role
  that gained access.

Return the run ID, protocol and case-set hashes, marker commitment, harness
revision, roles, each seal's capture manifest with hashes, the ordered seal
and transcript-availability events with UTC timestamps, the first role that
gained transcript access, interventions, detector controls and the reason for
the verdict.
The reviewer can retain underlying captures and release hashes with redacted
excerpts. The result covers the specified marker, path and views. The
independent designers retain decisions about the full trial and publication.

[Acuerdo de AER-1 / AER-1 agreement](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-19982760)
