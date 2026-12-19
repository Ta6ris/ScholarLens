# V8.9 paired investigation records

## StateNet 1 · C143 · [Domain Transfer in Dialogue Systems without Turn-Level Supervision](https://arxiv.org/pdf/1909.07101)

FINISHED → FINISHED · legacy PARTIAL · B True → True · A True · INDEPENDENT · [JSON](relations/556578f8ea3971ccb20f63d20236f7ebd688b9b317822c8310996a62d289ab32.json)

- 1. read_section:5 Results · Need the results section to determine whether and on which datasets the citing method outperforms the Ren et al. baseline; a reported comparison could change the benchmark conclusion. · saved 2 · ['negated_or_hypothetical', 'specific_resource_missing']
- 2. read_section:6.2 Comparisons to Weak Supervision · Whether the comparisons-to-weak-supervision analysis directly compares the proposed transfer method with Ren et al.'s fully supervised StateNet baseline, and what result it reports. · saved 0 · ['source:need_visible_anchor', 'source:need_visible_anchor']
- 3. search_document · What does the citing paper report when comparing its transfer method with the Ren et al. supervised baseline? · saved 0 · []
- 4. read_context:S3 · Does the surrounding implementation text explain why the citing work omits Ren et al.'s parameter sharing and single-slot pretraining, and whether this affects the use or comparison with the target? · saved 0 · []
- 5. review · No material gap remains: the visible evidence is limited to modeling and baseline-use statements; any performance comparison is table-only without a visible supporting sentence, so further reading is unlikely to change the conclusion. · saved 0 · ['inheritance_missing']
- 6. finish · No material gap remains: the visible evidence supports StateNet adoption and use as a supervised baseline; any explicit performance comparison is table-only, so further reading is unlikely to change those claims. · saved 0 · []
  - {'P5.0': {'decision': 'withdraw', 'reason': 'S2 states only a shared focus on user-state prediction and system-act inputs; it contains no inheritance claim, and the supported model adoption is already saved from S1.'}}

**METHOD_ADOPTION** (p. 2) The citing model is based on StateNet (Ren et al., 2018) and uses StateNet's separate encoders for the user utterance and the system acts in the previous turn.

> Our proposed model is based on StateNet (Ren et al., 2018), which uses separate encoders for the two basic inputs that define a turn: the user utterance and the system acts in the previous turn.


**ACTUAL_USE** (p. 8) The citing work adopts Ren et al.'s model as its supervised baseline in experiments.

> In our experiments, we adopt the model by Ren et al. (2018) as our supervised baseline.

## StateNet 2 · C13 · [Neural Approaches to Conversational AI](https://arxiv.org/pdf/1809.08267)

FINISHED → FINISHED · legacy FINISHED · B True → True · A True · INDEPENDENT · [JSON](relations/e19cfdd9cff8823b4e2ca0427c63c954e18cc348f7c2b6ea1f63bdbd6c26f236.json)

- 1. finish · No material gap remains: the visible passage directly supports the scalability claim, and no evidence suggests the survey itself used or benchmarked StateNet. · saved 1 · []

**POSITIVE_EVALUATION** (p. 43) The survey describes Ren et al.'s StateNet tracker as more scalable with domain size, including the number of slots and the number of slot values.

> the StateNet tracker of Ren et al. (2018b) that is more scalable with the domain size (number of slots and number of slot values).

## StateNet 3 · C33 · [Scalable and Accurate Dialogue State Tracking via Hierarchical Sequence Generation](https://aclanthology.org/D19-1196.pdf)

PARTIAL → FINISHED · legacy PARTIAL · B False → False · A False · COAUTHOR · [JSON](relations/8901d75d61c75f0e00b22bdd09176ace06b4cafe73ee43f52f57cb3133a9b2e8.json)

- 1. read_section:4.3 Results · What explicit comparison, if any, does Section 4.3 state between COMER and StateNet in the results, including dataset and metric? · saved 1 · ['advantage_unresolved']
- 2. review · No material gap remains: the only target-specific performance evidence is a table row, which cannot by itself support an evaluation, and the earlier S1 evaluative phrase was rejected as unresolved. A non-tabular prose sentence attributing a specific metric advantage to StateNet would change that conclusion. · saved 0 · ['duplicate_fact', 'need_independent_anchor_or_joint']
- 3. read_page:7 · Need prose around Table 3 that explicitly compares COMER with StateNet, since the table row alone cannot support an evaluation or comparison. · saved 0 · []
- 4. search_document · Is there any other citing-paper passage that explicitly compares COMER with StateNet in prose or gives a distinct attributed evaluation beyond the already-visible background claim? · saved 0 · []
- 5. finish · Stop: the target’s substantive background claim and linked complexity limitation are already saved; the remaining grouped table/protocol anchors lack independent target attribution or prose support, so no additional checkable fact can be accepted without repeating declined evidence. · saved 0 · []
  - {'P2.1': {'decision': 'withdraw', 'reason': 'The source attributes the name-slot exclusion jointly to Ren et al. and Liu and Perez, and no independent anchor permits assigning that protocol specifically to the target.'}}

**BACKGROUND_MENTION** (p. 8) StateNet supports online training or inference with dynamically changing slots and values, but its inference time complexity is proportional to the number of slots, a tradeoff noted immediately afterward.

> StateNet (Ren et al., 2018) achieves state-ofthe-art performance with the property that its parameters are independent of the number of slot values in the candidate set, and it also supports online training or inference with dynamically changing slots and values.

## StateNet 4 · C138 · [Scalable Neural Dialogue State Tracking](https://arxiv.org/pdf/1910.09942)

PARTIAL → PARTIAL · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/513ea3d1566035f8d048de013d94695056ab243c9b968e0609bacfe7f0be2312.json)

- 1. read_context:S4 · Does the citing paper actually evaluate StateNet/StateNet PSI as a baseline, and if so what comparison or outcome is reported? · saved 0 · []
- 2. read_section:6.1. DST Performance · Need an explicit prose result comparing StateNet PSI with the citing G-SAT model on WOZ2.0; the visible table alone is insufficient as a direct source. · saved 2 · ['advantage_unresolved', 'no_criticism']
- 3. finish · Stopping because the available direct sources support only background/architecture descriptions and a collective efficiency limitation; a StateNet-specific result or clearly attributed advantage would change the conclusion. · saved 1 · ['material_gap']

**BACKGROUND_MENTION** (p. 3) The citing paper describes StateNet [8] as using an LSTM to encode the user utterance into a vector and compare it against slot-value candidate vectors, explaining the target's architecture.

> StateNet, proposed by [8], uses a LSTM network to create a vector representation of the user utterance, which is then compared against the vector representation of the slot-value candidates.


**BACKGROUND_MENTION** (p. 5) The citing paper groups StateNet PSI [8] with GLAD and GCE as recurrent-neural-network models that use pre-trained embeddings.

> GLAD [9], GCE [10] and StateNet PSI [8] are based on recurrent neural networks and use pre-trained embeddings.


**BACKGROUND_MENTION** (p. 2) The citing paper states that recent RNN-based DST works, including StateNet [8], obtain very high performance but are quite limited in efficiency.

> Recent works [7, 9, 8] use RNNs to obtain very high performance for DST, but nevertheless are quite limited as far as the efficiency of the models are concerned.

## StateNet 5 · C29 · [A Sequence-to-Sequence Approach to Dialogue State Tracking](https://aclanthology.org/2021.acl-long.135.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/7b012ff025a504f4741f546944add721845fedc71164f08cdf71404de85d6d05.json)

- 1. read_section:4.5 Experimental Results · Need to check whether the reported results explicitly compare the citing model’s performance against StateNet on WOZ2.0/DSTC2. · saved 0 · []
- 2. finish · No material gap remains: StateNet's explicit role is as one of several baselines in the WOZ2.0/DSTC2 comparison and as a described prior method; the page-7 results only report Seq2Seq-DU's aggregate advantage over baselines, not a per-model outcome against StateNet, so no target-specific performance result can be asserted. · saved 3 · []

**BACKGROUND_MENTION** (p. 3) StateNet (Ren et al., 2018) is described as being independent of the number of values, sharing parameters across all slots, and using pre-trained word vectors.

> StateNet (Ren et al., 2018) Independent of number of values, shares parameters across slots and uses pre-trained word vectors.


**BACKGROUND_MENTION** (p. 2) Previous DST approaches, collectively including Ren et al. (2018), employ deep neural networks such as CNN, RNN, and LSTM-RNN to independently infer slot values from the encoded dialogue context.

> Previous approaches mainly focus on encoding of the dialogue context and employ deep neural networks such as CNN, RNN, and LSTM-RNN to independently infer the values of slots in DST (Mrkˇsi ́c et al., 2017; Xu and Hu, 2018; Zhong et al., 2018; Ren et al., 2018; Rastogi et al., 2017; Ramadan et al., 2018; Wu et al., 2019; Zhang et al., 2019; Heck et al., 2020).


**BENCHMARK_COMPARISON** (p. 6) Seq2Seq-DU is evaluated in comparison against a set of state-of-the-art methods and baselines, collectively including StateNet (Ren et al., 2018), on the WOZ2.0 and DSTC2 datasets.

> WOZ2.0 and DSTC2: Our approach is compared against the state-of-the-art methods on WOZ2.0 and DSTC2, including those using a hierarchical seq2seq model and BERT: COMER (Ren et al., 2019), BERT-DST (Chao and Lane, 2019), StateNet (Ren et al., 2018), GLAD (Zhong et al., 2018), Belief Tracking (Ramadan et al., 2018), and Neural Belief Tracker (Mrkˇsi ́c et al., 2017).

## StateNet 6 · C140 · [A Robust Data-Driven Approach for Dialogue State Tracking of Unseen Slot Values](https://arxiv.org/pdf/1911.00269)

FINISHED → PARTIAL · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/c15a4385c6e9d2a2c2923a857c951acd6bcd6676ab20aee4f5b240570c7d72f0.json)

- 1. read_section:5.4 Results · Section 5.4 may provide the authors' direct textual comparison to StateNet PSI; the visible table alone is insufficient to establish how they characterize the apparent performance gap. · saved 2 · []
- 2. finish · Stopping: all four anchors are covered. S1 and S3 are already saved; S2 is a grouped background list ('current state-of-the-art models for DST') that would only restate StateNet's status among DST models (group praise, not a target-specific evaluation) and is largely redundant; S4 is a results table, and tables alone are insufficient — no accompanying text states the citing method beats StateNet PSI (indeed the table shows StateNet PSI higher at 75.5/88.9 vs 73.8/87.5), so no valid benchmark-comparison or positive-evaluation fact can be formed. Material gap: the paper's explicit limitation critique that StateNet PSI 'force[s] a hard constraint on the presence of a pretrained semantic embedding for any unseen slot-values' and that this 'is not ideal for slots such as area, food or location' appears only as context text (S11/S12), not as a submittable anchor; if it were surfaced, it would justify a NEGATIVE_CITATION/limitation fact. No further browsing would change the supported conclusion. · saved 0 · ['material_gap']

**BACKGROUND_MENTION** (p. 2) The citing paper describes StateNet as using an LSTM to encode the user utterance and compare it with slot-value candidate vectors, adding that the approach is extendable to new slot-value candidates provided a pre-trained semantic embedding vector is available.

> The StateNet proposed by (Ren et al., 2018) uses LSTM network to create a vector representation of the user utterance which is then compared against the vector representation of the slot-value candidates.


**BACKGROUND_MENTION** (p. 6) The citing paper collectively groups StateNet PSI with NBT and GLAD as approaches focused on modelling seen slot-values, contrasting them with HDSTM, multi-domain DST and Pointer Net, which it says address unseen slot values.

> The approaches of neural belief tracker (NBT) (Mrkˇsi ́c et al., 2017), GLAD (Zhong et al., 2018) and StateNet PSI (Ren et al., 2018) are focused on modelling the seen slot-values, while HDSTM (Yang et al., 2018), multi-domain DST (Rastogi et al., 2017) and Pointer Net (Xu and Hu, 2018) addresses the problem of unseen slot values in some aspect.

## StateNet 7 · C48 · [Slot Attention with Value Normalization for Multi-Domain Dialogue State Tracking](https://aclanthology.org/2020.emnlp-main.243.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/f6983d50aafdb185db9568071e04042126affedced36a86a2b4db896a5cf3744.json)

- 1. read_section:4.2 Results · Need to check whether StateNet is used as a baseline, retrained, or compared quantitatively in the experiments, which could yield a distinct comparison or reuse fact. · saved 0 · []
- 2. finish · No material gap remains: the sole target-related statement is a related-work description of StateNet's parameter sharing and fixed word embeddings; evidence of actual use, retraining, or quantitative comparison would change this background-only conclusion. · saved 1 · []

**BACKGROUND_MENTION** (p. 8) Ren et al. (2018) propose StateNet, which shares all parameters among slots and fixes word embeddings during training to handle new slots.

> To transfer knowledge between slots, Zhong et al. (2018) propose a global-local architecture to share parameters among slots and Ren et al. (2018) propose StateNet that shares all parameters among slots and fix the word embeddings during training to handle new slots.

## StateNet 8 · C27 · [Multi-domain Dialogue State Tracking as Dynamic Knowledge Graph Enhanced Question Answering](https://arxiv.org/pdf/1911.06192)

FINISHED → PARTIAL · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/f32cde697d62cd95d52bc477643774067215b8698bdedea0b5efd228d2a9dc84.json)

- 1. search_document · What marked sentence reports the exact DSTQA comparison against StateNet PSI (Ren et al., 2018) on WOZ 2.0? · saved 2 · ['no_criticism']
- 2. read_context:S1 · Does the sentence after S1 explicitly attribute the scalability limitation to Ren et al. (2018), or is 'These models' a collective antecedent that cannot be assigned to the target alone? · saved 0 · []
- 3. read_section:5 Experiments · Does the Experiments section report a specific DSTQA-vs-StateNet/StateNet PSI comparison with an attributable marked sentence, beyond the already-saved background mentions? · saved 0 · []
- 4. finish · Only two target mentions exist as marked anchors (S1, S2), both already saved as BACKGROUND_MENTION; S3/S4's scalability criticism uses a collective antecedent ('These models') and cannot be attributed to Ren et al. (2018), and all other available pages/sections lack target mentions. Remaining evidence gap: the appendix reports DSTQA's 1.24% relative joint accuracy improvement over StateNet PSI on WOZ 2.0, but that sentence has no marked anchor and page 11 is not readable, so this benchmark comparison cannot be submitted. · saved 0 · ['material_gap']

**BACKGROUND_MENTION** (p. 10) The citing paper describes Ren et al. (2018) as proposing to share all parameters between slots and fix word embeddings during training so that the model can handle new slots and values during inference.

> Ren et al. (2018) propose to share all parameters between slots and fix the word embeddings during training, so that they can handle new slots and values during inference.


**BACKGROUND_MENTION** (p. 1) The citing paper lists Ren et al. (2018) among many single-domain DST algorithms.

> Many single-domain DST algorithms have been proposed (Mrkˇsi ́c et al., 2017; Ren et al., 2018; Zhong et al., 2018).

## StateNet 9 · C12 · [Transferable Multi-Domain State Generator for Task-Oriented Dialogue Systems](https://aclanthology.org/P19-1078.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/4ea147cbfb7ab4076016d82e12d8b50d6ba20ed74c7cdb19d7187bddcb664e77.json)

- 1. finish · No material gap remains: the visible related-work sentence only describes StateNet and provides no target-specific evaluation, adoption, or linked outcome. · saved 1 · []

**BACKGROUND_MENTION** (p. 9) Ren et al. (2018) propose StateNet, which generates a dialogue history representation and compares distances between that representation and the value vectors in the candidate set.

> Ren et al. (2018) propose StateNet that generates a dialogue history representation and compares the distances between this representation and value vectors in the candidate set.

## StateNet 10 · C38 · [A Contextual Hierarchical Attention Network with Adaptive Objective for Dialogue State Tracking](https://arxiv.org/pdf/2006.01554v1)

PARTIAL → FINISHED · legacy FINISHED · B True → True · A False · UNKNOWN · [JSON](relations/aa9fe38516b9829837ccf9fd32aa1a2440d25ee7866bb71040435902358e047c.json)

- 1. finish · Stop: the visible anchors support method-level reuse and related-work limitations, with no visible direct benchmark or dataset use of StateNet; such a comparison would be the main evidence that could change this conclusion. · saved 3 · []

**METHOD_ADOPTION** (p. 4) The citing authors follow Ren et al. (2018) by adopting the L2 norm to compute distance.

> We follow Ren et al. (2018) to adopt L2 norm to compute the distance.


**BACKGROUND_MENTION** (p. 2) The citing paper cites Ren et al. (2018) and Lee et al. (2019) jointly when stating that it similarly decomposes dialogue state tracking into a multilabel classification problem, scoring each value with slot-related features and choosing the best candidate.

> Similar to (Ren et al., 2018; Lee et al., 2019), we decompose the dialogue state tracking to a multilabel classification problem where we score each value with slot-related features in a non-parametric way and then choose the best candidate.


**BACKGROUND_MENTION** (p. 8) The citing paper notes that Ren et al. (2018) and Lee et al. (2019) use an RNN to encode the slot-related information of each turn, with the consequence that slots cannot directly attend to relevant past-turn information.

> Ren et al. (2018) and Lee et al. (2019) use an RNN to encode the slot-related information of each turn, where slots can not attend to relevant information of past turns directly.

## StateNet 11 · C55 · [Dialog State Tracking with Reinforced Data Augmentation](https://ojs.aaai.org/index.php/AAAI/article/download/6491/6347)

FINISHED → FINISHED · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/4663cb08363ee8fff0b516c24b8ecd63116f8d8e111bb2c31fbf40a7b436cbfe.json)

- 1. read_context:S1 · Check whether the surrounding text shows StateNet used as a baseline, a protocol adopted, or a concrete comparative result rather than only a method description. · saved 0 · []
- 2. review · No material gap remains: the citing paper only describes StateNet's method, jointly reuses its embedding protocol, and lists it in a SOTA survey; the ablation row (S6) gives bare metric numbers without a named comparison, so no target-specific performance evaluation can be attributed. · saved 2 · ['joint_behavior_unresolved']
- 3. finish · No material gap remains: the visible evidence supports only a general description of StateNet and its inclusion in a state-of-the-art model list. The embedding sentence is jointly attributed and was already declined, while the ablation row contains bare metrics without a named target-specific comparison. Further reading is unlikely to yield an attributable target-specific use, extension, or evaluation. · saved 0 · []
  - {'P2.0': {'decision': 'withdraw', 'reason': 'The only supporting sentence jointly attributes the embedding protocol to multiple prior works and does not establish a distinct target-specific protocol reuse; the same evidence was already declined as joint_behavior_unresolved.'}}

**BACKGROUND_MENTION** (p. 5) StateNet (Ren et al. 2018) learns a representation from the dialogue history and compares distances between that representation and candidate slot-value pair vectors to make its final prediction.

> StateNet learns a representation from the dialog history, and then compares the distances between the learned representation and the vectors of the candidate slot-value pairs for the final prediction (Ren et al. 2018).


**BACKGROUND_MENTION** (p. 1) Ren et al. (2018) is listed together with other neural network models as a state-of-the-art approach for dialogue state tracking.

> The state-of-the-art models for DST are based on neural network (Henderson, Thomson, and Young 2014; Mrkˇsi ́c et al. 2017; Zhong, Xiong, and Socher 2018; Ren et al. 2018;

## StateNet 12 · C108 · [Correctable-DST: Mitigating Historical Context Mismatch between Training and Inference for Improved Dialogue State Tracking](https://aclanthology.org/2022.emnlp-main.56.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/323723be191b03ba705cd92208090faf2bf55bf33d0382b8057c65e02fd3ceb1.json)

- 1. read_section:3.4 Baselines · Does the citing paper evaluate Ren et al. (2018) as a baseline with reported comparison results (which would support a BENCHMARK_COMPARISON or BASELINE_RETRAINING fact)? · saved 1 · ['inheritance_missing']
- 2. read_context:S1 · Does the text surrounding S1 explicitly state that the citing paper adopts Ren et al. (2018)'s slot-representation method, giving a concrete inheritance claim that the single sentence alone did not establish? · saved 0 · []
- 3. redisplay:S5 · The remaining baseline-list entries S5-S9 are needed to determine whether Ren et al. (2018) is explicitly evaluated as a baseline or only cited for the slot-name convention; a sentence naming it in the comparison or results would change the report. · saved 1 · []
- 4. finish · No material evidence gap remains: the visible baseline table does not name the target, so comparison or performance claims are unsupported. A passage explicitly evaluating it as a baseline or stating a concrete inherited component with a modification could change the conclusion. · saved 0 · []

**BACKGROUND_MENTION** (p. 1) Ren et al. (2018) is grouped with other traditional neural network-based DST approaches that cast slot value prediction into a classification task.

> Traditional neural network-based DST casts the prediction of slot values into a classification task(Mrkši ́c et al., 2017; Liu and Lane, 2017; Zhong et al., 2018; Ren et al., 2018; Nouri and


**ACTUAL_USE** (p. 3) The citing paper follows Ren et al. (2018) in representing domain and slot information by concatenating domain and slot names into the term "slot".

> Following (Ren et al., 2018), to represent domain and slot information, the term "slot" refers to the concatenation of domain and slot names, e.g., " <restaurant-name>".

## StateNet 13 · C35 · [A Probabilistic End-To-End Task-Oriented Dialog Model with Latent Belief States towards Semi-Supervised Learning](https://aclanthology.org/2020.emnlp-main.740.pdf)

REJECTED → FINISHED · legacy PARTIAL · B False → False · A False · INDEPENDENT · [JSON](relations/971f71eb315e93b0f457aa54e89779e7a65939fc3ce3981d726b722b7dcf6680.json)

- 1. read_context:S2 · Need the sentences immediately around the StateNet baseline comparison to determine whether a concrete result, metric, or qualification is explicitly linked to the comparison. · saved 0 · []
- 2. read_section:6.1 Benchmark Performance · Need the benchmark table's column headers and surrounding text to confirm whether StateNet's 88.9 and TripPy's 92.7 are CamRest676 joint goal accuracy, so the comparison can be stated accurately rather than inferred from a table row alone. · saved 0 · []
- 3. review · Stop: visible evidence supports only a background mention, a CamRest676 baseline comparison, and the citing authors' reported SOTA status for StateNet. New evidence tying StateNet's 88.9 to a specific metric would add a performance detail but would not change these claims. · saved 1 · ['need_independent_anchor_or_joint', 'negated_or_hypothetical']
- 4. finish · Stop: no material evidence gap remains for a background/baseline citation. A direct prose statement explicitly tying StateNet’s 88.9 table entry to a metric and comparative outcome would be needed to add a performance claim; the available prose and table structure do not provide that link. · saved 0 · []
  - {'P3.1': {'decision': 'withdraw', 'reason': 'The only support is a grouped baseline sentence that jointly labels StateNet and TripPy as SOTA without/with BERT; it lacks an independent, target-specific evaluative attribution.'}, 'P3.2': {'decision': 'withdraw', 'reason': 'The sentence records baseline selection for CamRest676 but no outcome, and the table row alone cannot establish a metric or comparative result.'}}

**BACKGROUND_MENTION** (p. 1) The authors cite Ren et al. (2018) among independently trained belief tracking models proposed in recent years.

> Different belief tracking models have been proposed in recent years, either trained independently (Mrkˇsi ́c et al., 2017; Ren et al., 2018;

## StateNet 14 · C40 · [Dialogue State Tracking with Explicit Slot Connection Modeling](https://aclanthology.org/2020.acl-main.5.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/f171225b29fd68e671bdd81ab4cd6c198a898300d9754a2f114e427051e7b700.json)

- 1. read_section:3.2 Baselines · Need to determine whether Ren et al. (2018) is merely a grouped related-work citation or an actual baseline with a reported comparison; the visible grouped anchor alone cannot support target-specific praise or use. · saved 0 · []
- 2. read_section:5 Related Work · Does the related-work discussion contain a target-specific technical inheritance, use, or evaluation of Ren et al. (2018), rather than only the grouped parameter-sharing mention? · saved 0 · []
- 3. read_section:2.4 Slot Connecting Mechanism · Does DST-SC's slot-connecting mechanism explicitly build on or use Ren et al.'s parameter-sharing approach, and is any linked outcome reported? · saved 1 · []
- 4. redisplay:S5 · Need to inspect the baselines section sentences S5-S8 to determine whether Ren et al. (2018) is an actual compared baseline or only related background. · saved 0 · []
- 5. read_section:4.1 Experimental Results · Does the experimental-results section explicitly name Ren et al. (2018) or StateNet as a compared baseline, beyond the grouped related-work parameter-sharing mention? · saved 0 · []
- 6. read_context:S1 · Check the sentence after S1 and surrounding related-work context for any explicit attribution to Ren et al. (2018) of a concrete mechanism, use, or target-specific assessment that would support more than the already-saved grouped background mention. · saved 0 · []
- 7. finish · No material evidence gap remains: the cited work appears only in grouped related-work background about parameter sharing among slots, with no explicit baseline, component use, comparison, or target-specific evaluation found in the examined sections. · saved 0 · []

**BACKGROUND_MENTION** (p. 5) The citing paper cites Ren et al. (2018), together with Zhong et al. (2018) and Nouri and Hosseini-Asl (2018), as work that shares parameters among slots.

> By sharing parameters among slots (Ren et al., 2018; Zhong et al., 2018; Nouri and Hosseini-Asl, 2018), the model is further improved to track rare slot values.

## StateNet 15 · C43 · [Amendable Generation for Dialogue State Tracking](https://aclanthology.org/2021.nlp4convai-1.8.pdf)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/e389ca0c818ce0190855591b0b3ce37e4ae8752ee97e680dbd0d3fddc5091d97.json)

- 1. read_context:S1 · Need surrounding text to determine whether StateNet is actually used as a baseline and whether any comparative result or limitation is reported. · saved 0 · []
- 2. read_section:3.4 Experimental Results · Need the results text to determine whether StateNet is actually evaluated as a baseline and what comparative outcome, if any, is reported. · saved 0 · []
- 3. finish · The visible baseline description does not explicitly say the citing authors ran StateNet or report its comparative result; an explicit passage naming StateNet in the experimental setup or results could change the baseline-use conclusion. · saved 1 · []

**BACKGROUND_MENTION** (p. 5) StateNet (Ren et al., 2018) is described as a model that composes a representation of the dialogue history and measures distances between that representation and value vectors.

> StateNet (Ren et al., 2018) proposes a model that composes a representation of the dialogue history and measures the distances between the representation and the value vectors.

## StateNet 16 · C73 · [STN4DST: A Scalable Dialogue State Tracking Based on Slot Tagging Navigation](https://arxiv.org/pdf/2010.10811)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/ea8f9b5be7e5e6512e98ab0afd8b38cb5726c4ed7a9e2de6dedb1fecf0304f3b.json)

- 1. read_context:S1 · Does the baselines section explicitly state that StateNet was used for comparison or report its results, rather than only describing its architecture? · saved 0 · []
- 2. search_document · Does the paper explicitly compare against StateNet or report StateNet results, rather than only describe it as a baseline? · saved 0 · []
- 3. finish · No authorized direct source shows the citing authors actually using StateNet, retraining it, or reporting an attributed benchmark comparison; the available anchors support only background characterization of StateNet. · saved 2 · []

**BACKGROUND_MENTION** (p. 6) The citing paper describes StateNet (Ren et al., 2018) as applying an LSTM to track inner dialogue states across dialogue turns.

> StateNet (Ren et al., 2018) applies LSTM to track the inner dialogue states among the dialogue turns.


**BACKGROUND_MENTION** (p. 1) The citing paper groups StateNet with traditional DST approaches that assume all candidate slot-value pairs are available in advance and select a slot-value pair by scoring all candidate pairs or classifying over all slot values.

> Traditionally, DST approaches typically assumes that all candidate slot-value pairs are available in advance, and then a slot-value pair is selected as the predicted one by scoring all slot-value pairs or performing classification over the set of all slot values (Mrkˇsi ́c et al., 2017; Ren et al., 2018; Zhong et al., 2018;

## StateNet 17 · C31 · [Recent Neural Methods on Dialogue State Tracking for Task-Oriented Dialogue Systems: A Survey](https://aclanthology.org/2021.sigdial-1.25.pdf)

PARTIAL → LIMIT_REACHED · legacy LIMIT_REACHED · B False → False · A False · INDEPENDENT · [JSON](relations/474a05161051464241c53feb8a6b011ff02e604e91b59c9efacf8787bbd72067.json)

- 1. read_context:S1 · Need full sentence for S1 (ends mid-clause 'proposed') to determine whether Ren et al.'s StateNet is described with a concrete change, evaluation or use. · saved 0 · []
- 2. read_section:4 Static Ontology DST Models · S1 ends mid-sentence at 'proposed'; section 4 may supply the missing concrete description of Ren et al.'s method or its evaluation. · saved 1 · []
- 3. read_page:4 · S1 ends mid-clause ('(Ren et al., 2018) proposed') so the survey's concrete description of StateNet's parameter sharing — and any attributed evaluation of it — is still missing; reading page 4 may supply that continuation sentence. · saved 0 · []
- 4. redisplay:S5 · The visible S1 ends mid-clause at “proposed”; S5 may contain the continuation naming StateNet and its concrete parameter-sharing contribution, which would determine whether a distinct method/background fact is warranted. · saved 0 · []
- 5. search_document · S1 ends mid-clause at “proposed,” so the survey’s concrete description of Ren et al.’s StateNet and any attributed evaluation remain unresolved; the table alone is insufficient. · saved 0 · []
- 6. read_page:5 · S1 is truncated after “(Ren et al., 2018) proposed,” so the survey’s concrete description of StateNet and any attributed assessment remain unresolved; page 5 may contain the continuation. · saved 0 · []
- 7. read_page:8 · The visible target references remain truncated or tabular; page 8 may supply the survey's prose assessment or comparison for StateNet, which could change a background-only conclusion. · saved 0 · []
- 8. redisplay:S25 · S1 ends at “(Ren et al., 2018) proposed,” so the survey’s concrete description of StateNet remains unresolved; check whether S25 continues that truncated sentence and supplies an explicit parameter-sharing change, which could change the current background-only conclusion. · saved 0 · []

**BACKGROUND_MENTION** (p. 1) The survey groups Ren et al. (2018) with recurrent neural network-based dialogue state tracking approaches, alongside Henderson et al., Wen et al., and Xu and Hu.

> The complexity of DST has driven research to propose various neural approaches, including recurrent neural networks-based (Henderson et al., 2014c; Henderson et al., 2014; Wen et al., 2017; Xu and Hu, 2018; Ren et al., 2018), attention-based models (Wu et al., 2019; Xu and Hu, 2018; Nouri and Hosseini-Asl, 2018), and the very recent transformer-based models (Heck et al., 2020; Kim et al., 2020; Zhang et al., 2019; Lee et al., 2019; Rastogi et al., 2020; Balaraman and Magnini, 2021; Lin et al., 2020).

## StateNet 18 · C24 · [BERT-DST: Scalable End-to-End Dialogue State Tracking with Bidirectional Encoder Representations from Transformer](https://arxiv.org/pdf/1907.03040)

PARTIAL → FINISHED · legacy PARTIAL · B False → False · A False · UNKNOWN · [JSON](relations/bdd5ee76cf31376e295bad08adc5234a928157ba6f3d2281712732d485d50ef5.json)

- 1. read_context:S1 · Need the surrounding text for the table to determine whether the citing authors explicitly compare StateNet's reported results and in what direction. · saved 0 · []
- 2. read_section:5. Results and Discussion · Need the explicit results discussion around Table 2 to determine whether the citing authors directly compare BERT-DST with StateNet and in which direction. · saved 0 · ['facts:list_required']
- 3. review · Stopping because no further visible passage addresses StateNet; the remaining uncertainty is whether the citing paper's fixed-ontology grouping is a substantive limitation or loose background, given the target's universality claim. · saved 1 · ['current_actor_required']
- 4. finish · Stopping because the visible evidence supports only a grouped fixed-ontology background mention, while StateNet’s table scores lack an explicit author comparison or use statement. An explicit BERT-DST-versus-StateNet comparison or an experimental use of StateNet would change the conclusion. · saved 0 · []
  - {'P3.1': {'decision': 'withdraw', 'reason': 'The visible table lists StateNet’s scores among prior work, but no sentence names StateNet as the object of an explicit BERT-DST comparison; a grouped table alone does not meet the current-actor requirement.'}}

**BACKGROUND_MENTION** (p. 1) The citing paper groups StateNet [4] with other state-of-the-art approaches that operate on a fixed ontology by classifying predefined slot values or iteratively scoring slot-value pairs from the ontology.

> Many state-of-the-art approaches operate on a fixed ontology, by performing classification over a predefined set of slot values or iteratively scoring slot-value pairs from the ontology [2, 3, 4].

## StateNet 19 · C18 · [SUMBT: Slot-Utterance Matching for Universal and Scalable Belief Tracking](https://aclanthology.org/P19-1546.pdf)

REJECTED → FINISHED · legacy FINISHED · B False → False · A False · UNKNOWN · [JSON](relations/39dd2eadb88cfb7cfc5da538f57dacf691acc3b7b84f4c0a7b3874c1a1b103e0.json)

- 1. read_section:4.1 Joint Accuracy Performance · Need the prose evaluation of StateNet-PSI versus SUMBT, because the visible comparison is a table only. · saved 0 · []
- 2. read_section:3.2 Baselines · Need the baseline description to determine whether the authors actually used StateNetPSI for comparison or only listed it in the WOZ 2.0 table. · saved 0 · ['need_independent_anchor_or_joint']
- 3. redisplay:S5 · Need the prose outcome after the WOZ 2.0 comparison setup to determine whether StateNetPSI's result is explicitly analyzed instead of relying on the table alone. · saved 0 · []
- 4. finish · Stop: no independent (non-grouped) sentence in the citing paper attributes a specific limitation or evaluation to StateNet, and the sole quantitative support (S2's WOZ 2.0 results table listing StateNetPSI at 0.889 vs. SUMBT at 0.910) is a table alone, which cannot ground a comparison claim. Evidence that would change this: a prose sentence explicitly discussing StateNetPSI's result or a standalone characterization of StateNet's per-domain/per-slot modeling. · saved 1 · []

**BACKGROUND_MENTION** (p. 1) The citing paper groups Ren et al. (2018, StateNet) with Zhong et al. (2018) and Goel et al. (2018) as previously proposed methods that individually model each domain and/or slot.

> However, the scalability still remains as a challenge; the previously proposed methods either individually model each domain and/or slot (Zhong et al., 2018; Ren et al., 2018; Goel et al., 2018) or have difficulty in adding new slot-values that are not defined in the ontology (Ramadan et al., 2018; Nouri and Hosseini-Asl, 2018).

## StateNet 20 · C100 · [A Multi-Task BERT Model for Schema-Guided Dialogue State Tracking](https://arxiv.org/pdf/2207.00828)

FINISHED → FINISHED · legacy FINISHED · B False → False · A False · INDEPENDENT · [JSON](relations/da72af9dfe1ecfd4feaf04a43faa689f000f2193a5e15fab866eb11474596758.json)

- 1. read_context:S1 · Need surrounding sentence to determine whether [17,18] is a substantive baseline comparison or only a grouped background mention. · saved 0 · []
- 2. finish · Only evidence for the target in this citing paper is a single grouped background citation ([17,18]) as a slot-independent, parameter-sharing DST; no explicit use, protocol/dataset reuse, result comparison, or target-attributed evaluative phrase is visible, so any stronger relation remains unverified rather than established as absent. · saved 1 · []

**BACKGROUND_MENTION** (p. 1) The citing paper collectively characterizes slot-independent DST methods [17, 18] — a group that includes the target Ren et al. work — as sharing parameters between all slots, offered as background motivation rather than as an adopted baseline, implementation, or measured comparison.

> In order to improve scalability and performance, slot-independent methods were proposed [17, 18] which share parameters between all slots.
