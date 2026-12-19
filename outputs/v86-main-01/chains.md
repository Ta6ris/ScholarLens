# 单轮调查轨迹

## StateNet · 1 · C143 · Domain Transfer in Dialogue Systems without Turn-Level Supervision

FINISHED · B True · INDEPENDENT

Proposed model is based on StateNet; pretraining adapts it without parameter sharing.

- 1. read_context:S4 · The visible evidence does not show whether adopting Ren et al. (2018) as the supervised baseline involved retraining or only baseline selection; its immediate context could resolve that. · ['specific_resource_missing', 'negated_or_hypothetical']
- 2. read_section:5 Results · Need the explicit experimental comparison against the Ren et al. (2018) supervised baseline, including any setting, metric, or limitation that would determine whether the comparison is positive, negative, or mixed. · []
- 3. anchor:6 · Need the complete anchor:6 sentence to state that Ren et al. (2018) proposed sharing parameters across slot-value estimators; that is the remaining distinct method-level evidence beyond the saved adoption fact. · []
- 4. finish · Saved evidence covers the model inheritance/adoption (S1) and the fixed pretrained-embedding practice (S5), and this turn adds the collective background claim that Ren et al. share parameters across slot-value estimators. The remaining visible anchors add nothing material: S2's protocol-reuse and S3's extension claims were already declined (no specific resource; negated formulation), and S4 only names Ren et al. as the supervised baseline with no immediate retraining sentence to bind as an outcome, so no baseline-retraining or comparative-performance fact can be supported. The results section (S17-S22) reports only the citing paper's own policy-gradient gains over zero-shot baselines, never an attributed assessment of Ren et al., so no target-specific positive evaluation or benchmark comparison exists in the available evidence. · []

METHOD_ADOPTION · p.2 · The citing paper's proposed model is based on StateNet (Ren et al., 2018) and adopts its separate encoders for the user utterance and previous-turn system acts.

> Our proposed model is based on StateNet (Ren et al., 2018), which uses separate encoders for the two basic inputs that define a turn: the user utterance and the system acts in the previous turn.

BACKGROUND_MENTION · p.5 · Ren et al. (2018) is grouped among recent dialogue state tracking methods that use fixed pretrained embeddings and do not update them during training.

> ogue state tracking, we use fixed pretrained embeddings and do not update them during the training (Mrkˇsi ́c et al., 2017a; Ren et al., 2018; Zhong et al., 2018).

BACKGROUND_MENTION · p.7 · Ren et al. (2018) is listed collectively among recent approaches that propose sharing parameters across estimators for slot-value pairs, characterizing the target work's parameter-sharing method design.

> Recent approaches have proposed sharing parameters across estimators for the slot-value pairs (Zhong et al., 2018; Ren et al., 2018; Ramadan et al., 2018; Nouri and Hosseini-

## StateNet · 2 · C13 · Neural Approaches to Conversational AI

FINISHED · B True · INDEPENDENT

Verified Gao calls StateNet more scalable with domain size; specific strength.

- 1. finish · No material gap remains: S1 explicitly gives the target-specific scalability assessment, and no linked experimental result, first-party adoption, or qualification is available in the visible evidence. · []

POSITIVE_EVALUATION · p.43 · The survey characterizes Ren et al.'s StateNet tracker as more scalable with domain size, specifically the number of slots and number of slot values.

> the StateNet tracker of Ren et al. (2018b) that is more scalable with the domain size (number of slots and number of slot values).

## StateNet · 3 · C33 · Scalable and Accurate Dialogue State Tracking via Hierarchical Sequence Generation

PARTIAL · B False · COAUTHOR

Credits StateNet with state-of-the-art performance, parameter independence, and dynamic slot support.

- 1. review · Can a marked source state an explicit first-party benchmark comparison against StateNet? The results table (S4) lists StateNet PSI at 88.9% but as a table it cannot support a comparison fact, and the inference-cost limitation in S5 is context-only without a marked source. A marked sentence explicitly comparing COMER's gains against StateNet would change the benchmark-comparison conclusion; otherwise no further marked evidence remains. · ['advantage_unresolved']
- 2. finish · No marked sentence states a first-party experimental comparison against StateNet (S4 is a results table only, S2 a complexity list), and the inference-cost limitation appears only in context text S5, not in a submittable anchor; thus the residual gap is a marked limitation/comparison passage that the visible sources do not provide, and the earlier 'state-of-the-art performance' advantage remains unsupported without a concrete metric. · ["beneficiary:Input should be 'target', 'citing' or 'other'", 'unresolved_at_close']

BACKGROUND_MENTION · p.6 · The authors exclude the name slot from their experiments because it rarely occurs in the dataset, following prior literature including Ren et al. (2018) and Liu and Perez (2017).

> Since the name slot rarely occurs in the dataset, it is not included in our experiments, following previous literature (Ren et al., 2018; Liu and Perez, 2017).

## StateNet · 4 · C138 · Scalable Neural Dialogue State Tracking

PARTIAL · B False · INDEPENDENT

Calls StateNet current state-of-the-art DST and notes extendability to new candidates.

- 1. read_section:5.3. Experimented Models · Need to determine whether the citing authors actually used or retrained StateNet/StateNet PSI as a baseline, and with what result, before deciding the report. · []
- 2. read_section:6.1. DST Performance · Need the explicit DST comparison result, if any, involving StateNet PSI [8] in the results/discussion section; specifically whether the authors retrained StateNet PSI or took the reported 88.9 number from prior work, and any statement of comparison outcome. · ['no_criticism']
- 3. review · Stop: visible evidence covers the target's architecture and one explicit state-of-the-art assessment, but no marked sentence separately reports a StateNet PSI numerical comparison; the collective Table 1 reference cannot be turned into a target-specific result. A sentence explicitly comparing StateNet PSI with G-SAT on joint goal/request performance would be needed to change that conclusion. · ['advantage_unresolved']
- 4. finish · Stop after capturing the target-specific limitation; no marked sentence separately reports a StateNet PSI numerical comparison. A sentence explicitly comparing StateNet PSI with G-SAT on joint goal/request performance, or an unambiguous target-specific positive assessment, would change the remaining conclusion. · ['no_criticism', 'unresolved_at_close']

BACKGROUND_MENTION · p.3 · The citing authors describe StateNet, proposed by [8], as using an LSTM network to create a vector representation of the user utterance, which is then compared against the vector representation of slot-value candidates.

> StateNet, proposed by [8], uses a LSTM network to create a vector representation of the user utterance, which is then compared against the vector representation of the slot-value candidates.

BACKGROUND_MENTION · p.2 · The citing authors group works [7, 9, 8], including the target, as using RNNs to obtain very high DST performance while being quite limited in model efficiency.

> Recent works [7, 9, 8] use RNNs to obtain very high performance for DST, but nevertheless are quite limited as far as the efficiency of the models are concerned.

BACKGROUND_MENTION · p.5 · The citing authors jointly describe GLAD, GCE, and StateNet PSI as based on recurrent neural networks and using pre-trained embeddings.

> GLAD [9], GCE [10] and StateNet PSI [8] are based on recurrent neural networks and use pre-trained embeddings.

## StateNet · 5 · C29 · A Sequence-to-Sequence Approach to Dialogue State Tracking

FINISHED · B False · UNKNOWN

Summarizes StateNet’s value independence, slot parameter sharing, and pretrained word vectors; baseline.

- 1. read_section:4.5 Experimental Results · What comparative results, if any, does the citing paper report for StateNet on WOZ2.0 and DSTC2? · []
- 2. finish · No material evidence gap remains: the visible anchors cover StateNet’s described characteristics and its role as a named WOZ2.0/DSTC2 baseline. The remaining grouped anchors are redundant: S2 is a generic related-work list, and S3 duplicates S4. Additional table values would not change the established comparison relationship; no visible passage specifically attributes a separate measured outcome or technique adoption to StateNet. · []

BACKGROUND_MENTION · p.3 · The citing paper describes StateNet (Ren et al., 2018) as independent of the number of values, sharing parameters across slots, and using pre-trained word vectors.

> StateNet (Ren et al., 2018) Independent of number of values, shares parameters across slots and uses pre-trained word vectors.

BENCHMARK_COMPARISON · p.6 · The citing paper compares its approach against StateNet and other named methods, including COMER, BERT-DST, GLAD, Belief Tracking, and Neural Belief Tracker, on WOZ2.0 and DSTC2.

> uding those using a hierarchical seq2seq model and BERT: COMER (Ren et al., 2019), BERT-DST (Chao and Lane, 2019), StateNet (Ren et al., 2018), GLAD (Zhong et al., 2018), Belief Tracking (Ramadan et al., 2018), and Neural Belief Tracker (Mrkˇsi ́c et al., 2017).

## StateNet · 6 · C140 · A Robust Data-Driven Approach for Dialogue State Tracking of Unseen Slot Values

FINISHED · B False · INDEPENDENT

Describes StateNet and notes extendability to new slot-value candidates with embeddings.

- 1. read_section:5.4 Results · Need a declarative sentence in Section 5.4 reporting the table result for StateNet PSI versus 'Our approach'; the table alone is insufficient to support a benchmark-comparison fact. · []
- 2. finish · S2 is only a collective class-level state-of-the-art description, not an individual endorsement of StateNet. The material remaining gap cannot be closed with a submittable source: no declarative sentence compares the citing system with StateNet PSI, and Table 2 (73.8/87.5 for the citing approach vs 75.5/88.9 for StateNet PSI) is a table alone, which is insufficient for a benchmark-comparison fact; the prose in Section 5.4 only claims improvement over NBT and Pointer Net. The limitation that StateNet PSI forces a hard constraint on pretrained semantic embeddings for unseen slot-values (S11–S12) is unmarked context and therefore not usable as a primary source, so it stays a noted but unsubmitted observation rather than negative evidence. · []

BACKGROUND_MENTION · p.2 · The citing paper describes StateNet (Ren et al., 2018) as using an LSTM to build a user-utterance vector and comparing it with vector representations of slot-value candidates.

> The StateNet proposed by (Ren et al., 2018) uses LSTM network to create a vector representation of the user utterance which is then compared against the vector representation of the slot-value candidates.

BACKGROUND_MENTION · p.6 · The citing paper groups StateNet PSI (Ren et al., 2018) with NBT and GLAD as approaches focused on modeling seen slot-values, while contrasting them with HDSTM, multi-domain DST, and Pointer Net, which address unseen slot values in some aspect.

> The approaches of neural belief tracker (NBT) (Mrkˇsi ́c et al., 2017), GLAD (Zhong et al., 2018) and StateNet PSI (Ren et al., 2018) are focused on modelling the seen slot-values, while HDSTM (Yang et al., 2018), multi-domain DST (Rastogi et al., 2017) and Pointer Net (Xu and Hu, 2018) addresses th

BACKGROUND_MENTION · p.1 · The citing authors list Ren et al. (2018) inside a group of deep neural network approaches that they collectively describe as the current state-of-the-art models for dialogue state tracking; the description is jointly attributed to the whole group, not to Ren et al. alone.

> networks are the current state-of-the-art models for DST (Henderson et al., 2014c; Wen et al., 2017; Mrkˇsi ́c et al., 2017; Ren et al., 2018; Zhong et al., 2018).

## StateNet · 7 · C48 · Slot Attention with Value Normalization for Multi-Domain Dialogue State Tracking

FINISHED · B False · INDEPENDENT

States StateNet shares all slot parameters and fixes word embeddings for new slots.

- 1. read_section:4.2 Results · The related-work sentence describes StateNet, but the visible evidence does not yet show whether the citing authors used StateNet as a baseline or compared results against it. Results may resolve that material gap. · []
- 2. read_page:7 · The saved related-work mention establishes only that Ren et al. proposed StateNet. The visible results list begins with GLAD, so page 7 may reveal whether StateNet is another named baseline and whether the citing authors compared against or used it. · []
- 3. search_document · StateNet may be used or compared outside Related Work; a results-table, baseline, or retraining mention would change whether only a background mention is warranted. · []
- 4. redisplay:S5 · Need to inspect the remaining results excerpt (S5–S9) to determine whether StateNet appears as a named baseline/comparison; current visible evidence supports only the saved background mention. · []
- 5. finish · No material gap remains: the only supported link is a related-work description of StateNet; no citing-author use, baseline comparison, retraining, or target-specific evaluation is evidenced, and further reading of already covered related-work/results material is unlikely to change that conclusion. · []

BACKGROUND_MENTION · p.8 · Ren et al. (2018) propose StateNet, which shares all parameters among slots and fixes the word embeddings during training to handle new slots.

> ransfer knowledge between slots, Zhong et al. (2018) propose a global-local architecture to share parameters among slots and Ren et al. (2018) propose StateNet that shares all parameters among slots and fix the word embeddings during training to handle new slots.

## StateNet · 8 · C27 · Multi-domain Dialogue State Tracking as Dynamic Knowledge Graph Enhanced Question Answering

FINISHED · B False · INDEPENDENT

States StateNet shares all slot parameters and fixes embeddings for new slots; notes scaling limits.

- 1. search_document · Search StateNet PSI for the appendix’s explicit benchmark comparison and result against Ren et al. (2018). · []
- 2. finish · No material gap remains for the visible anchors; the Appendix A.1 comparison reporting DSTQA's gain over StateNet PSI lacks a selectable marked source, so a benchmark-comparison fact could not be submitted. · []

BACKGROUND_MENTION · p.10 · Ren et al. (2018) share all parameters between slots and fix the word embeddings during training so that their model can handle new slots and values during inference.

> Ren et al. (2018) propose to share all parameters between slots and fix the word embeddings during training, so that they can handle new slots and values during inference.

BACKGROUND_MENTION · p.1 · The citing paper lists Ren et al. (2018) together with Mrkšić et al. (2017) and Zhong et al. (2018) as examples of the many proposed single-domain DST algorithms.

> Many single-domain DST algorithms have been proposed (Mrkˇsi ́c et al., 2017; Ren et al., 2018; Zhong et al., 2018).

## StateNet · 9 · C12 · Transferable Multi-Domain State Generator for Task-Oriented Dialogue Systems

FINISHED · B False · INDEPENDENT

Verified Fung describes StateNet generating history representation and comparing value-vector distances.

- 1. finish · No material evidence gap remains: the only visible target anchor is a neutral related-work description of StateNet, with no explicit adoption, extension, comparison, or performance result to investigate. · []

BACKGROUND_MENTION · p.9 · The citing paper's related work states that Ren et al. (2018) propose StateNet, which generates a dialogue history representation and compares distances between that representation and value vectors in the candidate set.

> Ren et al. (2018) propose StateNet that generates a dialogue history representation and compares the distances between this representation and value vectors in the candidate set.

## StateNet · 10 · C38 · A Contextual Hierarchical Attention Network with Adaptive Objective for Dialogue State Tracking

PARTIAL · B True · UNKNOWN

Adopts Ren et al.’s L2 distance and multilabel state decomposition for DST.

- 1. read_context:S1 · Does the sentence following S1 give an explicit outcome, parameter, or qualification for the adopted L2-norm distance computation? · []
- 2. read_section:3.2 Baseline Models · Does the baseline section identify Ren et al. (2018)/StateNet as a baseline and state how it is used or evaluated? · []
- 3. review · No material gap remains: the only unmined anchors (S2, S4) credit Ren et al. (2018) jointly with Lee et al. (2019) for a slot-history interaction limitation, so no additional claim attributable to the target alone can be supported. · ['need_independent_anchor_or_joint']
- 4. finish · Remaining gap: the multilabel-classification formulation in S3 is credited jointly to Ren et al. (2018) and Lee et al. (2019), so a target-specific METHOD_ADOPTION claim cannot be attributed from that grouped anchor and is left unresolved; the S4 limitation is likewise inseparable from Lee et al. (2019) and is recorded only as a joint background characterization, not as a target-specific assessment. · ['unresolved_at_close']

METHOD_ADOPTION · p.4 · The citing authors follow Ren et al. (2018) to adopt L2 norm to compute the distance in their model.

> We follow Ren et al. (2018) to adopt L2 norm to compute the distance.

BACKGROUND_MENTION · p.8 · The citing authors characterize Ren et al. (2018) together with Lee et al. (2019) as using an RNN to encode the slot-related information of each turn, so that slots cannot directly attend to relevant information from past turns.

> Ren et al. (2018) and Lee et al. (2019) use an RNN to encode the slot-related information of each turn, where slots can not attend to relevant information of past turns directly.

## StateNet · 11 · C55 · Dialog State Tracking with Reinforced Data Augmentation

FINISHED · B False · UNKNOWN

Follows StateNet for GloVe/character embeddings kept fixed; describes distance scoring.

- 1. read_page:5 · Could the experiments show whether StateNet is used as a baseline and how it compares, beyond the visible method description? · []
- 2. search_document · Find an explicit sentence, beyond the table row, stating how StateNet was used or compared in the experiments. · []
- 3. read_page:6 · Need an explicit sentence showing whether StateNet was a cited baseline or re-evaluated, and how its reported results were compared; the table row alone is insufficient. · []
- 4. finish · The visible evidence only describes StateNet in background or method terms; no sentence states that it was retrained, used as a baseline, or evaluated, so no further material claim can be supported. · []

BACKGROUND_MENTION · p.5 · The citing paper describes StateNet (Ren et al. 2018) as learning a representation from the dialogue history and predicting the final state by comparing distances between that representation and candidate slot-value pair vectors.

> the distances between the learned representation and the vectors of the candidate slot-value pairs for the final prediction (Ren et al. 2018).

BACKGROUND_MENTION · p.1 · The citing paper lists Ren et al. (2018) among the state-of-the-art dialogue state tracking models that are based on neural networks.

> r DST are based on neural network (Henderson, Thomson, and Young 2014; Mrkˇsi ́c et al. 2017; Zhong, Xiong, and Socher 2018; Ren et al. 2018;

## StateNet · 12 · C108 · Correctable-DST: Mitigating Historical Context Mismatch between Training and Inference for Improved Dialogue State Tracking

FINISHED · B False · INDEPENDENT

Follows Ren et al.’s domain-slot concatenation representation for slot information.

- 1. read_section:3.4 Baselines · Whether Correctable-DST uses StateNet (Ren et al., 2018) as a baseline and reports a direct comparison; the current evidence shows only adoption of its slot-representation convention. · ['inheritance_missing']
- 2. read_context:S1 · Does the context around S1 clarify whether Correctable-DST merely adopts Ren et al.'s slot-name representation convention or actually builds on/uses StateNet, so a supported adoption or non-adoption claim can be made? · []
- 3. read_section:4 Related Work · Does the related-work section give a substantive use, comparison, or evaluation of Ren et al. (2018)'s StateNet beyond the visible slot-name convention and grouped background citation? · []
- 4. finish · No material evidence gap remains: the available support is only a grouped background citation, with no visible baseline use or direct StateNet comparison reported. · []

BACKGROUND_MENTION · p.1 · Ren et al. (2018) is cited collectively with other work as an example of traditional neural network-based DST that casts slot-value prediction as a classification task.

> asts the prediction of slot values into a classification task(Mrkši ́c et al., 2017; Liu and Lane, 2017; Zhong et al., 2018; Ren et al., 2018; Nouri and

## StateNet · 13 · C35 · A Probabilistic End-To-End Task-Oriented Dialog Model with Latent Belief States towards Semi-Supervised Learning

REJECTED · B False · INDEPENDENT

Compares against StateNet as SOTA without BERT on CamRest676 benchmark.

- 1. read_section:6.1 Benchmark Performance · Need the metric and dataset wording for the 88.9 StateNet result in the benchmark table before treating that score as a substantive performance finding. · ['negated_or_hypothetical']
- 2. review · Remaining gap: table row S3 gives StateNet's 88.9 joint goal accuracy on CamRest676, but a table row alone is insufficient evidence and the earlier BENCHMARK_COMPARISON proposal on S2 was declined, so no further material claim can be substantiated from the visible anchors. · ['joint_behavior_unresolved']
- 3. finish · The only explicit, independently supported link is the collective background mention (S1). StateNet's role beyond that appears only in the shared baseline sentence (S2, already declined for both BENCHMARK_COMPARISON and ACTUAL_USE) and in a bare table row (S3, 88.9 joint goal accuracy on CamRest676), which cannot alone substantiate a performance claim or a target-specific comparison; no target-specific method adoption, extension, or attributed evaluation of StateNet is visible, so the remaining gap is direct evidence that the citing authors retrained or measured StateNet individually. · ['source:unexpected_field', 'unresolved_at_close']

## StateNet · 14 · C40 · Dialogue State Tracking with Explicit Slot Connection Modeling

FINISHED · B False · UNKNOWN

Credits parameter sharing among slots, including StateNet, with improving rare slot tracking.

- 1. read_context:S1 · Check whether the surrounding context shows StateNet itself adopting or extending Ren et al. (2018)'s parameter-sharing method, rather than only a grouped related-work mention. · []
- 2. read_section:3.2 Baselines · Need to determine whether StateNet (Ren et al., 2018) is only a grouped related-work mention or is explicitly used, retrained, compared against, or extended in the experiments. · []
- 3. finish · Only a grouped related-work mention links Ren et al. (2018) to parameter sharing; no explicit adoption, retraining, baseline comparison, or target-specific evaluation is visible. · []

BACKGROUND_MENTION · p.5 · Ren et al. (2018) is jointly cited with Zhong et al. (2018) and Nouri and Hosseini-Asl (2018) as work that shares parameters among slots; the citing authors describe this group of approaches as further improving tracking of rare slot values.

> By sharing parameters among slots (Ren et al., 2018; Zhong et al., 2018; Nouri and Hosseini-Asl, 2018), the model is further improved to track rare slot values.

## StateNet · 15 · C43 · Amendable Generation for Dialogue State Tracking

FINISHED · B False · INDEPENDENT

Describes StateNet as composing dialogue-history representation and measuring value-vector distances.

- 1. read_section:3.3 Baselines · Need determine whether StateNet is actually used as a baseline or only described; section 3.3 should clarify. · []
- 2. read_section:3.4 Experimental Results · The baselines section only identifies StateNet descriptively; the experimental-results section is needed to determine whether the authors actually evaluated against or retrained StateNet and to capture any explicit comparative outcome. · []
- 3. finish · No target-specific comparison outcome or actual baseline retraining/use is supported by the marked evidence: StateNet appears only as a descriptive baseline entry, while the results sentence reports a collective comparison against all baselines without naming StateNet. Further reading of the exhausted sections is unlikely to yield a standalone target-specific claim. · []

BACKGROUND_MENTION · p.5 · AG-DST’s baselines section describes StateNet as composing a representation of the dialogue history and measuring distances between that representation and value vectors.

> StateNet (Ren et al., 2018) proposes a model that composes a representation of the dialogue history and measures the distances between the representation and the value vectors.

## StateNet · 16 · C73 · STN4DST: A Scalable Dialogue State Tracking Based on Slot Tagging Navigation

FINISHED · B False · INDEPENDENT

Describes StateNet using LSTM to track dialogue states and output value distributions.

- 1. read_section:5 Experimental Results · Need whether the citing authors actually benchmark StateNet and any reported comparative result against it. · []
- 2. read_page:8 · Do Tables 3-4 or surrounding results include an explicit StateNet comparison, which would resolve whether the citing authors actually benchmarked the target rather than only listing it as a baseline? · []
- 3. read_page:7 · Need the actual baseline comparison numbers in Tables 2-4 (page 7) to determine whether StateNet was benchmarked by the citing authors and with what result; currently only baseline listing and ablation table on Sim-M are visible. · []
- 4. finish · No material evidence gap remains for a stronger claim: the citing paper describes StateNet only as a baseline and groups it with traditional ontology-dependent DST approaches. The results pages inspected contain no explicit StateNet benchmark result, so the absence of a comparative performance claim is a missing-evidence gap rather than negative evidence. · []

BACKGROUND_MENTION · p.6 · StateNet (Ren et al., 2018) applies an LSTM to track the inner dialogue states across dialogue turns.

> StateNet (Ren et al., 2018) applies LSTM to track the inner dialogue states among the dialogue turns.

BACKGROUND_MENTION · p.1 · The authors group Ren et al. (2018) with traditional DST approaches that assume all candidate slot-value pairs are available in advance and predict by scoring all slot-value pairs or classifying over all slot values.

> ed one by scoring all slot-value pairs or performing classification over the set of all slot values (Mrkˇsi ́c et al., 2017; Ren et al., 2018; Zhong et al., 2018;

## StateNet · 17 · C31 · Recent Neural Methods on Dialogue State Tracking for Task-Oriented Dialogue Systems: A Survey

PARTIAL · B False · INDEPENDENT

Survey reports StateNet WoZ2.0/DSTC2 scores in comparative results table.

- 1. read_context:S1 · Need the full sentence and following description of what Ren et al. (2018) proposed and how StateNet is characterized in the survey's static-ontology section; S1 alone is a truncated clause. · []
- 2. search_document · Need a standalone sentence describing or evaluating StateNet or Ren et al. (2018); the current target mentions are a truncated 'proposed' clause and a table row. · []
- 3. review · The table metrics for StateNet (0.755/0.889) are grouped table-only entries without an independent prose result, so no separate numeric benchmark claim can be sourced; no further material gap remains beyond the description and comparison already captured. · ['source:need_visible_anchor']
- 4. finish · Stop: S1 is a truncated clause with no stated object, and the only StateNet metrics appear in a table row; no independent prose result or explicit use/extension supports an additional material claim. A self-contained sentence describing StateNet or an explicit prose comparison would be needed to change this. · ['unresolved_at_close']

BACKGROUND_MENTION · p.1 · The survey groups Ren et al. (2018) with Henderson et al. (2014c, 2014), Wen et al. (2017), and Xu and Hu (2018) as recurrent neural-network-based approaches to dialogue state tracking.

> cluding recurrent neural networks-based (Henderson et al., 2014c; Henderson et al., 2014; Wen et al., 2017; Xu and Hu, 2018; Ren et al., 2018), attention-based models (Wu et al., 2019; Xu and Hu, 2018; Nouri and Hosseini-Asl, 2018), and the very recent transformer-based models (Heck et al., 2020; Ki

## StateNet · 18 · C24 · BERT-DST: Scalable End-to-End Dialogue State Tracking with Bidirectional Encoder Representations from Transformer

PARTIAL · B False · UNKNOWN

Benchmark table evaluates StateNet at 75.5% and 88.9%.

- 1. read_context:S1 · Need the table caption/headers or surrounding sentence to identify what StateNet's 75.5% and 88.9% measure and whether the citation reports a comparison. · []
- 2. search_document · Need an explicit prose sentence, if one exists, describing StateNet’s role or comparison in BERT-DST beyond table rows and the grouped fixed-ontology mention. · ['source:unexpected_field']
- 3. read_section:5. Results and Discussion · Need prose around Table 2 to determine whether BERT-DST explicitly compares against StateNet and what StateNet’s reported joint goal accuracy is. · []
- 4. read_page:4 · Need the full Table 1/Table 2 context and surrounding prose to determine whether BERT-DST explicitly compares against StateNet and what those reported results measure; current anchors only show a bare table row for StateNet and a grouped fixed-ontology mention. · []
- 5. review · The only marked sources are a benchmark table row and a grouped fixed-ontology characterization; no submit_id prose states an explicit comparison direction, adoption, or extension, and page/section reads yielded no new anchors, so no material gap can be closed with the available direct sources. · ['current_actor_required']
- 6. finish · No material gap remains: the usable marked source supports only the saved background characterization, while the StateNet table row provides no current-author comparison or explicit evaluative claim. Further reading yielded no new anchors; an explicit prose comparison, adoption statement, or extension claim involving StateNet would be needed to change the conclusion. · ['unresolved_at_close']

BACKGROUND_MENTION · p.1 · BERT-DST characterizes StateNet [4], together with Neural Belief Tracker [2] and GLAD [3], as a state-of-the-art approach that operates on a fixed ontology by classifying predefined slot values or iteratively scoring ontology slot-value pairs.

>  by performing classification over a predefined set of slot values or iteratively scoring slot-value pairs from the ontology [2, 3, 4].

## StateNet · 19 · C18 · SUMBT: Slot-Utterance Matching for Universal and Scalable Belief Tracking

REJECTED · B False · UNKNOWN

Benchmark table evaluates StateNetPSI at 0.889 joint accuracy.

- 1. read_section:4.1 Joint Accuracy Performance · Need the prose context for Table 2 to confirm the dataset, evaluation setting, and exact comparison between StateNetPSI and SUMBT before reporting a benchmark result. · []
- 2. read_section:3.2 Baselines · Does SUMBT actually use or retrain StateNetPSI, and does the baselines passage provide prose support for the StateNetPSI comparison (target result and protocol) beyond the table alone? · []
- 3. review · Stop after the only directly supportable target claim: the scalability limitation. The numeric StateNetPSI–SUMBT comparison appears only in a table and lacks prose-backed outcome context, so a prose sentence reporting that comparison would be needed to add the benchmark result. · ['need_independent_anchor_or_joint']
- 4. redisplay:S5 · Need the prose around the joint-accuracy table, especially whether it explicitly compares SUMBT with StateNetPSI and reports the direction/size of the result; the table alone is insufficient. · []
- 5. redisplay:S6 · Need the sentence immediately following the joint-accuracy table to see whether it explicitly states the StateNetPSI comparison or result, which the table alone cannot support. · []
- 6. read_page:4 · Need prose around WOZ 2.0 Table 1 that explicitly names StateNetPSI and states its comparison or result, if any, because the table row alone cannot support a benchmark fact. · []
- 7. read_section:1 Introduction · Need an independent or explicitly joint statement in the introduction that names Ren et al./StateNet and states its limitation or comparison; S1 is grouped and S2 is table-only. · []
- 8. finish · No submit-ready fact remains: S1 groups Ren et al. with other prior methods in a joint scalability limitation, and S2 is table-only, so neither independently supports a target-specific claim. An independent passage naming StateNet/Ren et al. with an explicit comparison, use, or limitation would be needed to change this conclusion. · ['unresolved_at_close']

## StateNet · 20 · C100 · A Multi-Task BERT Model for Schema-Guided Dialogue State Tracking

FINISHED · B False · INDEPENDENT

Describes slot-independent methods sharing parameters across all slots, citing StateNet.

- 1. finish · Stopping after submitting the sole supported background mention: [17,18] are described as slot-independent methods sharing parameters across slots. A passage showing the citing authors adopting, retraining, or benchmarking against the target would be needed to change the conclusion. · []

BACKGROUND_MENTION · p.1 · The citing authors describe slot-independent methods, jointly including Ren et al. [18], as sharing parameters between all slots to improve scalability and performance.

> In order to improve scalability and performance, slot-independent methods were proposed [17, 18] which share parameters between all slots.

## F5-TTS · 1 · C479 · DEFINE: Exemplar-Guided Accent Control for Zero-Shot TTS

PARTIAL · B True · UNKNOWN

Built on F5-TTS with LoRA; F5-TTS backbone kept frozen.

- 1. review · Stop because the visible marked sources already establish the target's extension/use and a direct comparative result; a distinct human-preference claim would require a marked listening-test source not available in submit_ids. · ['current_actor_required']
- 2. anchor:15 · The listening-test comparison may provide a distinct direct benchmark outcome involving F5-TTS; read anchor:15 to obtain a marked source sentence for that result. · ['outcome:one_complete_sentence_without_other_citations']
- 3. read_section:3.3. Accent guidance at inference · The accent-guidance component result (accuracy 6.5% to 19.6%) is visible only in context; reading Section 3.3 may supply a marked action/result source for a distinct component-test fact. · ['current_actor_required', 'current_actor_required']
- 4. read_section:3.1. Backbone and accent injection · Saved facts cover only the method extension. A distinct, material behavior may remain unrecorded: whether the authors actually initialize/use the official F5-TTS checkpoint or code as a frozen backbone (MODEL_REUSE/CODE_REUSE), which S2's passive clause leaves unresolved and which the earlier 3.3 read and anchor:15 did not supply. Section 3.1 is the most likely place for a marked sentence naming that concrete use; if it only repeats S1's inheritance claim, no material gap remains and I will finish. · []
- 5. anchor:6 · Section 3.1's sentence 'We build on F5-TTS...' is the strongest missing direct evidence for METHOD_ADOPTION; open anchor:6 to obtain a submitable marked source naming the authors' explicit use of F5-TTS as the backbone. · []
- 6. anchor:11 · Need the marked sentence at anchor:11 to confirm whether the per-step compute comparison (three sequence evaluations vs two for F5-TTS) is explicitly attributable and worth recording as a distinct tradeoff. · ['need_independent_anchor_or_joint']
- 7. finish · No further material gap can be closed with available evidence: the strongest remaining items (held-out/absent-accent comparisons in S3 and the listening-test vote tally in S9) were already declined for actor/attribution reasons and cannot be re-proposed from the same sentences, and no marked passage states that the authors loaded F5-TTS's official code or released checkpoint, so direct CODE_REUSE/MODEL_REUSE remains unattested rather than disproven. · ['current_actor_required', 'unresolved_at_close']

METHOD_EXTENSION · p.1 · DEFINE extends F5-TTS with parameter-efficient LoRA adaptation and an exemplar encoder to map short accent exemplars into a conditioning space.

> Built on F5-TTS with parameter-efficient LoRA adaptation, DEFINE maps short accent exemplars into a conditioning space using an exemplar encoder supervised through learned accent prototypes, requiring neither accent labels at inference time nor post-synthesis waveform conversion.

## F5-TTS · 2 · C226 · Transcript-Free Flow-Matching Text-to-Speech via Speech Feature Conditioning

FINISHED · B True · UNKNOWN

Extends F5-TTS as RTFree-F5 by replacing text-based reference conditioning.

- 1. anchor:29 · What exact F5-TTS CFG-dropout setting does the paper explicitly reuse, and does it attribute that protocol to F5-TTS? · ['use_action_missing']
- 2. anchor:30 · Does the paper's inference configuration explicitly reuse F5-TTS defaults, and if so which settings? · []
- 3. finish · No material evidence gap remains beyond a distinct inference-protocol reuse; an explicit F5-TTS-attributed outcome or code-reuse statement would be needed to change the conclusion. · []

METHOD_EXTENSION · p.1 · The authors propose RTFree-F5 as an extension of F5-TTS that replaces its text-based reference.

> We propose RTFree-F5 (Reference Transcript-Free F5-TTS), which extends F5-TTS [6] by replacing its text-based reference

POSITIVE_EVALUATION · p.1 · F5-TTS is credited with further improving text-speech alignment by refining the padded character sequence with an additional text encoder.

> F5-TTS further improves text-speech alignment by refining the padded character sequence with an additional text encoder.

PROTOCOL_REUSE · p.3 · The authors follow F5-TTS's CFG dropout protocol for training RTFree-F5, setting the audio-drop probability to 0.3 and the joint-drop probability to 0.2.

> Following F5-TTS, we apply CFG dropout with an audio-drop probability of 0.3 and a joint-drop probability of 0.2 [6].

PROTOCOL_REUSE · p.3 · The authors follow F5-TTS's default inference settings for RTFree-F5, using the Euler ODE solver with 32 function evaluations, a sway sampling coefficient of -1, and a CFG strength of 2.0.

> we use the Euler ODE solver with 32 function evaluations (NFE), a sway sampling coefficient of −1, and a CFG strength of 2.0 [6].

## F5-TTS · 3 · C50 · Cross-Lingual F5-TTS 2: A Simplified Framework for Language-Agnostic Voice Cloning

PARTIAL · B True · POSSIBLE_OVERLAP

Cross-Lingual F5-TTS 2 initialized from pretrained F5-TTS, retaining same architecture.

- 1. read_section:A. Main Results · What direct-source main-result comparison, if any, reports F5-TTS as a baseline against Cross-Lingual F5-TTS 2? · ['current_actor_required', 'no_criticism']
- 2. read_section:A. Dataset · Does the data-construction text state directly that pretrained F5-TTS was used to synthesize the same-speaker training prompts, which would support a distinct ACTUAL_USE rather than only METHOD_ADOPTION? · []
- 3. read_section:B. Synthetic-Prompt Supervised Fine-Tuning · Need a self-contained marked sentence showing the concrete modification to F5-TTS (e.g., removing the prompt transcript in its speech-infilling conditioning), not merely that the model is built on F5-TTS. · []
- 4. read_page:7 · Need a direct marked sentence from the main-results section reporting the comparative speaker-similarity, intelligibility, and naturalness outcomes against F5-TTS to complete a benchmark-comparison fact. · ['source:need_visible_anchor', 'source:need_visible_anchor']
- 5. anchor:35 · Remaining gap: the concrete reuse of F5-TTS's inference configuration (Euler solver, NFE=32, CFG 2.0, sway coefficient -1.0) is only visible as the unopened excerpt anchor:35; opening it should yield a marked source sentence with an ID so the protocol-reuse claim can be submitted rather than left as a navigation hint. · []
- 6. anchor:12 · Need the marked sentence for the concrete change made on top of F5-TTS (removing the audio prompt transcript at inference) so a METHOD_EXTENSION can be submitted from a visible anchor rather than the earlier unavailable excerpt. · ['specific_resource_missing']
- 7. review · Remaining gap: the direct quantitative comparison against F5-TTS (WER, SIM-o, UTMOS, CMOS) is visible only as table rows/headers with no marked prose sentence stating the comparative outcome, so no benchmark-comparison fact was submitted; table-only fragments are insufficient. Earlier F5-TTS protocol-reuse and model-reuse proposals were declined, and no new source resolves those gaps. · ['negated_or_hypothetical']
- 8. finish · No material gap remains for the supported adoption, extension, and training-data use findings; a direct marked prose benchmark comparison against F5-TTS was not available in the direct-source set, and table-only fragments are insufficient, so quantitative comparative claims stay unresolved. · ['current_actor_required', 'negated_or_hypothetical', 'unresolved_at_close']

METHOD_ADOPTION · p.3 · Cross-Lingual F5-TTS 2 is a transcript-free fine-tuning framework built on pretrained F5-TTS.

> We propose Cross-Lingual F5-TTS 2, a transcript-free finetuning framework built on pretrained F5-TTS.

## F5-TTS · 4 · C49 · F5-TTS-RO: Extending F5-TTS to Romanian TTS via Lightweight Input Adaptation

PARTIAL · B True · UNKNOWN

Extends F5-TTS with lightweight Romanian input adapter while freezing original weights.

- 1. anchor:15 · Need the direct-source sentence for applying F5-TTS's original flow-matching objective to SWARA; that would resolve whether a distinct METHOD_ADOPTION fact should be added. · ['use_action_missing', 'object:need_exact_target_name_in_code_sentence', 'comparison_object_missing']
- 2. anchor:8 · The direct-source set still lacks a self-contained sentence naming a concrete modification of F5-TTS by the citing authors; anchor:8 ('To adapt F5-TTS ... we introduce a lightweight and non-invasive ConvNeXt based adapter ...') should supply an explicit inheritance-plus-change phrase for a METHOD_EXTENSION fact, and could also clarify the frozen-backbone usage. · ['current_actor_required']
- 3. anchor:19 · Need to confirm whether the citing authors actually retrained the F5-TTS model on their own training data as a baseline (anchor:19), which would supply a distinct BASELINE_RETRAINING behavior not yet covered by the saved benchmark comparison. · ['use_action_missing']
- 4. anchor:9 · Need a self-contained first-party sentence that names F5-TTS as the base framework and states the concrete adapter change (anchor:9), to support a distinct METHOD_EXTENSION rather than only baseline/comparison evidence. · ['training_action_missing']
- 5. anchor:5 · Need a self-contained first-party sentence explicitly naming F5-TTS as the base and describing the concrete Romanian adaptation, to determine whether it supports METHOD_EXTENSION or only METHOD_ADOPTION. · []
- 6. anchor:3 · Need to open anchor:3 to confirm the exact marked sentence stating reliance on the ConvNeXt module implemented in F5-TTS, which would support a distinct CODE_REUSE finding. · []
- 7. review · No material gap remains for the visible evidence: adoption, frozen model reuse, code reuse, target praise, and the comparative WER/speaker-similarity result are covered. The unused sentences (S10, S12, S8, S13) were declined because they lack a self-contained first-party extension/retraining action or are redundant; the only unseen title/navigation anchor cannot support a new fact, so further reading is unlikely to change any material claim. · ['specific_resource_missing', 'use_action_missing']
- 8. finish · No material gap remains for the supported extension and component-reuse claims; the only unresolved item is whether the fully fine-tuned F5-TTS baseline in S12 was retrained by the citing authors, because that sentence lacks an unambiguous subject. · ['use_action_missing', 'unresolved_at_close']

POSITIVE_EVALUATION · p.1 · The citing authors report that F5-TTS demonstrates strong capabilities in speaker identity cloning.

> Moreover, F5-TTS demonstrates strong capabilities in speaker identity cloning.

BENCHMARK_COMPARISON · p.8 · The citing authors report that their adapter-based system achieved a lower WER than MMS-TTS-RON (5.27% vs. 5.77%) and stronger speaker similarity than the fully finetuned F5-TTS.

> stem achieved a lower WER than MMS-TTS-RON (5.27% vs. 5.77%) and stronger speaker similarity compared to the fully finetuned F5-TTS.

METHOD_ADOPTION · p.1 · The citing authors adopt F5-TTS, an open-source non-autoregressive framework, as the base model they extend to Romanian.

> In this work, we focus on extending the F5-TTS model (Chen et al., 2025), an open-source Non-Autoregressive generative framework, to the Romanian language.

COMPONENT_REUSE · p.1 · The citing authors rely on the ConvNeXt module implemented in F5-TTS to also model co-dependencies between the new character-level embeddings.

> For simplicity, we rely on ConvNeXt module implemented in F5-TTS to also model the co-dependencies between the new character-level embeddings.

## F5-TTS · 5 · C200 · DiaMoE-TTS: A Unified IPA-Based Dialect TTS Framework with Parameter-Efficient Adaptation and Reward-Driven Optimization

FINISHED · B True · UNKNOWN

Built upon F5-TTS, adding dialect-aware Mixture-of-Experts text encoder.

- 1. read_section:2.2. F5-TTS: A Lightweight and Efficient High-Quality · Need to check Section 2.2 for an explicit attributed evaluation or limitation of F5-TTS; current facts establish adoption, extension and checkpoint reuse, but not whether the citing authors assess its performance. · ['inheritance_missing', 'current_actor_required']
- 2. anchor:6 · Need the exact ablation sentence and any immediately linked result for replacing F5-TTS's pinyin front-end with IPA; without a linked outcome, only the front-end change can be asserted. · []
- 3. read_context:S14 · Need the linked result and any qualification for the IPA-vs-pinyin ablation; this could determine whether the authors report a benefit from replacing F5-TTS's pinyin front-end with IPA. · []
- 4. finish · Saved facts already capture the two substantive links: a METHOD_EXTENSION (dialect-aware MoE text encoder built on F5-TTS) and a METHOD_ADOPTION (dialect TTS pipeline built on the F5-TTS architecture). Remaining candidate sources do not add a materially different, well-attributed claim: S5 ('based on F5-TTS') was declined for missing inheritance; S2 checkpoint init was declined for lacking an unambiguous current actor; S4 merely restates 'building upon' (redundant with S3/S1); and S14 ('we compare IPA against pinyin because the original F5-TTS uses pinyin') is an ablation of the citing authors' own front-end whose nearby result ('replacing IPA with pinyin causes ... WER >90%', S15/S21) concerns their system, not a test or evaluation of F5-TTS, so attributing a performance judgment to F5-TTS would be misattribution. No explicit attributed positive/negative assessment of F5-TTS by the citing authors exists in the visible text, and the unseen anchor:4 is only a background architecture description. Material gap: none that a further read could reliably close for this citation's relationship claims. · []

METHOD_EXTENSION · p.1 · Built on the F5-TTS framework, the authors introduce a dialect-aware Mixture-of-Experts (MoE) text encoder to mitigate style averaging in multidialect training.

> Built upon the F5-TTS framework, we introduce a dialect-aware Mixture-of-Experts (MoE) text encoder to mitigate style averaging in multidialect training.

METHOD_ADOPTION · p.1 · The citing authors explore a unified dialect TTS pipeline built upon the F5-TTS architecture.

> To address these challenges, we explore a unified dialect TTS pipeline built upon the F5-TTS architecture.

## F5-TTS · 6 · C437 · X-Voice: Enabling Everyone to Speak 30 Languages via Zero-Shot Cross-Lingual Voice Cloning

PARTIAL · B True · COAUTHOR

Architecturally extends F5-TTS with dual-level language identifier injection.

- 1. read_context:S3 · Checking whether the F5TTS_v1_Base checkpoint is actually used for initialization, baseline comparison, or only cited as available code. · ['modification_missing']
- 2. read_section:4.3 Intra-lingual Evaluation · Whether X-Voice's intra-lingual evaluation explicitly compares against the F5-TTS baseline with an attributed result; if so, a BENCHMARK_COMPARISON fact is warranted. Otherwise the only remaining material gap is the F5-TTS-based architecture extension (S1), which was declined. · []
- 3. anchor:5 · Section 3.1 preliminaries describe F5-TTS's flow-matching DiT objective; need a sentence tying X-Voice explicitly to reuse of that objective/design (distinct from the already-saved architecture adoption). · []
- 4. anchor:9 · Remaining gap: whether X-Voice's training setup (model configurations) is explicitly taken from F5-TTS, which would be a distinct reuse behavior from the already-saved architecture adoption; anchor:9 names both F5-TTS and Cross-Lingual F5-TTS with separable attribution, so I need the marked sentence to check subject attribution. · ['current_actor_required']
- 5. review · Remaining gap: no accepted evidence captures X-Voice's architectural modification of F5-TTS (dual-level language-ID injection plus CFG decoupling/scheduling) because that S1 proposal was declined for a source-field issue and cannot be re-proposed on the same evidence; the intra-lingual evaluation only yields an F5-TTS table row, which is insufficient to support an explicit comparative claim. · ['need_independent_anchor_or_joint']
- 6. read_section:4.1 Training and Inference Setup · Footnote S3 points to the target's released F5TTS_v1_Base checkpoint; I need section 4.1's surrounding sentence to confirm whether X-Voice actually initializes/uses that F5-TTS checkpoint (a distinct MODEL_REUSE fact) rather than just citing a URL. · []
- 7. finish · No material gap remains from the visible sources: X-Voice's core relationship to F5-TTS is already captured by the architecture adoption and the flow-matching DiT background. The only unexamined leads are insufficient to change any claim — the unseen 'anchor:8' sentence attributes the learnable-prompt SFT recipe to Cross-Lingual F5-TTS 2 (a different work, not the target), and 'anchor:11' is a bare table row with metrics and asterisks that cannot support a behavioral or evaluative fact without prose context (the intra-lingual evaluation section was already unproductive). Remaining candidate claims (checkpoint initialization via S3's URL footnote, the S1 extension, S2/S21 attribution) were declined and no distinct source resolves them; further browsing would be redundant rather than probative. · ['unresolved_at_close']

METHOD_ADOPTION · p.3 · X-Voice is built upon F5-TTS, adopting its flow-matching Diffusion Transformer architecture.

> X-Voice is built upon F5-TTS (Chen et al., 2025b), a Flow Matching model using Diffusion Trans-

BACKGROUND_MENTION · p.4 · In the preliminaries describing the target, F5-TTS is characterized as adopting a Diffusion Transformer with Optimal Transport Conditional Flow Matching.

> Flow Matching Objective F5-TTS adopts DiT with Optimal Transport Condition Flow Matching (CFM) (Lipman et al., 2023).

## F5-TTS · 7 · C492 · Semantic-VAE: Semantic-Alignment Latent Representation for Better Speech Synthesis

REJECTED · B False · POSSIBLE_OVERLAP

Integrates Semantic-VAE into F5-TTS, reporting improved WER and speaker similarity.

- 1. anchor:7 · Need to confirm whether the cited F5-TTS inference setup—sway sampling and the Euler ODE solver—is explicitly reused; anchor:7 is the remaining direct lead that could add a distinct protocol-reuse fact. · ['specific_resource_missing', 'current_actor_required', 'current_actor_required']
- 2. review · No material gap remains: the two distinct target behaviors (reuse of F5-TTS's specific inference protocol, and integration of Semantic-VAE into F5-TTS as the base system) are captured; the remaining anchor results are redundant baseline numbers, and the previously declined comparison claims lack a current-actor framing in their visible sentences. · ['specific_resource_missing', 'purpose_missing']
- 3. anchor:13 · Need a concrete action sentence for how the citing authors use or modify F5-TTS in the high-resource setting; anchor:13 contains an explicit training/evaluation action and may become a citable marked source. · []
- 4. read_section:3.2. Zero-shot TTS Model Setup · Is there one self-contained marked sentence stating both inheritance from F5-TTS and the concrete change (replacing mel-spectrograms with VAE latents)? S2 plus its context only splits the inheritance and the substitution across two sentences, so METHOD_EXTENSION is not yet citable from a single anchor; section 3.2 may contain the explicit combined wording. · ['outcome:one_complete_sentence_without_other_citations']
- 5. finish · No material gap remains on the core use claim: the marked sentence supports that the citing authors trained F5-TTS Base with their Semantic-VAE and reused F5-TTS's sway-sampling/Euler inference setup. Remaining uncertainty is only whether the numeric benchmark table entries (F5-TTS reproducted vs +Semantic-VAE) constitute a separately citable comparison; table cells alone are insufficient, and the prose comparisons (S3/S5) were already declined, so further reading is unlikely to change the report. · ['outcome:one_complete_sentence_without_other_citations', 'specific_resource_missing', 'unresolved_at_close']

## F5-TTS · 8 · C37 · F5R-TTS: Improving Flow-Matching based Text-to-Speech with Group Relative Policy Optimization

PARTIAL · B True · UNKNOWN

F5R-TTS follows F5-TTS configuration, modifying only final output layer.

- 1. read_section:3.2.2 Metrics Analysis · What comparative metrics did vanilla F5-TTS achieve versus F5-P and the proposed F5-R in the GRPO experiment? · ['use_action_missing']
- 2. read_page:1 · Abstract anchor:1 indicates the authors trained a probabilistically reformulated flow-matching model derived from F5-TTS with an open-source dataset. Reading page 1 to confirm whether this is an explicit baseline retraining/dataset reuse and to check for any attributed advantage of F5-TTS versus generic description. · []
- 3. read_context:S3 · S3 only establishes that vanilla F5-TTS was selected as a baseline; the immediate context is needed to determine whether the authors explicitly retrained it and on what data, which would support BASELINE_RETRAINING or DATASET_REUSE without inferring use from selection alone. · []
- 4. read_page:6 · Need the exact reported comparative result or metric for vanilla F5-TTS versus F5-P/F5-R, if present on page 6, to decide whether a substantive benchmark-comparison finding remains beyond the saved adoption/extension facts. · []
- 5. read_page:7 · Experiments/results tables are not yet visible; need the exact reported metrics comparing vanilla F5-TTS against F5-P/F5-R (or any explicit assessment of F5-TTS) to decide whether a substantive benchmark-comparison finding remains beyond the saved adoption/extension facts. · []
- 6. read_context:S1 · S1 establishes that the authors compared vanilla F5-TTS, output-probabilized F5-TTS, and their proposed method, but does not give the comparative outcome or training/evaluation conditions. Reading its immediate context may reveal whether vanilla F5-TTS was retrained and what result the comparison produced; without that, I cannot safely add a benchmark-comparison or retraining fact. · []
- 7. review · No further reading is needed: the only unresolved point is the actual comparative outcome of vanilla F5-TTS versus F5-P/F5-R, and the available direct sources either lack results or are redundant baseline/background mentions. · ['advantage_unresolved']
- 8. finish · Stop: the accessible direct evidence supports only this comparison setup, not a comparative metric or direction. A reported result for vanilla F5-TTS versus F5-P/F5-R would be needed to support a performance or outcome claim. · ['unresolved_at_close']

METHOD_EXTENSION · p.2 · The F5R-TTS authors adopt F5-TTS as the backbone and reformulate the flow-matching model's deterministic outputs into probabilistic sequences as their modification.

> First, we reformulate the deterministic outputs of a flowmatching based model into probabilistic sequences, where F5-TTS [7] is adopted as the backbone for our modifications.

METHOD_ADOPTION · p.5 · The F5R-TTS authors built their model architecture mainly following the configuration described in the F5-TTS paper, applying modifications only to the last output layer.

> Our model architecture was built mainly following the configuration described in the F5-TTS paper, with modifications applied only to the last output layer.

BENCHMARK_COMPARISON · p.5 · To test whether GRPO improves TTS, the F5R-TTS authors compared the performance of vanilla F5-TTS, outputprobabilized F5-TTS, and their proposed method.

> To demonstrate the effectiveness of GRPO in improving TTS models, we compared the performance of vanilla F5-TTS, outputprobabilized F5-TTS, and the proposed method.

## F5-TTS · 9 · C298 · Towards Flow-Matching-based TTS without Classifier-Free Guidance

PARTIAL · B True · COAUTHOR

Validated on F5-TTS; halves inference cost without quality loss.

- 1. review · No material gap remains for the citation relationship; the only unresolved detail is whether the F5-TTS baseline was retrained with official code, which the visible text does not establish. · ['negated_or_hypothetical', 'specific_resource_missing']
- 2. read_section:I. INTRODUCTION · Need a marked (submittable) sentence for the citing authors' adoption of F5-TTS as the case-study model and the per-step cost-halving comparison versus baseline F5-TTS with CFG, which currently appear only as navigation hints (anchor:3, anchor:4). · []
- 3. anchor:10 · Need the marked sentence for F5-TTS's Sway Sampling claim so I can decide whether it is a distinct, attributable positive evaluation rather than background mention; current saved facts do not cover that technique-specific advantage. · []
- 4. read_section:A. Datasets · Need a marked sentence (not the anchor:12 navigation hint) showing the citing authors followed F5-TTS's evaluation setup with LibriSpeech-PC, which would support a distinct PROTOCOL_REUSE/DATASET_REUSE fact; S1/S2 issues already declined and will not be re-proposed. · []
- 5. anchor:3 · Need the marked, submittable sentence for the citing authors' explicit adoption of F5-TTS as their case-study model (validation purpose), which is not yet captured by the saved background, speed-up comparison, or quality-evaluation facts. · []
- 6. anchor:14 · Need a marked source for the distinct outcome that the proposed method is slightly better than F5-TTS in speaker similarity and significantly better in WER and MOS; anchor:14 may expose the submittable passage. · []
- 7. finish · Stop: the remaining unseen anchors concern the citing method's own training dynamics and guidance-weight sweep, while the distinct F5-TTS comparison is now captured. Protocol/dataset reuse lacks a submittable marked source, so no material gap remains. · ['unresolved_at_close']

BENCHMARK_COMPARISON · p.1 · The citing authors report a 9× inference speed-up for their method over the baseline F5-TTS while preserving comparable speech quality.

> Experimental results show that our method achieves a 9× inference speed-up compared to the baseline F5-TTS, while preserving comparable speech quality.

BACKGROUND_MENTION · p.2 · F5-TTS is based on flow matching with a Diffusion Transformer (DiT) and avoids duration models, text encoders, and phoneme alignment by directly populating character sequences and using a text-guided speech-filling training task.

> The F5-TTS [6] model is based on flow matching with Diffusion Transformer (DiT), which effectively avoids complex designs such as duration models, text encoders, and phoneme alignment by directly populating the character sequences and employing a simple textguided speech filling task for training.

POSITIVE_EVALUATION · p.2 · F5-TTS demonstrates highly natural, smooth speech synthesis and seamless code-switch in zero-shot generation tasks, a significant improvement over other diffusion model TTS models.

> While maintaining a concise text-to-speech generation process, F5-TTS demonstrates highly natural, smooth speech synthesis and seamless code-switch in zero-shot generation tasks, a significant improvement over other diffusion model TTS models.

POSITIVE_EVALUATION · p.2 · The citing authors report that F5-TTS's Sway Sampling inference strategy significantly improves model performance and efficiency and can be easily applied to other flow-matching-based models without retraining; this is a reported assessment of the target, not an independent measurement.

> In addition, F5-TTS introduces a Sway Sampling strategy for inference, which significantly improves model performance and efficiency, and can be easily applied to other flow-matching-based models without retraining.

ACTUAL_USE · p.1 · To validate the feasibility of their approach, the citing authors adopt F5-TTS, a representative flow-matching TTS model, as a case study, and report that their method halves the computational cost per sampling step without degrading generated speech quality versus the baseline F5-TTS with CFG.

> To validate the feasibility of this approach, we adopt F5-TTS, a representative flow-matching-based TTS model, as a case study.

BENCHMARK_COMPARISON · p.3 · The citing authors report that their CFG-free flow-matching model achieves slightly better speaker similarity than baseline F5-TTS and significantly better WER and MOS.

> allows the model to achieve slightly better than F5-TTS in terms of speaker similarity and significantly better than F5-TTS in terms of WER and MOS.

## F5-TTS · 10 · C54 · Accelerating Flow-Matching-Based Text-to-Speech via Empirically Pruned Step Sampling

PARTIAL · B False · POSSIBLE_OVERLAP

Fast F5-TTS accelerates original F5-TTS fourfold with pruned sampling.

- 1. review · No material evidence gap remains: the facts cover the target description, the authors' direct inspection/use of F5-TTS, and the reported speed comparison against the original F5-TTS. The remaining visible sources concern E2 TTS consistency or a future code-release statement, not a distinct F5-TTS claim. · ['use_action_missing', 'comparison_object_missing']
- 2. read_section:4.3. Results · Need the explicit comparison object and any qualification for the F5-TTS baseline; the visible speed-comparison sentence was rejected for a missing comparison object. · []
- 3. finish · Remaining gap: no submittable sentence supplies a target-specific advantage (the 4x speedup and RTF 0.030 claims attribute gains to Fast F5-TTS/EPSS, not to F5-TTS), and the earlier BENCHMARK_COMPARISON attempt from S3 was declined; the corroborating comparison sentences (anchors 27, 31) are index context only, not direct sources, so no further material claim can be added. · ['joint_behavior_unresolved', 'negated_or_hypothetical', 'unresolved_at_close']

BACKGROUND_MENTION · p.2 · F5-TTS is described as a fully non-autoregressive TTS system based on flow matching with optimal transport and a diffusion transformer (DiT).

> F5-TTS is a fully NAR TTS system based on FM-OT with diffusion transformer (DiT) [23].

## F5-TTS · 11 · C387 · DiTReducio: A Training-Free Acceleration for DiT-Based TTS via Progressive Calibration

PARTIAL · B False · UNKNOWN

DiTReducio evaluated on F5-TTS, reducing FLOPs and improving RTF.

- 1. read_page:7 · The measured outcomes for F5-TTS under DiTReducio (RTF speedup and quality at the optimal threshold T4) and its threshold sensitivity relative to MegaTTS 3 are only in page-7 prose/table anchors, not yet in citable marked sentences; page 7 could supply or qualify those results. · ['joint_behavior_unresolved', 'specific_resource_missing', 'current_actor_required']
- 2. read_section:4.2 Results · Need a citable, F5-TTS-specific outcome sentence: DiTReducio's speedup/quality at T4 and threshold sensitivity for F5-TTS versus MegaTTS 3, to decide whether to submit a PERFORMANCE_VALIDATION or joint ACTUAL_USE fact. · ['facts:list_required']
- 3. review · No material gap remains for the target's role: F5-TTS is used as one of the two DiT-TTS test models, its LibriSpeech-PC test-clean evaluation protocol is followed, and the authors jointly run MOS on F5-TTS and MegaTTS 3 at T0/T4. The remaining F5-TTS-specific numbers (1.37x speedup at T4, threshold sensitivity at 0.3, TS-only WER 23.06%) exist only in page-7/8 prose-table anchors that are not among the citable submit_ids, and the metric-adoption sentence (S4) was declined for an unspecified resource, so no further evidence from this citation could change the report. · ['joint_behavior_unresolved']
- 4. read_page:8 · Need a citable F5-TTS-specific outcome or limitation from the ablation results (e.g., BS-only quality, TS-only WER/degradation) to distinguish target-specific evidence from the joint evaluation sentences already declined. · []
- 5. finish · Stop: the only accepted fact is that the citing authors follow F5-TTS's LibriSpeech-PC-test-clean (1,127-sample) evaluation setup. The remaining direct sources are exhausted or refused — S1 and S3 report collective F5-TTS-plus-MegaTTS 3 outcomes (aggregate 75.4% FLOPs / 37.1% RTF gain; joint MOS at T0 and T4) that cannot be attributed to F5-TTS alone, S4's 'adopt the evaluation metrics from F5-TTS' names no specific resource, and S5 is a generic RTF-timing definition with no first-party action. The informative target-specific results (1.37x speedup at T4, quality loss at threshold 0.3, TS-only WER 23.06%) exist only in anchor passages that are not in submit_ids, so they cannot be cited. Material gap remaining: no citable F5-TTS-specific performance outcome or parent-method extension; this is missing evidence, not negative evidence about F5-TTS. · ['unresolved_at_close']

DATASET_REUSE · p.6 · The authors evaluate on the LibriSpeech-PC test-clean subset of 1,127 samples, following F5-TTS's evaluation data setup.

> Dataset & Task We utilize the LibriSpeech-PC-test-clean subset (Meister et al., 2023) comprising 1,127 samples, following F5-TTS.

## F5-TTS · 12 · C338 · Accelerating Diffusion Transformer-Based Text-to-Speech with Transformer Layer Caching

PARTIAL · B True · UNKNOWN

Integrates SmoothCache into F5-TTS to accelerate DiT inference.

- 1. read_context:S5 · Need the ablation outcome that follows the caching-vs-skipping comparison before deciding whether this is a material performance/limitation finding. · []
- 2. review · All five submit-able anchors (S1–S5) are covered: S1 gives an explicit positive assessment, S2 an explicit integration/use. The caching-vs-skipping ablation (S5 and linked context S10–S16) concerns the SmoothCache acceleration method, not a distinct F5-TTS property, so it yields no separate target fact; remaining pages (architecture figure caption S3, method-overview S4) add no new material claim. No material evidence gap remains. · ['current_actor_required']
- 3. anchor:18 · Need the marked conclusion sentence to confirm whether the citing study explicitly used or reused the F5-TTS base model without retraining, which would resolve the prior ACTUAL_USE rejection. · []
- 4. anchor:8 · Need the exact datasets the citing study shares with F5-TTS (LibriSpeech-PC test-clean and Seed-TTS test-en) to record dataset/protocol reuse against the target. · ['current_actor_required', 'negated_or_hypothetical']
- 5. anchor:14 · Need the concretely named object and first-party actor for the citing project's use of F5-TTS (the publicly available F5-TTS v1 base model with EMA weights), which the earlier S2/S4 attempts lacked, to record a supported model-use fact. · ['need_independent_anchor_or_joint']
- 6. finish · No material gap remains for the supported model-reuse and component-test claims; the ablation's exact quantitative outcomes and limitations are not in a direct submit source, so further reading would add detail but not change the conclusion. · ['current_actor_required', 'negated_or_hypothetical', 'unresolved_at_close']

POSITIVE_EVALUATION · p.2 · The citing paper characterizes F5-TTS as a streamlined yet effective approach.

> Building upon these, F5-TTS [15] offers a streamlined yet effective approach.

## F5-TTS · 13 · C63 · BED: Boundary and Expansion Driven Framework for Accelerating Speech Generation

PARTIAL · B False · UNKNOWN

BED retains F5-TTS flow-matching backbone for three-step synthesis.

- 1. anchor:9 · Anchor 9 suggests the corpus filtering protocol was followed from F5-TTS; reading it would establish whether this is a distinct protocol-reuse behavior or only a passing data-preparation remark. · ['current_actor_required', 'joint_behavior_unresolved', 'current_actor_required']
- 2. anchor:11 · Need an actor-named sentence for the citing authors' evaluation of BED on F5-TTS; anchor:11 ('We evaluate BED on two representative TTS generators: F5-TTS...') may yield a citable marked source naming the actor, replacing the rejected passive S2 claim. · []
- 3. read_section:4.1 Experimental Setup · Whether the authors train or retrain the F5-TTS backbone with BED on Emilia (and with how many steps) is unresolved; section 4.1 could establish a training/retraining behavior distinct from inference-time component reuse, otherwise the report rests only on evaluation, component reuse, protocol reuse, and metric comparisons. · ['use_action_missing', 'current_actor_required', 'current_actor_required', 'current_actor_required']
- 4. read_context:S2 · Need an active, actor-named sentence establishing who retains or retrains the F5-TTS backbone and text/reference conditions; the marked S2 sentence is passive and cannot attribute the action. · []
- 5. read_context:S9 · Need the sentence(s) immediately following S9 to check whether the authors report a concrete outcome or qualification for evaluating BED on F5-TTS, so the component-test action can be bound to its result rather than asserted alone. · ['joint_behavior_unresolved']
- 6. read_page:10 · Need an active, actor-named statement in the results section (e.g., that the authors train/retrain or evaluate F5-TTS with BED and what outcome followed); visible anchors were passive or collective and their claims were already declined. · []
- 7. anchor:13 · Need the exact marked wording and local context of the conclusion's joint F5-TTS/DiTAR comparison to decide whether it supports a jointly attributed benchmark comparison or is only a redundant collective claim. · []
- 8. finish · The joint F5-TTS testbed use and its explicit future-work limitation are captured; no distinct remaining source is likely to change the conclusion. · ['joint_behavior_unresolved']

BACKGROUND_MENTION · p.5 · For F5-TTS, the conditioning input c includes text and reference-speech conditions.

> For F5-TTS, c includes text and reference-speech conditions; for the DiTAR-style Flow Matching model, c includes the language-model hidden state, previous continuous speech tokens, and other local acoustic context.

## F5-TTS · 14 · C490 · PFluxTTS: Hybrid Flow-Matching TTS with Robust Cross-Lingual Voice Cloning and Inference-Time Model Fusion

PARTIAL · B False · UNKNOWN

PFluxTTS follows F5-TTS decoder, filler-token and CFM design.

- 1. read_section:1. INTRODUCTION · Need a direct marked sentence for the F5-TTS ConvNeXt positive assessment at anchor:2; the current excerpt is navigation only. · ['negated_or_hypothetical', 'current_actor_required', 'current_actor_required']
- 2. anchor:2 · Read anchor 2 to obtain the exact complete sentence and evaluative phrase for F5-TTS's ConvNeXt-based text representation; this could add a distinct positive assessment by the citing authors, which is a material remaining gap. · []
- 3. read_context:S16 · S16 ends mid-sentence with a comma, so a contrasting limitation may follow; reading its context is needed to capture the full qualification before settling the assessment. · ["beneficiary:Input should be 'target', 'citing' or 'other'"]
- 4. read_section:3.2. Results · Need an explicit statement on whether the F5-TTS baseline was actually run using its official code/model and under which evaluation conditions; the footnote URL alone is insufficient to support CODE_REUSE or MODEL_REUSE. · []
- 5. search_document · Search for an explicit statement that PFluxTTS ran the F5-TTS baseline using its official code, checkpoint, or implementation; the footnote URL and benchmark table alone do not establish CODE_REUSE or MODEL_REUSE. · []
- 6. review · No further action is likely to change the report: the only remaining material gaps are that the paper never states whether the F5-TTS baseline was actually run with its released code/checkpoint (the footnote URL is navigation only, not evidence of CODE_REUSE or MODEL_REUSE), and F5-TTS's per-system cross-lingual WER/SMOS values appear only inside a table (S5), which alone cannot support a numeric negative claim; the earlier prose comparisons involving F5-TTS (S1, S4) were already declined on attribution grounds and are not re-proposed. This is a missing-evidence gap, not evidence that the baseline was not run. · ['negated_or_hypothetical', 'outcome:need_id_and_quote']
- 7. finish · Remaining gap: the paper never states that the F5-TTS baseline was run with its released code or checkpoints (footnote URLs and the S5 table row are navigation/tabular only), so no CODE_REUSE/MODEL_REUSE or numeric per-system negative claim can be supported; this is missing evidence, not evidence the baseline was not run. Distinct remaining material evidence would be an explicit statement of baseline execution conditions or a prose report of F5-TTS's cross-lingual WER/SMOS. · ['unchanged_rejection', 'unchanged_rejection', 'unresolved_at_close']

PROTOCOL_REUSE · p.2 · During training, PFluxTTS follows F5-TTS by sampling a random 1–6 s crop from the reference audio as the acoustic prompt and masking the same span in the target mel to avoid content leakage.

> reference audio as the acoustic prompt; the same span is masked in the target mel to avoid content leakage, following F5-TTS [7].

## F5-TTS · 15 · C303 · UmbraTTS: Adapting Text-to-Speech to Environmental Contexts with Flow Matching

PARTIAL · B True · UNKNOWN

UmbraTTS follows F5-TTS framework for environmental-aware generation.

- 1. read_context:S3 · The paired human evaluation against F5-TTS is described, but no result is visible; its context may show which system participants preferred. · ["beneficiary:Input should be 'target', 'citing' or 'other'", 'comparison_object_missing']
- 2. read_section:3. Proposed Method · Section 3 may state a concrete architectural change to F5-TTS for environmental conditioning, which would support METHOD_EXTENSION beyond the saved adoption. · []
- 3. read_section:4.2. Qualitative Human Evaluation · The saved facts cover adoption and use of F5-TTS, but the 30-sample paired human evaluation described in S3 has no visible outcome; Section 4.2 may contain a marked result sentence showing which system (UmbraTTS vs. F5-TTS with post-hoc background mixing) was preferred or how they compared. · []
- 4. review · The comparison setup is captured, but the paired A/B result is only visible in unlinked context (87.89% preferred UmbraTTS); without a context_to_anchor link it cannot be submitted as a linked outcome. No further read is likely to yield a distinct direct-source claim, since the relevant context and section reads are exhausted. · ['unchanged_rejection']
- 5. finish · Stopping: no further marked source remains; the A/B preference result (87.89% for UmbraTTS) is only in unlinked context, so the exact comparative outcome is left unresolved rather than attributed. · ['modification_missing', 'unchanged_rejection', 'unresolved_at_close']

METHOD_ADOPTION · p.2 · The UmbraTTS authors follow the F5-TTS framework as the basis for their advanced architecture for environmental conditioning.

> Following the F5-TTS framework (Chen et al., 2024), which demonstrated the effectiveness of flow matching for textto-speech, we propose an advanced architecture for environmental conditioning.

ACTUAL_USE · p.4 · UmbraTTS uses F5-TTS to synthesize speech from text and then mixes that speech with real background recordings.

> Specifically, we use F5-TTS (Chen et al., 2024) to synthesize speech from text and then mix it with real background recordings.

POSITIVE_EVALUATION · p.2 · The UmbraTTS authors credit F5-TTS with demonstrating the effectiveness of flow matching for text-to-speech.

> Following the F5-TTS framework (Chen et al., 2024), which demonstrated the effectiveness of flow matching for textto-speech, we propose an advanced architecture for environmental conditioning.

## F5-TTS · 16 · C474 · DAIEN-TTS: Disentangled Audio Infilling for Environment-Aware Text-to-Speech Synthesis

PARTIAL · B False · UNKNOWN

DAIEN-TTS built upon F5-TTS, outperforming it under environmental prompts.

- 1. anchor:8 · What exact baseline retraining protocol and result are reported for F5-TTS on LibriTTS? · ['current_actor_required', 'use_action_missing', 'current_actor_required']
- 2. read_section:4.1. Evaluation with Silence Environment Prompts · Need a marked sentence reporting the observed limitation that F5-TTS is sensitive to background environment under environmental speaker prompts (anchor:12) to record a distinct negative finding; reading section 4.1 should confirm whether that limitation is explicitly stated by the citing authors. · ['current_actor_required', 'training_action_missing']
- 3. anchor:7 · Read anchor:7 to confirm whether DAIEN-TTS explicitly follows F5-TTS's training strategy (600k steps, same setup), which would support a distinct PROTOCOL_REUSE fact; if not stated as a direct current-actor claim, stop with that gap. · ['current_actor_required']
- 4. anchor:11 · Need the marked clean-speaker-prompt assessment of F5-TTS to record a distinct positive evaluation; the environmental-prompt limitation remains for anchor:12. · []
- 5. anchor:14 · Need the exact marked sentence at anchor:14 to decide whether the clean-speaker-prompt comparison against F5-TTS is a distinct, explicitly attributed result; S21/S22 already covers the clean-to-environmental-prompt tradeoff. · ["beneficiary:Input should be 'target', 'citing' or 'other'"]
- 6. review · No material gap remains that further reading could resolve without repeating declined claims: F5-TTS's clean-prompt quality and its environmental-prompt limitation are captured in one fact, and the comparative results against F5-TTS (S1, S23) were already declined/unsupported as target-favorable evidence. · ['advantage_unresolved']
- 7. finish · Submitting the unused direct clean-prompt comparison from S23. No material evidence gap remains for a distinct conclusion; exact numeric margins in the tables are the only detail that could further refine it. · ['negated_or_hypothetical', 'unresolved_at_close']

ACTUAL_USE · p.3 · For their baseline systems, the authors employed F5-TTS and trained it on the LibriTTS dataset for 600k steps, using it as a comparison baseline.

> For baseline systems, we employed F5-TTS and trained it on the LibriTTS dataset for 600k steps.

PROTOCOL_REUSE · p.3 · The authors trained both DAIEN-TTS modules for 600k steps with a batch size of 102,800 audio frames on 24 NVIDIA V100 32G GPUs, following the same training strategy as F5-TTS.

> for 600k steps with a batch size of 102,800 audio frames on 24 NVIDIA V100 32G GPUs, following the same training strategy as F5-TTS.

## F5-TTS · 17 · C493 · EmoSteer-TTS: Fine-Grained and Training-Free Emotion-Controllable Text-to-Speech via Activation Steering

REJECTED · B False · UNKNOWN

EmoSteer-TTS training-free steering integrated into F5-TTS and others.

- 1. read_section:C.2 HARDWARE AND SOFTWARE CONFIGURATIONS · Read Appendix C.2 because the visible GitHub links only show software references; a direct statement that the authors used or retrained F5-TTS's official code/checkpoints would add a distinct CODE_REUSE/MODEL_REUSE fact. Without that, the current facts already cover actual analysis, integration, and reported outcomes. · ['use_action_missing', 'current_actor_required', 'joint_behavior_unresolved']
- 2. read_section:4.1 DATASETS AND MODELS · Remaining gap: the definite first-person statement that the authors actually enhance F5-TTS (with CosyVoice2 and E2-TTS) using their method is at anchor 4/section 4.1 but not yet a marked source ID; reading section 4.1 would secure that joint use fact. · ['current_actor_required']
- 3. anchor:4 · Need a marked source ID for anchor 4's first-person sentence 'We enhance three SOTA flow matching-based TTS models (F5-TTS, CosyVoice2, E2-TTS) using our proposed method...' to support a joint ACTUAL_USE with the complete clause; opening it determines whether the collective behavior is unambiguously attributed to the citing authors. · []
- 4. review · Remaining gap: only collective/joint usage of F5-TTS is marked; no F5-TTS-specific improvement, limitation, or per-model outcome is available as a direct-source sentence, and the per-model experimental settings appear only in unmarked anchors that cannot serve as submission sources. · ['joint_behavior_unresolved']
- 5. finish · Stop: the only direct sources are group-level statements covering F5-TTS jointly with E2-TTS and CosyVoice2; no marked sentence gives an F5-TTS-specific outcome whose actor is unambiguous (the WER 2.79 / S-SIM 0.66-0.65 sentence in S4 uses an ambiguous 'it' and was declined). Evidence that would change this: a marked sentence naming 'EmoSteer-TTS+F5-TTS' with its own metric, or a first-person per-model steering/retraining configuration. · ['unchanged_rejection', 'unchanged_rejection', 'unresolved_at_close']

## F5-TTS · 18 · C487 · PoDAR: Power-Decoupled Audio Representation for Generative Modeling

PARTIAL · B False · UNKNOWN

PoDAR uses F5-TTS generator, modifying projections and improving speaker similarity/UTMOS.

- 1. read_section:7 CONCLUSION · Need the exact source sentence showing whether PoDAR retrained F5-TTS from its official implementation and whether code reuse is explicit; current visible evidence only establishes recipe-following and generator use. · ['inheritance_missing', 'current_actor_required', 'current_actor_required']
- 2. anchor:8 · Need the full marked sentence in section 7 to determine whether the F5-TTS generator is separately named as re-trained from its official open-source implementation (supporting CODE_REUSE/BASELINE_RETRAINING) or only appears in an inseparable joint list that cannot be attributed to F5-TTS alone. · []
- 3. review · Saved facts cover PoDAR's use of F5-TTS as its generator and reuse of F5-TTS's evaluation protocol (WER, SIM-o). Remaining gap: whether PoDAR actually reused F5-TTS's own open-source generator code — S18 states jointly that 'both autoencoder baselines and the generator are re-trained from open-source implementations, stable-audio-tools and F5-TTS', and the Appendix A license table (anchor:9) lists F5-TTS generator code, but both are inseparable/grouped sources, so CODE_REUSE and BASELINE_RETRAINING cannot be attributed to F5-TTS alone without inventing an antecedent; the reported 2x convergence acceleration and +0.055 SIM / +0.22 UTMOS (S2, S12) are benefits of PoDAR's decoupling, not assessments of F5-TTS, so no positive evaluation of the target is supportable. · ['inheritance_missing']
- 4. anchor:6 · Need the exact marked sentence and context for the WER comparison against the ground-truth WER reported in Chen et al. (2025) (page 8, 5.2 Generator Results) to decide whether a distinct BENCHMARK_COMPARISON fact is supportable; all other visible sources are either already saved, declined (S1/S2/S3/S5), or inseparable joint lists (S18). · []
- 5. finish · Remaining leads cannot change any material claim: S2/S19 report PoDAR's own convergence, SIM-o and UTMOS gains (whose results improved, not a target assessment), so they are not evidence about F5-TTS; S18's retraining sentence is a jointly phrased list whose mapping onto the generator alone cannot be safely attributed, and the appendices' license/label entries (anchor:9, anchor:10) are tables or bare labels insufficient on their own. Missing evidence would be a self-contained sentence with a single explicit subject stating that the F5-TTS generator was re-trained from F5-TTS's own released code (supporting CODE_REUSE/BASELINE_RETRAINING) or that F5-TTS itself was credited with an advantage; no visible passage provides that, so I stop rather than prove absence. · ['inheritance_missing', 'unresolved_at_close']

ACTUAL_USE · p.5 · PoDAR uses F5-TTS as the text-to-speech generator, adapted to operate on continuous autoencoder latents introduced in Section 4.1.

> We use F5-TTS (Chen et al., 2025) as the text-to-speech generator, adapted to operate on the continuous autoencoder latents introduced in Section 4.1.

PROTOCOL_REUSE · p.6 · PoDAR evaluates generated speech following F5-TTS's protocol, including WER and speaker similarity (SIM-o).

> We evaluate generated speech following the same protocol mentioned in F5-TTS (Chen et al., 2025), which includes WER and speaker similarity (SIM-o).

## F5-TTS · 19 · C172 · Chaboom at ImageCLEF 2026 Deepfake Task: Multimodal Deepfake Detection and Generation

PARTIAL · B True · UNKNOWN

Selected F5-TTS for final implementation due to superior zero-shot cloning.

- 1. review · Stop: direct use for speech synthesis and the stated selection advantage are supported. A first-party quantitative comparison of F5-TTS against alternatives, or an explicit F5-TTS limitation, would change the assessment, but none is visible; the surrogate-detector accuracy concerns the detector rather than target quality. · ['use_action_missing']
- 2. anchor:3 · Need a direct first-party use sentence for F5-TTS in the audio-generation pipeline; S4 lacked an explicit use action. · []
- 3. finish · No material evidence gap remains: S7 explicitly shows first-party use of F5-TTS for audio generation, and S2 is a distinct detector-accuracy result on F5-TTS samples; S5's selection claim is already covered by the saved evaluation and S3 is background. Further reading would only refine API/post-processing details. · ['validation_missing']

POSITIVE_EVALUATION · p.7 · The citing authors selected F5-TTS for their final implementation because of its superior zero-shot voice cloning with single reference samples.

> ally 6–10 seconds) and higher computational resources, making it less suitable for our single-reference constraint. • F5-TTS [11]: Selected for final implementation due to superior zero-shot voice cloning with single reference samples, open-source availability (MIT license for code, CC-BY-NC-4.0 for

ACTUAL_USE · p.7 · The authors employ F5-TTS, a flow-matching-based text-to-speech model with zero-shot voice cloning capabilities, for audio generation.

> We employ F5-TTS [11], a flow-matching-based text-to-speech model with zero-shot voice cloning capabilities, for audio generation.

## F5-TTS · 20 · C53 · Cross-Lingual F5-TTS: Towards Language-Agnostic Voice Cloning and Speech Synthesis

FINISHED · B False · POSSIBLE_OVERLAP

Cross-Lingual F5-TTS uses F5-TTS-Base and follows its evaluation/inference settings.

- 1. anchor:8 · Need the linked evaluation outcome in anchor:8 to determine whether the paper reports comparable performance to F5-TTS on Seed-TTS-eval and LibriSpeech-PC and any cross-lingual gain; current facts cover adoption, protocol reuse, inference settings, and baseline choice. · ['inheritance_missing', 'specific_resource_missing', 'conflicting:check_subject_F5-TTS-Base']
- 2. anchor:13 · Need the marked sentence at anchor:13 to confirm whether the citing authors explicitly modified the F5-TTS framework (word-boundary input) so a METHOD_EXTENSION with exact modification wording can be recorded instead of a bare adoption claim. · []
- 3. read_page:4 · Need the marked sentence at anchor:23 to capture the explicit tradeoff: the transcript-free cross-lingual variant shows reduced transfer of subtle speaker characteristics such as accents and emotions compared to the original F5-TTS, which is a distinct material comparison not yet saved. · ['inheritance_missing']
- 4. anchor:23 · Need the marked sentence at anchor:23 to record the explicit tradeoff that the transcript-free cross-lingual variant transfers subtle speaker characteristics (accents, emotions) less well than the original F5-TTS — a distinct comparison direction not yet saved; the prior read of page 4 produced no new anchors. · []
- 5. finish · No material gap remains for a further read: the only distinct unused anchor with a substantive, non-redundant finding is the accent/emotion transfer tradeoff now submitted (S19). Remaining anchors are either refused (S5 method adoption, S1 protocol reuse, S10 extension, S3 subject conflict), mere future-work intent (S4), or restate already-saved comparable performance; further browsing is unlikely to change a material claim. · []

ACTUAL_USE · p.3 · For inference, the citing work follows the standard F5-TTS settings: Euler ODE solver with 32 function evaluations (NFE = 32), CFG strength 2.0, sway sampling coefficient -1.0, and a pre-trained Vocos vocoder.

> For inference, we follow the standard F5-TTS settings using Euler ODE solver with 32 function evaluations (NFE = 32), CFG strength 2.0, sway sampling coefficient -1.0, and pre-trained Vocos [19] as the vocoder.

BENCHMARK_COMPARISON · p.1 · Cross-Lingual F5-TTS reports comparable performance to F5-TTS on both LibriSpeech-PC test-clean and Seed-TTS-eval, while extending the capability to cross-lingual scenarios.

> Our approach achieves comparable performance to F5-TTS on LibriSpeech-PC test-clean and Seed-TTS-eval, while successfully extending its capabilities to cross-lingual scenarios with promising results. 1

BENCHMARK_COMPARISON · p.4 · The citing authors report that Cross-Lingual F5-TTS's transcript-free cross-lingual approach shows reduced capability in transferring subtle speaker characteristics such as accents and emotions compared with the original F5-TTS, a tradeoff of dropping audio prompt transcripts.

> hows reduced capability in transferring subtle speaker characteristics such as accents and emotions compared to the original F5-TTS.

## META-GUI · 1 · C83 · Agent-Initiated Interaction in Phone UI Automation

PARTIAL · B False · UNKNOWN

Verified Dagan paper credits target model/dataset for multi-turn automation; notes limited app diversity.

- 1. read_context:S1 · Confirm whether the immediately following sentence about limited app/interaction diversity refers specifically to META-GUI’s dataset, so the limitation can be attributed correctly. · []
- 2. review · Stop: the visible evidence gives a background mention plus a dataset-diversity limitation for META-GUI, and only a generic grouped characterization of UI-based automation; no material evidence shows the citing authors actually used, retrained, or adapted META-GUI. Evidence of direct use or adoption would change that conclusion. · ['no_criticism']
- 3. finish · No material gap remains for the supported claims: the visible evidence contains only background citations and grouped motivation, not direct use, retraining, or comparative evaluation of META-GUI. A direct marked source evaluating META-GUI's dataset diversity would be needed to support the limitation seen only in context. · ['unresolved_at_close']

BACKGROUND_MENTION · p.2 · A cited group including META-GUI is associated with UI-based task automation, which offers greater generality and adaptability but faces challenges in generalizing to complex tasks across diverse apps.

> ons, offering greater generality and adaptability but facing challenges in generalizing to complex tasks across diverse apps [16, 20, 25].

BACKGROUND_MENTION · p.3 · Sun et al. [16] introduced META-GUI as a model and dataset for phone UI automation tasks involving multi-turn conversations.

> Sun et al. [16] introduced a model and dataset for phone UI automation tasks involving multi-turn conversations.

BACKGROUND_MENTION · p.2 · The citing paper groups META-GUI with [17,20] in support of the claim that many tasks require user interaction to gather additional information, confirm sensitive actions, or clarify ambiguous instructions.

> ser for purposes such as gathering additional information, confirming sensitive actions or clarifying ambiguous instructions [16, 17, 20].

## META-GUI · 2 · C20 · GUI-World: A Video Benchmark and Dataset for Multimodal GUI-oriented Understanding

PARTIAL · B False · UNKNOWN

Verified Gao-authored work uses MetaGUI as high-quality GUI content for fine-tuning dataset.

- 1. read_section:C.1 FINE-TUNE DATASET CONSTRUCTION · Whether GUI-World explicitly reuses META-GUI data for fine-tuning, and under what role and conditions. · []
- 2. read_context:S4 · Need surrounding text to determine whether GUI-World explicitly reused META-GUI data for fine-tuning or only lists it as high-quality GUI content. · []
- 3. read_section:5 RELATED WORK · Whether GUI-World gives META-GUI a standalone description or assessment in Related Work, beyond the grouped mobile-GUI citation list. · []
- 4. read_context:S1 · Does the immediate context around the standalone 'MetaGUI (Sun et al., 2022)' passage show GUI-World actually used META-GUI data for fine-tuning, or is it only a listed source/resource? · []
- 5. review · Remaining gap: the marked clause in C.1 is a fragment, so the governing verb (e.g., 'collect' versus merely 'list') is not self-contained; reuse is inferred from the contiguous context and the subsequent GPT-4V captioning step. A fuller page-25 sentence with that verb, or any results section comparing against META-GUI, could change this. Otherwise no material gap remains. · ['outcome:copy_immediately_following_sentence']
- 6. finish · Remaining gap: the page-25 C.1 clause naming MetaGUI is a sentence fragment with no governing verb, so whether GUI-World actually harvested or reused META-GUI data cannot be confirmed from a submittable anchor; only the collective related-work mention is safe. Further reading of C.1 would only help if a fuller sentence supplies that verb. · ['unresolved_at_close']

BACKGROUND_MENTION · p.10 · In its related work, GUI-World collectively names Sun et al. (2022) among research that has extensively covered mobile GUI environments.

>  and AitW (Rawles et al., 2023), which features 715k episodes of sequential images, research has extensively covered mobile (Sun et al., 2022; Li et al., 2020a; Zhang et al., 2023) and web GUI environments (L`u et al., 2024; Zhou et al., 2023; Yao et al., 2022; Koh et al., 2024; Liu et al., 2024b).

## META-GUI · 3 · C06 · Large Language Model-Brained GUI Agents: A Survey

PARTIAL · B False · UNKNOWN

Praises META-GUI as unique mobile TOD dataset, bypassing API-based controls via direct GUI interaction.

- 1. read_section:9.5 Mobile Agent Benchmarks · Section 9.5 may describe META-GUI's benchmark setup, metrics, or limitations and reveal a distinct evaluation claim not yet visible. · ['joint_behavior_unresolved']
- 2. search_document · Seeking a standalone non-joint use, evaluation, or concrete dataset detail for META-GUI beyond the already saved background mention and the declined joint CoCo-Agent use. · []
- 3. read_page:47 · S2 is a bare mention and S3's joint CoCo-Agent use was declined; checking page 47 context for any substantive detail about META-GUI (scale, cross-platform role, or evaluation) that could support a distinct non-joint fact rather than another background mention. · []
- 4. review · No material gap remains: the available evidence supports this explicit assessment but no distinct non-joint use, performance result, or linked outcome for META-GUI; further reading is unlikely to change the conclusion. · ["beneficiary:Input should be 'target', 'citing' or 'other'"]
- 5. finish · No further material gap is closable from visible sources: there is no independent performance result or non-joint use of META-GUI (S3's joint CoCo-Agent data use remains unresolved, S2 is a bare table mention), so only descriptive/evaluative coverage of the target's dataset contribution is available. · ['advantage_unresolved', 'unresolved_at_close']

BACKGROUND_MENTION · p.46 · The survey states that META-GUI provides a dataset for mobile task-oriented dialogue systems that enables direct interaction with mobile GUIs and bypasses API-based controls.

> In addition, META-GUI [357] provides a unique dataset for mobile task-oriented dialogue systems by enabling direct interaction with mobile GUIs, bypassing the need for API-based controls.

## META-GUI · 4 · C96 · Can Current Task-oriented Dialogue Models Automate Real-world Scenarios in the Wild?

FINISHED · B False · UNKNOWN

Credits target as deeply related WebTOD work, covering six TOD domains and visual element features.

- 1. read_context:S2 · Need the complete sentence identifying what visual features Sun et al. (2022) obtain element-level image features from. · []
- 2. read_page:7 · Need the complete sentence describing Sun et al. (2022)'s element-level image feature use in Section 4.3.2, including what those visual features are obtained from, to determine whether a stronger ACTUAL_USE or METHOD_EXTENSION claim is supported. · []
- 3. read_section:4.3.2 Direction 2: Using Visual Information · Need the complete text of the truncated marked sentence S2 about Sun et al. (2022) leveraging visual features with element-level image features, to see if it supports a distinct factual claim beyond the saved background mention. · []
- 4. finish · No material gap remains: the visible evidence supports only a background relation to Sun et al. (2022); S2 is a truncated method mention and S3 is a grouped prior-work list, so no citing-paper use, extension, or evaluation is evidenced. · []

BACKGROUND_MENTION · p.7 · Sun et al. (2022) is identified as a deeply related work of WebTOD.

> Sun et al. (2022) conduct a deeply related work of WebTOD.

## META-GUI · 5 · C23 · A Survey on (M)LLM-Based GUI Agents

FINISHED · B False · UNKNOWN

Describes META-GUI's Faster R-CNN/BERT multimodal fusion and task-execution plus dialogue data.

- 1. finish · The visible survey evidence only describes META-GUI's dataset and feature-extraction architecture plus a shared evaluation approach; it shows no citing-work adoption, benchmark result, or target-specific performance assessment. An explicit passage showing use, retraining, or measured performance would be needed to change the background-only conclusion. · []

BACKGROUND_MENTION · p.19 · The survey states that META-GUI provides task execution trajectories and associated dialogue data on the Android platform.

> META-GUI [181] provides task execution trajectories and associated dialogue data on the Android platform.

BACKGROUND_MENTION · p.6 · The survey describes META-GUI as using Faster R-CNN to extract image features from UI pages and BERT to extract text features, then merging the different modal features for training.

> Another early work is META-GUI [90], which uses Faster R-CNN [91] to extract image features from UI pages and BERT [92] to extract text features, merging different modal features for training.

BACKGROUND_MENTION · p.19 · The survey describes Step-wise Action Match as a widely adopted evaluation approach that compares generated action sequences with ground truth to assess task completion, and cites both [49] and META-GUI [181] in that context.

> Step-wise Action Match, a widely adopted evaluation approach [49, 181], compares the action sequence generated by the agent with ground-truth to assess task completion.

## META-GUI · 6 · C21 · CoCo-Agent: A Comprehensive Cognitive MLLM Agent for Smartphone GUI Automation

PARTIAL · B False · UNKNOWN

Follows original META-GUI splits; describes m-BASH ROI pooling in BERT multi-task system.

- 1. read_context:S4 · Need resolve the subject and comparison basis of the reported META-GUI performance figure before using it. · []
- 2. anchor:2 · anchor:2 appears to be a grouped sentence stating that CoCo-Agent's experiments cover two benchmarks (AITW and META-GUI) with dialogues; I need its marked form to record a joint ACTUAL_USE with the exact clause before finishing. · ['validation_missing']
- 3. review · META-GUI use, its SMCalFlow origin, and its joint benchmark role in CoCo-Agent's experiments are covered. Remaining gap: whether CoCo-Agent reuses META-GUI's specific evaluation metrics/baseline protocol (page 5 anchors) is unattributed in submittable form, and the '12% action accuracy' gain (S1) remains declined because the comparison basis is unstated; no material claim changes without that. · ['joint_behavior_unresolved']
- 4. read_section:4.4 Main Results · Need the exact comparison basis and subject for the reported 12% META-GUI action-accuracy improvement, and whether CoCo-Agent reports a benchmark result against named baselines. · []
- 5. finish · No material gap remains resolvable from the available direct sources. META-GUI dataset reuse (splits) and its SMCalFlow origin are already saved from S2 and S5. S1 cannot support PERFORMANCE_VALIDATION because its 12% META-GUI action-accuracy claim lacks an unambiguous comparison basis; S17's joint benchmark use was declined as joint_behavior_unresolved; S3 concerns m-BASH (Sun 2022b), a different work; S4's 'performance improvement (79.05% AITW / 88.27% META-GUI)' appears in Limitations framing future work, not an achieved first-party result. The baseline-following passage (S7) cites Sun et al. 2022b (=m-BASH), not META-GUI (2022a), so it cannot be attributed to the target. Residual uncertainty—whether CoCo-Agent reused META-GUI's exact evaluation protocol (F1 for input text, BLEU for responses)—has no unambiguous first-party marked sentence, so further reading is unlikely to change any material claim. · ['unresolved_at_close']

DATASET_REUSE · p.12 · CoCo-Agent uses the META-GUI dataset and follows its original dataset splits for its experiments.

> For META-GUI, we follow the original dataset splits.

BACKGROUND_MENTION · p.9 · META-GUI is built upon the task-oriented dialogue dataset SMCalFlow (Andreas et al., 2020).

> The META-GUI is based on a taskoriented dialogue dataset, SMCalFlow (Andreas et al., 2020), crowdsourced on Amazon Mechanical Turk with qualification requirements.

## META-GUI · 7 · C59 · AFRAgent : An Adaptive Feature Renormalization Based High Resolution Aware GUI agent

PARTIAL · B False · UNKNOWN

Reuses Meta-GUI's original experimental settings and compares against m-BASH baseline.

- 1. read_page:6 · Need to check whether AFRAgent retrained m-BASH with its official code or only cited its numbers, and the exact training/evaluation protocol; S3's joint 'same settings as Meta-GUI and CoCo-Agent' can't be submitted alone under the joint-list restriction. · ['conflicting:check_subject_m-BASH']
- 2. search_document · Need one targeted check for a Meta-GUI-specific assessment or limitation (e.g., dataset scale/settings constraints) in the Analysis/Results discussion; the only remaining submit_ids evidence is S3's joint settings sentence (not independently attributable) and the S4 table (numbers only, insufficient alone). · []
- 3. review · The only unsubmitted anchors are the S4 results table (numbers only, insufficient without an evaluative sentence, and its m-BASH/-[40] subject conflicts with the Meta-GUI reference identity) and S2, which was already declined on that same conflicting-subject ground. No separate sentence crediting Meta-GUI itself with a benefit, limitation, or method change remains, so no material gap can be closed with the available evidence. · ['joint_behavior_unresolved']
- 4. read_context:S3 · Need the sentence immediately after S3 to determine whether AFRAgent explicitly trains or evaluates on Meta-GUI under those settings, which could resolve the joint-attribution issue. · []
- 5. read_page:7 · Need the prose around the Meta-GUI results table to see whether the authors explicitly report AFRAgent's outcome or only list table numbers; a table alone cannot support a result claim. · []
- 6. finish · Only the background dataset description is securely attributable to Meta-GUI. No further material claim is supported: the remaining Meta-GUI comparison sentence (S2) and shared-settings sentence (S3) were declined for unresolved attribution/joint behavior, and the results table (S4) cannot alone establish an authored result or evaluation claim. · ['unresolved_at_close']

BACKGROUND_MENTION · p.5 · AFRAgent describes Meta-GUI as a dataset of 1k episodes with 18k steps across 11 applications in 6 domains, including weather, calendar, and search.

> Datasets Meta-GUI [40] consists of 1k episodes with 18k steps across 11 applications in 6 domains, including weather, calendar, and search.

## META-GUI · 8 · C58 · OS-Kairos: Adaptive Interaction for MLLM-Powered GUI Agents

PARTIAL · B False · UNKNOWN

Credits precise task-oriented dialogue guidance; notes manual step identification limits scalability; evaluates on META-GUI.

- 1. review · No material evidence gap remains: Meta-GUI's joint use as an OS-Kairos evaluation benchmark, the citing authors' explicit scalability limitation about its manually identified guidance steps, and their privacy-safeguard note are all captured from visible anchors. Further reading is unlikely to change these conclusions. · ['no_criticism']
- 2. finish · No material gap remains for direct-source facts: joint benchmark use and privacy safeguards are saved, and S3 adds the effectiveness-dataset listing. The scalability criticism is visible only in context S5, not in a direct submit source, so it remains unasserted rather than independently supported. · ['unresolved_at_close']

ACTUAL_USE · p.2 · The OS-Kairos authors used Meta-GUI, jointly with AITZ, as the two GUI benchmarks on which they confirmed OS-Kairos's effectiveness, i.e., a first-party evaluation use of Meta-GUI.

> Also, we confirm OS-Kairos’s effectiveness on two well-established GUI benchmarks: Meta-GUI (Sun et al., 2022) and AITZ (Zhang et al., 2024b).

BACKGROUND_MENTION · p.10 · The citing authors note that Meta-GUI and AITZ, the two benchmarks they employed, implemented safeguards to protect privacy.

> The two benchmarks employed also implemented safeguards to protect privacy (Zhang et al., 2024b; Sun et al., 2022).

BACKGROUND_MENTION · p.3 · The citing authors describe Meta-GUI as proposed by Sun et al. (2022) and as leveraging precise guidance through task-oriented dialogue.

> Sun et al. (2022) proposed Meta-GUI that leverages precise guidance through task-oriented dialogue.

BACKGROUND_MENTION · p.3 · The citing authors list Meta-GUI alongside PixelHelp and AndroidWorld as examples of large-scale, diverse, and high-quality trajectory datasets for identifying action-prediction challenges in terms of effectiveness.

> atasets can identify challenges of action prediction in terms of effectiveness (e.g., PixelHelp (Li et al., 2020), Meta-GUI (Sun et al., 2022), and AndroidWorld (Rawles et al., 2024)), task complexity (e.g., Mobile-Bench (Deng et al., 2024) and GUI Odyssey (Lu et al., 2024)), and data-scaling (e.g.,

## META-GUI · 9 · C57 · Generalist Virtual Agents: A Survey on Autonomous Agents Across Digital Platforms

FINISHED · B False · UNKNOWN

Notes META-GUI introduced BLEU for response evaluation; describes static observation-action trajectories.

- 1. finish · All five visible anchors are covered and are purely descriptive/background: S1 and S3 characterize META-GUI's evaluation metric and environment, S5 gives a joint Numsum-step definition, while S2 is a bare table row (insufficient) and S4 is a fragmentary set-inclusion list. No visible passage shows the citing survey building on, retraining, adopting, or quantitatively benchmarking META-GUI, so no adoption/extension/comparison claim can be supported. No unread candidates or strongest unread sources remain to resolve that gap, so the material remaining evidence is absent rather than merely unread. · []

BACKGROUND_MENTION · p.8 · The citing survey describes META-GUI's environment as consisting of static observation-action trajectories, characterizing the target's interaction setting.

> The environment in META-GUI [40] consists of static observation-action trajectories.

BACKGROUND_MENTION · p.13 · The citing survey states that META-GUI introduces the BLEU Score to evaluate the Response Module of the agent, identifying the target's evaluation protocol.

> META-GUI [40] introduces the BLEU Score to evaluate the Response Module of the agent.

BACKGROUND_MENTION · p.13 · The citing survey jointly notes that META-GUI, WebShop-like works, and [12] define Numsum as the total number of steps taken by the agent.

> Other works define Numsum as the total number of steps taken by the agent [40], [34], [12].

## META-GUI · 10 · C34 · Mobile-Env: Building Qualified Evaluation Benchmarks for LLM-GUI Interaction

FINISHED · B False · COAUTHOR

Recognizes META-GUI for conversational GUI evaluation; critiques static step-wise exact-match protocols.

- 1. read_section:Dataset · Need the prose around the META-GUI table row to determine whether it supports a substantive dataset comparison rather than a table-only mention. · []
- 2. read_section:2.2 Qualified benchmarks · Need the prose criteria around the META-GUI table row and static-benchmark discussion to determine whether Mobile-Env makes a substantive, specific comparison about META-GUI beyond table-only classification. · []
- 3. finish · No material evidence of actual dataset/model reuse, method extension, or positive evaluation of META-GUI appears in the visible anchors; the available passages only place it in related-work classifications as a static benchmark/dataset and in conversational GUI-agent evaluation. Additional table details would not yield an independently attributable claim because tables alone are insufficient, so the remaining evidence gap is not material. · []

BACKGROUND_MENTION · p.4 · Mobile-Env's authors characterize most static benchmarks, a group that includes META-GUI [21], as simply performing step-wise evaluation by comparing the predicted actions with the reference action trajectory.

> Most static benchmarks [8, 21, 3, 17, 13, 11] simply perform step-wise evaluation by comparing the predicted actions with the reference action trajectory.

BACKGROUND_MENTION · p.4 · Mobile-Env's authors cite META-GUI [21] and [11] together in stating that supporting intermediate instructions is crucial for evaluating conversational GUI agents.

> Moreover, supporting intermediate instructions is crucial for evaluating conversational GUI agents [21, 11], enabling agents and users to communicate about task details and progress.

## META-GUI · 11 · C75 · MobiBench: Multi-Branch, Modular Benchmark for Mobile GUI Agents

FINISHED · B False · UNKNOWN

Classifies Meta-GUI as offline single-path benchmark; critiques golden-path-only evaluation.

- 1. read_section:5 Related Works · Need a source that discusses META-GUI specifically (dataset/model/method contributions, any explicit comparison or limitation), since the current anchors only place it in a grouped offline-benchmark list and a table row. · []
- 2. read_page:2 · Table 1 row for Meta-Gui is a table alone (insufficient); need explicit surrounding text stating what META-GUI lacks (apps, multi-path, etc.) to support a benchmark-comparison fact. · []
- 3. finish · Only background evidence exists: META-GUI is grouped with offline benchmarks that rely on static prerecorded screenshot datasets with a single ground-truth action (S1, already saved; S3 is a near-duplicate characterization in Section 2.2), and its Table 1 row is a table alone and thus insufficient to support a comparison claim. No visible passage attributes any method inheritance, dataset/model reuse, evaluation result, or target-specific assessment to META-GUI, and the Related Works and page-2 reads produced no further META-GUI-specific anchors. Further browsing would be absence-proving rather than resolving a concrete missing fact, so I stop; the remaining gap is a citing-paper statement explicitly describing what META-GUI lacks or how it was used. · []

BACKGROUND_MENTION · p.1 · The MobiBench authors group META-GUI [33] with other offline benchmarks ([3, 4, 18, 29, 33, 46, 54]) that they characterize as relying on static datasets where each step is paired with a single "correct" action and any deviation from the prerecorded "golden path" is treated as failure.

> Offline benchmarks [3, 4, 18, 29, 33, 46, 54] rely on static datasets where each step is paired with a single "correct" action, treating any deviation from this prerecorded "golden path" as failure.

## META-GUI · 12 · C32 · LlamaTouch: A Faithful and Scalable Testbed for Mobile UI Task Automation

FINISHED · B False · UNKNOWN

Cites META-GUI among exact-action-match datasets, arguing static matching misses true capabilities.

- 1. read_page:3 · Table 1 lists META-GUI as supporting only one of four capabilities; page 3 is needed to identify what the four check columns denote (e.g. real device execution, dynamic state, faithful evaluation) so a concrete benchmark-comparison claim about META-GUI can be grounded in text rather than the table alone. · []
- 2. finish · Only background classifications were available for META-GUI: the table row (S3) reporting its capability checks cannot be turned into a BENCHMARK_COMPARISON because the per-column mapping is unverified and tables alone are insufficient, and the remaining grouped lists (e.g., concrete-coordinate action space) are either non-submittable anchors or redundant with the saved exact-action-match and dataset-state criticisms. No source shows LlamaTouch actually using, extending, or evaluating META-GUI, so no material evidence gap remains that further reading could close. · []

BACKGROUND_MENTION · p.2 · LlamaTouch lists META-GUI [26] among the prior works whose most popular evaluation approach is exact action match on established datasets.

> (2) The most popular approach used in most prior work [15, 25, 26, 30, 35, 37] is exact action match on established datasets, akin to traditional machine learning evaluations.

BACKGROUND_MENTION · p.3 · LlamaTouch classifies META-GUI [26] among learning-based mobile agents that learn from previous interaction traces but whose capabilities remain confined by their training data.

> (2) Learning-based agents [18, 25, 26, 37] utilize deep learning techniques to learn from previous mobile interaction traces, but their capabilities are still confined by their training data.

BACKGROUND_MENTION · p.2 · LlamaTouch groups META-GUI [26] with other dataset-based works [18, 25] in arguing that evaluating mobile agents on deterministic smartphone states from datasets cannot uncover their true capabilities.

> , simply evaluating mobile agents using deterministic smartphone states from datasets cannot uncover their true capabilities [18, 25, 26].

BACKGROUND_MENTION · p.3 · LlamaTouch groups META-GUI [26] among widely-used controllers that are deep learning models tailored for specific applications, alongside LLM and multi-modal LLM controllers.

> Widely-used controllers include deep learning models tailored for specific applications [18, 25, 26, 37], LLMs (e.g., GPT-4, Llama) [16, 29, 30], and multi-modality LLMs (e.g., GPT-4V) [15, 35, 36].

## META-GUI · 13 · C55 · GUI-Robust: A Comprehensive Dataset for Testing GUI Agent Robustness in Real-World Anomalies

FINISHED · B False · UNKNOWN

Focuses META-GUI on multi-turn dialogue interactions, distinguishing it from static mobile datasets.

- 1. finish · No material gap remains from the visible anchors: they only characterize META-GUI as a multi-turn dialog benchmark, with no evidence of use, extension, or evaluation. A later passage explicitly training or testing on META-GUI could change the conclusion. · []

BACKGROUND_MENTION · p.2 · The citing paper describes META-GUI as focusing on multi-turn dialog interactions when reviewing GUI benchmarks.

> META-GUI[21] focuses on multi-turn dialog interactions.

## META-GUI · 14 · C18 · Large Language Models Empowered Personalized Web Agents

FINISHED · B False · UNKNOWN

Credits META-GUI dataset for automating mobile apps following conversational user instructions.

- 1. finish · The visible evidence only describes META-GUI's dataset in related work; no citing-paper-specific use, benchmark comparison, or evaluation of META-GUI is supported. A later passage explicitly reporting such use or results could change the conclusion. · []

BACKGROUND_MENTION · p.3 · META-GUI introduced a dataset focused on automating actions in mobile apps following conversational user instructions.

> META-GUI [46] introduced a dataset focused on automating actions in mobile apps following conversational user instructions.

## META-GUI · 15 · C50 · Mobile-Bench-v2: A More Realistic and Comprehensive Benchmark for VLM-based Mobile Agents

FINISHED · B False · UNKNOWN

Notes Meta-GUI provides multi-round dialogue tasks among mobile agent benchmarks.

- 1. search_document · search_document · []
- 2. finish · Only citation context is a related-work benchmark listing ('Meta-GUI provides tasks for multi-round dialogues'), already saved as BACKGROUND_MENTION; S2 is a redundant grouped duplicate and the document search for 'meta-gui' is exhausted with no experimental, training, or evaluation use, so no material evidence gap remains beyond an absence of any adoption/use claim the paper does not make. · []

BACKGROUND_MENTION · p.4 · META-GUI is described in the related-work discussion of mobile-agent benchmarks as providing tasks for multi-round dialogues.

> Meta-GUI [48] provides tasks for multi-round dialogues.

## META-GUI · 16 · C67 · Atomic-to-Compositional Generalization for Mobile Agents with A New Benchmark and Scheduling System

FINISHED · B False · UNKNOWN

Notes Meta-GUI provides annotated GUI data with training/test splits for offline evaluation.

- 1. search_document · Does the citing paper actually use, evaluate on, or compare against Meta-GUI beyond this grouped background mention? · []
- 2. finish · No material evidence gap remains: the only visible anchor is the grouped background list mentioning Meta-GUI, already saved, and the document search for Meta-GUI returned no other occurrence, so there is no evidence the citing authors used, evaluated on, or compared against it. · []

BACKGROUND_MENTION · p.4 · The citing authors list Meta-GUI alongside Android-in-the-Wild, AndroidControl, and Mind2Web as benchmarks that provide large-scale annotated GUI data split into training and test sets for offline evaluation.

> Benchmarks like Android-in-the-Wild [16], AndroidControl [19], Meta-GUI [50] and Mind2Web [51] provide large-scale annotated GUI data split into training and test sets for offline evaluation.

## META-GUI · 17 · C15 · ScreenAgent: A Vision Language Model-driven Computer Control Agent

FINISHED · B False · UNKNOWN

Describes META-GUI as dataset for training a multimodal conversational agent on mobile GUI.

- 1. read_page:2 · Need the surrounding paragraph of the META-GUI citation to determine whether ScreenAgent states any use, comparison, limitation or extension relative to META-GUI, rather than only a background mention. · []
- 2. search_document · No evidence yet that ScreenAgent uses, evaluates on, or extends META-GUI; check whether the dataset appears beyond this background citation. · []
- 3. read_page:3 · Check the Related Work section for any concrete statement about META-GUI beyond the background dataset description (e.g., comparison, limitation, or reuse). · []
- 4. finish · Stop: the available META-GUI anchor supports only a background dataset description. No marked passage shows ScreenAgent using, extending, comparing against, or evaluating on META-GUI. A material claim would require a specific marked sentence describing such action or outcome. · []

BACKGROUND_MENTION · p.2 · META-GUI is described as a dataset for training a multi-modal conversational agent on mobile GUI.

> META-GUI [Sun et al., 2022] is a dataset for training a multi-modal conversational agent on mobile GUI.

## META-GUI · 18 · C04 · AutoDroid: LLM-powered Task Automation in Android

PARTIAL · B False · UNKNOWN

Uses META-GUI conversational agent as main baseline, retraining on MoTiF; LLM outperforms.

- 1. review · No material evidence gap remains for the core citation relationship: META-GUI is used and retrained as a baseline and is outperformed by larger LLMs. A target-specific non-collective limitation beyond that would require evidence isolating META-GUI from grouped citations. · ['current_actor_required']
- 2. read_section:6.3 Task Completion Rate · Looking for a first-party sentence reporting the concrete task-completion comparison between AutoDroid and the retrained META-GUI baseline; the current BENCHMARK_COMPARISON proposal on S1 was declined for lacking an explicit current actor, so a distinct, explicitly attributed result sentence is needed. · []
- 3. read_context:S1 · Need surrounding text to identify whether the authors themselves produced the benchmark comparison between LLM-based methods and the META-GUI model trained from scratch; if attribution remains passive, no comparison fact can be submitted. · []
- 4. read_context:S3 · The only strong remaining lead is whether the sentence 'LLM-based methods outperform the model trained from scratch [35]' has surrounding text that explicitly names META-GUI as the underperforming baseline (which would make a negative/comparison fact submittable), or only continues the general, passively attributed remark. The earlier BENCHMARK_COMPARISON on S1 was declined for lacking an explicit current actor, so I need a distinct marked source naming META-GUI before submitting any comparison or limitation; otherwise no material gap remains beyond the already-saved background mention and baseline retraining. · []
- 5. finish · Stop: the remaining target-specific comparison is only passively stated and was already declined for lacking an explicit current actor; the other unread anchors are grouped background/limitations that cannot be attributed to META-GUI alone without violating the joint-list rule. New evidence would need a first-party sentence explicitly naming META-GUI and reporting a distinct result, limitation, or use. · ['unresolved_at_close']

BACKGROUND_MENTION · p.10 · META-GUI is a training-based conversational agent on mobile GUI that can accomplish various tasks.

> META-GUI [35] is a training-based conversational agent on mobile GUI that can accomplish various tasks.

BASELINE_RETRAINING · p.10 · The AutoDroid authors train the META-GUI baseline on the MoTiF dataset.

> META-GUI [35] is a training-based conversational agent on mobile GUI that can accomplish various tasks.

## META-GUI · 19 · C08 · You Only Look at Screens: Multimodal Chain-of-Action Agents

FINISHED · B False · UNKNOWN

Credits target's multimodal architecture but notes reliance on fine-grained environment parsing.

- 1. search_document · Does the citing paper explicitly use or evaluate on the META-GUI dataset/model, and are there target-specific results or limitations beyond the grouped related-work mentions? · []
- 2. read_section:2.2 GUI Control with Natural Language · Does section 2.2 contain an individually attributed claim or limitation about META-GUI (Sun et al. 2022) beyond the grouped sentence, or only the collective statement? · []
- 3. read_section:4.2 Baselines · Do the citing authors list Sun et al. (2022) META-GUI as a named baseline they compare against or use for training, which would support a comparison or adoption claim beyond background mentions? · []
- 4. finish · Only two grouped background mentions support the citation: Sun et al. (2022) is listed among fine-tuning approaches for action execution (S1) and among multimodal-architecture GUI studies that still rely on fine-grained environment parsing (S2). No marked sentence shows the citing authors training on, evaluating on, or comparing against META-GUI; section 4.2's baselines are ICL LLMs (PaLM 2, ChatGPT) and fine-tuning paradigms, and a document search for META-GUI found no further occurrence beyond the reference list. Absence of evidence here is not evidence of non-use, but no additional visible or unread source could yield a direct-use or comparison claim, so no material gap remains that further reading would close. · []

BACKGROUND_MENTION · p.1 · The citing paper's introduction groups Sun et al. (2022) among fine-tuning techniques used to elicit language models' capability to execute actions in interactive environments.

> 23; Reworkd, 2023; Sumers et al., 2023; Liu et al., 2023) and fine-tuning techniques (Rawles et al., 2023; Wen et al., 2023; Sun et al., 2022) to elicit the capability of language models to execute actions in interactive environments.

BACKGROUND_MENTION · p.3 · The citing paper's related work states that multimodal-architecture studies including Sun et al. (2022) and Yan et al. (2023) still rely on fine-grained environment parsing to ensure competitive performance.

> Although there are studies that have considered multimodal architecture for processing inputs in different modalities (Sun et al., 2022; Yan et al., 2023), those studies still rely on fine-grained environment parsing to ensure competitive performance.

## META-GUI · 20 · C25 · Large Language Models for Planning: A Comprehensive and Systematic Survey

FINISHED · B False · UNKNOWN

Lists META-GUI with Action Completion Rate and Turn Completion Rate metrics.

- 1. finish · Stop: all visible anchors are grouped dataset mentions; none supports direct use, extension, or a META-GUI-specific evaluation. A distinct passage explicitly using or assessing META-GUI would change the conclusion. · []

BACKGROUND_MENTION · p.21 · The survey collectively lists META-GUI among datasets commonly used to support research in this domain, without describing direct use of META-GUI itself.

> as AndroidWorld [199], PIXELHELP [142], META-GUI [230], AITW [200], ANDROIDCONTROL [138], Mobile-Env [320], and A3 [18] are commonly used to support research in this domain.
