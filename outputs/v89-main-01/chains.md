# V8.7 paired investigation records

## F5-TTS 1 · C479 · [DEFINE: Exemplar-Guided Accent Control for Zero-Shot TTS](https://arxiv.org/pdf/2609.32777)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/9c18f30c5728009f592b99faec0a5a4edbe3401af517ec005a0772eed873620a.json)

- 1. anchor:11 · Need the exact per-step inference-cost comparison with F5-TTS to preserve the efficiency tradeoff; it could add a distinct limitation. · saved 0 · ['modification_missing', 'current_actor_required', 'current_actor_required']
- 2. read_section:3.1. Backbone and accent injection · Need a direct self-contained sentence naming DEFINE's F5-TTS modification and any linked result or qualification for the accent injection. · saved 1 · ['current_actor_required']
- 3. anchor:15 · Need the complete listening-test result sentence with DEFINE, F5-TTS, and cascade vote counts/confidence interval to preserve a distinct human-evaluation comparison. · saved 0 · []
- 4. read_context:S2 · Need the antecedent of 'The resulting representation' to confirm that S2 describes DEFINE's accent-conditioning modification of the F5-TTS backbone, not another representation. · saved 0 · []
- 5. review · The visible evidence covers the backbone adoption/extension and a direct joint listening-test comparison; no material unread lead remains. The only residual uncertainty is whether the passive accent-injection sentence (S2) is accepted as a METHOD_EXTENSION, since its antecedent is in the preceding paragraph; an explicit authors' comparison-protocol sentence could sharpen attribution but would not change the core conclusion. · saved 0 · ['current_actor_required', 'current_actor_required']
- 6. finish · Stopping because the remaining submit_ids are already saved, prose-less tables (S5), or declined for missing actor attribution, and the already-read sections produced no self-contained sentence crediting DEFINE with the accent-injection change. The only material gap is that attribution: no direct span explicitly makes DEFINE the actor that shifts/injects the accent representation into the F5-TTS backbone (S2 is passive, S4's subject is 'the accent vector', and the antecedent sits only in context S20); a sentence explicitly attributing that modification to DEFINE would change the extension conclusion. · saved 0 · ['current_actor_required', 'current_actor_required', 'open_claims', 'material_gap']
  - {'P5.0': {'decision': 'withdraw', 'reason': "S2 is a passive clause ('The resulting representation is injected...') whose antecedent exists only in the non-primary context S20, and S4 makes 'the accent vector' the subject, so neither submit_id span explicitly names DEFINE as the actor performing the injection/shift; declined with current_actor_required and no alternative primary span supports the concrete change."}}

**METHOD_ADOPTION** (p. 1) DEFINE builds on F5-TTS with parameter-efficient LoRA adaptation.

> Built on F5-TTS with parameter-efficient LoRA adaptation, DEFINE maps short accent exemplars into a conditioning space using an exemplar encoder supervised through learned accent prototypes, requiring neither accent labels at inference time nor post-synthesis waveform conversion.

## F5-TTS 2 · C226 · [Transcript-Free Flow-Matching Text-to-Speech via Speech Feature Conditioning](https://www.isca-archive.org/interspeech_2026/eom26_interspeech.pdf)

FINISHED → FINISHED · legacy FINISHED · B True → True · A True · UNKNOWN · [JSON](relations/416cda117d2e1f52d386cc45ce1063dec3f31279cbda924ecdea3cd35ac7455a.json)

- 1. anchor:1 · Reading anchor 1 will determine whether the citing paper explicitly identifies F5-TTS's reliance on an external ASR transcript as a limitation; that could add a distinct negative-citation finding beyond the current extension and reuse facts. · saved 3 · ['current_actor_required', 'current_actor_required', 'use_action_missing']
- 2. read_context:S13 · Need a self-contained sentence stating F5-TTS inheritance plus the concrete change (anchor 8) for a METHOD_EXTENSION, and the explicit reused F5-TTS training/inference defaults (anchors 29-30) for PROTOCOL_REUSE. · saved 0 · ['no_criticism']
- 3. anchor:29 · Need the exact self-contained sentence and source ID for the claim that the authors follow F5-TTS's CFG dropout settings (audio-drop 0.3, joint-drop 0.2), to record an explicit PROTOCOL_REUSE rather than inferring it. · saved 0 · []
- 4. read_context:S2 · Need the full S2 sentence to confirm clear inheritance from F5-TTS plus the concrete replacement of its text-based reference transcript; otherwise the method-extension claim remains only partially supported. · saved 2 · []
- 5. anchor:30 · Need the exact submit-table source and full sentence for F5-TTS inference defaults (Euler solver, 32 NFE, sway coefficient, CFG strength) to record distinct protocol reuse beyond the already-saved CFG dropout settings. · saved 0 · []
- 6. finish · Stopping because the visible anchors cover explicit inheritance (S2), model reuse of the pretrained F5-TTS v1 Base checkpoint (S9), architectural compatibility (S5), and reuse of F5-TTS's CFG-dropout and inference protocols (S22, S30); no material gap remains beyond numeric F5-TTS-baseline comparisons, which appear only in tables/results not usable as standalone sources. · saved 2 · []

**MODEL_REUSE** (p. 3) The authors build RTFree-F5 on the pretrained F5-TTS v1 Base checkpoint, using it as the base model.

> We build RTFree-F5 upon the pretrained F5-TTS v1 Base checkpoint1.


**BACKGROUND_MENTION** (p. 2) RTFree-F5's formulation remains compatible with the original F5-TTS architecture, where the DiT backbone receives concatenated conditioning alongside the masked mel-spectrogram input.

> This formulation maintains compatibility with the original F5-TTS architecture, where the DiT backbone receives the concatenated conditioning alongside the masked mel-spectrogram input.


**BACKGROUND_MENTION** (p. 1) The citing paper states that F5-TTS improves text-speech alignment by refining the padded character sequence with an additional text encoder.

> F5-TTS further improves text-speech alignment by refining the padded character sequence with an additional text encoder.


**PROTOCOL_REUSE** (p. 3) Following F5-TTS, the authors apply CFG dropout with an audio-drop probability of 0.3 and a joint-drop probability of 0.2 during training.

> Following F5-TTS, we apply CFG dropout with an audio-drop probability of 0.3 and a joint-drop probability of 0.2 [6].


**POSITIVE_EVALUATION** (p. 1) The citing paper reports that F5-TTS further improves text-speech alignment by refining the padded character sequence with an additional text encoder.

> F5-TTS further improves text-speech alignment by refining the padded character sequence with an additional text encoder.


**PROTOCOL_REUSE** (p. 3) For inference, the authors follow F5-TTS's default settings, using the Euler ODE solver with 32 function evaluations (NFE), a sway sampling coefficient of -1, and a CFG strength of 2.0.

> Following the default settings from F5-TTS, we use the Euler ODE solver with 32 function evaluations (NFE), a sway sampling coefficient of −1, and a CFG strength of 2.0 [6].


**METHOD_EXTENSION** (p. 1) The authors propose RTFree-F5 (Reference Transcript-Free F5-TTS), which extends F5-TTS [6] by replacing its text-based reference transcript conditioning.

> We propose RTFree-F5 (Reference Transcript-Free F5-TTS), which extends F5-TTS [6] by replacing its text-based reference

## F5-TTS 3 · C50 · [Cross-Lingual F5-TTS 2: A Simplified Framework for Language-Agnostic Voice Cloning](https://arxiv.org/pdf/2609.15184)

PARTIAL → PARTIAL · legacy PARTIAL · B True → False · A False · POSSIBLE_OVERLAP · [JSON](relations/86b612f3bae88cdc79c0b11ff5f2e8a27da2de69ecc1140dd2159e71d334234a.json)

- 1. review · Stop: the fixed direct-source set (S1-S9) has no sentence comparing pretrained F5-TTS head-to-head with Cross-Lingual F5-TTS 2 (S8/S9 name only Cross-Lingual F5-TTS), so the direction and size of any F5-TTS-vs-citing-model performance gap is an evidence gap; no further submittable claim about F5-TTS's role as base method/model remains. · saved 1 · ['modification_missing', 'current_actor_required', 'outcome:one_complete_sentence_without_other_citations']
- 2. read_context:S3 · Need to verify whether the citing authors explicitly state they initialize/fine-tune Cross-Lingual F5-TTS 2 from F5-TTS, because the current anchor is passive and MODEL_REUSE was rejected for lacking a current actor. · saved 0 · []
- 3. read_section:VI. CONCLUSION · Need a marked source that explicitly states the authors' reuse of pretrained F5-TTS, because the current model-initialization sentence is passive and was rejected for lacking a current actor. · saved 0 · ['source:need_visible_anchor']
- 4. finish · Only S1–S9 are submittable. S1 is already saved as the background mention. S2's phrasing was declined as a non-specific modification and S3 is passive with no current actor, so neither supports a separate extension/model-reuse fact, and S4–S9 describe the citing paper's own speaking-rate predictor, synthetic-prompt SFT, and cross-lingual comparisons rather than any F5-TTS behavior. The remaining inheritance details (explicit 'built on pretrained F5-TTS' / 'initialized from pretrained F5-TTS' wording) exist only in unsubmittable context, so further reading cannot yield a new admissible F5-TTS claim. · saved 0 · ['open_claims', 'material_gap']
  - {'P1.0': {'decision': 'withdraw', 'reason': "The only submittable sentence (S2) offers just 'transcript-free finetuning framework' as the change; this was rejected as an insufficient/overlapping modification and no better continuous phrase exists in S2, while the fuller 'removes the audio prompt transcript at inference without forced alignment' wording appears only in non-submittable context."}, 'P1.1': {'decision': 'withdraw', 'reason': "S3 is a passive construction ('is initialized from pretrained F5-TTS') with no current actor, and the declined MODEL_REUSE issue is current_actor_required; no submittable active-voice source exists."}, 'P1.2': {'decision': 'withdraw', 'reason': 'S5 is a bare evaluative fragment whose needed outcome sentence is not a single complete sentence in the submittable pool, and reusing it for another kind would repeat a declined action on the same evidence.'}}

**BACKGROUND_MENTION** (p. 3) The citing paper's method section reviews F5-TTS as one of its preliminaries, alongside flow matching and Cross-Lingual F5-TTS, before describing its SFT procedure and the silence-robust speaking rate predictor for duration estimation.

> This section first reviews the preliminaries on flow matching, F5-TTS, and Cross-Lingual F5-TTS, then describes the SFT procedure, and finally introduces the silence-robust speaking rate predictor used for duration estimation.

## F5-TTS 4 · C49 · [F5-TTS-RO: Extending F5-TTS to Romanian TTS via Lightweight Input Adaptation](https://arxiv.org/pdf/2512.12297)

PARTIAL → FINISHED · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/34be783c4a684a2de45a9c8ff2cf25616679a3bc2b5d9650c399e6e0fcd839ad.json)

- 1. read_context:S8 · What exact speaker-similarity and WER values underlie the reported trade-off between the adapter and fully fine-tuned F5-TTS, and does it qualify the apparent speaker-similarity advantage? · saved 3 · ['use_action_missing', 'use_action_missing']
- 2. anchor:9 · Whether the citing paper states an explicit, concrete extension or use of F5-TTS (not just a proposal) that distinguishes it from the already-declined S7/S3 wording. · saved 0 · []
- 3. anchor:13 · Does the text explicitly state that the authors feed the adapter output into the frozen F5-TTS model to generate Romanian speech? · saved 0 · []
- 4. anchor:19 · Does the paper explicitly state that the authors fully fine-tuned F5-TTS as a baseline on their SWARA training data, and can that be recorded as baseline retraining? · saved 0 · ['current_actor_required']
- 5. review · Remaining gap: the paper's central pipeline statement that adapter output is fed into the frozen F5-TTS backbone is phrased passively (S20/S21), so no actor-attributed ACTUAL_USE of the pretrained model could be recorded; no independent measurement of F5-TTS itself was found, only the citing authors' own adapter-vs-fine-tuned comparisons. · saved 0 · ['training_action_missing', 'comparison_object_missing']
- 6. anchor:15 · Whether the paper explicitly states that it applied F5-TTS's original flow-matching training objective to the SWARA corpus, which would support a distinct PROTOCOL_REUSE fact for the target's training objective. · saved 0 · ['use_action_missing']
- 7. anchor:5 · Does the unread sentence explicitly show the authors adopting or extending F5-TTS as the base model, and does it add a concrete action beyond background? · saved 0 · ['current_actor_required']
- 8. finish · No material gap remains for the target's role: adoption as base model (S25), direct reuse of its ConvNeXt implementation (S2), attributed speaker-cloning strength (S1), and the objective comparison against the fully fine-tuned F5-TTS (S5) are all captured. The only unexamined item is the exact subjective MOS/CMOS anchors using unmodified F5-TTS as a lower bound, which would not change any reported claim. · saved 1 · []
  - {'P5.0': {'decision': 'withdraw', 'reason': "S22 describes 'results obtained by fully finetuning the F5-TTS model on our training data' but was already declined for a missing training action; the same evidence cannot be resubmitted and no other anchor states the retraining procedure explicitly."}, 'P5.1': {'decision': 'withdraw', 'reason': 'S8 states an improvement and a trade-off but never names the comparison object, and the objective comparison against the fully fine-tuned F5-TTS (WER and speaker similarity) is already captured from S5.'}}

**CODE_REUSE** (p. 2) The authors apply a temporal 1D ConvNeXt using the implementation from the F5-TTS repository to model dependencies between Romanian character embeddings.

> To model dependencies between character embeddings, we apply a ConvNeXt architecture with 1D convolutions along the temporal dimension (implementation from the F5-TTS repository), producing contextualized embeddings hctx = ConvNeXt(h0) ∈RT×dh.


**POSITIVE_EVALUATION** (p. 1) The citing authors state that F5-TTS demonstrates strong capabilities in speaker identity cloning.

> Moreover, F5-TTS demonstrates strong capabilities in speaker identity cloning.


**BENCHMARK_COMPARISON** (p. 8) The adapter-based system achieved a lower WER than MMS-TTS-RON (5.27% vs. 5.77%) and stronger speaker similarity than the fully fine-tuned F5-TTS.

> Objectively, our system achieved a lower WER than MMS-TTS-RON (5.27% vs. 5.77%) and stronger speaker similarity compared to the fully finetuned F5-TTS.


**METHOD_ADOPTION** (p. 1) The authors adopt F5-TTS, described as an open-source non-autoregressive generative framework, as the base model that their work extends to the Romanian language.

> In this work, we focus on extending the F5-TTS model (Chen et al., 2025), an open-source Non-Autoregressive generative framework, to the Romanian language.

## F5-TTS 5 · C200 · [DiaMoE-TTS: A Unified IPA-Based Dialect TTS Framework with Parameter-Efficient Adaptation and Reward-Driven Optimization](https://www.isca-archive.org/interspeech_2026/chen26z_interspeech.pdf)

FINISHED → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/5972ea1a24c07737b5c0f2195b20fb1c17eb0b53a828ff76395ded735d35e52f.json)

- 1. anchor:6 · Does the ablation comparing IPA against the original F5-TTS pinyin front-end report a concrete outcome, and is init/extension evidence sufficient to submit? · saved 0 · ['facts:list_required']
- 2. read_context:S10 · What outcome or qualification does the IPA-versus-pinyin ablation immediately report after the comparison statement? · saved 0 · []
- 3. review · No material evidence gap remains for the citation relationship: the visible anchors establish F5-TTS method inheritance, checkpoint initialization, and a pinyin-vs-IPA ablation. Further reading is unlikely to change these claims; F5-TTS performance itself is not independently measured here. · saved 1 · ['current_actor_required', 'outcome:copy_immediately_following_sentence']
- 4. read_context:S2 · Need an explicit actor/subject for the Stage 0 F5-TTS checkpoint initialization; the visible sentence alone does not name who starts training, so the actual-use claim remains unresolved. · saved 0 · []
- 5. read_section:4.4.2. Ablation Study · The pending IPA-versus-pinyin component test (S10) still lacks a submittable outcome: read_context showed the following spans only as context, not as an anchor with a linked outcome in context_to_anchor, so I am opening the ablation section for an explicit result sentence (e.g., the reported performance collapse) that can be bound to the comparison. · saved 0 · ['inheritance_missing']
- 6. finish · Stop because explicit inheritance, checkpoint initialization, and the pinyin baseline are covered; the only unbound detail is the IPA-vs-pinyin ablation result, which would add an outcome but not change the target-role conclusion. · saved 1 · ['test_missing', 'current_actor_required', 'open_claims']

**METHOD_EXTENSION** (p. 1) DiaMoE-TTS extends the F5-TTS framework by adding a dialect-aware Mixture-of-Experts (MoE) text encoder intended to mitigate style averaging in multidialect training.

> Built upon the F5-TTS framework, we introduce a dialect-aware Mixture-of-Experts (MoE) text encoder to mitigate style averaging in multidialect training.


**METHOD_ADOPTION** (p. 1) DiaMoE-TTS explores a unified dialect TTS pipeline built upon the F5-TTS architecture.

> To address these challenges, we explore a unified dialect TTS pipeline built upon the F5-TTS architecture.

## F5-TTS 6 · C437 · [X-Voice: Enabling Everyone to Speak 30 Languages via Zero-Shot Cross-Lingual Voice Cloning](https://arxiv.org/pdf/2605.05611)

PARTIAL → FINISHED · legacy FINISHED · B True → True · A False · COAUTHOR · [JSON](relations/9f5cf70c804aafdda5fcc9502822f2fe06bf7c0ab2aa0f2956309d58a026df7d.json)

- 1. read_context:S3 · Can the F5-TTS checkpoint URL be tied to an explicit initialization or model-reuse action, rather than only appearing as a link? · saved 0 · ['modification_missing', 'current_actor_required']
- 2. finish · Stopping after capturing the explicit architectural adoption; the visible text does not tie the F5-TTS checkpoint link to an explicit initialization or reuse action, so such a sentence would be needed to add a model-reuse finding. · saved 1 · []

**METHOD_ADOPTION** (p. 3) X-Voice is built upon the F5-TTS architecture.

> X-Voice is built upon F5-TTS (Chen et al., 2025b), a Flow Matching model using Diffusion Trans-

## F5-TTS 7 · C492 · [Semantic-VAE: Semantic-Alignment Latent Representation for Better Speech Synthesis](https://arxiv.org/pdf/2509.22167)

REJECTED → PARTIAL · legacy PARTIAL · B False → False · A False · POSSIBLE_OVERLAP · [JSON](relations/637569e7a77f3cddb5d3604674fa561a0adf4d376d5b711fe754a1c68487c77a.json)

- 1. read_section:4.2. Scaling to a High-Resource TTS Results · Need the high-resource scaling conditions and results: whether the authors retrained/reused F5-TTS Base on Emilia 100k and how it compared with the baseline across the reported test sets. · saved 2 · ['current_actor_required', 'current_actor_required']
- 2. anchor:7 · Need to verify whether the authors' inference setup explicitly reuses F5-TTS's sway sampling and Euler ODE solver. · saved 0 · ['current_actor_required', 'current_actor_required']
- 3. review · No material gap remains: the available evidence shows baseline use and reuse of F5-TTS training and inference protocols, while the reported gains are attributed to the citing Semantic-VAE method rather than to F5-TTS. · saved 0 · ['specific_resource_missing']
- 4. read_context:S16 · Does the surrounding inference-setup passage explicitly establish that the authors reuse F5-TTS's own inference protocol, including Sway Sampling and Euler ODE, or only compare configurations? · saved 0 · []
- 5. read_context:S6 · Need the immediate outcome of the convergence comparison in S6—whether Semantic-VAE converged faster or better than the F5-TTS baseline and any qualification—to decide if a distinct component-test fact is supported. · saved 0 · []
- 6. read_page:4 · Need an explicit sentence on page 4 confirming whether the authors retrained/reproduced the F5-TTS baseline under the same budget, rather than relying on table rows alone, and whether the integrated F5-TTS Base training on Emilia is explicitly described as a method extension. · saved 0 · ['source:need_visible_anchor', 'inheritance_missing']
- 7. anchor:13 · What does anchor 13 explicitly state about training F5-TTS Base integrated with Semantic-VAE on Emilia under the same training budget, and does it support a distinct model-use or extension fact beyond the already-saved baseline adoption? · saved 0 · ['joint_use_only:quote_complete_clause']
- 8. finish · Material gap: the paper never states in prose that the F5-TTS baseline itself was retrained/reproduced—only table rows labeled 'F5-TTS(reproduce)' suggest it—so a BASELINE_RETRAINING claim remains unsupported; F5-TTS's sway-sampling/Euler inference setup is followed but cannot be reported as a distinct resource-specific protocol reuse. · saved 0 · ['outcome:one_complete_sentence_without_other_citations', 'inheritance_missing']
  - {'P3.0': {'decision': 'withdraw', 'reason': "S16 only says the authors 'follow the same setup as F5-TTS', which specifies no distinct reusable resource beyond the general setup already captured by the saved PROTOCOL_REUSE of F5-TTS's training setup; it was already declined for specific_resource_missing, so the same evidence is not re-proposed."}}

**ACTUAL_USE** (p. 3) The authors use F5-TTS as the baseline for their zero-shot TTS model and adopt its training setup.

> We use the F5-TTS [9] as the baseline and adopt its training setup.


**PROTOCOL_REUSE** (p. 3) The authors adopt F5-TTS's training setup for their Semantic-VAE zero-shot TTS experiments.

> We use the F5-TTS [9] as the baseline and adopt its training setup.

## F5-TTS 8 · C37 · [F5R-TTS: Improving Flow-Matching based Text-to-Speech with Group Relative Policy Optimization](https://arxiv.org/pdf/2504.02407)

PARTIAL → FINISHED · legacy FINISHED · B True → True · A False · UNKNOWN · [JSON](relations/87dddc8b88d741dc9291511930769f0ebe0ca09b61fbfbd5db2e49ca52551920.json)

- 1. read_context:S1 · Does the sentence immediately following the comparison setup report a concrete outcome, qualification, or exception for the vanilla F5-TTS baseline versus F5-P/F5-R? · saved 0 · []
- 2. finish · Remaining gap: the surrounding setup text (S11-S17) gives only training/evaluation configuration, not a quantitative outcome comparing vanilla F5-TTS with F5-R, so no performance direction or advantage for the target is captured; no further material source remains for that result in the visible anchors. · saved 3 · []

**METHOD_EXTENSION** (p. 5) F5R-TTS builds its model architecture mainly following the F5-TTS configuration, applying changes only to the last output layer.

> Our model architecture was built mainly following the configuration described in the F5-TTS paper, with modifications applied only to the last output layer.


**ACTUAL_USE** (p. 2) The authors adopt F5-TTS as the backbone for their modifications, reformulating its deterministic flow-matching outputs into probabilistic sequences.

> First, we reformulate the deterministic outputs of a flowmatching based model into probabilistic sequences, where F5-TTS [7] is adopted as the backbone for our modifications.


**BENCHMARK_COMPARISON** (p. 5) The authors jointly compare vanilla F5-TTS, an output-probabilized F5-TTS variant (F5-P), and their GRPO-based method (F5-R) to test whether GRPO improves TTS models.

> To demonstrate the effectiveness of GRPO in improving TTS models, we compared the performance of vanilla F5-TTS, outputprobabilized F5-TTS, and the proposed method.

## F5-TTS 9 · C298 · [Towards Flow-Matching-based TTS without Classifier-Free Guidance](https://arxiv.org/pdf/2504.20334)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · COAUTHOR · [JSON](relations/bf1a113fc6a282024cff61148ab6b8e927156765b9b91b4f6ab1268f1c4f8d63.json)

- 1. review · No material gap remains: the visible evidence covers actual use, setup reuse, positive assessment, and speed/quality/training comparisons. A different conclusion would require evidence that F5-TTS was not the model tested or that the stated baseline comparison was misattributed. · saved 3 · ['specific_resource_missing', 'negated_or_hypothetical', 'current_actor_required', 'specific_resource_missing']
- 2. anchor:3 · Does the paper explicitly adopt F5-TTS as its case-study model in a directly attributable source, resolving the rejected actual-use claim? · saved 0 · []
- 3. finish · Stopping after the case-study use and linked halving result are captured; a source showing the result was not attributable to the authors' method or that F5-TTS was not actually used would change the conclusion. · saved 2 · ['open_claims']
  - {'P1.1': {'decision': 'withdraw', 'reason': 'S6 names an evaluation dataset and a general F5-TTS setup, but does not specify enough reusable protocol details to support PROTOCOL_REUSE as framed.'}, 'P1.4': {'decision': 'withdraw', 'reason': "S7's 'proposed F5-TTS' wording does not unambiguously establish the citing authors as the actor in the comparison, so the stronger stability/convergence claim is not safe."}, 'P1.5': {'decision': 'withdraw', 'reason': 'S2 supports a background description of the F5-TTS base architecture, not a sufficiently specific PROTOCOL_REUSE of F5-TTS.'}}

**POSITIVE_EVALUATION** (p. 2) F5-TTS is reported to demonstrate highly natural, smooth speech synthesis and seamless code-switching in zero-shot generation, a significant improvement over other diffusion-model TTS systems.

> While maintaining a concise text-to-speech generation process, F5-TTS demonstrates highly natural, smooth speech synthesis and seamless code-switch in zero-shot generation tasks, a significant improvement over other diffusion model TTS models.


**BENCHMARK_COMPARISON** (p. 1) Compared with the baseline F5-TTS, the proposed method achieves a 9× inference speed-up while preserving comparable speech quality.

> Experimental results show that our method achieves a 9× inference speed-up compared to the baseline F5-TTS, while preserving comparable speech quality.


**BACKGROUND_MENTION** (p. 2) F5-TTS is described as a flow-matching TTS model with a Diffusion Transformer that avoids duration models, text encoders, and phoneme alignment by filling character sequences and training on text-guided speech filling.

> The F5-TTS [6] model is based on flow matching with Diffusion Transformer (DiT), which effectively avoids complex designs such as duration models, text encoders, and phoneme alignment by directly populating the character sequences and employing a simple textguided speech filling task for training.


**ACTUAL_USE** (p. 1) The authors adopted F5-TTS as a representative flow-matching TTS model for their case study; they report that their method halves the computational cost per sampling step without degrading generated speech quality relative to the CFG-based F5-TTS baseline.

> To validate the feasibility of this approach, we adopt F5-TTS, a representative flow-matching-based TTS model, as a case study.


**BACKGROUND_MENTION** (p. 3) The F5-TTS base model used as the baseline is described as having a 22-layer, 16-head, 1024-dimensional DiT block and a 4-layer, 512-dimensional ConvNeXt V2 module, totaling 335.8M parameters.

> We follow the F5-TTS setup and use the base model as our baseline, which consists of 22 layers, 16 attention heads, and a 1024-dimensional embedding for the DiT block; and 4 layers with a 512-dimensional embedding for the ConvNeXt V2 module, totaling 335.8M parameters.

## F5-TTS 10 · C54 · [Accelerating Flow-Matching-Based Text-to-Speech via Empirically Pruned Step Sampling](https://arxiv.org/pdf/2505.19931)

PARTIAL → PARTIAL · legacy PARTIAL · B False → True · A False · POSSIBLE_OVERLAP · [JSON](relations/e4dea0ea6e1a5ec38c34664fba684eeab16f5ed1de4b0d36a9df162d1f825820.json)

- 1. read_page:3 · Need the exact Seed-TTS-eval quality tradeoff and lower-NFE comparison for Fast F5-TTS versus F5-TTS before finalizing. · saved 1 · ['use_action_missing', 'comparison_object_missing']
- 2. anchor:13 · Need a distinct positive assessment of F5-TTS's sway sampling and clearer benchmark comparisons (Seed-TTS-eval) involving F5-TTS; checking anchor:13 for a citable positive-evaluation or protocol-reuse statement. · saved 0 · ['comparison_object_missing']
- 3. anchor:18 · Need the exact F5-TTS inference-setting reuse sentence to confirm protocol reuse and its linked conditions. · saved 0 · ['source:need_visible_anchor', "beneficiary:Input should be 'target', 'citing' or 'other'", 'negated_or_hypothetical']
- 4. anchor:22 · Need a directly marked source for Fast F5-TTS's comparison against lower-NFE F5-TTS baselines (16 and 7 NFE). · saved 1 · ['specific_resource_missing']
- 5. anchor:21 · Need the adjacent WER comparison in anchor:21 to determine whether the claimed quality preservation has a concrete transcription-accuracy exception; that could materially qualify the speed/quality trade-off. · saved 0 · ['current_actor_required']
- 6. review · Stop: visible sources cover the target's background, a positive evaluation, the extension mechanism, and the main quality/speed tradeoff; an explicit code/checkpoint reuse or a contrary benchmark result would change the conclusion. · saved 0 · ['use_action_missing', 'current_actor_required']
- 7. anchor:16 · Need the exact visible sentence confirming actual use of the official F5-TTS Base checkpoint as the baseline and the stated purpose; this could support a distinct model-use fact not yet saved. · saved 0 · []
- 8. finish · Stopping after direct-source coverage of F5-TTS background, the attributed benefit of sway sampling, official baseline use, and sway-sampling reuse; no direct source shows a distinct F5-TTS limitation. A direct sentence reporting F5-TTS's own performance or limitation could change the conclusion. · saved 0 · ['need_independent_anchor_or_joint', 'specific_resource_missing']
  - {'P6.0': {'decision': 'withdraw', 'reason': "S1 states the authors inspect F5-TTS's sampling trajectory and propose EPSS, but it does not state that EPSS inherits or modifies an F5-TTS component; the action is a new sampling strategy, so method-extension attribution to F5-TTS is unsupported."}, 'P6.1': {'decision': 'withdraw', 'reason': "S22 reports Fast F5-TTS's WER relative to the F5-TTS baseline; it is an evaluation of the citing method, not a benchmark comparison attributed to F5-TTS, so the current-actor requirement is not met."}}

**BACKGROUND_MENTION** (p. 2) F5-TTS is described as a fully non-autoregressive TTS system built on flow matching with a diffusion transformer (DiT).

> F5-TTS is a fully NAR TTS system based on FM-OT with diffusion transformer (DiT) [23].


**POSITIVE_EVALUATION** (p. 2) F5-TTS's sway sampling is credited with improving sampling performance and achieving higher efficiency at the same NFE.

> F5-TTS introduced sway sampling, a non-uniform schedule which improves sampling performance, achieving higher efficiency at the same NFE.

## F5-TTS 11 · C387 · [DiTReducio: A Training-Free Acceleration for DiT-Based TTS via Progressive Calibration](https://aclanthology.org/2026.findings-acl.1157.pdf)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/160bba7514c3eeeb6093f4682816d6613041cf908e81f6db718c7ccfb52735f7.json)

- 1. read_section:4.2 Results · What F5-TTS-specific speedup and perceptual-quality result does DiTReducio report at its optimal threshold? · saved 1 · ['specific_resource_missing', 'current_actor_required', 'current_actor_required']
- 2. anchor:9 · Does the explicit model-evaluation sentence show the authors evaluating DiTReducio on F5-TTS, and can it support a distinct actual-use finding? · saved 0 · ['source:need_visible_anchor', 'source:need_visible_anchor']
- 3. review · Stop: the direct sources show F5-TTS used as an evaluation backbone (applied to DiTReducio) and its test split reused; no direct source offers an explicit positive assessment of F5-TTS itself, so further reading of available pages would not change the usage conclusion. The remaining uncertainty is only whether a target-specific praise statement exists outside the marked spans, which is a missing-evidence gap rather than a contradiction. · saved 0 · ['joint_behavior_unresolved']
- 4. read_context:S4 · What specific evaluation metrics does the citing paper adopt from F5-TTS (e.g., WER, SIM-o, UTMOS), so that the metric/protocol reuse claim can name the concrete resource instead of the earlier vague 'evaluation metrics' wording? · saved 0 · ['joint_behavior_unresolved']
- 5. anchor:6 · Need the concrete wording of the F5-TTS attention-analysis sentence (cosine similarity between attention heatmaps and diagonal matrices across all layer-step pairs) to record whether the citing authors performed a target-specific component probe; if that anchor yields no checkable verbatim claim, no further material gap remains beyond the already-saved dataset reuse and the joint MOS/RTF protocol facts. · saved 0 · ['joint_behavior_unresolved', 'source:unexpected_field']
- 6. finish · Stopping: the material claims are covered - dataset reuse is saved, and the joint use of F5-TTS for DiTReducio evaluation, the F5-TTS attention-map probe with its interpretation, and the joint FLOPs/RTF comparison are submitted. Remaining gap: no verbatim anchored sentence states an F5-TTS-only quantitative result (speedup, WER, SIM-o) or names the specific metrics borrowed from F5-TTS; those details sit in tables and unanchored context, so a further read of the same pages is unlikely to change the report. · saved 0 · ['joint_behavior_unresolved', 'test_missing', 'current_actor_required', 'open_claims', 'material_gap']

**DATASET_REUSE** (p. 6) The authors use the LibriSpeech-PC-test-clean subset of 1,127 samples, following F5-TTS.

> Dataset & Task We utilize the LibriSpeech-PC-test-clean subset (Meister et al., 2023) comprising 1,127 samples, following F5-TTS.

## F5-TTS 12 · C338 · [Accelerating Diffusion Transformer-Based Text-to-Speech with Transformer Layer Caching](https://arxiv.org/pdf/2509.08696)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/3cc66730f94ee2987d27daa65c3d1abf11e20eceed8ed5e7cba36e60693b7434.json)

- 1. read_section:4.1 Ablation of Caching Steps · What was the measured quality outcome of the caching-versus-skipping ablation, and does it change the claim that caching preserves synthesis performance? · saved 1 · ['current_actor_required', 'current_actor_required', 'negated_or_hypothetical']
- 2. anchor:14 · Need the exact citing-paper sentence establishing which F5-TTS checkpoint they actually instantiate, and whether hyperparameter/solver matching to the F5-TTS protocol is explicitly stated, before claiming model or protocol reuse. · saved 0 · []
- 3. anchor:15 · Need the explicit sentence on whether all hyperparameters and solvers were matched to the original F5-TTS paper (protocol reuse for a controlled baseline). · saved 0 · ['outcome:one_complete_sentence_without_other_citations']
- 4. anchor:18 · Need the conclusion's own statement of how SmoothCache is applied to F5-TTS without retraining, to resolve actual-use attribution. · saved 0 · ['current_actor_required']
- 5. anchor:8 · Need the exact sentence for joint dataset reuse with the F5-TTS paper's evaluation benchmarks, and to check anchors 12/13 for actual-use of the F5-TTS denoising loop and the limitation anchor 6. · saved 0 · []
- 6. anchor:6 · Need the explicit limitation that F5-TTS remains constrained by iterative denoising, to determine whether the citing paper reports a computational-burden weakness in the target. · saved 0 · ['negated_or_hypothetical', 'joint_behavior_unresolved']
- 7. anchor:12 · Need the exact current-actor sentence showing use of the standard F5-TTS denoising loop during calibration, to establish actual use rather than only background discussion. · saved 0 · ['no_criticism']
- 8. finish · No material evidence gap remains: the only accepted fact is the positive characterization of F5-TTS, and all other visible anchors (integration, caching, dataset reuse, limitations) were already declined for lacking current-actor attribution or because they describe the citing work rather than an action on/assessment of F5-TTS; the newly submitted ACTUAL_USE covers the calibration use of the standard F5-TTS denoising loop with its linked outcome, so further reading is unlikely to change the report. · saved 0 · ['current_actor_required']

**POSITIVE_EVALUATION** (p. 2) The citing paper characterizes F5-TTS as a streamlined yet effective approach.

> Building upon these, F5-TTS [15] offers a streamlined yet effective approach.

## F5-TTS 13 · C63 · [BED: Boundary and Expansion Driven Framework for Accelerating Speech Generation](https://arxiv.org/pdf/2612.21896)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/0efbc1a86cbb7521ec618c64cc6bb04bbfbfa79122a88f87ced65ffe1c9c8870.json)

- 1. review · No material evidence gap remains after the explicit F5-TTS backbone/condition reuse and F5-specific performance-validation claims; further reading is unlikely to change the conclusion. · saved 0 · ['current_actor_required', 'current_actor_required', 'current_actor_required']
- 2. finish · No material F5-TTS-specific evidence gap remains: the retained backbone/conditioning, joint evaluation on F5-TTS, and the F5-TTS metric outcomes with their null result and unchanged RTF have been submitted. A changed conclusion would only come from a source naming the citing authors in first person for the F5-TTS setup, or from an explicit statement of which F5-TTS components were modified rather than retained. · saved 1 · ['joint_behavior_unresolved', 'current_actor_required', 'current_actor_required', 'open_claims']

**BENCHMARK_COMPARISON** (p. 1) The BED authors report that their approach, evaluated on F5-TTS and a DiTAR-style flow-matching model, achieves high-fidelity synthesis in three sampling steps and consistently outperforms SplitMeanFlow while substantially lowering RTF.

> Experimental results on F5-TTS and a DiTAR-style Flow Matching model demonstrate that our approach enables high-fidelity synthesis in only three sampling steps, consistently outperforming SplitMeanFlow while substantially reducing the Real-Time Factor (RTF).

## F5-TTS 14 · C490 · [PFluxTTS: Hybrid Flow-Matching TTS with Robust Cross-Lingual Voice Cloning and Inference-Time Model Fusion](https://arxiv.org/pdf/2602.04160)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/42e87d56c5646bb076d9772f4cf0cba48f45ab7187836f866889e5f4a365e7d5.json)

- 1. review · Stopping after capturing the explicit architecture adoption (S2), voice-cloning protocol reuse (S3), and two distinct joint benchmark comparisons (S1 in-the-wild; S4 noisy cross-lingual prompts). No material unexamined lead remains for the report; the table entry was not used because table values alone are insufficient, and the introduction excerpt about ConvNeXt is not an independently submittable source. · saved 1 · ['negated_or_hypothetical', 'current_actor_required', 'current_actor_required']
- 2. read_section:1. INTRODUCTION · Need the exact introduction sentence on F5-TTS's ConvNeXt-refined text representation (visible only as anchor:2) to decide whether it supports a distinct target-specific partial assessment rather than a bare background mention. · saved 1 · ['negated_or_hypothetical', 'current_actor_required']
- 3. read_context:S4 · S4 reports F5-TTS's low intelligibility under noisy cross-lingual prompts alongside a robust proposed system, but attribution of the proposed system is unresolved; the adjacent sentences may explicitly name PFluxTTS and allow a properly attributed negative evaluation or comparison. · saved 0 · []
- 4. anchor:2 · Need the full anchor:2 sentence to verify whether it explicitly credits F5-TTS's ConvNeXt-refined text representation as a partial mitigation and to extract the exact evaluative phrase for a POSITIVE_EVALUATION. · saved 0 · []
- 5. read_context:S23 · S23 credits F5-TTS with 'partially mitigat[ing]' alignment issues via ConvNeXt-refined text representations, but the visible span is cut off mid-sentence at a comma; the continuation could add a limitation or qualification that changes whether this is a positive assessment, a negative citation, or both, so the complete sentence and its immediate successor are needed before submitting. · saved 0 · []
- 6. finish · Stop: the accepted facts already cover the benchmark comparison and prompt-cropping protocol, and S23 supplies a target-specific positive evaluation; further reading would only matter if it explicitly named PFluxTTS in the S4 noisy-prompt comparison or supplied a non-declined source for the S2 architecture-adoption claim. · saved 0 · ['advantage_unresolved', 'open_claims', 'material_gap']
  - {'P1.0': {'decision': 'withdraw', 'reason': "The S2 METHOD_ADOPTION submission was already declined, and no alternative source states PFluxTTS's adoption without relying on that same sentence."}, 'P1.2': {'decision': 'withdraw', 'reason': 'The S1 benchmark comparison is already an accepted saved fact; resubmitting it would duplicate accepted evidence.'}, 'P1.3': {'decision': 'withdraw', 'reason': "S4 names only 'the proposed system,' and the same S4 comparison was declined for unresolved current-actor attribution; no submit-id context explicitly names PFluxTTS."}}

**PROTOCOL_REUSE** (p. 2) During training, PFluxTTS samples a random 1–6 s crop from the reference audio as the acoustic prompt and masks the same span in the target mel to avoid content leakage, following F5-TTS.

> During training, we sample a random 1–6 s crop from the reference audio as the acoustic prompt; the same span is masked in the target mel to avoid content leakage, following F5-TTS [7].


**BENCHMARK_COMPARISON** (p. 1) On cross-lingual in-the-wild data, the citing system PFluxTTS is reported to clearly outperform F5-TTS, FishSpeech, and SparkTTS, match ChatterBox in naturalness (MOS 4.11) with 23% lower WER (6.9% vs. 9.0%), and surpass ElevenLabs in speaker similarity (+0.32 SMOS).

> On cross-lingual in-the-wild data, PFluxTTS clearly outperforms F5-TTS, FishSpeech, and SparkTTS, matches ChatterBox in naturalness (MOS 4.11) while achieving 23% lower WER (6.9% vs. 9.0%), and surpasses ElevenLabs in speaker similarity (+0.32 SMOS).

## F5-TTS 15 · C303 · [UmbraTTS: Adapting Text-to-Speech to Environmental Contexts with Flow Matching](https://arxiv.org/pdf/2506.09874)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/879bb113fdea577d484039addc6246a8c2307e087875b6370508dab189c76e52.json)

- 1. read_context:S3 · Need the human preference result of the paired AudioSet comparison (UmbraTTS vs F5-TTS with post-hoc background) to report the comparison direction and any F5-specific limitation. · saved 2 · ['modification_missing']
- 2. review · No material gap remains: the framework adoption, credited flow-matching benefit, actual F5-TTS baseline synthesis, and paired human-comparison outcome are covered; further pages would not change these conclusions. · saved 1 · ["beneficiary:Input should be 'target', 'citing' or 'other'", 'outcome:copy_immediately_following_sentence']
- 3. finish · No material gap remains for the saved adoption/use/evaluation facts; the only unbound item is the 87.89% A/B preference result, which appears only in context S8 and cannot be tied to a submit_id under the immediate-outcome rule. · saved 1 · ['open_claims', 'material_gap']
  - {'P2.1': {'decision': 'correct', 'index': 0}, 'P2.2': {'decision': 'withdraw', 'reason': 'The 87.89% result sentence is not the sentence immediately following anchor S3, and resubmitting the same S3 benchmark-comparison evidence would repeat a declined claim.'}}

**ACTUAL_USE** (p. 4) UmbraTTS uses F5-TTS to synthesize speech from text and then mixes it with real background recordings, producing baseline audio for comparison.

> Specifically, we use F5-TTS (Chen et al., 2024) to synthesize speech from text and then mix it with real background recordings.


**BACKGROUND_MENTION** (p. 2) The authors cite flow matching architectures, including F5-TTS (Chen et al., 2024) and Navon et al. (2025), as having demonstrated superior synthesis quality specifically for speech synthesis tasks.

> Flow matching architectures (Lipman et al., 2022) have demonstrated superior synthesis quality in generative models, specifically for speech synthesis tasks (Chen et al., 2024; Navon et al., 2025).


**METHOD_ADOPTION** (p. 2) UmbraTTS follows the F5-TTS framework and proposes an advanced architecture for environmental conditioning on that basis.

> Following the F5-TTS framework (Chen et al., 2024), which demonstrated the effectiveness of flow matching for textto-speech, we propose an advanced architecture for environmental conditioning.


**POSITIVE_EVALUATION** (p. 2) The citing authors credit F5-TTS with demonstrating the effectiveness of flow matching for text-to-speech.

> Following the F5-TTS framework (Chen et al., 2024), which demonstrated the effectiveness of flow matching for textto-speech, we propose an advanced architecture for environmental conditioning.

## F5-TTS 16 · C474 · [DAIEN-TTS: Disentangled Audio Infilling for Environment-Aware Text-to-Speech Synthesis](https://arxiv.org/pdf/2509.14684)

PARTIAL → FINISHED · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/edcfc79a6ad859cedac0bcaed2705e11159b4d61cd9baa589bbd1b0a57cef775.json)

- 1. read_section:3.2. Baselines and Evaluation Metrics · Need to verify whether F5-TTS was actually retrained as a baseline and under what exact settings. · saved 0 · ['current_actor_required', 'use_action_missing', 'current_actor_required']
- 2. anchor:7 · Need the exact sentence and submit source for the protocol-reuse claim that DAIEN-TTS follows F5-TTS's training strategy. · saved 0 · []
- 3. anchor:8 · Need to confirm whether F5-TTS was actually retrained as a baseline and under what exact dataset/settings. · saved 1 · []
- 4. anchor:11 · Need the direct sentence/source for F5-TTS clean-prompt assessment and any environmental-prompt limitation before deciding whether further evidence is material. · saved 0 · ['current_actor_required', 'training_action_missing']
- 5. review · No material gap remains for the captured limitation, but the quantitative DAIEN-TTS-vs-F5-TTS margin under environmental prompts was not captured because the directly attributed comparison (S1) and the baseline retraining (S19) were declined; a properly attributed comparison sentence would be needed to state that outcome. · saved 0 · ['no_criticism']
- 6. read_context:S1 · Need the immediately following sentence/quantitative outcome of the DAIEN-TTS-vs-F5-TTS environmental-prompt comparison (S1) to state the margin concretely; if none is attributable, the comparison rests on the qualitative 'across all the metrics' claim. · saved 0 · ['current_actor_required', 'advantage_unresolved', 'no_criticism', 'current_actor_required']
- 7. anchor:6 · Does Section 2.3.1 explicitly state how DAIEN-TTS modifies or extends F5-TTS's classifier-free guidance, giving a clean current-actor method-extension claim? · saved 0 · []
- 8. finish · Stop after capturing the explicit baseline use and F5-TTS's CFG design; a source specifying whether the baseline was initialized from released checkpoints could refine the use claim, but no direct anchor makes that a material gap. · saved 2 · []
  - {'P5.0': {'decision': 'withdraw', 'reason': 'S21 only supports clean-prompt performance; the environmental-drop negative claim is in a separate context sentence, not the direct anchor.'}}

**PROTOCOL_REUSE** (p. 3) DAIEN-TTS trained both its speech-environment separation module and TTS module for 600k steps with a batch size of 102,800 audio frames on 24 NVIDIA V100 32G GPUs, following the same training strategy as F5-TTS, thereby reusing the target's training protocol.

> Both the SES module and the TTS module were trained for 600k steps with a batch size of 102,800 audio frames on 24 NVIDIA V100 32G GPUs, following the same training strategy as F5-TTS.


**ACTUAL_USE** (p. 3) For baseline systems, the authors employed F5-TTS and trained it on the LibriTTS dataset for 600k steps, using it as a baseline.

> For baseline systems, we employed F5-TTS and trained it on the LibriTTS dataset for 600k steps.


**BACKGROUND_MENTION** (p. 3) F5-TTS employs classifier-free guidance to trade off generation fidelity and diversity.

> F5-TTS employs CFG [18] to achieve a trade-off between generation fidelity and diversity.

## F5-TTS 17 · C493 · [EmoSteer-TTS: Fine-Grained and Training-Free Emotion-Controllable Text-to-Speech via Activation Steering](https://arxiv.org/pdf/2508.03543)

REJECTED → REJECTED · legacy REJECTED · B False → False · A False · UNKNOWN · [JSON](relations/175c520943c967317e18e155216dec142dc582b31486e6711c8d87c9409db1d7.json)

- 1. read_context:S3 · What is the complete claim and result in the truncated sentence about EmoSteer-TTS+F5-TTS? · saved 0 · []
- 2. review · The EI-MOS outcome for the truncated sentence '“EmoSteer-TTS+F5-TTS” obtains the high-' is unavailable even after reading its context, so the magnitude of that F5-TTS-specific emotion-interpolation result cannot be reported. · saved 0 · ['joint_behavior_unresolved', 'joint_behavior_unresolved', 'current_actor_required', 'current_actor_required']
- 3. anchor:3 · Anchor 3 suggests a target-specific F5-TTS component test of adding a sadness steering vector to five DiT layers; its context may provide the exact measured effect and layer settings. · saved 0 · ['joint_behavior_unresolved', 'current_actor_required']
- 4. finish · No material gap remains for F5-TTS: its steering-vector component test, joint representation analysis and joint E-SIM result with CosyVoice2/E2-TTS, and its F5-TTS-specific WER of 2.79 are captured. The only unrecovered item is the truncated headline sentence (S3, "obtains the high-"), whose context read returned only metric definitions and no completion, so no claim rests on it. · saved 0 · ['current_actor_required', 'joint_behavior_unresolved', 'current_actor_required', 'current_actor_required', 'open_claims']
  - {'P2.0': {'decision': 'withdraw', 'reason': "S2 says the algorithm 'can be seamlessly integrated into' pretrained models 'e.g., F5-TTS' — an applicability claim with illustrative examples, not evidence of an executed use of F5-TTS."}}
## F5-TTS 18 · C487 · [PoDAR: Power-Decoupled Audio Representation for Generative Modeling](https://arxiv.org/pdf/2605.10084)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/e7a4ef70040f32a6c4bef25d7c634252d18e7f20621ff0915168e1745089ff46.json)

- 1. review · No material gap remains among the visible anchors; only explicit official-code reuse by the citing authors is not established by the direct marked sources. · saved 2 · ['inheritance_missing', 'joint_behavior_unresolved', 'current_actor_required']
- 2. read_section:5.2 GENERATOR RESULTS · Need the generator-results context to determine whether PoDAR reports a target-specific use, comparison, or performance result for F5-TTS rather than transferring PoDAR's gains to it. · saved 0 · []
- 3. read_page:10 · Need the full conclusion sentence and surrounding context to determine whether PoDAR explicitly retrained the F5-TTS generator from its official open-source implementation, and whether that supports separate BASELINE_RETRAINING and CODE_REUSE facts rather than an ambiguous grouped statement. · saved 0 · []
- 4. anchor:8 · Need exact wording of the F5-TTS retraining/code-use sentence to decide whether it separately supports BASELINE_RETRAINING and CODE_REUSE rather than an ambiguous grouped baseline statement. · saved 0 · []
- 5. finish · Stopping because the only independent anchors left are already-declined reformulations (S1 recipe adoption vs. architectural extension, S5 collective 'generators' dataset, S2 PoDAR's own latent gains) and the unseen anchors 6/7/9/10 are unbound table labels, licensing lists, or a WER sentence whose configurations are unattributed. Material remaining gap: a single sentence attributing the F5-TTS generator's official-code retraining would support separate BASELINE_RETRAINING/CODE_REUSE facts, but S25 mixes stable-audio-tools and F5-TTS in one joint list, so nothing new could change the conclusion; new evidence would be a sentence stating specifically that the F5-TTS generator was retrained with the F5-TTS open-source implementation. · saved 0 · ['open_claims', 'material_gap']
  - {'P1.0': {'decision': 'withdraw', 'reason': "Declined for missing inheritance: 'follow the published F5-TTS v1 Base recipe and modify the input/output projections' reads as recipe-level protocol adoption plus a projection-size change, and no separate sentence proves inherited architecture with a concrete architectural modification; resubmitting the same evidence is not allowed."}, 'P1.3': {'decision': 'withdraw', 'reason': "S5's subject is the collective 'Generators' and only says the Emilia ZH-EN subset was released for the original F5-TTS recipe; it does not single out the F5-TTS-derived generator as the dataset user, and this same evidence was already declined."}, 'P1.4': {'decision': 'withdraw', 'reason': "In S2 the actor is PoDAR's latent/generator configuration; the 2x convergence, +0.055 SIM-o and +0.22 UTMOS are gains of the citing method, not a measured assessment or comparison of F5-TTS itself, and the anchor was declined for actor attribution."}}

**ACTUAL_USE** (p. 5) PoDAR uses F5-TTS as its text-to-speech generator, adapting it to operate on continuous autoencoder latents.

> We use F5-TTS (Chen et al., 2025) as the text-to-speech generator, adapted to operate on the continuous autoencoder latents introduced in Section 4.1.


**PROTOCOL_REUSE** (p. 6) PoDAR evaluates generated speech with the same protocol as F5-TTS, including WER and speaker similarity (SIM-o).

> We evaluate generated speech following the same protocol mentioned in F5-TTS (Chen et al., 2025), which includes WER and speaker similarity (SIM-o).

## F5-TTS 19 · C172 · [Chaboom at ImageCLEF 2026 Deepfake Task: Multimodal Deepfake Detection and Generation](https://ceur-ws.org/Vol-4283/paper267.pdf)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/0fd2cf6e80a386343664098d0eef6cd61e98bc9d82d1bf07cb6c9610214a2f54.json)

- 1. read_context:S2 · Check the immediate context of the adversarial-evasion detector result for any qualification or linked evasion outcome before deciding whether it supports a distinct fact. · saved 0 · []
- 2. read_section:4.2.3. Adversarial Evasion Experiments · What evasion result or qualification follows Strategy A in section 4.2.3, and does it change whether F5-TTS samples remain detectable? · saved 1 · ['duplicate_fact', 'use_action_missing']
- 3. anchor:3 · anchor:3 contains an explicit employment statement ('We employ F5-TTS ... for audio generation') not yet in submit_ids; reading it should yield a direct ACTUAL_USE source after the earlier S4 attempt was rejected for missing a use action. · saved 0 · []
- 4. review · Stop: the selection rationale, explicit audio-generation use, architecture, and a detection result on F5-TTS samples are covered; the adversarial evasion outcomes are peripheral and lack a direct submit source. · saved 2 · ['validation_missing']
- 5. read_section:4.2.2. Inference and Post-processing · Section 4.2.2 may state concrete F5-TTS inference settings (e.g., reference audio length, NFE steps, Sway Sampling coefficient) that form a distinct experimental-setting fact not yet saved; if it only repeats that inference occurred, no new claim exists. · saved 0 · ['facts:list_required']
- 6. finish · No material gap remains for the F5-TTS adoption/use conclusion; the remaining unverified detector accuracy in S2 concerns the surrogate detector, not an F5-TTS performance claim. · saved 0 · ['advantage_unresolved']
  - {'P4.1': {'decision': 'withdraw', 'reason': 'S2 reports the accuracy of a CNN-based surrogate detector on F5-TTS samples, not a validated performance attribute or quality evaluation of F5-TTS itself.'}}

**POSITIVE_EVALUATION** (p. 7) The citing authors selected F5-TTS for final implementation because it offered superior zero-shot voice cloning with single reference samples.

> However, it requires longer reference audio (typically 6–10 seconds) and higher computational resources, making it less suitable for our single-reference constraint. • F5-TTS [11]: Selected for final implementation due to superior zero-shot voice cloning with single reference samples, open-source availability (MIT license for code, CC-BY-NC-4.0 for model), and efficient inference.


**ACTUAL_USE** (p. 7) The citing authors employed F5-TTS for audio generation.

> We employ F5-TTS [11], a flow-matching-based text-to-speech model with zero-shot voice cloning capabilities, for audio generation.


**BACKGROUND_MENTION** (p. 7) F5-TTS combines flow matching with Diffusion Transformers (DiT).

> F5-TTS (Fairytaler that Fakes Fluent and Faithful Speech) combines flow matching with Diffusion Transformers (DiT).

## F5-TTS 20 · C53 · [Cross-Lingual F5-TTS: Towards Language-Agnostic Voice Cloning and Speech Synthesis](https://arxiv.org/pdf/2509.14579)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · POSSIBLE_OVERLAP · [JSON](relations/35472ddaad9d7db64462f22947034d15178db3af55076fb6eb6c4618d1fc9685.json)

- 1. anchor:8 · What exact benchmark comparison and any qualification does anchor 8 report against F5-TTS? · saved 1 · ['inheritance_missing', 'joint_behavior_unresolved', 'specific_resource_missing']
- 2. read_section:2.2. MMS Forced Alignment · Section 2.2 reportedly states the authors modify the F5-TTS framework to add word-boundary information as an extra input; I need that sentence as a submittable source to judge whether it is a genuine METHOD_EXTENSION of F5-TTS (inheritance plus concrete architectural change) rather than mere adoption. · saved 1 · []
- 3. anchor:13 · Need the marked sentence confirming that the authors modify the F5-TTS framework by adding word-boundary information as an additional input, to support a METHOD_EXTENSION with both inheritance and a concrete change. · saved 0 · []
- 4. anchor:23 · Need the exact conclusion sentence stating that the transcript-free cross-lingual model has reduced ability to transfer subtle speaker characteristics such as accents and emotions compared with the original F5-TTS, to record this tradeoff/limitation. · saved 0 · ['inheritance_missing']
- 5. read_section:2.3. Speaking Rate Predictor · Need the exact sentence in Section 2.3 showing how the speaking-rate predictor modifies or replaces F5-TTS's original length-ratio duration estimation, because a method-extension claim requires both explicit inheritance and a concrete change. · saved 0 · ['specific_resource_missing']
- 6. finish · No material gap remains for the target's role: its architecture/training formulation and benchmark parity are saved, and the citing authors' own stated limitation (weaker accent/emotion transfer than original F5-TTS) is now captured. Baseline-selection-only and re-proposed protocol/method-extension claims (S1/S2/S5/S18) were declined for insufficient inheritance or specificity and are not re-offered. · saved 1 · []

**BACKGROUND_MENTION** (p. 2) F5-TTS is a fully flow-matching-based TTS system with a diffusion transformer, trained on text-guided speech-infilling using OT-CFM.

> F5-TTS is a fully flow-Matching-based TTS system with diffusion transformer (DiT), which is trained on the text-guided speech-infilling task using OT-CFM.


**BENCHMARK_COMPARISON** (p. 1) The citing Cross-Lingual F5-TTS reports performance comparable to F5-TTS on LibriSpeech-PC test-clean and Seed-TTS-eval while additionally supporting cross-lingual voice cloning, i.e., parity with the target on the standard benchmarks alongside an extended capability.

> Our approach achieves comparable performance to F5-TTS on LibriSpeech-PC test-clean and Seed-TTS-eval, while successfully extending its capabilities to cross-lingual scenarios with promising results. 1


**BENCHMARK_COMPARISON** (p. 4) The citing Cross-Lingual F5-TTS reports an explicit tradeoff: although its transcript-free approach enables cross-lingual voice cloning, it shows reduced capability in transferring subtle speaker characteristics such as accents and emotions compared to the original F5-TTS, i.e., the target retains an advantage in fine-grained prosodic/style transfer.

> Although our transcript-free approach enables cross-lingual voice cloning, it shows reduced capability in transferring subtle speaker characteristics such as accents and emotions compared to the original F5-TTS.

## META-GUI 1 · C83 · [Agent-Initiated Interaction in Phone UI Automation](https://arxiv.org/pdf/2503.19537)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/8370a0b5320bcf01b037f061fd976024f9ac7a665f99262d46db0daf8ad50844.json)

- 1. review · No material gap remains: the visible target-specific evidence is limited to a related-work introduction and a data-diversity limitation; no citing-paper use, retraining, or benchmark comparison of META-GUI is shown. · saved 1 · ['no_criticism']
- 2. read_context:S1 · Need to verify whether the visible limitation on META-GUI is an author-stated assessment directly linked to the S1 introduction and can be securely attributed, rather than merely an unsupported context continuation. · saved 0 · []
- 3. finish · Stop: no directly attributable evidence supports a target-specific criticism; S1 supports only background, and grouped S2/S3 cannot be assigned to META-GUI. A direct target-specific submit anchor stating the limited app/interaction diversity would change the negative-evaluation conclusion. · saved 0 · ['open_claims', 'material_gap']
  - {'P1.1': {'decision': 'withdraw', 'reason': 'S1 is the only direct source for the claim and contains no criticism; the diversity limitation appears only in non-submittable context S4, so the attributed negative evaluation cannot be verified from a primary source.'}}

**BACKGROUND_MENTION** (p. 3) Sun et al. introduced a model and dataset for phone UI automation tasks involving multi-turn conversations.

> Sun et al. [16] introduced a model and dataset for phone UI automation tasks involving multi-turn conversations.

## META-GUI 2 · C20 · [GUI-World: A Video Benchmark and Dataset for Multimodal GUI-oriented Understanding](https://proceedings.iclr.cc/paper_files/paper/2025/file/3926df1a00c9abf056df7bcf253d026a-Paper-Conference.pdf)

PARTIAL → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/76a995764e10880fb206db799ff1514479ca4e9c5b748c0f5f9b7b0089fe0194.json)

- 1. read_context:S1 · Confirm the full fine-tune dataset construction sentence and whether MetaGUI images are used for a specific training/fine-tuning purpose beyond being listed as high-quality source. · saved 0 · []
- 2. finish · No material gap remains: MetaGUI is cited only as a source of GUI images for GUI-World's fine-tune dataset and as grouped prior mobile-GUI work; the visible anchors do not report a specific comparison, numeric evaluation, or technical extension of MetaGUI, so further reading is unlikely to change the conclusion. · saved 2 · []

**DATASET_REUSE** (p. 24) GUI-World selects images from MetaGUI — together with its own GUI-WORLD and OmniAct — as source GUI content for constructing its fine-tune image/video dataset.

> These images are selected from our GUI-WORLD, MetaGUI (Sun et al., 2022), and OmniAct (Kapoor et al., 2024) for high-quality GUI content.


**BACKGROUND_MENTION** (p. 10) In related work, GUI-World groups MetaGUI (Sun et al., 2022) with Li et al. (2020a) and Zhang et al. (2023) as research that has extensively covered mobile GUI environments.

> Building upon the foundational work of Rico (Deka et al., 2017), the first mobile GUI video dataset, and AitW (Rawles et al., 2023), which features 715k episodes of sequential images, research has extensively covered mobile (Sun et al., 2022; Li et al., 2020a; Zhang et al., 2023) and web GUI environments (L`u et al., 2024; Zhou et al., 2023; Yao et al., 2022; Koh et al., 2024; Liu et al., 2024b).

## META-GUI 3 · C06 · [Large Language Model-Brained GUI Agents: A Survey](https://arxiv.org/pdf/2411.18279)

PARTIAL → PARTIAL · legacy PARTIAL · B False → True · A False · UNKNOWN · [JSON](relations/339e99eda4798b5bdf7198283bc7f52c87e58be68f0bc3b3b13f83582ec3d1d9.json)

- 1. review · No material gap remains for the visible claims: the survey describes META-GUI's dataset contribution and positive utility, and reports CoCo-Agent's joint reuse of AITW and META-GUI data. Further reading of benchmark sections might add empirical evaluation details, but the current evidence does not require them and no specific missing condition or result could change the captured conclusions. · saved 1 · ["beneficiary:Input should be 'target', 'citing' or 'other'", 'joint_behavior_unresolved']
- 2. finish · Corrected both pending facts by adding the required beneficiary (target) and joint:true fields; the visible evidence supports META-GUI's dataset contribution and CoCo-Agent's joint data reuse, with no further material gap identified. · saved 1 · ['joint_behavior_unresolved', 'open_claims']
  - {'P1.1': {'decision': 'correct', 'index': 0}}

**BACKGROUND_MENTION** (p. 46) META-GUI provides a unique dataset for mobile task-oriented dialogue systems by enabling direct interaction with mobile GUIs and bypassing the need for API-based controls.

> In addition, META-GUI [357] provides a unique dataset for mobile task-oriented dialogue systems by enabling direct interaction with mobile GUIs, bypassing the need for API-based controls.


**POSITIVE_EVALUATION** (p. 46) The survey states that META-GUI's support for complex interactions and multi-turn dialogue scenarios makes the dataset valuable for building robust conversational agents.

> In addition, META-GUI [357] provides a unique dataset for mobile task-oriented dialogue systems by enabling direct interaction with mobile GUIs, bypassing the need for API-based controls. This approach allows agents to interact across various mobile applications using multi-turn dialogues and GUI traces, broadening their capabilities in real-world applications without custom API dependencies. The dataset’s support for complex interactions and multi-turn dialogue scenarios makes it valuable for building robust conversational agents.

## META-GUI 4 · C96 · [Can Current Task-oriented Dialogue Models Automate Real-world Scenarios in the Wild?](https://arxiv.org/pdf/2212.10504)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/a77cec58b553b5600d47bc4481c23fab1fdadef47cd017a0f765c74a8f4be820.json)

- 1. read_context:S2 · Need the full sentence and immediate context for S2 to determine whether Sun et al. (2022) are described as using element-level visual features and, if so, how this is attributed. · saved 0 · []
- 2. finish · No material gap remains: the citation treats META-GUI as related prior work and mentions its visual-feature approach, without evidence of dataset/model reuse or evaluation; explicit use or a reported assessment would change the conclusion. · saved 2 · []

**BACKGROUND_MENTION** (p. 7) Sun et al. (2022) is presented as a deeply related prior work of WebTOD.

> Sun et al. (2022) conduct a deeply related work of WebTOD.


**BACKGROUND_MENTION** (p. 7) Sun et al. (2022) are described as leveraging visual features by obtaining elements-level image features.

> Sun et al. (2022) also leverage visual features by obtaining elements-level image features from

## META-GUI 5 · C23 · [A Survey on (M)LLM-Based GUI Agents](https://arxiv.org/pdf/2504.13865)

FINISHED → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/d5682f2585910824f3d9ba84ece46a98202378c59ad4e604065e4a8366368da2.json)

- 1. read_context:S3 · Does the passage surrounding S3 add an evaluation, outcome, or qualification for META-GUI's Faster R-CNN/BERT multimodal architecture? · saved 0 · []
- 2. read_context:S2 · Whether the survey attributes Step-wise Action Match individually to META-GUI or only as a joint adoption with another work. · saved 1 · ['need_independent_anchor_or_joint']
- 3. review · Material gap remaining: the survey gives no META-GUI performance numbers, model results, or component-level assessment of its Faster R-CNN/BERT feature-merging model, so the only supported claims are the Android trajectory/dialogue resource and the adopted Step-wise Action Match evaluation protocol. · saved 0 · ['joint_behavior_unresolved']
- 4. read_context:S4 · Does the table row for META-GUI have surrounding prose that independently confirms its action-match trajectory evaluation or any task/performance detail beyond the table? · saved 0 · []
- 5. finish · Stop because the only directly attributable META-GUI evidence is already saved as BACKGROUND_MENTION. The remaining anchors are grouped/indirect (S3, S2) or table-only (S4), so further reading is unlikely to change the background-only conclusion. A source independently stating META-GUI's component reuse or evaluation would change it. · saved 0 · ['open_claims']

**BACKGROUND_MENTION** (p. 19) META-GUI provides task execution trajectories and associated dialogue data on the Android platform.

> META-GUI [181] provides task execution trajectories and associated dialogue data on the Android platform.

## META-GUI 6 · C21 · [CoCo-Agent: A Comprehensive Cognitive MLLM Agent for Smartphone GUI Automation](https://aclanthology.org/2024.findings-acl.539.pdf)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/66276c0942aec481be46d41222703aca59cabd2615613bc9a4df1b443c79ea8a.json)

- 1. read_context:S4 · Need the full sentence around the 79.05%/88.27% result to identify the metric and whether it is an evaluation outcome or a limitation. · saved 0 · []
- 2. read_context:S1 · Does the reported 12% action-accuracy improvement on META-GUI compare CoCo-Agent against META-GUI baselines, or is it only an internal ablation? This decides whether it is a benchmark comparison or a component result. · saved 0 · ['facts:list_required']
- 3. review · The visible evidence covers dataset reuse, split/protocol reuse, implementation settings, dataset scale/provenance, and reported META-GUI results. The only remaining uncertainty is the exact comparator behind the 12% action-accuracy improvement; resolving it would require a passage naming the baseline. · saved 3 · ['specific_resource_missing', 'specific_resource_missing', 'comparison_object_missing', 'validation_missing']
- 4. finish · No material gap can be closed with the remaining submittable spans: the only META-GUI-textual evidence left is S1/S7 (the 12% action-accuracy gain, whose comparator the surrounding context never names, so it stays an internal report rather than a benchmark comparison) and S4 (a fragmented 'performance improvement ... and future action reasoning' limitation sentence whose subject and metric are not recoverable). The metric definition 'For META-GUI, F1 is computed for input text, and BLEU is computed for response generation' (anchor:6) and the baseline list 'following Sun et al. (2022b)' (anchor:7) exist only as non-submittable navigation/context spans, so metric-protocol and baseline-selection reuse of META-GUI cannot be asserted from an authoritative source; this is missing evidence, not negative evidence. S3 concerns m-BASH (Sun et al., 2022b), a different work, so it is a subject mismatch and is dropped. · saved 0 · ['open_claims', 'material_gap']
  - {'P3.1': {'decision': 'withdraw', 'reason': "'Follow the original dataset splits' names no specific reusable protocol/artifact and duplicates the already-saved DATASET_REUSE of META-GUI from the same sentence."}, 'P3.2': {'decision': 'withdraw', 'reason': "Action-history length, epoch grid and learning rate are the citing authors' own training hyperparameters, not use of a resource identifiable as META-GUI's protocol."}, 'P3.3': {'decision': 'withdraw', 'reason': 'The 12% action-accuracy improvement is never attached to a named comparator in the surrounding text (context S20-S26 gives only item/type/direction commentary), so the comparison object remains missing.'}, 'P3.4': {'decision': 'withdraw', 'reason': "The claim is the citing authors' self-reported result on META-GUI with no independent validation or protocol-level check to bind it to."}}

**DATASET_REUSE** (p. 12) CoCo-Agent uses the META-GUI dataset in its experiments.

> For META-GUI, we follow the original dataset splits.


**BACKGROUND_MENTION** (p. 5) META-GUI contains 1k episodes and 18k steps, spanning 11 applications across 6 domains.

> META-GUI consists of 1k episodes with 18k steps.


**BACKGROUND_MENTION** (p. 9) META-GUI is based on the SMCalFlow task-oriented dialogue dataset, which was crowdsourced on Amazon Mechanical Turk with qualification requirements.

> The META-GUI is based on a taskoriented dialogue dataset, SMCalFlow (Andreas et al., 2020), crowdsourced on Amazon Mechanical Turk with qualification requirements.

## META-GUI 7 · C59 · [AFRAgent : An Adaptive Feature Renormalization Based High Resolution Aware GUI agent](https://arxiv.org/pdf/2512.00846)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/297d0cb330fddba4c674e19e5a521f84dda0b7df43944aafb0c899b5c02e373d.json)

- 1. read_context:S3 · Does the surrounding text of S3 qualify the 'same settings as Meta-GUI and CoCo-Agent' adoption (e.g., a deviation or exception), and is any reported outcome attached to it? · saved 1 · ['joint_use_only:quote_complete_clause', 'joint_use_only:quote_complete_clause', 'joint_behavior_unresolved', 'conflicting:check_subject_m-BASH']
- 2. read_context:S2 · Does the surrounding text of S2 resolve whether m-BASH is Meta-GUI's own proposed model and give AFRAgent's comparison result against it on Meta-GUI, which could support a distinct benchmark-comparison fact? · saved 0 · ['joint_use_only:quote_complete_clause', 'joint_use_only:quote_complete_clause']
- 3. redisplay:S7 · Does S7 contain a concrete reported result, comparison outcome, or qualification for AFRAgent's use of Meta-GUI settings that is not already saved? · saved 0 · ['joint_use_only:quote_complete_clause']
- 4. read_context:S4 · Whether the text surrounding the Meta-GUI results table states an explicit comparison between AFRAgent and Meta-GUI's own m-BASH/CoCo-Agent baseline would determine if a benchmark-comparison fact exists beyond the bare table numbers. · saved 0 · ['joint_use_only:quote_complete_clause']
- 5. read_section:6. Analysis · Section 6 Analysis may explicitly compare AFRAgent with Meta-GUI's m-BASH or report a result beyond the bare table; without such prose, a benchmark-comparison fact would rest on an insufficient table alone. · saved 0 · ['joint_use_only:quote_complete_clause']
- 6. read_section:5. Results · Does Section 5 Results contain an explicit prose sentence comparing AFRAgent with m-BASH [40] on Meta-GUI, beyond the bare table, that would support a benchmark-comparison or performance-validation fact? · saved 0 · []
- 7. review · Stop: the prose supports joint Meta-GUI benchmark use and a joint baseline comparison, but no prose sentence isolates m-BASH's Meta-GUI performance; the bare results table is insufficient for an m-BASH-specific performance claim. · saved 0 · ['unchanged_rejection', 'conflicting:check_subject_m-BASH']
- 8. finish · No material gap remains for target-level relations: corrected joint dataset-use and joint baseline-comparison facts are submitted. The only unavailable detail is per-baseline Meta-GUI scores for m-BASH from prose; the bare results table is insufficient, and further reads were unproductive. · saved 0 · ['joint_use_only:quote_complete_clause', 'conflicting:check_subject_m-BASH', 'open_claims']

**BACKGROUND_MENTION** (p. 5) Meta-GUI consists of 1k episodes with 18k steps across 11 applications in 6 domains, including weather, calendar and search.

> Datasets Meta-GUI [40] consists of 1k episodes with 18k steps across 11 applications in 6 domains, including weather, calendar, and search.

## META-GUI 8 · C58 · [OS-Kairos: Adaptive Interaction for MLLM-Powered GUI Agents](https://arxiv.org/pdf/2503.16465)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/9c6f82c0e243c4b5bd3d9bd93d4a7f779cdf6d3917b4e88835083e8074d7471b.json)

- 1. review · No material gap remains for the citation-level claims: the visible anchors support joint benchmark evaluation, grouped background mention, privacy safeguards, and the scalability limitation. Exact Meta-GUI scores are absent but are not needed to change the supported conclusion. · saved 3 · ['no_criticism']
- 2. finish · No material gap remains for the citation-level claims: the visible anchors support joint benchmark evaluation, grouped background mention, privacy safeguards, and the scalability limitation. Exact Meta-GUI scores are not reported in the visible text and would not change the supported conclusion. · saved 0 · ['no_criticism', 'open_claims']

**ACTUAL_USE** (p. 2) The OS-Kairos authors jointly evaluate OS-Kairos on Meta-GUI and AITZ and report that the results confirm its effectiveness on both benchmarks.

> Also, we confirm OS-Kairos’s effectiveness on two well-established GUI benchmarks: Meta-GUI (Sun et al., 2022) and AITZ (Zhang et al., 2024b).


**BACKGROUND_MENTION** (p. 3) Meta-GUI is listed alongside PixelHelp and AndroidWorld as an example trajectory dataset relevant to identifying action-prediction challenges in terms of effectiveness.

> Besides, large-scale, diverse, and high-quality trajectory datasets can identify challenges of action prediction in terms of effectiveness (e.g., PixelHelp (Li et al., 2020), Meta-GUI (Sun et al., 2022), and AndroidWorld (Rawles et al., 2024)), task complexity (e.g., Mobile-Bench (Deng et al., 2024) and GUI Odyssey (Lu et al., 2024)), and data-scaling (e.g., AITW (Rawles et al., 2024) and AndroidControl (Li et al., 2024)).


**BACKGROUND_MENTION** (p. 10) OS-Kairos reports that both benchmarks it employed, Meta-GUI and AITZ, implemented safeguards to protect privacy.

> The two benchmarks employed also implemented safeguards to protect privacy (Zhang et al., 2024b; Sun et al., 2022).

## META-GUI 9 · C57 · [Generalist Virtual Agents: A Survey on Autonomous Agents Across Digital Platforms](https://arxiv.org/pdf/2411.10943)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/dd52478e0bc3d9143b3fccb8ac3ec62a93fdc2d9708dbbdffe81cb9dfbe0104a.json)

- 1. read_context:S2 · Decode the META-GUI action-space table row to see whether it supports a concrete capability claim rather than an unsupported table-only inference. · saved 0 · []
- 2. finish · The visible anchors only describe META-GUI (BLEU response evaluation, static trajectory environment, set inclusion, Numsum definition); no evidence shows the survey actually reusing META-GUI's dataset, code, or model, and the S2 action-space table row could not be decoded. Any evidence of substantive reuse or an explicit positive/negative assessment of META-GUI would change this background-only conclusion; otherwise no material gap remains. · saved 4 · []

**BACKGROUND_MENTION** (p. 13) The survey reports that META-GUI introduces the BLEU score to evaluate the Response Module of an agent, describing the target's evaluation methodology rather than adopting it.

> META-GUI [40] introduces the BLEU Score to evaluate the Response Module of the agent.


**BACKGROUND_MENTION** (p. 8) The survey describes META-GUI's environment as consisting of static observation-action trajectories, characterizing the target's setting.

> The environment in META-GUI [40] consists of static observation-action trajectories.


**BACKGROUND_MENTION** (p. 2) The survey groups META-GUI together with WebShop and VisualWebArena under a 'Set Inclusion' listing, a collective background grouping with no individual praise or use attributed.

> Set Inclusion WebShop [39], META-GUI [40], VisualWebArena [30].


**BACKGROUND_MENTION** (p. 13) The survey notes that other works, including META-GUI, define Numsum as the total number of steps taken by the agent, a shared metric definition it describes but does not itself claim to reuse.

> Other works define Numsum as the total number of steps taken by the agent [40], [34], [12].

## META-GUI 10 · C34 · [Mobile-Env: Building Qualified Evaluation Benchmarks for LLM-GUI Interaction](https://arxiv.org/pdf/2305.08144)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · COAUTHOR · [JSON](relations/c0ce4698e95e5c2b152f967bdd44f6f03519e38ab04f85cc342f10e47c8f0409.json)

- 1. read_context:S3 · Looking for whether the citing paper gives a specific qualification or limitation about META-GUI's step-wise static evaluation, which could support a substantive finding beyond background mention. · saved 0 · []
- 2. finish · Stopping: no material evidence gap remains; the visible citation supports only background characterization of META-GUI as a static GUI benchmark evaluated step-wise. An explicit statement that Mobile-Env reuses META-GUI data/code or reports META-GUI performance would change this conclusion. · saved 2 · []

**BACKGROUND_MENTION** (p. 1) META-GUI [21] is listed among GUI interaction benchmarks that the citing paper groups as static datasets.

> Currently, a large portion of benchmarks for GUI interaction are static datasets [21, 3, 13, 11].


**BACKGROUND_MENTION** (p. 4) META-GUI [21] is grouped with static benchmarks that the citing paper says simply perform step-wise evaluation by comparing predicted actions with the reference action trajectory.

> Most static benchmarks [8, 21, 3, 17, 13, 11] simply perform step-wise evaluation by comparing the predicted actions with the reference action trajectory.

## META-GUI 11 · C75 · [MobiBench: Multi-Branch, Modular Benchmark for Mobile GUI Agents](https://arxiv.org/pdf/2512.12634)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/7f39eaefaaaec5069c2ec66ad1cfc3765018d34abb18b20fbf43e3d26dfa2659.json)

- 1. read_context:S2 · Resolve the table columns and whether the Meta-GUI row yields any explicit, attributable benchmark limitation or comparison rather than relying on the table alone. · saved 0 · []
- 2. read_page:2 · What are the table's column definitions, and does the prose explicitly attribute a benchmark limitation or comparison to Meta-GUI beyond the unlabeled table row? · saved 2 · []
- 3. finish · Stopping: the only supported roles for Meta-GUI in this citing paper are a background example of single-path offline benchmarks (S1) and a source dataset whose annotations were adopted as the default trajectory (S4); both are already saved. S3 repeats the same background characterization of prerecorded single-ground-truth-action datasets and adds no distinct claim. S2 is a bare table row with no visible column headers or prose attribution, so it cannot support a specific limitation or comparison for Meta-GUI. No remaining evidence gap could materially change the report. · saved 0 · []

**DATASET_REUSE** (p. 4) MobiBench reused Meta-GUI as one of its source datasets by sampling tasks and screenshots and adopting Meta-GUI's original annotations as the default trajectory.

> Rather than constructing the dataset from scratch, we sampled tasks and screenshots from existing single-path datasets—LlamaTouch, MobileGPT, Meta-GUI, and AndroidWorld—and adopted their original annotations as the default trajectory.


**BACKGROUND_MENTION** (p. 1) MobiBench characterizes Meta-GUI, together with several other offline benchmarks, as relying on static datasets with a single 'correct' action per step and treating deviations from the prerecorded 'golden path' as failure.

> Offline benchmarks [3, 4, 18, 29, 33, 46, 54] rely on static datasets where each step is paired with a single "correct" action, treating any deviation from this prerecorded "golden path" as failure.

## META-GUI 12 · C32 · [LlamaTouch: A Faithful and Scalable Testbed for Mobile UI Task Automation](https://arxiv.org/pdf/2404.16054)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/cc54c3da64e0b33941710a8ce619432ba0ed5f80ddfd544c44fce985c5efd390.json)

- 1. read_section:2.2 Mobile UI Task Automation Benchmarks · Need detail on how this citing paper describes or uses META-GUI (dataset contents, evaluation protocol, any model retraining) beyond grouped background mentions. · saved 0 · []
- 2. search_document · Does LlamaTouch substantively use or evaluate the META-GUI dataset/model, beyond grouped background mentions? · saved 0 · []
- 3. finish · No material gap remains: META-GUI appears in LlamaTouch only inside grouped background citations about static-dataset evaluation and learning-based agents, with no independent sentence showing dataset reuse, model reuse, method extension, retraining, or a target-specific evaluation; the table row (S3, ✓/✗ marks) and grouped anchor sentences are insufficient for a distinct comparison claim. Evidence that could change this conclusion would be an unexamined LlamaTouch sentence explicitly using the META-GUI dataset/model or reporting a META-GUI-specific result. · saved 3 · []

**BACKGROUND_MENTION** (p. 2) LlamaTouch cites META-GUI [26] only within a grouped citation [18, 25, 26] when arguing that evaluating mobile agents on deterministic smartphone states from static datasets cannot reveal their true capabilities, i.e., META-GUI is used as background for the limitation of dataset-based evaluation rather than as a system LlamaTouch adopts or evaluates.

> Therefore, simply evaluating mobile agents using deterministic smartphone states from datasets cannot uncover their true capabilities [18, 25, 26].


**BACKGROUND_MENTION** (p. 2) LlamaTouch groups META-GUI [26] with prior work [15, 25, 26, 30, 35, 37] that evaluates mobile agents by exact action match on established datasets, characterizing this as the most popular prior evaluation approach rather than reporting use of META-GUI's protocol.

> (2) The most popular approach used in most prior work [15, 25, 26, 30, 35, 37] is exact action match on established datasets, akin to traditional machine learning evaluations.


**BACKGROUND_MENTION** (p. 3) LlamaTouch cites META-GUI [26] jointly with other learning-based agents [18, 25, 26, 37] that learn from previous mobile interaction traces and whose capabilities are described as still confined by their training data, a limitation attributed to the group rather than specifically to META-GUI.

> (2) Learning-based agents [18, 25, 26, 37] utilize deep learning techniques to learn from previous mobile interaction traces, but their capabilities are still confined by their training data.

## META-GUI 13 · C55 · [GUI-Robust: A Comprehensive Dataset for Testing GUI Agent Robustness in Real-World Anomalies](https://arxiv.org/pdf/2506.14477)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/80a8eba43194342b60d531ee8b6957309bbfa9ef7be03039fcdb09cea713353d.json)

- 1. search_document · Find any additional explicit use, comparison, or evaluation of META-GUI beyond the multi-turn-dialog characterization. · saved 0 · []
- 2. read_section:2.2 GUI Benchmarks · Does the GUI Benchmarks section add any explicit use, comparison, or evaluation of META-GUI beyond the visible multi-turn-dialog characterization? · saved 0 · []
- 3. finish · Stop: the citing paper provides only a background characterization of META-GUI; evidence of actual dataset use, comparison, or evaluation would change this conclusion. · saved 1 · []

**BACKGROUND_MENTION** (p. 2) META-GUI is characterized as focusing on multi-turn dialog interactions.

> META-GUI[21] focuses on multi-turn dialog interactions.

## META-GUI 14 · C18 · [Large Language Models Empowered Personalized Web Agents](https://arxiv.org/pdf/2410.17236)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/7fed4be2002359e40a084632bb1b8ad631589cd78b08d65d1c5b1b88e8826b3d.json)

- 1. read_context:S1 · Does the surrounding Related Work text add a concrete use, limitation, or evaluation of META-GUI beyond the dataset introduction? · saved 0 · []
- 2. finish · No material evidence gap remains in the visible anchors: the citing paper treats META-GUI only as related-work background, with no visible dataset reuse, benchmark comparison, or target-specific evaluation; fuller evidence could change this only if unmarked text reports such use or comparison. · saved 2 · []

**BACKGROUND_MENTION** (p. 3) META-GUI introduced a dataset focused on automating actions in mobile apps following conversational user instructions.

> META-GUI [46] introduced a dataset focused on automating actions in mobile apps following conversational user instructions.


**BACKGROUND_MENTION** (p. 2) The citing paper collectively groups META-GUI with studies [7, 29, 46] that explore using LLM interactive capabilities for multi-turn user interactions supporting conversational Web navigation and task execution.

> Notably, in addition to single-turn user instructions, some studies have explored utilizing the powerful interactive capabilities of LLMs to enable multi-turn interactions with users, facilitating conversational Web navigation and task execution [7, 29, 46].

## META-GUI 15 · C50 · [Mobile-Bench-v2: A More Realistic and Comprehensive Benchmark for VLM-based Mobile Agents](https://arxiv.org/pdf/2505.11891)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/43a60b54174f32409d74c2ad13f287ab2c544eb6e90007a4af8a125aeeef421a.json)

- 1. read_context:S1 · What does the surrounding passage say about META-GUI’s role or limitations relative to Mobile-Bench-v2? · saved 0 · []
- 2. finish · Stop: the visible citation supports only a background characterization of META-GUI as providing multi-round dialogue tasks; no explicit use, comparison, or evaluation of META-GUI is present in the available evidence. · saved 1 · []

**BACKGROUND_MENTION** (p. 4) META-GUI is characterized as providing tasks for multi-round dialogues.

> Meta-GUI [48] provides tasks for multi-round dialogues.

## META-GUI 16 · C67 · [Atomic-to-Compositional Generalization for Mobile Agents with A New Benchmark and Scheduling System](https://arxiv.org/pdf/2506.08972)

FINISHED → PARTIAL · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/702a746d0f1aa65ea90f9ddceb0997022a97100caed21d7644bb150536df0a61.json)

- 1. search_document · search_document · saved 0 · []
- 2. read_section:2.2 GUI Agent Evaluation · Does the citing paper explicitly use Meta-GUI data or only mention it as an existing benchmark? Need surrounding evaluation discussion to distinguish use from background. · saved 0 · []
- 3. review · No material gap remains: the visible evidence treats META-GUI only as prior benchmark data for offline evaluation, with no reported experiment using it. An explicit later experiment or dataset-reuse statement would be needed to change that conclusion. · saved 0 · ['source:need_visible_anchor']
- 4. finish · No material gap remains: META-GUI appears only in a grouped related-work list of offline GUI benchmarks, with no reported use, experiment, or target-specific result; evidence of actual dataset reuse or evaluation involving META-GUI could change the conclusion. · saved 1 · ['open_claims']

**BACKGROUND_MENTION** (p. 4) The citing paper jointly identifies Meta-GUI, Android-in-the-Wild, AndroidControl, and Mind2Web as offline-evaluation GUI benchmarks that provide large-scale annotated GUI data split into training and test sets.

> Benchmarks like Android-in-the-Wild [16], AndroidControl [19], Meta-GUI [50] and Mind2Web [51] provide large-scale annotated GUI data split into training and test sets for offline evaluation.

## META-GUI 17 · C15 · [ScreenAgent: A Vision Language Model-driven Computer Control Agent](https://ijcai.org/proceedings/2024/0711.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/68b6a8558a7f3c480db43cd6c557bf7575d973442797852c7c19a59a886420db.json)

- 1. search_document · Does ScreenAgent actually use the META-GUI dataset or model in experiments, or is the citation background-only? · saved 0 · []
- 2. finish · Stopping because the visible citation only identifies META-GUI as a dataset; no evidence of actual dataset, model, code, or benchmark use remains, so further reading is unlikely to change the background-only conclusion. · saved 1 · []

**BACKGROUND_MENTION** (p. 2) META-GUI is described as a dataset for training a multi-modal conversational agent on mobile GUI, indicating background relevance in ScreenAgent's introduction.

> META-GUI [Sun et al., 2022] is a dataset for training a multi-modal conversational agent on mobile GUI.

## META-GUI 18 · C04 · [AutoDroid: LLM-powered Task Automation in Android](https://arxiv.org/pdf/2308.15272)

PARTIAL → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/0f11aee7315a1613657cc02f0eceefebcbc4d721d16679debddae23153162e5a.json)

- 1. read_section:5 BENCHMARK · Does Section 5 provide a direct marked source for the grouped claim that earlier benchmarks including META-GUI lack a reproducible environment? · saved 4 · ['current_actor_required']
- 2. anchor:3 · Does the grouped benchmark-limitation sentence ('previous benchmarks [3,16,35] ... lack a reproducible environment') provide a self-contained joint comparison that can be attributed jointly to META-GUI without over-claiming? · saved 0 · []
- 3. read_context:S1 · Does the surrounding text in Section 6.2 explicitly attribute the comparison with the trained-from-scratch META-GUI model to the current AutoDroid authors, resolving the earlier current_actor_required issue? · saved 0 · ['current_actor_required']
- 4. read_section:6.3 Task Completion Rate · Does Section 6.3 provide an explicit, current-author-attributed comparison of AutoDroid and META-GUI task completion rates, including any numbers or limitations? · saved 0 · []
- 5. finish · No material gap remains for the supported background, baseline-selection, and retraining claims. An explicit author-attributed quantitative comparison between AutoDroid and META-GUI could change the conclusion, but the available overlapping action-accuracy sentence was already declined and the later grouped anchors are only generic background mentions. · saved 0 · []

**BACKGROUND_MENTION** (p. 10) META-GUI is a training-based conversational agent on mobile GUI that is designed to accomplish various tasks.

> META-GUI [35] is a training-based conversational agent on mobile GUI that can accomplish various tasks.


**BASELINE_RETRAINING** (p. 10) The authors train the META-GUI model on the MoTiF dataset.

> META-GUI [35] is a training-based conversational agent on mobile GUI that can accomplish various tasks.


**BENCHMARK_COMPARISON** (p. 10) The authors select META-GUI and an existing LLM-based UI-automation design (LLM-framework) as their main baselines for evaluation.

> We choose META-GUI [35] and an existing LLM-based design for UI task automation [42] (referred to as LLM-framework) as our main baselines.


**BACKGROUND_MENTION** (p. 2) The authors include META-GUI among supervised-learning approaches [3, 16, 35] that require ad-hoc and/or large-scale human demonstrations, which they cite as a scalability limitation.

> However, these methods still suffer from poor scalability, since they either require ad-hoc and/or large-scale human demonstrations of tasks (e.g. programming-by-demonstration approaches [2, 14, 15] and supervised learning approaches [3, 16, 35]) or require defining a clear reward for task completion (e.g. reinforcement learning approaches [10, 19, 39]).

## META-GUI 19 · C08 · [You Only Look at Screens: Multimodal Chain-of-Action Agents](https://aclanthology.org/2024.findings-acl.186.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/636de1a87abed5e444f58d60562fad4a064bcaa2a354b5bfb6801f3aa4b1ef11.json)

- 1. read_context:S2 · Does the surrounding text attribute the fine-grained environment parsing limitation individually to Sun et al. 2022 (META-GUI), or only collectively to Sun et al. 2022 and Yan et al. 2023? · saved 0 · []
- 2. read_section:4.1 Dataset · Did the citing paper actually use META-GUI data or its proposed model/baselines in experiments, and if so under what setting and comparison? · saved 1 · []
- 3. finish · No material evidence gap remains for the citation's role: the additional target-specific grouping only identifies META-GUI collectively with another study as relying on fine-grained environment parsing, and the experiments use AITW rather than META-GUI. · saved 1 · []

**BACKGROUND_MENTION** (p. 1) The citing paper groups Sun et al. 2022 with other studies as having explored fine-tuning techniques to elicit language models' capability to execute actions in interactive environments.

> Recent studies have explored prompt engineering (Richards, 2023; Nakajima, 2023; Reworkd, 2023; Sumers et al., 2023; Liu et al., 2023) and fine-tuning techniques (Rawles et al., 2023; Wen et al., 2023; Sun et al., 2022) to elicit the capability of language models to execute actions in interactive environments.


**BACKGROUND_MENTION** (p. 3) The citing paper groups META-GUI (Sun et al., 2022) with Yan et al. (2023) as multimodal studies that still rely on fine-grained environment parsing to ensure competitive performance.

> Although there are studies that have considered multimodal architecture for processing inputs in different modalities (Sun et al., 2022; Yan et al., 2023), those studies still rely on fine-grained environment parsing to ensure competitive performance.

## META-GUI 20 · C25 · [Large Language Models for Planning: A Comprehensive and Systematic Survey](https://arxiv.org/pdf/2505.19683)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/b7dd1d9e972431745c0152db1448ae53b6387ad7c5feacc7b9799dfd2b80f381.json)

- 1. read_section:4.1 Datasets · Need narrative (not table-only) description of META-GUI's role/attributes and whether authors evaluate on it. · saved 0 · []
- 2. read_context:S2 · Need to determine whether the survey authors actually use or evaluate META-GUI, or only list it as a commonly used dataset. · saved 0 · []
- 3. read_section:4.3 Performance Comparisons · Whether section 4.3 reports any META-GUI-specific benchmark results, evaluations, or comparisons beyond the dataset list. · saved 1 · []
- 4. finish · Stop: the available text supports only a routine background listing of META-GUI among mobile-GUI datasets; its table-only metrics entry is grouped and insufficient for a stronger claim, and no narrative META-GUI evaluation, reuse, or comparison was found. New evidence of direct use, adaptation, or target-specific assessment could change this background-only conclusion. · saved 0 · []

**BACKGROUND_MENTION** (p. 21) The survey lists META-GUI alongside AndroidWorld, PixelHelp, AITW, AndroidControl, Mobile-Env, and A3 as datasets commonly used to support research in this domain.

> as AndroidWorld [199], PIXELHELP [142], META-GUI [230], AITW [200], ANDROIDCONTROL [138], Mobile-Env [320], and A3 [18] are commonly used to support research in this domain.
