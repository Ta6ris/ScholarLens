# V8.7 paired investigation records

## F5-TTS 1 · C479 · [DEFINE: Exemplar-Guided Accent Control for Zero-Shot TTS](https://arxiv.org/pdf/2609.32777)

PARTIAL → PARTIAL · legacy FINISHED · B True → True · A False · UNKNOWN · [JSON](relations/17c4d6084f7f961210f09395ec41e7d1be46b93e0bf01f0bc818daa9b45ec0e5.json)

- 1. read_page:4 · What is the full human listening-test result comparing DEFINE, the cascade, and F5-TTS, and does it add a distinct benchmark outcome involving the target? · saved 0 · ['modification_missing', 'current_actor_required', 'current_actor_required']
- 2. read_context:S3 · Does the text around S3 contain an explicit author-action sentence (e.g., 'we compare') that cleanly attributes the F5-TTS benchmark comparison, or should I rely on a different visible anchor? · saved 0 · []
- 3. read_section:3.1. Backbone and accent injection · Need an explicit author sentence showing how DEFINE modifies or extends the frozen F5-TTS backbone with LoRA, to decide whether a METHOD_EXTENSION claim is supported beyond adoption. · saved 1 · []
- 4. read_context:S4 · Need explicit attribution that the accent-vector shift is DEFINE's own method, not a generic related-work description, before submitting a method-extension fact. · saved 0 · []
- 5. anchor:14 · The listening-test paragraph (anchor 14 with its following outcome sentence) appears to give explicit preference counts of DEFINE over stock F5-TTS; reading it would settle whether a concrete head-to-head comparison outcome involving F5-TTS can be reported, which is the last material gap. · saved 0 · ['current_actor_required']
- 6. redisplay:S23 · Need the exact author sentence in S23–S29 describing freezing or adapting the F5-TTS backbone with LoRA, to decide whether an explicit METHOD_EXTENSION fact beyond adoption is supported. · saved 0 · ['outcome:one_complete_sentence_without_other_citations']
- 7. finish · Stop because the core inheritance and LoRA extension are explicitly supported; the remaining material gap is a complete accepted head-to-head DEFINE-vs-F5-TTS outcome, and the available comparison anchors were already declined for actor/outcome structure rather than a lack of reading. · saved 1 · ['material_gap']

**METHOD_ADOPTION** (p. 1) DEFINE is built on F5-TTS with parameter-efficient LoRA adaptation.

> Built on F5-TTS with parameter-efficient LoRA adaptation, DEFINE maps short accent exemplars into a conditioning space using an exemplar encoder supervised through learned accent prototypes, requiring neither accent labels at inference time nor post-synthesis waveform conversion.


**METHOD_EXTENSION** (p. 1) DEFINE extends F5-TTS by adapting the F5-TTS model with parameter-efficient LoRA.

> Built on F5-TTS with parameter-efficient LoRA adaptation, DEFINE maps short accent exemplars into a conditioning space using an exemplar encoder supervised through learned accent prototypes, requiring neither accent labels at inference time nor post-synthesis waveform conversion.

## F5-TTS 2 · C226 · [Transcript-Free Flow-Matching Text-to-Speech via Speech Feature Conditioning](https://www.isca-archive.org/interspeech_2026/eom26_interspeech.pdf)

FINISHED → FINISHED · legacy PARTIAL · B True → True · A True · UNKNOWN · [JSON](relations/46829245a8702fea2624c38125a3cccbb3c5f8e1f57bc0afc1e81cbacde3ae62.json)

- 1. review · Stop: visible sources establish the central extension, checkpoint reuse, conditioning-space reuse, and two-stage training; no unresolved outcome is needed for these claims. · saved 1 · ['use_original_anchor', 'use_original_anchor', 'use_original_anchor', 'use_original_anchor', 'use_action_missing']
- 2. anchor:26 · Need the original source sentence for RTFree-F5's use of the pretrained F5-TTS v1 Base checkpoint; the current continuation span cannot serve as the primary source. · saved 1 · []
- 3. anchor:30 · Need the original sentence for the F5-TTS inference protocol adopted (Euler ODE, 32 NFE, sway -1, CFG 2.0) to record a distinct protocol-reuse fact. · saved 1 · []
- 4. anchor:22 · Need the original anchor for the cross-utterance training-pair change because S7 is only a continuation span; this decides whether a distinct METHOD_EXTENSION is supported. · saved 1 · []
- 5. finish · Saved facts cover the method extension, model reuse, the attributed F5-TTS text-encoder benefit, and the inference-protocol reuse. No material gap remains: pending P1.1–P1.5 were declined for invalid anchors/actions and should not be repeated; the only unread lead (CFG dropout probabilities, anchor:29) is an ordinary training-configuration detail unlikely to change any material claim about F5-TTS. · saved 0 · []
  - {'P1.1': {'decision': 'withdraw', 'reason': 'The only cited source (S6) is a continuation span, not a standalone primary sentence, and the submission was declined for that reason; no independent source supports a distinct component-reuse claim beyond the already saved extension and model reuse.'}, 'P1.2': {'decision': 'withdraw', 'reason': 'S7 is a continuation span; the original anchor S17 exists but was already used to support the saved METHOD_EXTENSION and repeating it would duplicate that accepted fact.'}, 'P1.3': {'decision': 'withdraw', 'reason': 'The model-reuse claim is already saved from the valid standalone anchor S13; S9 is a continuation span and would be redundant.'}, 'P1.4': {'decision': 'withdraw', 'reason': 'S8 is a continuation span rather than a primary marked sentence, and the claim is closely covered by the saved frame-extension and model-reuse facts.'}, 'P1.5': {'decision': 'withdraw', 'reason': 'S4 lacks an explicit action anchor tying the two-stage training to the cited target and was declined as use_action_missing; no valid replacement anchor is available among submit_ids.'}}

**METHOD_EXTENSION** (p. 1) RTFree-F5 extends F5-TTS by replacing its text-based reference.

> We propose RTFree-F5 (Reference Transcript-Free F5-TTS), which extends F5-TTS [6] by replacing its text-based reference


**POSITIVE_EVALUATION** (p. 1) F5-TTS further improves text-speech alignment by refining the padded character sequence with an additional text encoder.

> F5-TTS further improves text-speech alignment by refining the padded character sequence with an additional text encoder.


**MODEL_REUSE** (p. 3) RTFree-F5 is built upon the pretrained F5-TTS v1 Base checkpoint, i.e., the citing work initializes its system from the target's released model weights rather than training a new model from scratch.

> We build RTFree-F5 upon the pretrained F5-TTS v1 Base checkpoint1.


**PROTOCOL_REUSE** (p. 3) RTFree-F5 follows F5-TTS's default inference settings, using the Euler ODE solver with 32 function evaluations (NFE), a sway sampling coefficient of -1, and CFG strength 2.0.

> Following the default settings from F5-TTS, we use the Euler ODE solver with 32 function evaluations (NFE), a sway sampling coefficient of −1, and a CFG strength of 2.0 [6].

## F5-TTS 3 · C50 · [Cross-Lingual F5-TTS 2: A Simplified Framework for Language-Agnostic Voice Cloning](https://arxiv.org/pdf/2609.15184)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · POSSIBLE_OVERLAP · [JSON](relations/c076b215ec4789335800dfd8e2eb0bbab04dae7abbffb10396af5987e8f45660.json)

- 1. anchor:32 · Need explicit evidence that pretrained F5-TTS is used to synthesize same-speaker prompts for training pairs, not merely as initialization; anchor 32 may support an ACTUAL_USE fact. · saved 0 · ['current_actor_required', 'no_criticism', 'use_original_anchor', 'use_original_anchor']
- 2. review · Remaining gap: no submittable sentence explicitly shows the citing authors adopting F5-TTS as a named baseline or following its inference/evaluation protocol; those supporting passages exist only as navigation anchors (e.g., baseline-adoption and evaluation-setting sentences), so the report stops after the supported prompt-synthesis, initialization, adoption and characterization facts. · saved 2 · ['use_action_missing', 'current_actor_required']
- 3. anchor:5 · Need the explicit sentence comparing Cross-Lingual F5-TTS 2 with F5-TTS so the benchmark comparison can be reported with a direct submit source rather than inferred from table rows. · saved 0 · []
- 4. anchor:13 · Need a direct action sentence establishing the authors' use of pretrained F5-TTS to synthesize training prompts, not just model initialization. · saved 0 · ['current_actor_required']
- 5. read_context:S16 · S16 establishes generation of training prompts with pretrained F5-TTS; the adjacent sentence (S17) may add the transcript-free fine-tuning condition, so checking its context could confirm or qualify the purpose of this use. · saved 0 · ['use_action_missing']
- 6. anchor:35 · Need the exact sentence establishing the authors' use of F5-TTS inference settings, including solver, NFE, CFG, sway coefficient, and vocoder, to report protocol reuse with concrete conditions; otherwise no material gap remains beyond the saved adoption and background facts. · saved 0 · []
- 7. finish · No material gap remains: saved outcomes cover the base-model adoption and the noted difficulty of transcript removal, and the new protocol-reuse fact captures the F5-TTS inference configuration actually used. The only unresolved item is the exact operational step by which the authors' synthetic prompts are produced, which the available marked spans do not establish as a distinct, acceptable use claim. · saved 0 · ['specific_resource_missing']
  - {'P2.0': {'decision': 'withdraw', 'reason': 'The proposed ACTUAL_USE of S13 was rejected twice as lacking an explicit use action; the same evidence cannot be re-proposed, and no distinct anchor establishes the prompt-synthesis use independently.'}, 'P2.1': {'decision': 'withdraw', 'reason': "S3 describes the citing model's own initialization/fine-tuning rather than an extension of F5-TTS, and the MODEL_REUSE/METHOD_EXTENSION readings of it were both declined for actor attribution."}}

**METHOD_ADOPTION** (p. 3) The proposed Cross-Lingual F5-TTS 2 is a transcript-free fine-tuning framework built on pretrained F5-TTS, adopting it as the base system.

> We propose Cross-Lingual F5-TTS 2, a transcript-free finetuning framework built on pretrained F5-TTS.


**BACKGROUND_MENTION** (p. 1) The citing paper notes that removing the audio prompt transcript is more involved for F5-TTS, motivating its replacement by synthetic prompts.

> Removing the transcript is more involved for F5-TTS.

## F5-TTS 4 · C49 · [F5-TTS-RO: Extending F5-TTS to Romanian TTS via Lightweight Input Adaptation](https://arxiv.org/pdf/2512.12297)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/b84ba41fd83c82dc78e38a5dac561fea5345722e832770531c61072f36736d3b.json)

- 1. read_context:S8 · Need the exact speaker-similarity versus WER trade-off when comparing the adapter system with fully fine-tuned F5-TTS. · saved 0 · []
- 2. review · Stopping because the visible anchors cover the target's positive assessment, frozen-model use, code reuse, input-adapter extension, and benchmark trade-offs; a contradictory WER or speaker-similarity result would be the only material change. · saved 3 · ['use_action_missing', 'use_original_anchor', 'use_original_anchor']
- 3. redisplay:S10 · Need the original anchor behind continuation S7 (likely S10) to check whether it gives a self-contained F5-TTS inheritance plus concrete adapter modification; S7 alone was rejected as a continuation. · saved 0 · []
- 4. anchor:9 · Need the full self-contained contribution sentence to determine whether the lightweight adapter is stated as a concrete extension of F5-TTS with voice-cloning capabilities. · saved 0 · []
- 5. anchor:19 · Need a source-backed sentence on whether the authors actually retrained F5-TTS as a baseline and on what training data, to decide whether BASELINE_RETRAINING is materially supported. · saved 0 · ['use_original_anchor', 'use_original_anchor']
- 6. finish · No further material gap remains for the target: use, code reuse, extension and baseline comparison are covered. The available sentences do not state the absolute WER/speaker-similarity scores of the fine-tuned F5-TTS baseline, only that the adapter is stronger on speaker similarity. · saved 0 · ['inheritance_missing', 'training_action_missing']
  - {'P2.2': {'decision': 'withdraw', 'reason': 'The only available sentence (S3) describes keeping F5-TTS frozen while training a separate module, without an explicit use action; no submit_id supplies a self-contained use statement.'}, 'P2.3': {'decision': 'withdraw', 'reason': 'S7 is a continuation span; an equivalent, self-contained extension claim is submitted from the original contribution sentence S18 instead.'}, 'P2.5': {'decision': 'withdraw', 'reason': 'S8 was rejected as a continuation; the same comparison direction (stronger speaker similarity than fully fine-tuned F5-TTS) is already captured in the saved benchmark comparison from S5.'}}

**POSITIVE_EVALUATION** (p. 1) The citing paper assesses F5-TTS as demonstrating strong capabilities in speaker identity cloning.

> Moreover, F5-TTS demonstrates strong capabilities in speaker identity cloning.


**CODE_REUSE** (p. 2) The citing work reuses the ConvNeXt implementation from the F5-TTS repository to model dependencies between character embeddings in its Romanian adapter.

> To model dependencies between character embeddings, we apply a ConvNeXt architecture with 1D convolutions along the temporal dimension (implementation from the F5-TTS repository), producing contextualized embeddings hctx = ConvNeXt(h0) ∈RT×dh.


**BENCHMARK_COMPARISON** (p. 8) In objective evaluation, the citing system achieved a lower WER than MMS-TTS-RON (5.27% vs. 5.77%) and stronger speaker similarity than the fully fine-tuned F5-TTS.

> Objectively, our system achieved a lower WER than MMS-TTS-RON (5.27% vs. 5.77%) and stronger speaker similarity compared to the fully finetuned F5-TTS.

## F5-TTS 5 · C200 · [DiaMoE-TTS: A Unified IPA-Based Dialect TTS Framework with Parameter-Efficient Adaptation and Reward-Driven Optimization](https://www.isca-archive.org/interspeech_2026/chen26z_interspeech.pdf)

FINISHED → FINISHED · legacy FINISHED · B True → True · A False · UNKNOWN · [JSON](relations/4a68aa8e8b927446dfcbe723db23143f0869722e03c4fc52457b8623905e6341.json)

- 1. read_section:4.4.2. Ablation Study · Whether the IPA-versus-pinyin ablation reports a concrete result or condition involving the original F5-TTS pinyin front-end; this could add or qualify a comparison fact. · saved 0 · ['inheritance_missing', 'modification_missing', 'current_actor_required']
- 2. read_section:3.2. Dialect-style MoE in Text Embedding · Need the exact section 3.2 wording describing how the dialect-aware MoE text encoder changes F5-TTS, because the earlier S1 extension proposal was rejected for a missing modification. · saved 1 · ['current_actor_required']
- 3. finish · Stop: no other non-declined submit_id source supports a distinct material claim; an IPA-vs-pinyin ablation result or explicit author-actor wording for initializing from the F5-TTS checkpoint would change the report. · saved 1 · []

**METHOD_ADOPTION** (p. 1) The authors build their unified dialect TTS pipeline on the F5-TTS architecture.

> To address these challenges, we explore a unified dialect TTS pipeline built upon the F5-TTS architecture.


**BACKGROUND_MENTION** (p. 2) The F5-TTS checkpoint is pre-trained on large-scale Mandarin and English data.

> Stage 0: Initialization with F5-TTS checkpoint The training starts from a pre-trained F5-TTS checkpoint, trained on large-scale Mandarin and English data.

## F5-TTS 6 · C437 · [X-Voice: Enabling Everyone to Speak 30 Languages via Zero-Shot Cross-Lingual Voice Cloning](https://arxiv.org/pdf/2605.05611)

PARTIAL → PARTIAL · legacy FINISHED · B True → True · A False · COAUTHOR · [JSON](relations/24f48f0dfe39ea532f327cceeabfcaf617458840835bbb62bd39b1b4f6e08880.json)

- 1. read_context:S3 · The bare F5-TTS checkpoint link may indicate actual checkpoint initialization or reuse; surrounding context is needed before deciding whether X-Voice uses the official F5TTS_v1_Base model. · saved 1 · ['modification_missing', 'current_actor_required']
- 2. read_section:4.3 Intra-lingual Evaluation · Does the intra-lingual evaluation explicitly compare against F5-TTS as a baseline, and what result or qualification is reported beyond the bare table row? · saved 0 · []
- 3. anchor:9 · Does the marked training-configuration sentence explicitly state that X-Voice reuses F5-TTS model configurations, and for which component? · saved 0 · []
- 4. read_context:S1 · S1 states that X-Voice extends F5-TTS, but the prior METHOD_EXTENSION submission was rejected for missing modification evidence; does the surrounding text provide a distinct self-contained sentence specifying the concrete architectural change? · saved 0 · ['need_independent_anchor_or_joint']
- 5. read_page:5 · Does page 5 contain a distinct, self-contained sentence stating X-Voice's inheritance from F5-TTS together with a concrete architectural change, usable as an independent METHOD_EXTENSION source (unlike the already-declined S1)? · saved 0 · []
- 6. read_context:S19 · Does the surrounding text provide an independent, self-contained sentence that X-Voice follows F5-TTS model configurations, or clarify whether that configuration-following applies jointly to X-Voice and Cross-Lingual F5-TTS? · saved 0 · []
- 7. read_section:4.1 Training and Inference Setup · Does Section 4.1 contain a direct marked sentence stating that X-Voices1 initializes its DiT module from the official F5-TTS-v1-Base checkpoint, so the explicit model reuse or retraining can be sourced without relying on context-only S39? · saved 0 · []
- 8. finish · Stop: adoption of F5-TTS is already saved, but no independent source directly states a concrete architectural modification; S1 was declined and checkpoint initialization appears only in context. A new self-contained sentence with current actor and exact modification would change that. · saved 0 · ['material_gap']

**METHOD_ADOPTION** (p. 3) X-Voice is built upon F5-TTS as its base architecture.

> X-Voice is built upon F5-TTS (Chen et al., 2025b), a Flow Matching model using Diffusion Trans-

## F5-TTS 7 · C492 · [Semantic-VAE: Semantic-Alignment Latent Representation for Better Speech Synthesis](https://arxiv.org/pdf/2509.22167)

REJECTED → PARTIAL · legacy PARTIAL · B False → True · A False · POSSIBLE_OVERLAP · [JSON](relations/dfc14face9295871d6929a5d295eeb780e052ca42af508af933f21f80ab45d18.json)

- 1. anchor:7 · Need to verify the exact inference procedure reused from F5-TTS before finishing. · saved 1 · ['specific_resource_missing', 'purpose_missing', 'current_actor_required', 'current_actor_required']
- 2. read_section:4.2. Scaling to a High-Resource TTS Results · What did the 336M F5-TTS Base integrated with Semantic-VAE achieve on the high-resource Emilia benchmarks, and does it outperform the reproduced F5-TTS baseline? · saved 0 · []
- 3. read_section:4.1. Downstream Zero-shot TTS Results · What convergence result and exact baseline comparison does Section 4.1 report for Semantic-VAE versus the mel-based F5-TTS baseline? · saved 0 · ['specific_resource_missing', 'validation_missing']
- 4. read_context:S4 · Does the F5-TTS GitHub eval link at S4 directly show reuse of F5-TTS's official evaluation code, or is it only a reference? That could support CODE_REUSE; otherwise no material gap remains. · saved 2 · []
- 5. search_document · search_document · saved 0 · []
- 6. read_section:3.2. Zero-shot TTS Model Setup · Does Section 3.2 explicitly state how the F5-TTS model is modified to use Semantic-VAE (e.g., replacing the mel-spectrogram input with Semantic-VAE latent features), giving a self-contained inheritance-plus-change sentence for a METHOD_EXTENSION claim? · saved 0 · []
- 7. review · Stop: baseline use, training/inference setup, integrated component test, and convergence comparison are covered. No material gap remains; only an explicit official-code-reuse statement or a self-contained F5-TTS inheritance-plus-modification sentence would change the unsupported code-reuse/extension conclusions. · saved 0 · ['current_actor_required', 'joint_use_only:quote_complete_clause']
- 8. finish · The submission covers baseline use, training and inference adoption, and an explicit integrated Semantic-VAE test on F5-TTS. No material evidence gap remains for the target relationship; official-code reuse is unsupported because the only lead is a repository URL, not a statement of reuse. · saved 0 · ['test_missing', 'open_claims']
  - {'P7.1': {'decision': 'withdraw', 'reason': 'S6 reports a convergence comparison against the mel-based F5-TTS baseline; it does not establish joint benchmark use and its grouped form lacks a complete joint-use clause.'}}

**ACTUAL_USE** (p. 3) The authors use F5-TTS as the baseline for their zero-shot TTS experiments.

> We use the F5-TTS [9] as the baseline and adopt its training setup.


**METHOD_ADOPTION** (p. 3) The authors adopt the training setup of F5-TTS while using F5-TTS as the baseline.

> We use the F5-TTS [9] as the baseline and adopt its training setup.


**ACTUAL_USE** (p. 3) For inference, the authors follow F5-TTS's setup by applying the sway sampling strategy and using the Euler ODE solver.

> For inference, we follow the same setup as F5-TTS, applying the sway sampling strategy and using the Euler ODE solver.

## F5-TTS 8 · C37 · [F5R-TTS: Improving Flow-Matching based Text-to-Speech with Group Relative Policy Optimization](https://arxiv.org/pdf/2504.02407)

PARTIAL → FINISHED · legacy FINISHED · B True → True · A False · UNKNOWN · [JSON](relations/6801db2c5cf384008c9dc23b796428a24abac8026bb037635fceb7a9845839cd.json)

- 1. finish · Finish: the core citation relationships are supported (F5-TTS adopted as backbone, architecture extended only at the output layer, and a joint comparison set up). The only unread gap is the comparative metrics outcome for vanilla F5-TTS versus the proposed model, which could quantify but not change the reuse/extension conclusion. · saved 3 · []

**ACTUAL_USE** (p. 2) F5-TTS is adopted as the backbone for the citing work's modifications, which reformulate the deterministic outputs of a flow-matching model into probabilistic sequences.

> First, we reformulate the deterministic outputs of a flowmatching based model into probabilistic sequences, where F5-TTS [7] is adopted as the backbone for our modifications.


**METHOD_EXTENSION** (p. 5) The citing model architecture was built mainly following the F5-TTS configuration, with modifications applied only to the last output layer.

> Our model architecture was built mainly following the configuration described in the F5-TTS paper, with modifications applied only to the last output layer.


**BENCHMARK_COMPARISON** (p. 5) To demonstrate GRPO's effectiveness, the citing work compared vanilla F5-TTS, output-probabilized F5-TTS, and its proposed method.

> To demonstrate the effectiveness of GRPO in improving TTS models, we compared the performance of vanilla F5-TTS, outputprobabilized F5-TTS, and the proposed method.

## F5-TTS 9 · C298 · [Towards Flow-Matching-based TTS without Classifier-Free Guidance](https://arxiv.org/pdf/2504.20334)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · COAUTHOR · [JSON](relations/c0c75e151712982cc6f8d0641852143e60ee29a8120a0784a94c5c552a4a89c0.json)

- 1. review · Stop because the use, protocol reuse, baseline retraining, and speed/convergence comparisons are covered; no pending component test remains. The only uncaptured detail is a direct submit-source sentence for F5-TTS's Sway Sampling formulation; contrary results under the reused LibriSpeech-PC protocol could change the comparison conclusions. · saved 3 · ['use_original_anchor', 'negated_or_hypothetical', 'training_action_missing', 'use_original_anchor']
- 2. anchor:14 · What is the full, correctly attributed benchmark comparison at anchor:14 showing the proposed method versus F5-TTS on speaker similarity, WER, and MOS? · saved 0 · ['unchanged_rejection']
- 3. read_context:S12 · Does the surrounding context identify the subject of “allows the model to achieve slightly better than F5-TTS…” as the authors’ proposed method, so the speaker-similarity/WER/MOS comparison can be attributed correctly? · saved 0 · []
- 4. anchor:4 · Can the computational-cost comparison tied to F5-TTS be captured as a distinct, correctly attributed benchmark result rather than a duplicate of the 9x speed-up already saved? · saved 0 · []
- 5. anchor:10 · What exact sentence credits F5-TTS's Sway Sampling strategy with significantly improving performance and efficiency, and what submit ID can support that distinct positive-evaluation fact? · saved 0 · ['inheritance_missing', 'negated_or_hypothetical']
- 6. anchor:20 · Does the w=0.5/0.7 result at anchor:20 provide a distinct, correctly attributed comparison with baseline F5-TTS without duplicating the saved 9x speed-up? · saved 1 · []
- 7. anchor:24 · Read anchor:24 to see whether its exact conclusion explicitly supports a distinct ACTUAL_USE fact for F5-TTS as the case-study model and its halved inference cost, without duplicating the saved benchmark comparison. · saved 1 · []
- 8. finish · No material gap remains for the submitted claims; the only unresolved visible lead is the training-convergence wording at anchor:15, which lacks an eligible direct source, so further reading is unlikely to change the report. · saved 0 · ['negated_or_hypothetical', 'open_claims', 'material_gap']
  - {'P1.2': {'decision': 'withdraw', 'reason': 'The only eligible span is a continuation/declined protocol-reuse anchor; no direct submit_id supports the evaluation-setup reuse without repeating a declined claim.'}, 'P1.3': {'decision': 'withdraw', 'reason': 'S1 was declined; distinct ACTUAL_USE is instead supported by S26.'}, 'P1.4': {'decision': 'withdraw', 'reason': 'S2 states baseline selection, not an explicit retraining action; the linked training details do not establish baseline retraining.'}, 'P1.6': {'decision': 'withdraw', 'reason': 'S7 is a continuation/declined comparison and the saved comparison facts already cover distinct eligible outcomes; the convergence wording remains only a visible gap.'}}

**BACKGROUND_MENTION** (p. 2) F5-TTS is described as a flow-matching TTS model with a Diffusion Transformer (DiT) that avoids separate duration, text-encoder, and phoneme-alignment modules by directly populating character sequences and training with a text-guided speech-filling task.

> The F5-TTS [6] model is based on flow matching with Diffusion Transformer (DiT), which effectively avoids complex designs such as duration models, text encoders, and phoneme alignment by directly populating the character sequences and employing a simple textguided speech filling task for training.


**POSITIVE_EVALUATION** (p. 2) The citing authors credit F5-TTS with highly natural, smooth speech synthesis and seamless code-switch in zero-shot generation, calling it a significant improvement over other diffusion-model TTS systems.

> While maintaining a concise text-to-speech generation process, F5-TTS demonstrates highly natural, smooth speech synthesis and seamless code-switch in zero-shot generation tasks, a significant improvement over other diffusion model TTS models.


**BENCHMARK_COMPARISON** (p. 1) The authors report that their method achieves a 9× inference speed-up over baseline F5-TTS while preserving comparable speech quality.

> Experimental results show that our method achieves a 9× inference speed-up compared to the baseline F5-TTS, while preserving comparable speech quality.


**POSITIVE_EVALUATION** (p. 2) The citing authors state that F5-TTS's Sway Sampling strategy significantly improves model performance and efficiency and can be applied to other flow-matching models without retraining.

> In addition, F5-TTS introduces a Sway Sampling strategy for inference, which significantly improves model performance and efficiency, and can be easily applied to other flow-matching-based models without retraining.


**BENCHMARK_COMPARISON** (p. 4) In comparisons with baseline F5-TTS, the proposed approach outperforms it on WER at w=0.5 and improves both WER and SIM-O over baseline F5-TTS at w=0.7.

> We observe that at w = 0.5, the proposed approach outperforms the baseline F5-TTS in terms of WER, and at w = 0.7, it achieves improvements in both WER and SIM-O compared to baseline F5-TTS.

## F5-TTS 10 · C54 · [Accelerating Flow-Matching-Based Text-to-Speech via Empirically Pruned Step Sampling](https://arxiv.org/pdf/2505.19931)

PARTIAL → PARTIAL · legacy PARTIAL · B False → True · A False · POSSIBLE_OVERLAP · [JSON](relations/4e14d6ca88f2124fdb74328299f359084f2bcce4834961a1f1361bbb7da09f3f.json)

- 1. anchor:18 · Need to confirm whether the authors explicitly reuse F5-TTS's inference protocol (Euler solver, CFG strength, sway coefficient, vocoder), which would add a distinct protocol-reuse fact; without that, the current evidence covers architecture, trajectory analysis, speed comparison, and codebase reuse. · saved 1 · ['use_action_missing', 'comparison_object_missing', 'negated_or_hypothetical']
- 2. review · No submit_id independently credits F5-TTS itself with an attributable positive evaluative advantage (the SOTA claim appears only in context S8, not a direct source); an explicit POSITIVE_EVALUATION of the target would require that F5-TTS-attributed sentence to be a usable source. The speedup comparison and protocol reuse are now covered, so no further decisive gap remains. · saved 0 · ['use_original_anchor', 'specific_resource_missing']
- 3. anchor:16 · Need a direct marked sentence confirming the authors actually use F5-TTS Base as their baseline (and whether it was retrained), since the strongest claim so far exists only as an unmarked anchor excerpt. · saved 0 · []
- 4. anchor:14 · Need a direct marked sentence documenting F5-TTS's reported 32-NFE computational cost/limitation; current facts cover baseline use and EPSS speed but not the target's own inference burden. · saved 0 · ['need_independent_anchor_or_joint', 'validation_missing']
- 5. anchor:22 · Need a marked sentence reporting Fast F5-TTS's comparison against the lower-NFE F5-TTS baselines (16 and 7 NFE), including the quality/efficiency tradeoff; this could supply a fresh independent benchmark comparison after the earlier comparison proposals were declined. · saved 0 · ['no_criticism', 'test_missing', 'inheritance_missing']
- 6. anchor:13 · Need the exact marked sentence attributing a performance or efficiency benefit to F5-TTS's introduced sway sampling. · saved 0 · ['current_actor_required']
- 7. anchor:27 · Need the marked sentence explicitly comparing EPSS with the F5-TTS baseline, including the setting and result, to support a new benchmark comparison rather than relying on the declined S15. · saved 0 · []
- 8. finish · No material gap remains for the submitted claims: the F5-TTS technique credit (sway sampling) and the EPSS-vs-F5-TTS NFE comparison are both explicitly anchored. Missing evidence, not negative evidence, concerns a valid independent anchor for S13's baseline use and the declined speed comparisons; no further reading is likely to change these. · saved 1 · ['current_actor_required']
  - {'P2.0': {'decision': 'withdraw', 'reason': 'Declined as use_original_anchor; the verbatim 4x-speedup comparison would need a different anchor and its continuation span is not available in submit_ids, so repeating S6 would re-propose rejected evidence.'}, 'P2.1': {'decision': 'withdraw', 'reason': 'Declined as specific_resource_missing; S11 names settings but does not specify a concrete reusable resource or artifact attributable to F5-TTS, so PROTOCOL_REUSE cannot be supported.'}}

**BACKGROUND_MENTION** (p. 2) F5-TTS is a fully non-autoregressive TTS system based on flow matching with optimal transport (FM-OT) and a diffusion transformer (DiT).

> F5-TTS is a fully NAR TTS system based on FM-OT with diffusion transformer (DiT) [23].


**POSITIVE_EVALUATION** (p. 2) F5-TTS's introduced sway sampling, a non-uniform schedule, is explicitly credited with improving sampling performance and achieving higher efficiency at the same NFE.

> F5-TTS introduced sway sampling, a non-uniform schedule which improves sampling performance, achieving higher efficiency at the same NFE.

## F5-TTS 11 · C387 · [DiTReducio: A Training-Free Acceleration for DiT-Based TTS via Progressive Calibration](https://aclanthology.org/2026.findings-acl.1157.pdf)

PARTIAL → LIMIT_REACHED · legacy LIMIT_REACHED · B False → False · A False · UNKNOWN · [JSON](relations/08beb6fedb41c0ee4efb85e2aae1fb0e279ddddd0e3321c6f3855e828782fe40.json)

- 1. read_page:7 · Page 7 holds the per-model F5-TTS results (e.g., 1.37x speedup at T4 and quality degradation at threshold 0.3) that are missing from the aggregate abstract claim and could establish target-specific limitations. · saved 1 · ['joint_behavior_unresolved', 'specific_resource_missing', 'joint_behavior_unresolved']
- 2. read_context:S5 · S5 anchors how F5-TTS RTF was measured; I need to see the following sentence for any concrete per-model RTF value or exclusion/qualification, since the only saved fact so far is dataset reuse and per-model result sentences (1.37x at T4, quality drop at threshold 0.3) sit in non-submittable page-7 anchors. · saved 0 · []
- 3. review · Stop: the remaining submittable sources give only a joint F5-TTS/MegaTTS 3 aggregate or an unnamed metric suite, so they cannot support a separable F5-TTS outcome or concrete protocol reuse. Direct per-model F5-TTS speed/quality results or the exact borrowed metric names could change that conclusion. · saved 0 · ['current_actor_required']
- 4. read_page:8 · Need a target-specific F5-TTS result or limitation from page 8, especially the ablation showing TS alone causes major SIM-o/WER degradation, because the visible aggregate/joint submittable statements cannot support a separable F5-TTS outcome. · saved 0 · []
- 5. read_context:S3 · Need the sentence after S3 to see whether MOS results separately support F5-TTS or only the joint F5-TTS/MegaTTS 3 evaluation. · saved 0 · ['current_actor_required']
- 6. search_document · Can I find an explicit current-actor sentence that the authors evaluate DiTReducio on F5-TTS, or a separately attributable F5-TTS outcome, rather than only passive/joint statements? · saved 0 · []
- 7. anchor:9 · Need the full text of anchor 9 to confirm an explicit current-actor sentence that DiTReducio is evaluated on F5-TTS, jointly with MegaTTS 3, before recording ACTUAL_USE. · saved 0 · []
- 8. read_section:4.2 Results · The visible set lacks a current-actor, F5-TTS-specific result statement; section 4.2 should expose the marked source sentence(s) for the reported RTF/threshold and quality tradeoff, if available. · saved 0 · []

**DATASET_REUSE** (p. 6) The authors use the LibriSpeech-PC-test-clean subset of 1,127 samples, following F5-TTS's setup.

> Dataset & Task We utilize the LibriSpeech-PC-test-clean subset (Meister et al., 2023) comprising 1,127 samples, following F5-TTS.

## F5-TTS 12 · C338 · [Accelerating Diffusion Transformer-Based Text-to-Speech with Transformer Layer Caching](https://arxiv.org/pdf/2509.08696)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/acf945a773c7b3a7d963b0e526ed9d8000576c74f60f2e8cb9dfb277a4a4ad32.json)

- 1. read_section:4.1 Ablation of Caching Steps · The ablation may provide a concrete cached-versus-uncached comparison outcome; if it does not, the remaining gap is only the exact size/quality tradeoff. · saved 0 · ["beneficiary:Input should be 'target', 'citing' or 'other'", 'current_actor_required', 'negated_or_hypothetical']
- 2. review · No direct submit-source states a quantified cached-versus-skipped comparison (the ablation text S14-S16 reports metrics closely matched and a slight 53%/47% subjective preference for caching, but that context is not an attributable source), so the size/quality tradeoff of the caching on F5-TTS remains evidenced only qualitatively; a submitted result table or matched-NFE metrics from a permitted source would change that conclusion. · saved 1 · ['current_actor_required', 'target_and_exact_advantage']
- 3. anchor:18 · Does the conclusion explicitly establish that this study applies SmoothCache to F5-TTS inference without modifying or retraining the base model, giving a direct ACTUAL_USE source? Read to confirm the exact scope and attribution. · saved 0 · []
- 4. anchor:14 · Remaining gap: which exact F5-TTS artifact the experiments run on (base model version, weights, and inference settings) is not yet sourced from a submitted sentence; anchor:14 appears to state the F5-TTS v1 base model with EMA weights, which would change the level of detail about actual use of the target artifact. · saved 0 · ['negated_or_hypothetical', 'current_actor_required']
- 5. anchor:15 · Gap: whether the citing paper explicitly reproduces F5-TTS's own hyperparameters and solvers (protocol reuse) rather than merely selecting a baseline; anchor:15 appears to state that all hyperparameters and solvers match the original F5-TTS paper for a controlled baseline, which would add a distinct protocol-level finding. · saved 0 · ['outcome:one_complete_sentence_without_other_citations']
- 6. anchor:6 · Which exact sentence states the target's iterative-denoising computational limitation, so it can be recorded as a NEGATIVE_EVALUATION? · saved 0 · ['current_actor_required', 'current_actor_required']
- 7. finish · Evidence covers F5-TTS as the accelerated base model and its iterative-denoising limitation; an independent F5-TTS-only benchmark or evidence of retraining could change the assessment, but neither is required for this citation report. · saved 0 · ['current_actor_required', 'no_criticism']
  - {'P2.1': {'decision': 'withdraw', 'reason': 'The S2 extension proposal was rejected for actor attribution; the distinct S4 sentence supplies the supported extension instead.'}, 'P2.2': {'decision': 'withdraw', 'reason': "S5 evaluates SmoothCache's effect on F5-TTS, not an advantage of F5-TTS itself, so it cannot be a target positive evaluation."}}

**POSITIVE_EVALUATION** (p. 2) The citing paper characterises F5-TTS as offering a streamlined yet effective approach, an explicit positive assessment of the target system used as its base.

> Building upon these, F5-TTS [15] offers a streamlined yet effective approach.

## F5-TTS 13 · C63 · [BED: Boundary and Expansion Driven Framework for Accelerating Speech Generation](https://arxiv.org/pdf/2612.21896)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/848edf07f0f13ac88945a5c94bac50f1cac922bca33fdd7cd22a976f384fbe4f.json)

- 1. review · No material gap remains: the visible sources establish F5-TTS as the experimental base model, its retained backbone and text/reference conditions, and BED's reported F5-TTS performance; further reading would not change these claims. · saved 0 · ['current_actor_required', 'current_actor_required', 'current_actor_required']
- 2. read_section:3.1 Model Interface and BED Conversion · The rejected anchors are agentless passives; I need a sentence that explicitly attributes the retained backbone/conditioning to the citing authors before any ACTUAL_USE or COMPONENT_REUSE claim about F5-TTS can be saved. · saved 0 · []
- 3. read_section:4.1 Experimental Setup · Need an explicitly attributed author-action or result sentence, not an agentless passive, to establish how the BED authors used/evaluated F5-TTS and to capture setup conditions or results. · saved 0 · []
- 4. anchor:11 · Need an explicitly attributed author action showing the BED authors evaluated F5-TTS; anchor:11 may supply that attribution and support ACTUAL_USE or COMPONENT_TEST. · saved 0 · []
- 5. finish · No material gap remains for how the citing work used F5-TTS: explicit first-person evaluation (S22) and an explicitly attributed joint comparison (S1) are captured, and F5-TTS's conditioning is described (S3). The only residual uncertainty is quantitative: the F5-TTS WER/SIM/UTMOS numbers appear solely in an agentless result sentence, so no accepted fact pins those figures to the citing authors. · saved 2 · ['use_action_missing', 'open_claims', 'material_gap']
  - {'P1.0': {'decision': 'withdraw', 'reason': "S2 is an agentless passive about the F5-TTS experiment retaining the original backbone; the citing authors' use of F5-TTS is already established by the first-person sentence S22, so this sentence adds no attributable behavior."}, 'P1.1': {'decision': 'withdraw', 'reason': 'S5 reports the WER/SIM/UTMOS/RTF changes without any first-person or otherwise explicit attribution to the citing authors, the same defect for which it was declined; it cannot be re-proposed on identical evidence.'}, 'P1.2': {'decision': 'withdraw', 'reason': "The S4 comparison claim lacks explicit attribution, but the same comparison is available with unambiguous first-person attribution in S1 ('our approach ... outperforming SplitMeanFlow'), which is submitted instead."}}

**BENCHMARK_COMPARISON** (p. 1) Across experiments on F5-TTS and a DiTAR-style flow-matching model, the authors report that their BED approach achieves high-fidelity synthesis in only three sampling steps, consistently outperforming SplitMeanFlow while substantially reducing the Real-Time Factor.

> Experimental results on F5-TTS and a DiTAR-style Flow Matching model demonstrate that our approach enables high-fidelity synthesis in only three sampling steps, consistently outperforming SplitMeanFlow while substantially reducing the Real-Time Factor (RTF).


**BACKGROUND_MENTION** (p. 5) The citing paper describes F5-TTS's conditioning input c as comprising text and reference-speech conditions.

> For F5-TTS, c includes text and reference-speech conditions; for the DiTAR-style Flow Matching model, c includes the language-model hidden state, previous continuous speech tokens, and other local acoustic context.

## F5-TTS 14 · C490 · [PFluxTTS: Hybrid Flow-Matching TTS with Robust Cross-Lingual Voice Cloning and Inference-Time Model Fusion](https://arxiv.org/pdf/2602.04160)

PARTIAL → PARTIAL · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/e240faf97dec809a67cdf967e24282d5fa16c360e900bed49e4d7df96c3f0ebe.json)

- 1. anchor:2 · Need the full intro sentence in anchor:2 to determine whether the citing paper's 'partially mitigates' assessment of F5-TTS is a distinct qualified positive evaluation worth recording. · saved 1 · ['negated_or_hypothetical', 'current_actor_required', 'current_actor_required']
- 2. anchor:6 · Need to check the footnote/context around the F5-TTS GitHub link (anchor:6) for any explicit statement that the authors ran or retrained F5-TTS with its official implementation, which would support CODE_REUSE/BASELINE_RETRAINING; also left unresolved: F5-TTS's low cross-lingual intelligibility and word skipping (S4/S5) appear only in a joint list/table row, so it cannot be recorded as an individual evaluation of F5-TTS. · saved 0 · ["beneficiary:Input should be 'target', 'citing' or 'other'"]
- 3. read_section:3.1. Experiment setup · Need to determine whether the citing authors actually ran or retrained F5-TTS as a baseline (BASELINE_RETRAINING / CODE_REUSE); the only implementation trace so far is a bare GitHub footnote link (S10), which is insufficient. If no such statement exists in the setup section, no material gap remains beyond the already-captured protocol reuse, the qualified positive assessment, and the collective/citing-actor benchmark rows. · saved 0 · ['advantage_unresolved']
- 4. read_context:S9 · S9's positive remark on F5-TTS ('partially mitigates these issues via ConvNeXtrefined text representations...') ends mid-sentence with a comma, so the advantage phrase is unresolved and prior submissions were rejected for that and for beneficiary. I need the complete sentence plus any following qualifying clause (e.g., a 'but still...' limitation) to decide whether a valid POSITIVE_EVALUATION of the target is supported or whether only a qualified/background mention is warranted; no other distinct source (S1/S4/S5 are collective or table-only; S2 adoption already declined) can change a material claim without this context. · saved 0 · []
- 5. finish · Stopping because no further reading has a concrete expected benefit. The one well-supported behavior (PFluxTTS reusing F5-TTS's random 1–6 s reference-crop plus target-mel masking protocol) is already saved. All other visible F5-TTS-related spans are blocked for evidentiary reasons: S2 (DiT-style decoder + learned filler tokens) was already declined as METHOD_ADOPTION, so it cannot be re-proposed; S9's favourable remark ('partially mitigates these issues via ConvNeXt-refined text representations…') is truncated mid-sentence at a comma and context_to_anchor S18 supplies the identical truncated text, so no complete evaluative phrase or qualifier can be quoted — the read_context:S9 lead is already exhausted; S1 and S4 are comparisons/evaluations whose actor is the citing system (or a joint three-system list) and were declined, and the joint list cannot be assigned to F5-TTS alone; S5 is a bare table row (insufficient alone); S10 is only a GitHub URL footnote, with no statement that the authors ran, retrained or reused F5-TTS's implementation, so CODE_REUSE/BASELINE_RETRAINING is missing evidence rather than evidence of absence. What could change the conclusion: a sentence in the citing paper explicitly stating the authors retrained/ran F5-TTS using its official code (would support CODE_REUSE + BASELINE_RETRAINING), a non-truncated continuation of the intro sentence giving an explicit attributed assessment or limitation of F5-TTS, or a per-model (non-collective) result row for F5-TTS with accompanying text interpretation. · saved 0 · ['material_gap']

**PROTOCOL_REUSE** (p. 2) PFluxTTS follows F5-TTS's training-time voice-cloning prompt protocol by sampling a random 1–6 s crop from the reference audio and masking the same span in the target mel to avoid content leakage.

> During training, we sample a random 1–6 s crop from the reference audio as the acoustic prompt; the same span is masked in the target mel to avoid content leakage, following F5-TTS [7].

## F5-TTS 15 · C303 · [UmbraTTS: Adapting Text-to-Speech to Environmental Contexts with Flow Matching](https://arxiv.org/pdf/2506.09874)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/95c7928af8686524b51aff2a00a76884ad3adf8800c7bb0794c9826ae3711a09.json)

- 1. read_context:S3 · Need the human evaluation outcome after the F5-TTS comparison setup to determine whether a comparative result can be captured. · saved 0 · []
- 2. review · Stop: no material gap remains for the selected claims; S1 gives the modification at the level of an advanced architecture for environmental conditioning rather than component-level detail. · saved 2 · ['modification_missing', 'outcome:copy_immediately_following_sentence']
- 3. finish · Material gap: the 87.89% preference result for UmbraTTS over F5-TTS-plus-background appears only in context S8, not in a direct submit source, so the benchmark-comparison outcome remains unsourced; S4 is collective background praise of flow matching and is not specific to F5-TTS. · saved 1 · ['purpose_missing', 'open_claims', 'material_gap']
  - {'P2.0': {'decision': 'withdraw', 'reason': 'S1 supports explicit framework adoption, not a concrete component-level modification; the extension formulation remains unsupported.'}, 'P2.3': {'decision': 'withdraw', 'reason': 'The preference result is not the sentence immediately after S3 and S8 is context-only, so the benchmark comparison cannot be sourced from submit_ids.'}}

**POSITIVE_EVALUATION** (p. 2) The citing paper reports that F5-TTS demonstrated the effectiveness of flow matching for text-to-speech.

> Following the F5-TTS framework (Chen et al., 2024), which demonstrated the effectiveness of flow matching for textto-speech, we propose an advanced architecture for environmental conditioning.


**ACTUAL_USE** (p. 4) UmbraTTS uses F5-TTS to synthesize speech from text and then mixes the synthesized speech with real background recordings.

> Specifically, we use F5-TTS (Chen et al., 2024) to synthesize speech from text and then mix it with real background recordings.


**METHOD_ADOPTION** (p. 2) UmbraTTS follows the F5-TTS framework as the basis for its proposed architecture for environmental conditioning.

> Following the F5-TTS framework (Chen et al., 2024), which demonstrated the effectiveness of flow matching for textto-speech, we propose an advanced architecture for environmental conditioning.

## F5-TTS 16 · C474 · [DAIEN-TTS: Disentangled Audio Infilling for Environment-Aware Text-to-Speech Synthesis](https://arxiv.org/pdf/2509.14684)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/62e9c3b35da05bdbce957c44cb92abab4ae53cc1311c9bd83a38496e08e5ca4a.json)

- 1. anchor:12 · Does the cited paper report a condition-specific limitation of F5-TTS under environmental speaker prompts that would qualify the comparison? · saved 0 · ['current_actor_required', 'use_action_missing', 'current_actor_required']
- 2. anchor:8 · Still need the baseline-setup sentence detail (what F5-TTS was retrained on and for how long) and whether the clean-prompt comparison with its hedging attribution is a separate documented outcome. · saved 0 · ['current_actor_required', "beneficiary:Input should be 'target', 'citing' or 'other'", 'no_criticism']
- 3. anchor:11 · Need the full sentence around the F5-TTS clean-prompt result to confirm the exact evaluative wording and condition before crediting it as a distinct positive outcome; this could qualify the environmental-prompt comparison. · saved 0 · ['current_actor_required', 'training_action_missing', 'use_action_missing', 'current_actor_required', 'no_criticism']
- 4. anchor:7 · Need the direct source text showing whether the citing authors followed F5-TTS's training strategy, to support protocol reuse rather than only baseline retraining. · saved 0 · ['advantage_unresolved']
- 5. review · Stop: the visible record supports baseline use, training-protocol reuse, a clean-prompt performance result, and the F5-TTS framework basis; further reading is unlikely to change these. A directly accepted active-voice statement that DAIEN-TTS extends F5-TTS remains unavailable because the 'built upon' wording is passive. · saved 3 · ['current_actor_required']
- 6. read_section:2. METHODOLOGY · Need an explicit active-voice method-extension statement showing how DAIEN-TTS modifies F5-TTS; the visible 'built upon' wording is passive and was rejected for missing actor. · saved 0 · []
- 7. anchor:14 · Need the complete sentence for the clean-prompt comparison to determine whether the DAIEN-TTS variants' slight advantage over F5-TTS is explicitly reported and attributable; without it, the existing comparison remains only partial. · saved 0 · []
- 8. finish · Stopping: the covered claims are the baseline use/retraining, the shared F5-TTS training strategy, the SES-module framing, and the clean-prompt benchmark comparison. The remaining gap is that the sharper environmental-prompt superiority statement and F5-TTS's reported sensitivity to background environment are only visible as single sentences that could not be attributed as accepted comparison/limitation facts; only a new passage from the target paper's own evaluation would change that, and no such source is reachable here. · saved 0 · ['negated_or_hypothetical', 'open_claims']
  - {'P5.2': {'decision': 'withdraw', 'reason': 'S13 reports evaluation numbers for the F5-TTS baseline the citing authors themselves retrained and tested; it is neither an attributed endorsement of the target technique nor a distinct performance-validation of the target by these authors, so the evaluation cannot be credited to a identifiable beneficiary.'}}

**ACTUAL_USE** (p. 3) DAIEN-TTS's authors employed F5-TTS as a baseline system and trained it on LibriTTS for 600,000 steps.

> For baseline systems, we employed F5-TTS and trained it on the LibriTTS dataset for 600k steps.


**PROTOCOL_REUSE** (p. 3) The citing authors trained both the SES module and the TTS module for 600k steps with a batch size of 102,800 audio frames on 24 V100 32G GPUs, following F5-TTS's training strategy.

> Both the SES module and the TTS module were trained for 600k steps with a batch size of 102,800 audio frames on 24 NVIDIA V100 32G GPUs, following the same training strategy as F5-TTS.


**BACKGROUND_MENTION** (p. 1) DAIEN-TTS is built upon the flow-matching-based F5-TTS framework and adds a pretrained speech-environment separation (SES) module to extract clean speech and environment mel-spectrograms.

> Built upon the flowmatching-based F5-TTS framework [4], DAIEN-TTS incorporates a pretrained speech–environment separation (SES) module to extract clean speech and environment mel-spectrograms from environmental speech.

## F5-TTS 17 · C493 · [EmoSteer-TTS: Fine-Grained and Training-Free Emotion-Controllable Text-to-Speech via Activation Steering](https://arxiv.org/pdf/2508.03543)

REJECTED → REJECTED · legacy REJECTED · B False → False · A False · UNKNOWN · [JSON](relations/1ccba6f725ce873eb5288aec49c73ffe3b3ccc2b4ee1cb1598e731f0eb035c8f.json)

- 1. read_context:S3 · S3 is truncated at 'the high-'; need the complete F5-TTS-specific E-SIM result to decide whether a separate performance fact is warranted. · saved 0 · ['current_actor_required', 'current_actor_required', 'current_actor_required', 'joint_behavior_unresolved']
- 2. read_page:6 · Need the explicit author action and any result for F5-TTS in the datasets/models section; current visible S2/S4/S5 do not yet establish an unambiguous actor-action-object claim. · saved 0 · []
- 3. read_context:S4 · Need the sentences adjacent to 'Integrated with F5-TTS' to identify the actor and whether the WER 2.79 is an author-run EmoSteer+F5-TTS result rather than an inherited F5-TTS claim. · saved 0 · []
- 4. read_page:20 · Need the explicit main-experiment sentence showing the authors jointly steer F5-TTS, E2-TTS, and CosyVoice2, to establish current-author actual use rather than inferring it from the abstract or combined-system label. · saved 0 · []
- 5. anchor:4 · Need the full verbatim sentence for the grouped model-use claim to confirm the authors actually enhance and evaluate F5-TTS with their method, rather than only listing it as compatible. · saved 0 · []
- 6. anchor:3 · Need the exact marked source for the F5-TTS sadness-steering component test at anchor:3 to decide whether to record that outcome separately. · saved 0 · ['joint_behavior_unresolved']
- 7. anchor:8 · Need anchor:8 to confirm whether the steering-dynamics analyses were run on F5-TTS alone (a single-model use statement) rather than only in a three-model list. · saved 0 · ['current_actor_required']
- 8. finish · No material gap remains for the visible claims: F5-TTS is explicitly used for steering analyses, and a layer-specific sadness-steering test is reported. Additional evidence would be needed only to establish broader emotion-control outcomes on F5-TTS. · saved 0 · ['current_actor_required', 'current_actor_required']
## F5-TTS 18 · C487 · [PoDAR: Power-Decoupled Audio Representation for Generative Modeling](https://arxiv.org/pdf/2605.10084)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/348be5772b2178e5ad3f4c6ef179604fe93749b0dc5c391bc9b602bda8442586.json)

- 1. read_page:10 · Does page 10 explicitly state that the F5-TTS generator was retrained from its official open-source implementation, adding distinct BASELINE_RETRAINING/CODE_REUSE evidence? · saved 2 · ['inheritance_missing', 'current_actor_required', 'current_actor_required']
- 2. anchor:8 · Does the full sentence explicitly state that the F5-TTS generator was re-trained from the open-source F5-TTS implementation, with wording sufficient for BASELINE_RETRAINING and CODE_REUSE? · saved 0 · []
- 3. read_section:5.2 GENERATOR RESULTS · Read the generator-results section for an explicit F5-TTS-baseline comparison or reported result tied to the F5-TTS generator; this is the remaining material performance/comparison gap. · saved 0 · []
- 4. review · No material evidence gap remains for the citation relationship: actual use, recipe adoption, protocol reuse, baseline retraining and code reuse are covered. Further reading would add only performance detail, not change those claims. · saved 0 · ['inheritance_missing', 'need_independent_anchor_or_joint', 'need_independent_anchor_or_joint']
- 5. finish · Saved evidence already covers F5-TTS use as the TTS generator (adapted to continuous autoencoder latents) and reuse of its evaluation protocol (WER, SIM-o). Remaining gap: an independent (non-grouped) sentence stating that the F5-TTS generator baseline was re-trained from the open-source F5-TTS implementation following its published recipe, which CODE_REUSE and BASELINE_RETRAINING require; the only support is the collective conclusion sentence S18 (rejected as grouped) plus a license-table row, and the S1 recipe/projection sentence was already declined twice for missing inheritance, so no further reading is likely to change these claims. · saved 0 · ['open_claims', 'material_gap']
  - {'P4.0': {'decision': 'withdraw', 'reason': "S1's 'follow the published F5-TTS v1 Base recipe and modify the input/output projections' was declined twice for inheritance_missing and no independent self-contained sentence establishing architectural inheritance is available."}, 'P4.1': {'decision': 'withdraw', 'reason': "Only grouped collective sentence S18 supports re-training; no independent anchor names the F5-TTS generator's own retraining."}, 'P4.2': {'decision': 'withdraw', 'reason': 'Direct use of the F5-TTS code is only implied by the grouped S18 and a table row; both are insufficient for CODE_REUSE.'}}

**ACTUAL_USE** (p. 5) The authors use F5-TTS as the text-to-speech generator, adapted to operate on continuous autoencoder latents.

> We use F5-TTS (Chen et al., 2025) as the text-to-speech generator, adapted to operate on the continuous autoencoder latents introduced in Section 4.1.


**PROTOCOL_REUSE** (p. 6) PoDAR evaluates generated speech with the same protocol as F5-TTS, which includes WER and speaker similarity (SIM-o).

> We evaluate generated speech following the same protocol mentioned in F5-TTS (Chen et al., 2025), which includes WER and speaker similarity (SIM-o).

## F5-TTS 19 · C172 · [Chaboom at ImageCLEF 2026 Deepfake Task: Multimodal Deepfake Detection and Generation](https://ceur-ws.org/Vol-4283/paper267.pdf)

PARTIAL → PARTIAL · legacy PARTIAL · B True → True · A False · UNKNOWN · [JSON](relations/87f49c3daf83288df23dd1f18d1cde45e57c5bde3edbc6d3ca8043650c4c34b4.json)

- 1. read_context:S2 · Need the qualifying result and experimental condition surrounding the 99.8% detector accuracy on F5-TTS samples before deciding whether it supports a material component-test/performance claim. · saved 0 · []
- 2. review · No material gap remains for the core citation: the authors explicitly select and use F5-TTS for audio generation. The visible 99.8% result concerns their surrogate detector, not an F5-TTS quality score. Evidence that could change the conclusion would be an explicit F5-TTS-specific quality metric or stated limitation. · saved 1 · ['use_action_missing', 'test_missing']
- 3. anchor:3 · Need an explicit use-action sentence for F5-TTS (S4 was declined as use_action_missing); opening anchor:3, which states the authors employ F5-TTS for audio generation, to obtain a submit_id-backed source. · saved 0 · []
- 4. finish · No material gap remains: explicit selection, direct use, and architecture are covered. The 99.8% detector result on F5-TTS samples assesses their surrogate detector, not F5-TTS itself, so it would not change the target report. · saved 2 · ['current_actor_required']
  - {'P2.0': {'decision': 'withdraw', 'reason': 'S4 is a grouped pipeline description without a direct F5-TTS use verb; direct use is separately supported by S14.'}, 'P2.2': {'decision': 'withdraw', 'reason': "The 99.8% accuracy sentence reports the surrogate detector's performance on F5-TTS samples, not a test of an F5-TTS component or its TTS quality."}}

**POSITIVE_EVALUATION** (p. 7) The authors selected F5-TTS for final implementation, citing its superior zero-shot voice cloning with single reference samples, open-source availability, and efficient inference.

> However, it requires longer reference audio (typically 6–10 seconds) and higher computational resources, making it less suitable for our single-reference constraint. • F5-TTS [11]: Selected for final implementation due to superior zero-shot voice cloning with single reference samples, open-source availability (MIT license for code, CC-BY-NC-4.0 for model), and efficient inference.


**ACTUAL_USE** (p. 7) The authors employed F5-TTS, a flow-matching-based TTS model with zero-shot voice cloning capabilities, for audio generation.

> We employ F5-TTS [11], a flow-matching-based text-to-speech model with zero-shot voice cloning capabilities, for audio generation.


**BACKGROUND_MENTION** (p. 7) F5-TTS combines flow matching with Diffusion Transformers (DiT).

> F5-TTS (Fairytaler that Fakes Fluent and Faithful Speech) combines flow matching with Diffusion Transformers (DiT).

## F5-TTS 20 · C53 · [Cross-Lingual F5-TTS: Towards Language-Agnostic Voice Cloning and Speech Synthesis](https://arxiv.org/pdf/2509.14579)

FINISHED → PARTIAL · legacy PARTIAL · B False → False · A False · POSSIBLE_OVERLAP · [JSON](relations/e1bd9a034789a2ab096a4125bad3423ae4ebf2902ded5bdaf60f68449e40f594.json)

- 1. anchor:8 · The visible sources cover method inheritance, inference/evaluation protocol reuse, and target architecture, but no direct performance comparison involving F5-TTS is in submit_ids; anchor:8 may provide the explicit comparable-performance result and is the remaining material gap. · saved 0 · ['inheritance_missing', 'specific_resource_missing', 'specific_resource_missing', 'use_original_anchor', 'conflicting:check_subject_F5-TTS-Base']
- 2. anchor:13 · Need the concrete modification applied to the F5-TTS framework (word-boundary conditioning) as an explicit method extension, so read anchor:13. · saved 1 · []
- 3. anchor:23 · A distinct material gap remains: whether the transcript-free Cross-Lingual F5-TTS explicitly loses subtle speaker-transfer quality versus the original F5-TTS; anchor:23 appears to state that comparative limitation. · saved 0 · ['inheritance_missing']
- 4. anchor:22 · Need the full conclusion sentence explicitly stating whether the original F5-TTS baseline cannot handle cross-lingual voice cloning from unseen-language speakers, to support a distinct target limitation beyond the already saved parity comparison. · saved 0 · ['no_criticism']
- 5. review · Stop: no material evidence gap remains after capturing the explicit baseline limitation; further reading is unlikely to change the saved benchmark-parity comparison or this negative capability finding. · saved 0 · ['no_criticism']
- 6. read_context:S3 · Check whether the model setup explicitly states that F5-TTS-Base was actually retrained, initialized, or fine-tuned, which would distinguish real use from baseline selection. · saved 0 · []
- 7. finish · No material evidence gap remains for the target-use and comparison claims; a direct quantitative accent/emotion transfer test or a direct cross-lingual baseline run would be needed to overturn the reported qualitative comparison. · saved 1 · ['inheritance_missing', 'conflicting:check_subject_F5-TTS-Base', 'specific_resource_missing']
  - {'P5.0': {'decision': 'withdraw', 'reason': 'S15 states that the F5-TTS baseline cannot handle cross-lingual cloning from unseen-language speakers, but this is a capability limitation rather than the negative quality evaluation P5.0 proposed; the earlier no-criticism rejection stands.'}}

**BENCHMARK_COMPARISON** (p. 1) Cross-Lingual F5-TTS reports comparable performance to F5-TTS on LibriSpeech-PC test-clean and Seed-TTS-eval (parity with the target baseline) while extending the model to cross-lingual scenarios.

> Our approach achieves comparable performance to F5-TTS on LibriSpeech-PC test-clean and Seed-TTS-eval, while successfully extending its capabilities to cross-lingual scenarios with promising results. 1


**BENCHMARK_COMPARISON** (p. 4) Cross-Lingual F5-TTS reports a tradeoff: its transcript-free approach transfers subtle speaker characteristics such as accents and emotions less well than the original F5-TTS.

> Although our transcript-free approach enables cross-lingual voice cloning, it shows reduced capability in transferring subtle speaker characteristics such as accents and emotions compared to the original F5-TTS.

## META-GUI 1 · C83 · [Agent-Initiated Interaction in Phone UI Automation](https://arxiv.org/pdf/2503.19537)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/c987a37c38b594b40ebe4c544419a8afc59a1bbbb2ae7825b3ed3ec631972fae.json)

- 1. review · Visible anchors support only a background mention of META-GUI's model/dataset and a limitation that its data covers a limited set of apps and lacks diversity. The conclusion would change if the citing paper actually used or evaluated META-GUI directly (e.g., DATASET_REUSE or POSITIVE_EVALUATION), but no such evidence is visible, so further reading is unlikely to alter the report. · saved 3 · ['no_criticism']
- 2. finish · No material evidence gap remains in the visible anchors: the citing paper treats META-GUI as related work and explicitly notes its limited app/interaction diversity; direct use or benchmarking of META-GUI by the citing paper is not evidenced. · saved 0 · ['unchanged_rejection', 'open_claims']

**BACKGROUND_MENTION** (p. 3) Sun et al. [16] introduced a model and dataset for phone UI automation tasks involving multi-turn conversations.

> Sun et al. [16] introduced a model and dataset for phone UI automation tasks involving multi-turn conversations.


**BACKGROUND_MENTION** (p. 2) Many tasks necessitate interaction with the user for purposes such as gathering additional information, confirming sensitive actions or clarifying ambiguous instructions.

> In fact, many tasks necessitate interaction with the user for purposes such as gathering additional information, confirming sensitive actions or clarifying ambiguous instructions [16, 17, 20].


**BACKGROUND_MENTION** (p. 2) UI-based task automation simulates human-UI interactions, offering greater generality and adaptability but facing challenges in generalizing to complex tasks across diverse apps.

> In contrast, UI-based task automation simulates human-UI interactions, offering greater generality and adaptability but facing challenges in generalizing to complex tasks across diverse apps [16, 20, 25].

## META-GUI 2 · C20 · [GUI-World: A Video Benchmark and Dataset for Multimodal GUI-oriented Understanding](https://proceedings.iclr.cc/paper_files/paper/2025/file/3926df1a00c9abf056df7bcf253d026a-Paper-Conference.pdf)

PARTIAL → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/ef79d8fdd114f1904a43fc821f2e15b355f2f106a7df2825ae139eeb6d7ca562.json)

- 1. finish · No material gap remains for the visible anchors: MetaGUI is cited as one of several datasets whose images are reused as high-quality GUI content, and as a member of a background list of mobile GUI work. The dataset table row (1,125 episodes, Mobile Navigation) does not by itself support an evaluation or benchmark claim, and no linked result or explicit comparison for MetaGUI is reported in the visible text. · saved 2 · []

**DATASET_REUSE** (p. 24) In constructing its fine-tune dataset, GUI-World selects images from MetaGUI, together with its own GUI-WORLD and OmniAct, as high-quality GUI content.

> These images are selected from our GUI-WORLD, MetaGUI (Sun et al., 2022), and OmniAct (Kapoor et al., 2024) for high-quality GUI content.


**BACKGROUND_MENTION** (p. 10) GUI-World's related work states that research has extensively covered mobile GUI environments, citing MetaGUI among the mobile GUI works.

> Building upon the foundational work of Rico (Deka et al., 2017), the first mobile GUI video dataset, and AitW (Rawles et al., 2023), which features 715k episodes of sequential images, research has extensively covered mobile (Sun et al., 2022; Li et al., 2020a; Zhang et al., 2023) and web GUI environments (L`u et al., 2024; Zhou et al., 2023; Yao et al., 2022; Koh et al., 2024; Liu et al., 2024b).

## META-GUI 3 · C06 · [Large Language Model-Brained GUI Agents: A Survey](https://arxiv.org/pdf/2411.18279)

PARTIAL → FINISHED · legacy PARTIAL · B False → True · A False · UNKNOWN · [JSON](relations/ddb739ef78f7e052e853da3b1bf8c1aee79f618d2c325d8a276b3ecd2fb737e1.json)

- 1. read_context:S3 · Need to check whether CoCo-Agent's mention of AITW and META-GUI reflects actual dataset use, benchmark evaluation, or only a grouped example list. · saved 2 · []
- 2. review · Anchors and linked context are covered, and no unread source points to a META-GUI-specific result. The only remaining gap would be an independent evaluation of META-GUI's own action-prediction/response model; without such a result in the survey, further reading is unlikely to change the conclusion. · saved 0 · ['joint_behavior_unresolved']
- 3. finish · No material gap remains for the claims supported by this survey: META-GUI's dataset role and value are covered. Further evidence that could change the conclusion would be an explicit META-GUI-specific benchmark/model result or an unambiguous separately attributed dataset-use claim; neither is present in the visible material. · saved 0 · []
  - {'P2.0': {'decision': 'withdraw', 'reason': 'S3 mentions META-GUI only within a grouped example list of benchmarks used by CoCo-Agent, and the surrounding context does not confirm a separate META-GUI data-use action.'}}

**BACKGROUND_MENTION** (p. 46) META-GUI provides a dataset for mobile task-oriented dialogue systems that enables direct interaction with mobile GUIs and bypasses the need for API-based controls.

> In addition, META-GUI [357] provides a unique dataset for mobile task-oriented dialogue systems by enabling direct interaction with mobile GUIs, bypassing the need for API-based controls.


**POSITIVE_EVALUATION** (p. 46) The survey says META-GUI's support for complex interactions and multi-turn dialogue scenarios makes it valuable for building robust conversational agents.

> In addition, META-GUI [357] provides a unique dataset for mobile task-oriented dialogue systems by enabling direct interaction with mobile GUIs, bypassing the need for API-based controls. This approach allows agents to interact across various mobile applications using multi-turn dialogues and GUI traces, broadening their capabilities in real-world applications without custom API dependencies. The dataset’s support for complex interactions and multi-turn dialogue scenarios makes it valuable for building robust conversational agents.

## META-GUI 4 · C96 · [Can Current Task-oriented Dialogue Models Automate Real-world Scenarios in the Wild?](https://arxiv.org/pdf/2212.10504)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/c1299ef62e4a9dba49468b86d953dde8e758b1f4b6bc7dbc881169412e7cfdf2.json)

- 1. read_context:S1 · read_context:S1 · saved 0 · []
- 2. read_context:S2 · The S2 sentence ends mid-clause ('obtaining elements-level image features from') — this could establish the target's multimodal/visual method contribution; need the complete sentence. · saved 0 · []
- 3. read_page:8 · S2 is truncated after 'element-level image features from'; page 8 may complete the sentence and identify the visual feature source, which could change the method characterization. · saved 2 · []
- 4. finish · No material evidence gap remains: the survey's only treatment of META-GUI/Sun et al. (2022) is as closely related prior WebTOD work (saved as two background mentions, including the joint introduction with Nakano et al. 2021 and Adept 2022); no use, reuse, evaluation, or comparison involving the target is attributed, so there is no further anchor to read that could change the report. Minor residual: the S2 sentence on visual features is truncated after 'element-level image features from' and its surrounding context (already read) does not supply the missing source, so no additional supported claim can be extracted. · saved 0 · []

**BACKGROUND_MENTION** (p. 7) The survey describes Sun et al. (2022) as deeply related work to WebTOD.

> Sun et al. (2022) conduct a deeply related work of WebTOD.


**BACKGROUND_MENTION** (p. 5) The WebTOD section introduces Sun et al. (2022) among prior studies, jointly with Nakano et al. (2021) and Adept (2022).

> This section introduces the concept of WebTOD along with challenges and previous studies (Nakano et al., 2021; Sun et al., 2022; Adept, 2022).

## META-GUI 5 · C23 · [A Survey on (M)LLM-Based GUI Agents](https://arxiv.org/pdf/2504.13865)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/77413ea4367bd58b312626d671c9abb4b085ac07c0908ba8e62dc6ae29c7d8e8.json)

- 1. finish · No material gap remains for the visible descriptive claims; an explicit linked performance result or limitation for META-GUI would be needed to change the assessment. · saved 3 · []

**BACKGROUND_MENTION** (p. 19) META-GUI provides task execution trajectories and associated dialogue data on the Android platform.

> META-GUI [181] provides task execution trajectories and associated dialogue data on the Android platform.


**BACKGROUND_MENTION** (p. 6) The survey describes META-GUI as using Faster R-CNN to extract image features from UI pages and BERT to extract text features, then merging different modal features for training.

> Another early work is META-GUI [90], which uses Faster R-CNN [91] to extract image features from UI pages and BERT [92] to extract text features, merging different modal features for training.


**BACKGROUND_MENTION** (p. 19) The survey cites META-GUI, jointly with another work, as an example of the widely adopted Step-wise Action Match evaluation approach, which compares the agent's generated action sequence with ground truth to assess task completion.

> Step-wise Action Match, a widely adopted evaluation approach [49, 181], compares the action sequence generated by the agent with ground-truth to assess task completion.

## META-GUI 6 · C21 · [CoCo-Agent: A Comprehensive Cognitive MLLM Agent for Smartphone GUI Automation](https://aclanthology.org/2024.findings-acl.539.pdf)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/c618ccd6faf0cab3be45565cb16b372fee6e5fc1a9d27ab837898b6150c29bbe.json)

- 1. read_context:S4 · The metric and meaning behind the reported 88.27% META-GUI figure are unclear; reading its context could establish whether it is a performance result or a limitation. · saved 0 · []
- 2. read_page:5 · Need direct sources for META-GUI baseline and metric setup on page 5; current submit IDs lack the baseline-following and F1/BLEU sentences. · saved 0 · []
- 3. anchor:7 · Need the exact META-GUI baseline and metric setup: anchor:7 may show whether CoCo-Agent explicitly follows Sun et al.'s baseline protocol, adding a distinct protocol-reuse finding. · saved 2 · ['use_original_anchor', 'use_original_anchor']
- 4. review · Stopping because coverage of META-GUI reuse (original splits), its SMCalFlow/AMT origin, and CoCo-Agent's reported META-GUI performance numbers is adequate; the only residual gap is that the exact metric definition behind the 88.27% META-GUI figure and the 12% action-accuracy improvement is not stated in the visible submit sentences (context read of S4 yielded no clearer anchor), so these are reported-author figures rather than independently verified measurements. · saved 0 · ['validation_missing', 'negated_or_hypothetical']
- 5. finish · Stopping because the remaining META-GUI performance figures lack a directly usable anchor defining their metric or comparison basis; the baseline sentences also cite Sun et al. (2022b) rather than the target reference Sun et al. (2022a), so target-specific protocol reuse cannot be safely inferred. · saved 0 · ['use_original_anchor', 'open_claims', 'material_gap']
  - {'P4.0': {'decision': 'withdraw', 'reason': 'S1 reports an observed 12% action-accuracy improvement on META-GUI but provides no independent validation or comparison baseline, so PERFORMANCE_VALIDATION is unsupported.'}, 'P4.1': {'decision': 'withdraw', 'reason': 'S4 is a fragment from the Limitations section and was already rejected as negated/hypothetical; it cannot support a standalone performance validation.'}}

**DATASET_REUSE** (p. 12) CoCo-Agent evaluates on META-GUI and follows the dataset's original splits.

> For META-GUI, we follow the original dataset splits.


**BACKGROUND_MENTION** (p. 9) META-GUI is based on the SMCalFlow task-oriented dialogue dataset and was crowdsourced on Amazon Mechanical Turk.

> The META-GUI is based on a taskoriented dialogue dataset, SMCalFlow (Andreas et al., 2020), crowdsourced on Amazon Mechanical Turk with qualification requirements.

## META-GUI 7 · C59 · [AFRAgent : An Adaptive Feature Renormalization Based High Resolution Aware GUI agent](https://arxiv.org/pdf/2512.00846)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/427af7e021f36338c07025841d4f8495d478a211c6ba708ebdbefceaa17ed8db.json)

- 1. read_context:S2 · Does the text following S2 report a concrete Meta-GUI performance result for AFRAgent versus m-BASH, or another qualification that changes the comparison? · saved 1 · ['joint_use_only:quote_complete_clause']
- 2. read_section:5. Results · Does the Results section explicitly report AFRAgent's Meta-GUI comparison with m-BASH, including a concrete outcome or qualification that is not available from the table alone? · saved 0 · []
- 3. read_page:6 · Need the continuous Results text to confirm whether the 2.56% and 3.34% improvements are explicitly on Meta-GUI before proposing a performance-validation fact. · saved 0 · ['need_independent_anchor_or_joint', 'conflicting:check_subject_m-BASH']
- 4. review · Stop: visible anchors and result context are covered. Remaining gaps: S3's shared experimental settings with META-GUI and CoCo-Agent cannot be attributed to META-GUI alone without an independent submit anchor, and no prose result beyond the S4 table states AFRAgent's META-GUI margin over m-BASH. A sentence separating the S3 settings or narrating that margin would change the conclusion. · saved 0 · ['source:unexpected_field', 'source:unexpected_field', 'joint_use_only:quote_complete_clause']
- 5. finish · No further material evidence is visible for a distinct supported claim: the remaining table lacks prose for a performance margin, and S3 cannot be attributed to META-GUI alone. A sentence explicitly reporting AFRAgent's META-GUI result versus m-BASH would change the performance conclusion. · saved 0 · ['joint_use_only:quote_complete_clause', "beneficiary:Input should be 'target', 'citing' or 'other'", 'joint_use_only:quote_complete_clause', 'open_claims', 'material_gap']

**BACKGROUND_MENTION** (p. 5) META-GUI contains 1k episodes with 18k steps across 11 applications in 6 domains, including weather, calendar, and search.

> Datasets Meta-GUI [40] consists of 1k episodes with 18k steps across 11 applications in 6 domains, including weather, calendar, and search.

## META-GUI 8 · C58 · [OS-Kairos: Adaptive Interaction for MLLM-Powered GUI Agents](https://arxiv.org/pdf/2503.16465)

PARTIAL → PARTIAL · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/fd326df8f1e68357e7e6010a3f69e0328716a0a7120b06d94afacc7b3cb226ad.json)

- 1. review · All four visible anchors are covered: Meta-GUI's method description, the citing authors' scalability limitation, its reuse as an evaluation benchmark jointly with AITZ, and the shared privacy safeguard. Further reading would mainly yield OS-Kairos's own benchmark scores, which do not change claims about Meta-GUI; a direct positive evaluation of Meta-GUI alone or evidence contradicting the limitation would change the conclusion. · saved 2 · ['no_criticism', 'joint_behavior_unresolved']
- 2. finish · All four visible anchors are now covered: Meta-GUI's task-oriented-dialogue approach (S1), joint evaluation reuse with AITZ (S2), its role as an effectiveness-diagnostic trajectory dataset (S3), and shared privacy safeguards (S4). No positive evaluation of Meta-GUI itself and no direct performance assessment appear in submit_ids; the scalability criticism exists only in the context-only continuation S5, which cannot serve as a primary source, so no further reading would change the report. · saved 1 · ['joint_behavior_unresolved', 'open_claims']
  - {'P1.0': {'decision': 'withdraw', 'reason': "S1 contains no evaluative criticism; the criticism ('manually identifying complex steps... severely limiting scalability') occurs only in context span S5, which is not a submit_id and cannot be used as a primary source, and no test/outcome binding applies here."}}

**BACKGROUND_MENTION** (p. 10) The citing paper reports that the two benchmarks employed, including Meta-GUI, implemented safeguards to protect privacy.

> The two benchmarks employed also implemented safeguards to protect privacy (Zhang et al., 2024b; Sun et al., 2022).


**BACKGROUND_MENTION** (p. 3) Meta-GUI is cited alongside PixelHelp and AndroidWorld as an example of a trajectory dataset that can identify challenges of action prediction in terms of effectiveness.

> Besides, large-scale, diverse, and high-quality trajectory datasets can identify challenges of action prediction in terms of effectiveness (e.g., PixelHelp (Li et al., 2020), Meta-GUI (Sun et al., 2022), and AndroidWorld (Rawles et al., 2024)), task complexity (e.g., Mobile-Bench (Deng et al., 2024) and GUI Odyssey (Lu et al., 2024)), and data-scaling (e.g., AITW (Rawles et al., 2024) and AndroidControl (Li et al., 2024)).


**BACKGROUND_MENTION** (p. 3) The citing paper describes Meta-GUI, proposed by Sun et al. (2022), as leveraging precise guidance through task-oriented dialogue.

> Sun et al. (2022) proposed Meta-GUI that leverages precise guidance through task-oriented dialogue.

## META-GUI 9 · C57 · [Generalist Virtual Agents: A Survey on Autonomous Agents Across Digital Platforms](https://arxiv.org/pdf/2411.10943)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/02435a9f682d820b84d3fa600909ef697c9606792018edf4891fd3af5ac2f382.json)

- 1. read_context:S2 · Need interpret the action-space comparison table row for META-GUI before deciding whether it supports a benchmark-comparison fact. · saved 0 · []
- 2. read_context:S1 · Section 'B. Detail Evaluation' may contain explicit metric comparisons; reading around S1 checks whether META-GUI's BLEU evaluation is compared against other benchmarks, a distinct fact not yet captured. · saved 4 · []
- 3. finish · All visible anchors are covered; the unused action-space row S2 is a bare checkmark table without interpretable headers and cannot support a standalone claim. New prose explicitly stating META-GUI's action-space capabilities or an evaluation outcome would change the conclusion. · saved 0 · []

**BACKGROUND_MENTION** (p. 13) The citing survey states that META-GUI introduces the BLEU Score to evaluate the Response Module of the agent.

> META-GUI [40] introduces the BLEU Score to evaluate the Response Module of the agent.


**BACKGROUND_MENTION** (p. 8) The citing survey characterizes META-GUI's environment as consisting of static observation-action trajectories.

> The environment in META-GUI [40] consists of static observation-action trajectories.


**BACKGROUND_MENTION** (p. 2) The survey groups META-GUI with WebShop and VisualWebArena under the 'Set Inclusion' category.

> Set Inclusion WebShop [39], META-GUI [40], VisualWebArena [30].


**BACKGROUND_MENTION** (p. 13) The survey jointly attributes to META-GUI (with [34] and [12]) the definition of Numsum as the total number of steps taken by the agent.

> Other works define Numsum as the total number of steps taken by the agent [40], [34], [12].

## META-GUI 10 · C34 · [Mobile-Env: Building Qualified Evaluation Benchmarks for LLM-GUI Interaction](https://arxiv.org/pdf/2305.08144)

FINISHED → PARTIAL · legacy FINISHED · B False → False · A False · COAUTHOR · [JSON](relations/c3da017a22e727ba8e4cc7bf88fbcc741f8cb61f6c7b28fa11c8ba8bf2a8c2be.json)

- 1. read_table:S4 · Need the table row context to determine whether META-GUI's properties are explicitly characterized beyond the bare dataset label. · saved 0 · []
- 2. read_section:Dataset · Need surrounding Dataset text/table context to determine whether META-GUI is explicitly characterized beyond being cited as a static benchmark. · saved 0 · []
- 3. finish · Stop: the visible anchors support only grouped background characterizations of META-GUI; the marked table row lacks headers, so column-wise properties cannot be verified. Explicit text stating META-GUI's interactive capability, actual use, or evaluation outcome could change this limited conclusion. · saved 3 · ['material_gap']

**BACKGROUND_MENTION** (p. 1) META-GUI is one of the cited examples in the paper's claim that a large portion of GUI-interaction benchmarks are static datasets.

> Currently, a large portion of benchmarks for GUI interaction are static datasets [21, 3, 13, 11].


**BACKGROUND_MENTION** (p. 4) META-GUI is cited in the paper's claim that supporting intermediate instructions is crucial for evaluating conversational GUI agents.

> Moreover, supporting intermediate instructions is crucial for evaluating conversational GUI agents [21, 11], enabling agents and users to communicate about task details and progress.


**BACKGROUND_MENTION** (p. 4) META-GUI is one of the cited examples for the paper's claim that most static benchmarks simply perform step-wise evaluation by comparing predicted actions with reference action trajectories.

> Most static benchmarks [8, 21, 3, 17, 13, 11] simply perform step-wise evaluation by comparing the predicted actions with the reference action trajectory.

## META-GUI 11 · C75 · [MobiBench: Multi-Branch, Modular Benchmark for Mobile GUI Agents](https://arxiv.org/pdf/2512.12634)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/a4711ec694331ecea2b7ad0b2765dc30bb57db391291ea7e88b2a5807562d998.json)

- 1. read_page:2 · The Meta-GUI row in the page-2 table is not interpretable without its column headers; reading page 2 could establish a concrete capability comparison between Meta-GUI and MobiBench. · saved 2 · []
- 2. finish · Stop: all four marked anchors are covered. MobiBench explicitly reuses Meta-GUI tasks/screenshots and annotations, and otherwise cites it only as an example of static single-golden-path offline benchmarking. No material gap remains; a specific Meta-GUI evaluation result or model/protocol adoption in a later section would add a distinct fact, but no such anchor is visible. · saved 1 · []

**DATASET_REUSE** (p. 4) MobiBench sampled tasks and screenshots from LlamaTouch, MobileGPT, Meta-GUI, and AndroidWorld and adopted their original annotations as default trajectories.

> Rather than constructing the dataset from scratch, we sampled tasks and screenshots from existing single-path datasets—LlamaTouch, MobileGPT, Meta-GUI, and AndroidWorld—and adopted their original annotations as the default trajectory.


**BACKGROUND_MENTION** (p. 3) MobiBench groups META-GUI with offline benchmarks [3, 8, 29, 33, 36] that use static datasets of prerecorded screenshot sequences, each paired with a single groundtruth action.

> Offline benchmarks [3, 8, 29, 33, 36] use static datasets of prerecorded screenshot sequences, each paired with a single groundtruth action.


**BACKGROUND_MENTION** (p. 1) MobiBench characterizes offline benchmarks including Meta-GUI [33] as relying on static datasets where each step is paired with a single 'correct' action and any deviation from the prerecorded 'golden path' is treated as failure.

> Offline benchmarks [3, 4, 18, 29, 33, 46, 54] rely on static datasets where each step is paired with a single "correct" action, treating any deviation from this prerecorded "golden path" as failure.

## META-GUI 12 · C32 · [LlamaTouch: A Faithful and Scalable Testbed for Mobile UI Task Automation](https://arxiv.org/pdf/2404.16054)

FINISHED → FINISHED · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/868fce4935d987d43db8a1ddd40c861d15525f72074ce5ba712fee66cc8754fa.json)

- 1. read_section:2.2 Mobile UI Task Automation Benchmarks · Does the benchmarks section describe META-GUI's specific features or comparison with LlamaTouch (beyond the unlabeled table row), which could support a concrete dataset/comparison fact? · saved 0 · []
- 2. anchor:7 · Read the context around anchor:7 (page 9, step-wise action match list) to see whether the citing paper states a concrete limitation or comparison about the evaluation protocol META-GUI uses; that could change the citation-role report. · saved 0 · []
- 3. review · No material gap remains: the visible sources support only collective background/limitation citations, with no META-GUI-specific reuse, measured outcome, or positive evaluation. A sentence explicitly attributing a concrete adoption, reuse, or result to META-GUI would change the report. · saved 2 · ['no_criticism']
- 4. finish · No material gap remains: the visible evidence supports only collective background mentions, with no META-GUI-specific use, measured outcome, or direct assessment. A sentence explicitly using or evaluating META-GUI would change the conclusion. · saved 1 · []
  - {'P3.1': {'decision': 'withdraw', 'reason': 'The sentence criticizes dataset-based evaluation generally but does not directly criticize META-GUI; the prior submission was rejected for lacking criticism, and no stronger attribution is present.'}}

**BACKGROUND_MENTION** (p. 9) The citing paper reports that step-wise action match is widely utilized for evaluating mobile agents on well-established datasets, citing the group [25, 26, 30, 37] in which META-GUI is [26].

> • Step-wise action match is widely-utilized in evaluating mobile agents on well-established datasets [25, 26, 30, 37].


**BACKGROUND_MENTION** (p. 3) The citing paper characterizes learning-based agents in the cited group [18, 25, 26, 37], including META-GUI [26], as utilizing deep learning from previous mobile interaction traces but remaining confined by their training data.

> (2) Learning-based agents [18, 25, 26, 37] utilize deep learning techniques to learn from previous mobile interaction traces, but their capabilities are still confined by their training data.


**BACKGROUND_MENTION** (p. 3) The citing paper groups META-GUI with prior deep learning controllers tailored for specific applications, alongside LLM and multi-modality LLM controllers, as widely used mobile-agent controllers.

> Widely-used controllers include deep learning models tailored for specific applications [18, 25, 26, 37], LLMs (e.g., GPT-4, Llama) [16, 29, 30], and multi-modality LLMs (e.g., GPT-4V) [15, 35, 36].

## META-GUI 13 · C55 · [GUI-Robust: A Comprehensive Dataset for Testing GUI Agent Robustness in Real-World Anomalies](https://arxiv.org/pdf/2506.14477)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/bbb4c8dda03ccb20f7b4759088aa7cdc0b5a889ff2433bf5a126a54a05d06927.json)

- 1. search_document · Searching for any additional META-GUI usage, comparison, or evaluation beyond the related-work benchmark mention. · saved 1 · ['current_actor_required']
- 2. read_section:2.2 GUI Benchmarks · Does section 2.2 contain an attributed comparison or stated limitation of META-GUI (e.g., static vs. anomalous GUI) beyond the already-saved dialog-focus mention? · saved 0 · []
- 3. finish · No material evidence gap remains visible: the citing paper only characterizes META-GUI as dialog-focused in related work. Direct evidence that it uses, evaluates, or compares against META-GUI would change this conclusion. · saved 0 · []

**BACKGROUND_MENTION** (p. 2) META-GUI is described as focusing on multi-turn dialog interactions, identifying it as a dialog-oriented GUI benchmark in the related-work discussion.

> META-GUI[21] focuses on multi-turn dialog interactions.

## META-GUI 14 · C18 · [Large Language Models Empowered Personalized Web Agents](https://arxiv.org/pdf/2410.17236)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/f3ca7e87efe3098bf212ae319dfd07b1a3da20952c388bf1e118288242effd4c.json)

- 1. read_table:S3 · Need to identify what the page-2 table cell says about META-GUI and whether it supports a benchmark characterization beyond the related-work background mention. · saved 0 · []
- 2. finish · No material gap remains: the citing paper only background-mentions META-GUI's dataset and multi-turn setting, with no reported use, comparison, or evaluation; different evidence would require a passage reporting adoption or results. · saved 2 · []

**BACKGROUND_MENTION** (p. 3) META-GUI is cited as introducing a dataset focused on automating actions in mobile apps following conversational user instructions.

> META-GUI [46] introduced a dataset focused on automating actions in mobile apps following conversational user instructions.


**BACKGROUND_MENTION** (p. 2) The citing paper jointly lists META-GUI with two other studies as exploring multi-turn interaction with users to facilitate conversational navigation and task execution.

> Notably, in addition to single-turn user instructions, some studies have explored utilizing the powerful interactive capabilities of LLMs to enable multi-turn interactions with users, facilitating conversational Web navigation and task execution [7, 29, 46].

## META-GUI 15 · C50 · [Mobile-Bench-v2: A More Realistic and Comprehensive Benchmark for VLM-based Mobile Agents](https://arxiv.org/pdf/2505.11891)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/7057045878d25f001bba5214540502d46973b9991594c1b36c3cc4910938093c.json)

- 1. read_context:S1 · Need to determine whether the citing paper actually uses META-GUI tasks or only cites it as related benchmark work. · saved 0 · []
- 2. finish · Only a related-work characterization is supported; no explicit use, comparison, or evaluation of META-GUI by the citing paper is visible, so further evidence would need a methods or dataset section that directly names META-GUI. · saved 1 · []

**BACKGROUND_MENTION** (p. 4) META-GUI is cited as providing tasks for multi-round dialogues in an overview of mobile-agent benchmarks.

> Meta-GUI [48] provides tasks for multi-round dialogues.

## META-GUI 16 · C67 · [Atomic-to-Compositional Generalization for Mobile Agents with A New Benchmark and Scheduling System](https://arxiv.org/pdf/2506.08972)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/5d8fc5caabcfaae8b2a9a5b87cc74f7e1706971c238c89821ae56f8f4eb5e204.json)

- 1. read_context:S1 · Check the grouped benchmark sentence for an adjacent qualification or comparison about Meta-GUI that could support a distinct factual claim rather than only the collective background mention. · saved 0 · []
- 2. search_document · search_document · saved 0 · ['facts:list_required']
- 3. finish · No material evidence gap remains: the sole marked mention places Meta-GUI in a grouped list of offline action-prediction benchmarks. Evidence that the citing authors directly used or evaluated on Meta-GUI would materially change that conclusion. · saved 1 · []

**BACKGROUND_MENTION** (p. 4) Meta-GUI is included among the benchmarks described as providing large-scale annotated GUI data split into training and test sets for offline evaluation.

> Benchmarks like Android-in-the-Wild [16], AndroidControl [19], Meta-GUI [50] and Mind2Web [51] provide large-scale annotated GUI data split into training and test sets for offline evaluation.

## META-GUI 17 · C15 · [ScreenAgent: A Vision Language Model-driven Computer Control Agent](https://ijcai.org/proceedings/2024/0711.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/3df5f5d7a34a7692f9b65f9d7ec13091baf7fe6ed5c992be6268ad874ed93a2a.json)

- 1. read_context:S1 · Need surrounding introduction context to determine whether ScreenAgent only cites META-GUI as related work or actually uses/evaluates it, which would change background mention to dataset reuse or benchmark comparison. · saved 0 · []
- 2. finish · No visible evidence indicates that ScreenAgent uses, evaluates, or extends META-GUI; it appears only as related-work background. Evidence of dataset reuse or benchmark comparison would change this background-only conclusion. · saved 1 · []

**BACKGROUND_MENTION** (p. 2) The citing paper's related work describes META-GUI as a dataset for training a multi-modal conversational agent on mobile GUI.

> META-GUI [Sun et al., 2022] is a dataset for training a multi-modal conversational agent on mobile GUI.

## META-GUI 18 · C04 · [AutoDroid: LLM-powered Task Automation in Android](https://arxiv.org/pdf/2308.15272)

PARTIAL → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/30e64ef1f987eb45e987c89d36f7c5bc072677236eb4231e8dc4cc95b0d17ec8.json)

- 1. read_context:S4 · Need to check whether the META-GUI baseline setup used its official implementation, which could add CODE_REUSE; grouped negative statements cannot be individually attributed. · saved 1 · ['need_independent_anchor_or_joint', 'current_actor_required']
- 2. read_context:S3 · Does the surrounding text show that the comparison between LLM-based methods and META-GUI is the citing authors' own experimental result with a clear current actor, rather than an unattributed general observation? · saved 0 · []
- 3. anchor:3 · Need the exact marked sentence and attribution for the claim that prior benchmarks, including META-GUI, lack a reproducible environment; this is a distinct limitation/comparison not covered by the saved baseline-retraining fact. · saved 0 · []
- 4. read_section:6.2 Action Accuracy · Need an independently marked sentence reporting the action-accuracy comparison between AutoDroid and META-GUI with a clear actor and outcome, because the S3 observation was declined for lacking a current actor. · saved 0 · ['current_actor_required']
- 5. anchor:2 · Need the exact marked sentence for anchor:2 to see whether META-GUI is described as a GUI-manipulating agent in a citation-anchored background statement that could support a joint BACKGROUND_MENTION. · saved 0 · ['facts:list_required']
- 6. finish · No material gap remains: the only independently supported relation is that AutoDroid retrains META-GUI as a baseline on the MoTiF dataset (already saved), while the remaining anchors (S4 baseline selection, S3/S1 model-size observation without a current-study actor, and the collective passes S22/S5/S30) cannot support any separately attributable use, extension, or evaluation of META-GUI; further reading of pages 13 or the experiment sections is unlikely to change this conclusion. · saved 0 · []

**BASELINE_RETRAINING** (p. 10) The authors train META-GUI, a training-based conversational agent on mobile GUI, on the MoTiF dataset.

> META-GUI [35] is a training-based conversational agent on mobile GUI that can accomplish various tasks.

## META-GUI 19 · C08 · [You Only Look at Screens: Multimodal Chain-of-Action Agents](https://aclanthology.org/2024.findings-acl.186.pdf)

FINISHED → PARTIAL · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/699a2a7e96b4f3ffb55b8f78edc016172b588c88e958018adf44ec23e268cfe3.json)

- 1. finish · The visible citations only place META-GUI in grouped related-work lists; it remains unresolved whether the citing paper used the META-GUI dataset, code, or benchmark, and no independent assessment of META-GUI is visible. · saved 2 · ['material_gap']

**BACKGROUND_MENTION** (p. 1) The citing paper groups Sun et al. (2022) with studies that explored fine-tuning techniques to elicit language models' capability to execute actions in interactive environments.

> Recent studies have explored prompt engineering (Richards, 2023; Nakajima, 2023; Reworkd, 2023; Sumers et al., 2023; Liu et al., 2023) and fine-tuning techniques (Rawles et al., 2023; Wen et al., 2023; Sun et al., 2022) to elicit the capability of language models to execute actions in interactive environments.


**BACKGROUND_MENTION** (p. 3) The citing paper groups Sun et al. (2022) with studies that considered multimodal architectures for processing inputs in different modalities, while noting that those studies still rely on fine-grained environment parsing to ensure competitive performance.

> Although there are studies that have considered multimodal architecture for processing inputs in different modalities (Sun et al., 2022; Yan et al., 2023), those studies still rely on fine-grained environment parsing to ensure competitive performance.

## META-GUI 20 · C25 · [Large Language Models for Planning: A Comprehensive and Systematic Survey](https://arxiv.org/pdf/2505.19683)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/af1aff943ecd7f2d119dcdb12a570f966008db76488fbac0961b472f6b35cd33.json)

- 1. read_section:4.1 Datasets · Does the datasets section describe META-GUI specifically (modality, task, metrics) beyond the grouped list, which would support a distinct background or benchmark claim? · saved 1 · []
- 2. read_section:4.3 Performance Comparisons · Does the survey's performance-comparison section report META-GUI results, baselines, metrics, or limitations that are distinct from the already-saved grouped dataset mention? · saved 0 · []
- 3. finish · No material gap remains: the survey only lists META-GUI within a grouped set of mobile-agent datasets (already saved) and its table row gives metrics without prose description; there is no evidence of specific use, comparison, or evaluation of META-GUI that could change the report. · saved 0 · []

**BACKGROUND_MENTION** (p. 21) META-GUI is grouped among the datasets commonly used to support research in the mobile/agent planning domain, alongside AndroidWorld, PIXELHELP, AITW, ANDROIDCONTROL, Mobile-Env and A3.

> as AndroidWorld [199], PIXELHELP [142], META-GUI [230], AITW [200], ANDROIDCONTROL [138], Mobile-Env [320], and A3 [18] are commonly used to support research in this domain.
