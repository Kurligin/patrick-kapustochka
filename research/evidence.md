# Карта свидетельств

Рабочее приложение к отчёту. Структурные заметки приведены на языке извлечения.

## Scope and rules

**Question:** What is compulsory in the case and what does the official event add?

- A concept and high-level architecture now, a semester MVP plan, a presentation of solutions/architecture/five-person division. Required in the product design: Russian, two or more visual hosts, trusted materials, speaking-time interruption, obsolete continuation cancellation, lesson plan adaptation, voice and text, roles and publishing, isolated sessions, pause/resume, progress, comprehension, grounding, limiting model cost, unknowns, replaceable providers. Application backend and participant logic in Python. — Attached case brief, §§01–04 (full extracted text and OOXML checked; no tables, drawings, or external links)
- Exactly five, including captain; case choice deadline December 13 at 15:00 Moscow time. No public judging rubric observed here. — <https://ledokol.voltix.biz/help>
- Selection meetup December 14 2026 at 14:00 Moscow time; in-person final December 17 at 10:00. No weights or pitch length seen in the public program. — <https://ledokol.voltix.biz/journey>

**Limits:** No private team cabinet or unprovided organiser playbook was checked. Written product constraints should not become claims about judging weights.

**Implication:** Use the required medium and interactive behaviors but vary the mechanism; arrive at selection with a small comparison, not a platform.

**Disconfirming signal:** An additional official team-cabinet rubric or case clarification about voice mode, live generation or pitch timing may change scope.

**Baseline or counterexample:** Webinars and corporate video courses motivate the problem but do not mandate video as input; photoreal avatars, cloned voices, compulsory 1C integration and a specific LLM are not stated requirements.

## Decision practice and transfer

**Question:** Can a short active branch change an unassisted decision instead of making the current task feel easier?

- Bastani et al., PNAS 2025, high-school math RCT in Turkey, fall 2023; nearly 1,000 students, four 90-minute sessions. GPT Base improved assisted practice, but mean unassisted normalized score was estimated to fall by 0.054 of 1 relative to control mean 0.321 (about 17% relative); GPT Tutor hints arm was not statistically distinguishable from control on the subsequent unassisted exam. — <https://pmc.ncbi.nlm.nih.gov/articles/PMC12232635/#t01>
- Correction is to an author affiliation, not the results. — <https://pmc.ncbi.nlm.nih.gov/articles/PMC12403119/>
- Szpunar et al., PNAS 2013, two lab experiments, total n=80. In Exp. 1 (n=32), 84% versus 59% mean correct on questions about the fourth segment of a 21-minute statistics video for students tested after the preceding segments versus the non-tested group. Both groups were tested about segment four. The authors also examined mind wandering. — <https://pmc.ncbi.nlm.nih.gov/articles/PMC3631699/>

**Limits:** One school and short math assessments in one study; short student video learning in the other. Neither tested corporate learning, voice hosts, or the relative merits of A versus B.

**Implication:** Measure unassisted transfer separately; give A a first independent decision and feedback rather than a quiz appended after the episode.

**Disconfirming signal:** Comparable participants show no transfer difference from a recording plus sources, or the required decisions are too heterogeneous to author useful branches.

**Baseline or counterexample:** Control practice with course books and notes, but not GPT, in Bastani, and between-segment tests versus no tests/restudy in Szpunar. Do not equate helpfulness, practice scores or answer delivery with learning.

## Point-of-work guidance

**Question:** What does a person do when stuck at a decision, and when would a second interface add friction?

- Leiß, Rausch and Seifried 2022, Study 2 survey of 652 ERP users, convenience sample mainly in Germany. Consulting colleagues was among the most frequently available and used ways of resolving ERP problems; data are self-reported, not direct observations. In the separate Study 1 survey, HR participants cited content maintenance effort and competing LMSs as perceived obstacles. — <https://pmc.ncbi.nlm.nih.gov/articles/PMC9102809/>
- Brynjolfsson, Li and Raymond, NBER working paper revised November 2023; staggered introduction of agent-facing text assistance for technical customer support. The console offered suggestions that agents could accept or ignore; the research looked at issues resolved per hour as an outcome. — <https://www.nber.org/system/files/working_papers/w31161/w31161.pdf>

**Limits:** A convenience sample on ERP and one support setting do not establish this team’s target employees use the same workaround, or would open an audio portal while working.

**Implication:** B may be worth prioritizing if people already have a pending, repeatable decision and can reach the needed rule faster than asking someone; test from the actual entry point, not just once the player is open.

**Disconfirming signal:** The real escalation gets authorization or current context not available in approved materials, or lookup and escalation are already quicker than the simulated portal.

**Baseline or counterexample:** Compare with the current choice of scanning the source or asking a colleague. Record access time, missing context and correct escalation.

## Direct and component precedents

**Question:** What mechanism already exists and what would be worth copying?

- Google documents Audio Overview with two hosts in Deep Dive and Interactive mode with Join and voice questions. It answers from sources and resumes the original Audio Overview. Interactive mode is documented as English-only, distinct from multilingual pre-rendered audio. This is a product description, not a comparative evaluation. — <https://support.google.com/notebooklm/answer/16212820?hl=ru>
- H5P documents author-built trees with choices that select the next content and configurable feedback/endings. Use it as a component precedent, not a compliant out-of-the-box solution. — <https://h5p.org/branching-scenario>
- Vendor documents dialogue simulations with characters and voice-over for practising work conversations. No outcome measurement inferred from commercial material. — <https://www.ispring.ru/ispring-suite>

**Limits:** No hands-on testing or exhaustive competitive analysis. Language availability is time-sensitive and is not a moat.

**Implication:** A distinct choice is visible plan revision linked to a work decision; authoring focus can be portable without a full generative conversation.

**Disconfirming signal:** User questions are not covered by a small number of routes and a validated broad voice model can demonstrably serve them well without delaying or sacrificing accuracy.

**Baseline or counterexample:** Two-host audio with optional voice joining is already available in a widely used service. Compare plan changes, not realism or number of voices.

## Interruption and verifiable evidence

**Question:** Which technical behaviors need to be controlled by the product rather than the language model?

- Liu, Zhang and Liang: 2023 human audit of four generative search engines, testing whether citations back all sentences and individually support claims. Presence of an inline source does not establish support. — <https://aclanthology.org/2023.findings-emnlp.467/>
- LiveKit documents real and false interruptions with optional resumed speech. This supports separating playback control and actual question capture; does not implement course versioning or adaptation. — <https://docs.livekit.io/agents/logic/turns/#false-interruptions>
- Local Russian model vosk-model-small-ru-0.22 Apache-2.0. Vosk API Apache-2.0. Russian recognition quality with the chosen domain vocabulary and device was not benchmarked. — <https://alphacephei.com/vosk/models>
- FastAPI MIT; PostgreSQL uses the PostgreSQL License (https://www.postgresql.org/about/licence/). — <https://github.com/fastapi/fastapi/blob/master/LICENSE>

**Limits:** No latency, cancellation reliability, costs or citation correctness have been measured for the proposed product.

**Implication:** Start with explicit voice interruption and a deterministic plan, keep a session version bound to audio and control packets, and release only approved excerpts and claims or ask/refuse.

**Disconfirming signal:** Source-version checks, late chunk rejection, interruption/ASR quality, or safe access are not achievable in the semester with selected components; narrow the course and replace the relevant adapter.

**Baseline or counterexample:** Recorded approved dialogue can be canceled and replaced by another node without dynamic TTS or generative narration. Physical playback and server plan invalidation are distinct tests.

## Editorial operating loop

**Question:** Can recurring unknowns be resolved and published by a named owner?

- Knowledge-Centered Service Flag It or Fix It: people change sources only within their permission and confidence, otherwise flag for a subject expert through a workflow. — <https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/030/040/030>
- KCS Knowledge Domain Analysis uses recurring usage patterns and source gaps to improve articles or change the underlying policy/process. — <https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/040/010/060>

**Limits:** KCS is a documented practice in support, not a causal test of a two-speaker course. Employees learning a policy are not expert support agents, and cannot approve new policy themselves.

**Implication:** Known answer can be voiced; missing rule is a safe handoff and a potential editorial ticket, not a prompt to improvise. Build D only if gaps recur and someone is paid to close them; otherwise keep a light manual handoff.

**Disconfirming signal:** No source owner, no review time or no recurrent questions beyond a small FAQ.

**Baseline or counterexample:** FAQ by a subject expert, update a single guide, or fix the policy itself rather than add more responses.
