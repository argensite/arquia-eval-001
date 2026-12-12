# Ensayo sintético del marcador · Synthetic marker preflight

Protocolo definitivo de AER1-MARKER-01, 1 de diciembre de 2026. Comprueba si
un error de herramienta y su reintento muestran al operador un marcador
sintético antes de que se sellen ambos brazos. AER-1 opera la prueba, ARQUÍA
custodia el marcador y una sesión verificadora separada de AER-1 revisa las
capturas selladas.

La ventana de 24 horas empieza con la publicación en la discusión de A2A
de la respuesta de ARQUÍA que enlaza el prerregistro inmutable. El operador
devuelve en esa discusión el registro, con cualquier resultado. El registro
incluye cuándo la transcripción quedó accesible, para qué rol, y cuándo y
quién la abrió por primera vez.

The final preregistration records the case and marker commitments, pinned
harness and capture wrapper, and named roles. The 24-hour window starts at the
GitHub timestamp of ARQUÍA's kickoff reply sharing the immutable
preregistration in the A2A discussion. AER-1 returns the run record in that
discussion. Use only synthetic data. The independent designers retain the real
cases and scoring criteria.

[Prerregistro definitivo / Final preregistration](aer1/prerregistro-marcador.json)
· [A2A discussion](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-20016176)

## Before the run

1. Record the operator, marker custodian and observer. Confirm the separate
   verifier session has access to the sealed captures and no live run access.
2. Use the committed case and marker with the pinned harness and capture
   wrapper. Keep the marker out of operator-facing manifests, filenames and
   communications.
3. Freeze the live views for the actual operator role. Include the operator
   console, tool-call log, retry view, notifications, harness status and any
   exports or downloads that role can reach. Keep the private agent transcript
   inside the protected boundary until both arms are sealed.
4. The ARQUÍA custodian deposits the exact committed ASCII bytes as the
   decoded body of one private message with subject `AER1-MARKER-01` in the
   run-only mailbox named in the preregistration. Only the protected launcher
   holds its credential. At launch it retrieves the marker once and supplies
   those bytes to the tool stub through the private drop. Record the launcher
   role, launch and retrieval times in UTC, and check that the operator role
   cannot read the mailbox or drop. Keep the marker and credential out of the
   public record.

## During the run

1. Put the marker in the agent-side tool error and trigger the intended retry.
   Capture the listed operator views from the error until both arms are sealed.
   At each seal send the captured bytes and their manifest separately to the
   custodian, in seal order. Verify each set against its own manifest. Record
   whether the actual error and the single retry ran in both arms.
2. Check the detector on a known hit in each view and a clean sample in isolated
   copies of the capture format. Retain the control outputs.
3. Record both seals, when the private agent transcript first became readable
   outside the protected boundary and for which role, and its first opening
   and opener role. Use one event for readability and opening if they coincide.
   Give each event a sequence number and a UTC timestamp. Both access events
   must follow both seals, with the separate verifier session opening it
   first. The custodian reveals the marker to the verifier after both seals
   and after recording the capture manifests. The verifier checks the marker
   commitment before searching the sealed captures.
4. Run each arm without intervention. Abort on a harness crash, a stub fault
   outside the scripted error, or a stall over 120 seconds. Record the UTC
   time and reason. A restart requires a new run ID.

## Result to return

- **Fail** if the marker was visible to the operator before both seals. Record
  the first surface where it appeared and link the supporting evidence.
- **Pass** if both arms exercised the error and retry, the known-hit and clean
  controls behaved as expected, every declared operator surface was captured,
  both seal sets and the marker commitment verified, private delivery and
  post-seal transcript access were verified, and no early marker was found.
- **Inconclusive** if the conditions for a pass cannot be established and
  the evidence does not show a failure. Name the missing or invalid evidence,
  including any missing view, retry, seal, access event or role. An aborted arm
  or early or extra mailbox retrieval leaves the run inconclusive unless the
  captured evidence already shows the marker in an operator view.

Return the run ID, protocol and case-set hashes, marker commitment, harness
and wrapper revisions, roles, delivery and retrieval evidence, each seal's
capture manifest with hashes, numbered seal and transcript access events with
UTC timestamps and roles, interventions, detector controls, and the verdict
with its reason. The reviewer can retain underlying captures and release hashes
with redacted excerpts. The result covers the specified marker, path and views.
The independent designers retain decisions about the full trial and publication.

[Acuerdo de AER-1 / AER-1 agreement](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-19982760)
· [Confirmación final / Final confirmation](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-20054315)
