# Finding write-up and case-note standard

Explain the feature. Show what the tested account could do. Give the requests and results. Fix the cause.

This is the shared editorial standard for security findings and public case notes, refined from the playbook write-up. Use the same explanation, technical proof and evidence discipline for both. Apply the delivery differences below without rewriting the finding into marketing copy.

This document supplements the wider reporting guidance. It is source documentation, not a public page; the static build does not copy it into the deployment.

## Audience and voice

Write as a consultant explaining the finding to a client in the room. A non-specialist should understand the issue before reaching the reproduction steps. An engineer should have enough detail in those steps to understand the actual test.

Use ordinary verbs, concrete nouns and Australian spelling. No em dashes. Keep useful technical names, roles, routes and field names. Explain an unfamiliar feature briefly: "Playbooks are instructions that tell the assistant how to behave when a conversation matches certain conditions. Think of them as conditional system prompts."

Do not add enthusiasm, severity theatre, tradecraft labels or a publishing-policy introduction. The evidence supplies the credibility.

## Structure

1. **Title:** name the action and result. Avoid a technique name when the result says more.
2. **Opening:** explain the feature and the relevant system context. State who should control it if the failure would otherwise be unclear.
3. **Description:** walk through what happened. Use a short numbered flow when order matters. Explain the cause only as far as the evidence supports it.
4. **Impact:** state what the tested account could access or change and why that matters. Keep material limits here, once.
5. **Steps to reproduce:** retain the actual role, sequence, request or prompt, and observed response. Put the result next to the request that produced it. Keep negative controls and repeat identical requests where the changed response is the proof.
6. **Remediation:** address the demonstrated cause in the relevant component. A short regression check may follow. Do not turn this into generic security advice.

The default write-up has four section headings: Description, Impact, Steps to reproduce, Remediation. The opening has no separate heading. No mandatory layer list or concluding slogan. Use a required client or programme template where applicable without changing the evidence standard.

An optional final **Controls observed** section may list relevant protections and their tested behaviour in two or three short bullets. Omit it when there is nothing supported to add. Do not infer active protection from a vendor name, model statement or configuration identifier, and do not imply every listed control was bypassed. If the architecture is client-reported rather than observed, use **Controls described by the client** and attribute it. Keep observed and client-reported claims distinct. Move existing control commentary here rather than repeating it.

## Client findings and public case notes

- **Client finding:** retain the affected assets, tested identities, timestamps and evidence references needed to investigate and retest. Put required severity, scoring and tracking fields in the report metadata. Link supporting captures and PoC files through the agreed secure delivery channel.
- **Public case note:** remove identifying or confidential details while preserving the mechanism, request structure and demonstrated outcome. Do not include internal file paths or private evidence links. Screenshots are optional, not a condition of publication.

Neither format needs extra prose to sound more formal. Both must explain the same finding accurately.

## Cut repetition, not meaning

Each section has a job. Do not retell a numbered flow in a paragraph immediately below it. Do not append a sentence explaining a result the reader can already see.

Cut: "This crossed the boundary between using the assistant and managing its instructions."

Keep the concrete fact: "A standard traveller account could create a shared playbook, and the assistant followed it in a fresh conversation."

"In other words", "this means" and short analogies are welcome when they genuinely explain an unfamiliar mechanism. They are not required transitions. If deleting the sentence loses nothing, delete it.

## Claims and limits

Prefer a precise observation to a broad claim followed by a disclaimer.

- "The assistant returned labels referring to playbooks" needs no detour about whether those labels are configuration filenames. Do not call them extracted source files.
- If the finding itself depends on the accuracy of reported tools or rules, distinguish the assistant's output from details independently verified. Model confidence is not verification.
- Keep limits that change impact: another user was not tested, a feedback write was accepted but persistence was not checked, a lower role was denied, intervening turns prevent isolating phrasing as the cause.
- Do not list every escalation that could have been attempted. Preserve relevant controls that actually held.
- Do not generalise two tested accounts into every role or tenant. Authenticated non-admin access is not unauthenticated access.
- Preserve chronology. Independent discovery paths must not become an invented attack chain.

## Technical proof

Preserve exact request fields, role values, status codes and observed responses. Use `http` fences for requests with headers, `json` for JSON alone and `text` for prompts or excerpts.

Replace identifying values consistently without changing the mechanism. Label redacted excerpts; do not present reconstructed responses as quotations. Do not invent requests to fill a gap. A schema-validation error is not proof of a successful write. A successful response is not automatically proof of persistence.

An editorial sweep is not a fresh evidence audit. Record unresolved source gaps internally and do not use smoother wording to hide them.

## Screenshots at critical steps only

Include a screenshot where it supports a decisive observation: the tested identity or role when essential, a control rejecting the baseline request, another account's data appearing, or a saved change taking effect. Do not add a screenshot for every click, login screen or routine request.

Place each screenshot immediately after the relevant reproduction step and observed result. Give it a short caption naming what is visible and the account or role involved. The caption must not claim more than the capture shows.

Keep requests, payloads and response excerpts as selectable text. A screenshot supplements the reproduction, not replaces it. If a text capture already proves the point and the image adds nothing, omit the image.

Crop to the relevant area while retaining the context needed to interpret it. Use a restrained highlight when needed. Preserve the unedited original in the engagement evidence store; label redactions and do not alter or reconstruct the observed content. Remove tokens, unrelated personal data and identifying details as appropriate to the recipient, including identifiers in browser chrome.

For a state change, show before and after only when that comparison is necessary. Provide concise alt text in rendered documents and web pages so the result does not depend on seeing the image.

## Final read-through

- Can a client explain what happened and why it matters after reading the opening and Description?
- Does every paragraph add a fact, an explanation the reader needs, or a material limit?
- Are technical requests and responses still intact and in the tested order?
- Are confirmed results stated directly and inferences kept separate?
- Does each remediation point address this finding?
- Does each screenshot prove a critical step, remain legible and have an accurate caption with appropriate redactions?
- For the website, are routes unchanged, generated pages rebuilt and static checks passing?

Do not remove cases, change publication status or publish as part of a copy sweep unless requested.
