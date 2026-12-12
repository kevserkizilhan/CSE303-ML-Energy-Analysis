# -*- coding: utf-8 -*-
"""All prose of the paper. Text marked [TO BE FILLED ...] is completed only after the
real experiments have been run, so that no result is written before it exists."""

TITLE = ("Experimental Analysis of Time, Memory, Energy and Classification Performance "
         "of Logistic Regression, k-Nearest Neighbors and Random Forest")

AUTHORS = [
    ["Eda Nur Akbolat", "Department of Software Engineering",
     "Istanbul Health and Technology University", "Istanbul, Türkiye", "Student ID: 230610025"],
    ["Kevser Kızılhan", "Department of Software Engineering",
     "Istanbul Health and Technology University", "Istanbul, Türkiye", "Student ID: 230610050"],
    ["Zeynep Güneş", "Department of Software Engineering",
     "Istanbul Health and Technology University", "Istanbul, Türkiye", "Student ID: 230610041"],
    ["Şevval Dağ", "Department of Software Engineering",
     "Istanbul Health and Technology University", "Istanbul, Türkiye", "Student ID: 230610061"],
]

KEYWORDS = ("algorithm analysis, computational complexity, energy consumption, green AI, "
            "logistic regression, k-nearest neighbors, random forest, CodeCarbon")

ABSTRACT_DRAFT = (
    "Machine learning models are usually compared by accuracy alone, although their time, memory "
    "and energy costs can differ by orders of magnitude. This paper compares Logistic Regression (LR), "
    "k-Nearest Neighbors (KNN) and Random Forest (RF) on the OpenML electricity dataset in four "
    "dimensions: classification performance, training and inference time, peak RAM usage and "
    "estimated energy consumption. Each model was trained with 25%, 50% and 100% of the training "
    "set and each configuration was repeated five times (45 runs). Training and inference were "
    "measured separately; energy was estimated with CodeCarbon using batched measurement windows. "
    "The measured scaling behaviour is compared with the asymptotic complexity of the scikit-learn "
    "implementations. [TO BE FILLED: two or three sentences with the main measured findings.]")
ABSTRACT = (
    "Machine learning models are usually compared by accuracy alone, although their time, memory "
    "and energy costs can differ by orders of magnitude. This paper compares Logistic Regression (LR), "
    "k-Nearest Neighbors (KNN) and Random Forest (RF) on the OpenML electricity dataset (45,312 samples) "
    "in four dimensions: classification performance, training and inference time, peak RAM usage and "
    "estimated energy consumption. Each model was trained with 25%, 50% and 100% of the training set "
    "and each configuration was repeated five times (45 runs) on a CPU-only laptop. Training and "
    "inference were measured separately; energy was estimated with CodeCarbon using batched measurement "
    "windows that targeted about ten seconds. The measured scaling was consistent with the asymptotic "
    "complexity of the implementations: LR inference cost was independent of the training-set size, KNN "
    "training energy grew by 4.63x for a 4x larger training set (n log n predicts 4.61x), and KNN and RF "
    "inference grew far less than linearly, in line with the predicted logarithmic growth. With the full training set RF reached the best F1-score (0.906) but needed "
    "about 12x the total estimated energy of KNN (F1 0.835) and 55x that of LR (F1 0.741). KNN had a low "
    "training cost, close to that of LR, but the highest inference cost of the three models.")

INTRO = [
    "Artificial intelligence (AI) systems are increasingly evaluated not only by how accurate they are, "
    "but also by how much computation, memory and energy they require. Studies on green and sustainable "
    "computing show that algorithm choice has a direct effect on energy use and carbon emissions [1], [3], "
    "and that the most accurate model is not always the most efficient one [2], [5]. For classical "
    "machine learning (ML) algorithms this question is particularly relevant: they are widely used on "
    "tabular data, they often run on ordinary CPUs or embedded devices [7], and their costs follow "
    "very different asymptotic laws.",
    "Algorithm analysis describes cost with asymptotic notation such as O(n log n), but real costs also "
    "depend on constants, memory access patterns, library implementations and hardware. The relation "
    "E(n) = P_avg × T(n), where E is energy, P_avg average power and T running time, links energy to time, "
    "yet energy should also be interpreted together with CPU load and memory behaviour.",
    "This paper presents a controlled experimental comparison of three widely used classifiers, "
    "Logistic Regression (LR), k-Nearest Neighbors (KNN) and Random Forest (RF), on the same binary "
    "classification task and the same hardware. The contributions are: (i) a reproducible measurement "
    "protocol that measures training and inference separately for time, peak RAM and estimated energy; "
    "(ii) the derivation of time and memory complexity for the concrete scikit-learn implementations; "
    "(iii) a comparison of the theoretical expectations with measured scaling over three training-set "
    "sizes; and (iv) an analysis of the performance versus computational cost trade-off.",
]

RELATED = [
    "Yu et al. [2] compared LR, KNN, support vector machines, RF, extreme gradient boosting (XGB) and "
    "several neural networks on two clinical laboratory datasets, measuring inference time and power "
    "with Intel Power Gadget. Tree ensembles achieved the highest AUROC values, while XGB and LR had the "
    "shortest inference times, which shows that accuracy and efficiency rankings need not coincide. "
    "Our study uses three of the same algorithm families but additionally measures the training phase, "
    "peak RAM and the effect of training-set size.",
    "Akpınar et al. [1] compared divide-and-conquer algorithms (MergeSort, QuickSort, classical and "
    "Strassen matrix multiplication) in terms of time, CodeCarbon-estimated energy and carbon emissions, "
    "using batched measurement windows of about ten seconds. They conclude that energy behaviour depends "
    "on data characteristics and implementation choices and not only on asymptotic complexity. We adopt "
    "their batching idea for very short ML operations.",
    "Penev et al. [3] studied the energy efficiency of heuristic search and optimisation algorithms and "
    "identified factors that influence the energy consumption of algorithms. Çetinkaya and Sertbaş [6] "
    "measured processing time and power of CNN, RNN and LSTM models on CPU and GPU architectures with "
    "datasets of different sizes. Koç and Çetintaş [5] evaluated BERTurk, DistilBERTurk and ConvBERTurk "
    "for Turkish sentiment analysis and found that the most accurate model also had the highest memory, "
    "runtime and estimated carbon cost. Iyer et al. [4] proposed a Green AI framework for selecting "
    "pruning and quantization settings in a CPU-only environment and observed that compression can "
    "increase runtime memory, so memory has to be treated as a separate constraint. Zhang and Li [7] "
    "reviewed AI on resource-constrained embedded hardware, where energy and memory are primary limits.",
    "Unlike most of these works, which focus on deep learning or on inference only, the present study "
    "measures both phases of classical ML classifiers and links them to asymptotic complexity.",
]

THEORY = [
    ("Notation", [
        "Let n be the number of training samples, d the number of features, m the number of test "
        "(query) samples, k the number of neighbours, B the number of trees, K the number of features "
        "tried at each split and T the number of optimizer iterations. All three models are used "
        "through scikit-learn [8] with the settings given in Section IV.",
    ]),
    ("Logistic Regression", [
        "LR models the class probability as P(y=1|x) = σ(wᵀx + b), where σ is the sigmoid function. "
        "Training minimises the L2-regularised log-loss with the L-BFGS quasi-Newton method [16]. Each "
        "iteration evaluates the loss and gradient over all samples in O(nd) time and updates the search "
        "direction from a history of h = 10 vector pairs in O(hd). Training therefore costs O(T·n·d). "
        "Besides the data, the solver needs O(n + hd) memory, and the final model stores only d + 1 "
        "parameters, i.e. O(d). Prediction is one dot product per sample, O(d), giving O(m·d) for the "
        "test set, independent of n.",
    ]),
    ("k-Nearest Neighbors", [
        "KNN is a lazy learner: it stores the training set and classifies a query by majority vote among "
        "its k nearest training samples (Euclidean distance) [10]. With the kd-tree index [11] used here, "
        "fitting builds the tree by recursive median splits in O(d·n log n) time, and the model must keep "
        "the whole training set, so memory is O(n·d). A query costs about O(d·log n) on average in low "
        "dimension (d = 8 here) but can degrade to O(n·d), the brute-force cost, when the data are "
        "difficult to partition. Inference therefore costs between O(m·d·log n) and O(m·n·d) and, unlike "
        "LR, grows with the training-set size.",
    ]),
    ("Random Forest", [
        "RF is an ensemble of B decision trees, each grown on a bootstrap sample of the training data, "
        "where only K randomly chosen features are evaluated at each split [9]; the prediction is the "
        "majority vote (average probability) of the trees. For fully grown CART trees, finding the best "
        "split requires sorting the node samples, and the average-case training cost is "
        "Θ(B·K·ñ log² ñ), with ñ ≈ 0.632n distinct samples per bootstrap [12]; in the worst case "
        "(degenerate, unbalanced trees) it rises to O(B·K·n² log n). A fully grown tree has O(n) nodes, so "
        "the forest occupies O(B·n) memory. Prediction traverses each tree from root to leaf, O(B·log n) "
        "per sample on average, giving O(m·B·log n) for the test set.",
        "Energy follows E(n) = P_avg × T(n). If average power stays roughly constant during a CPU-bound "
        "computation with n_jobs = 1, the estimated energy should grow in proportion to running time, "
        "so the complexity classes above also predict the shape of the energy curves.",
    ]),
]

COMPLEXITY_ROWS = [
    ["LR (L-BFGS)", "O(T·n·d)", "O(m·d)", "O(d)"],
    ["KNN (kd-tree)", "O(d·n log n)", "O(m·d·log n) avg., O(m·n·d) worst", "O(n·d)"],
    ["RF (B trees)", "Θ(B·K·n log² n) avg.", "O(m·B·log n) avg.", "O(B·n)"],
]
COMPLEXITY_NOTE = ("Assumptions: dense numeric data; d = 8, k = 5, B = 100, K = ⌊√d⌋ = 2, "
                   "trees grown without depth limit, n_jobs = 1. Training memory "
                   "additionally includes the O(n·d) training data in every case.")

METHOD = [
    ("Dataset", [
        "The OpenML electricity dataset (data_id 151) [13], [14] was used. It describes the New South "
        "Wales (Australia) electricity market from May 1996 to December 1998; each record is a 30-minute "
        "period and the target class (UP/DOWN) indicates whether the price moved up or down relative to a "
        "24-hour moving average. It contains {n_samples} instances, {n_features} numeric input features "
        "({features}), a binary target with class distribution {class_dist}, and {missing} missing "
        "values. The nominal day-of-week attribute was encoded as an integer. The dataset is large enough "
        "for meaningful scaling curves but small enough for all 45 runs to finish on a laptop CPU.",
    ]),
    ("Preprocessing and Data Split", [
        "A single stratified 80/20 split with a fixed random seed (42) produced {n_train_full} training "
        "and {n_test} test samples. The same test set was used for every run. For the 25% and 50% "
        "settings, stratified subsamples were drawn from the training set only. All models used the same "
        "pipeline of median imputation and standardisation; because the pipeline is fitted on the "
        "training subset only, no information from the test set leaks into training.",
    ]),
    ("Models and Experimental Design", [
        "LR used the lbfgs solver with C = 1 and max_iter = 1000; KNN used k = 5 with a kd-tree; RF used "
        "100 trees with default settings (max_features = sqrt, unlimited depth). All estimators were "
        "configured with n_jobs = 1 (a single worker) so that the comparison reflects algorithmic cost "
        "rather than scikit-learn's parallelisation; threads used internally by the numerical libraries "
        "(e.g. BLAS) were not restricted. Each of the 3 models × 3 training sizes (25%, 50%, 100%) was repeated 5 times "
        "with seeds 43–47, which changed the training subsample and the RF randomisation, giving 45 "
        "experiments. A short warm-up run preceded the measurements. Mean and sample standard deviation "
        "over the five repetitions are reported.",
    ]),
    ("Measurement Protocol", [
        "Training and inference were measured separately. Time was measured with time.perf_counter for "
        "one fit on the training subset and one prediction on the full test set. Peak RAM was measured "
        "with psutil by sampling the process resident set size (RSS) every 2 ms in a background thread; "
        "we report the peak increase over the RSS just before the phase (ΔRAM), and the absolute peak "
        "RSS is also stored in results.csv. Performance was measured by accuracy and macro-averaged "
        "precision, recall and F1-score.",
        "Energy was estimated with CodeCarbon [15] (OfflineEmissionsTracker, 1 s sampling). Because "
        "many operations last only milliseconds, the operation was repeated k = ⌈10 s / t⌉ times inside "
        "one tracker window, where t is the single-run time measured just before; this targets a window "
        "of about ten seconds, following [1]. k ranged from 2 for RF training to 5,821 for LR inference, "
        "and the energy per operation was computed as E_window / k. Because the repeated calls often ran "
        "faster than the first timed call, the realised windows lasted 1.8–15.5 s (median 10.4 s; 41 of "
        "90 windows were shorter than 10 s). On this "
        "Windows laptop CodeCarbon cannot read hardware energy counters; the CPU power it reported "
        "(15.6–30.4 W) followed the CPU utilization, i.e. it was derived from a load-based power model, "
        "and RAM power was a constant 10 W. The reported energy is the sum of the CPU and RAM terms. The "
        "machine's GPU was not used by any experiment, and the GPU power values reported by CodeCarbon "
        "were physically implausible (up to 3,435 W for a laptop GPU), so the GPU term was excluded; it "
        "remains in the raw logs. All energy values are therefore software estimates, not physical "
        "power-meter measurements, and are best used for relative comparison. All raw results "
        "(results.csv), aggregated results (summary.csv) and the CodeCarbon logs (90 measurement "
        "windows) are provided with the source code.",
    ]),
]

FIGURES = [
    ("fig1_dataset_size_vs_time.png", "Fig. 1. Training-set size vs. training and inference time "
                                      "(log scale; mean ± std over 5 runs)."),
    ("fig2_dataset_size_vs_peak_ram.png", "Fig. 2. Training-set size vs. peak RAM increase during "
                                          "training and inference."),
    ("fig3_dataset_size_vs_energy.png", "Fig. 3. Training-set size vs. CodeCarbon-estimated energy per "
                                        "fit and per test-set prediction (log scale)."),
    ("fig4_dataset_size_vs_performance.png", "Fig. 4. Training-set size vs. accuracy, precision, recall "
                                             "and F1-score (macro average)."),
    ("fig5_performance_vs_cost_tradeoff.png", "Fig. 5. F1-score vs. total estimated energy, total time "
                                              "and peak RAM increase (totals and error bars computed per run)."),
]

TBF = "[TO BE FILLED after the real run: {}]"
RESULTS = [
    ("Time", [
        "Fig. 1 and Table III show the measured times. LR training time grew from 0.021 s to 0.072 s "
        "(3.4x) when the training set grew 4x, in line with the linear O(T·n·d) bound. RF was by far the "
        "most expensive model to train: 1.06 s at 25% and 4.39 s at 100% (4.1x). This growth is below the "
        "average-case bound Θ(B·K·ñ log² ñ), which predicts 5.3x, and close to n log n (4.6x), suggesting "
        "that the log² n term and the worst-case behaviour are not reached on this dataset. KNN training "
        "only builds the kd-tree and was nearly as cheap as LR (0.030–0.123 s), but single-run times of "
        "about 0.1 s had a large coefficient of variation (up to 112%), so the batched energy estimate "
        "below is the more reliable indicator of its scaling.",
        "Inference behaved as predicted by Table I. LR prediction of the 9,063 test samples took "
        "2.4–3.0 ms independently of n, since the model size does not depend on n. KNN inference was the "
        "slowest (0.21–0.30 s) and increased by 1.4x for 4x more training data, which is far below the 4x "
        "of a brute-force O(m·n·d) search and consistent with logarithmic kd-tree queries. RF inference "
        "rose slowly from 0.138 s to 0.164 s (1.18x), which is consistent with the O(m·B·log n) growth of "
        "tree depth (log n grows by 1.15x). With only three training-set sizes these ratios agree with the "
        "predicted growth orders but cannot prove them.",
    ]),
    ("Memory", [
        "Table IV reports both the absolute peak RSS of the process and its peak increase over the "
        "pre-phase baseline (ΔRAM); Fig. 2 plots ΔRAM because the absolute value also contains the "
        "Python interpreter and the loaded libraries (about 210 MB in every run). The absolute training "
        "peak ranged from 214 MB (LR, 25%) to 278 MB (RF, 100%). During training RF needed the most additional memory, "
        "16.8 MB at 25% and 62.6 MB at 100% (3.7x), which reflects the O(B·n) size of 100 fully grown "
        "trees. LR and KNN reached about 9 MB at 100%; for LR this is mainly the O(n·d) copies made by the "
        "imputation and scaling steps, and for KNN the stored training data and kd-tree index, both O(n·d). "
        "At 25% the KNN increase was below the resolution of the RSS measurement. During inference the "
        "additional memory stayed below about 2 MB for all models and showed no clear trend, because the "
        "test set size was fixed; at this scale these small values are dominated by allocator effects.",
    ]),
    ("Energy", [
        "The estimated energy (Fig. 3) closely followed the running time, as expected from "
        "E = P_avg × T: the ratio E/T corresponded to an average power of about 18–31 W for all models and "
        "phases. Training energy grew by 3.6x for LR, 4.6x for KNN and 3.9x for RF when the training set "
        "grew 4x. The KNN value (4.63x) is almost exactly the n log n ratio (4.61x) predicted for kd-tree "
        "construction. Thanks to batching, the coefficient of variation of the energy estimates was "
        "7–16%, lower than that of single-run KNN timings. At 100% one RF fit cost 122 J, compared with "
        "2.9 J for KNN and 2.3 J for LR.",
        "Inference energy for the whole test set was 0.05 J for LR (constant across sizes), 3.5–4.4 J for "
        "RF and 5.8–7.4 J for KNN, i.e. about 0.8 mJ per KNN prediction versus 6 µJ per LR prediction. "
        "KNN therefore shifts its cost from training to inference: its training cost is low, close to that "
        "of LR (2.9 J vs. 2.3 J at 100%), but its inference cost is the highest of the three models, which "
        "matters when a model serves many predictions.",
    ]),
    ("Classification Performance", [
        "Fig. 4 and Table V show that RF achieved the best performance at every training size, with accuracy rising "
        "from 0.863 to 0.909 and F1-score from 0.859 to 0.906. KNN improved from F1 = 0.789 to 0.835, "
        "since more stored neighbours give a denser sample of the decision boundary. LR stayed at "
        "accuracy 0.757 and F1 = 0.741 for all sizes, indicating that the linear model is limited by "
        "bias rather than by the amount of data. Precision and recall followed the same ordering (at 100%: "
        "RF 0.908/0.905, KNN 0.837/0.833, LR 0.761/0.736). The standard deviations of all performance "
        "metrics were about 0.003 or less.",
    ]),
    ("Performance–Cost Trade-off", [
        "Fig. 5 combines performance with cost. With the full training set the total estimated energy "
        "(training plus inference) was 2.3 J for LR, 10.3 J for KNN and 126.6 J for RF. RF thus bought an "
        "F1 gain of 0.071 over KNN with about 12x more energy, and a gain of 0.165 over LR with about 55x "
        "more energy. The trade-off is not purely monotonic, however: RF trained on only 25% of the data "
        "(F1 = 0.859, 34.5 J) was more accurate than KNN trained on all of it (F1 = 0.835, 10.3 J), and "
        "adding data improved RF and KNN but not LR. The choice therefore depends on the deployment: RF "
        "is preferable when accuracy matters most, LR when energy and memory are strictly limited, and KNN "
        "only when retraining is frequent and the number of predictions is small.",
    ]),
]

THREATS = [
    "Energy values are CodeCarbon estimates based on a power model rather than physical measurements, "
    "and they include background system activity during the measurement window. Peak RAM was sampled "
    "every 2 ms, so very short allocation peaks may be missed, and RSS also depends on the memory "
    "allocator. Only one dataset, default hyperparameters and n_jobs = 1 were used; "
    "results may differ for high-dimensional data, tuned models or multi-core execution. Finally, the "
    "electricity data are a time series, and the random split ignores temporal order; this is "
    "acceptable for comparing computational cost under identical conditions but may make the absolute "
    "accuracy values optimistic. The experiments ran on a laptop on which other user applications "
    "remained open, and the threads of the numerical libraries were not restricted, which explains part "
    "of the timing variance.",
]

CONCLUSION_DRAFT = [TBF.format("conclusion and future work")]
CONCLUSION = [
    "This study compared LR, KNN and RF in terms of time, memory, estimated energy and classification "
    "performance, measuring training and inference separately. The measured scaling agreed well "
    "with the theoretical analysis: LR inference was independent of n, KNN training energy followed "
    "n log n almost exactly, KNN and RF inference grew much less than linearly, consistent with the "
    "predicted logarithmic growth, and RF training was the most "
    "expensive in time, energy and memory. RF gave the best F1-score (0.906) at roughly 12x the energy "
    "of KNN and 55x that of LR, while KNN had a low training cost but the highest inference cost. "
    "Estimated energy was approximately proportional to running time, so asymptotic time complexity "
    "was a useful first predictor of energy cost for these CPU-bound algorithms.",
    "Future work: physical power measurement, more and higher-dimensional datasets, multi-core and GPU "
    "execution, tuned hyperparameters, and further algorithms such as SVM and gradient boosting.",
]

ACK = ""

REFERENCES = [
    "D. Akpınar, Ü. B. İnce, O. İlgın, and N. Gözüaçık, “A comparative analysis of divide-and-conquer "
    "algorithms in terms of energy consumption and carbon emissions,” *Akdeniz Journal of Engineering "
    "(AKUJE)*, no. 2026-04, 2026. [Online]. Available: https://izlik.org/JA45NX79ZU",
    "J.-R. Yu, C.-H. Chen, T.-W. Huang, J.-J. Lu, C.-R. Chung, T.-W. Lin, M.-H. Wu, Y.-J. Tseng, and "
    "H.-Y. Wang, “Energy efficiency of inference algorithms for clinical laboratory data sets: Green "
    "artificial intelligence study,” *J. Med. Internet Res.*, vol. 24, no. 1, Art. no. e28036, 2022, "
    "doi: 10.2196/28036.",
    "K. Penev, A. Gegov, O. Isiaq, and R. Jafari, “Energy efficiency evaluation of artificial "
    "intelligence algorithms,” *Electronics*, vol. 13, no. 19, Art. no. 3836, 2024, "
    "doi: 10.3390/electronics13193836.",
    "A. C. Iyer, N. Akshatha, and B. Suma, “Green AI: A comprehensive framework for energy-, latency-, "
    "memory-, and carbon-efficient deep learning model optimization,” *IEEE Access*, vol. 14, "
    "pp. 110919–110939, 2026, doi: 10.1109/ACCESS.2026.3714889.",
    "B. Koç and D. Çetintaş, “Sustainability-aware evaluating of Turkish sentiment analysis: "
    "Performance, efficiency of BERTurk, DistilBERTurk, and ConvBERTurk on Humir,” *Malatya Turgut "
    "Özal Univ. J. Eng. Nat. Sci.*, vol. 6, no. 2, pp. 54–61, 2025, doi: 10.46572/naturengs.1776538.",
    "T. Saray Çetinkaya and A. Sertbaş, “Derin öğrenme algoritmalarının GPU ve CPU donanım mimarileri "
    "üzerinde uygulanması ve performans analizi: Deneysel araştırma,” *Avrupa Bilim ve Teknoloji "
    "Dergisi*, no. 33, pp. 10–19, 2022, doi: 10.31590/ejosat.937936.",
    "Z. Zhang and J. Li, “A review of artificial intelligence in embedded systems,” *Micromachines*, "
    "vol. 14, no. 5, Art. no. 897, 2023, doi: 10.3390/mi14050897.",
    "F. Pedregosa *et al.*, “Scikit-learn: Machine learning in Python,” *J. Mach. Learn. Res.*, "
    "vol. 12, pp. 2825–2830, 2011.",
    "L. Breiman, “Random forests,” *Mach. Learn.*, vol. 45, no. 1, pp. 5–32, 2001, "
    "doi: 10.1023/A:1010933404324.",
    "T. Cover and P. Hart, “Nearest neighbor pattern classification,” *IEEE Trans. Inf. Theory*, "
    "vol. 13, no. 1, pp. 21–27, 1967, doi: 10.1109/TIT.1967.1053964.",
    "J. L. Bentley, “Multidimensional binary search trees used for associative searching,” "
    "*Commun. ACM*, vol. 18, no. 9, pp. 509–517, 1975, doi: 10.1145/361002.361007.",
    "G. Louppe, “Understanding random forests: From theory to practice,” Ph.D. dissertation, "
    "Univ. of Liège, Liège, Belgium, 2014, arXiv:1407.7502.",
    "J. Vanschoren, J. N. van Rijn, B. Bischl, and L. Torgo, “OpenML: Networked science in machine "
    "learning,” *SIGKDD Explor.*, vol. 15, no. 2, pp. 49–60, 2013, doi: 10.1145/2641190.2641198.",
    "M. Harries, “SPLICE-2 comparative evaluation: Electricity pricing,” Tech. Rep., Univ. of New South "
    "Wales, Sydney, Australia, 1999.",
    "CodeCarbon. Accessed: Dec. 2026. [Online]. Available: https://codecarbon.io/",
    "D. C. Liu and J. Nocedal, “On the limited memory BFGS method for large scale optimization,” "
    "*Math. Program.*, vol. 45, pp. 503–528, 1989, doi: 10.1007/BF01589116.",
]


def numbers(s, info, ds):
    cls = ", ".join(f"{k}: {v:,}" for k, v in ds["classes"].items())
    return dict(n_samples=f'{ds["n_samples"]:,}', n_features=ds["n_features"],
                features=", ".join(ds["feature_names"]), class_dist=cls,
                missing=ds["missing_values"], n_train_full=f'{ds["n_train_full"]:,}',
                n_test=f'{ds["n_test"]:,}')
