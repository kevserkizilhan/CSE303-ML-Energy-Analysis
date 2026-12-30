"""All text of the paper. build_paper_ieee.py places it in the IEEE template.

The tables are read from results/summary.csv. The numbers inside the sentences are
written by hand, so they must be checked again if the experiment is ever repeated."""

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

ABSTRACT = (
    "This paper compares Logistic Regression (LR), k-Nearest Neighbors (KNN) and Random Forest (RF) on the "
    "OpenML electricity dataset (45,312 samples) in terms of classification performance, training and "
    "inference time, peak RAM usage and estimated energy consumption. Each model was trained with 25%, 50% "
    "and 100% of the training set, and each configuration was repeated five times (45 runs) on a laptop CPU. "
    "Energy was estimated with CodeCarbon by repeating short operations in windows of about ten seconds. "
    "When the training set grew four times, mean training energy grew 3.6 times for LR, 4.6 times for KNN and "
    "3.9 times for RF, while inference energy grew by at most 1.3 times. These ratios are compatible with "
    "the expected time complexities, but three sizes and five repetitions cannot prove a growth order. "
    "With the full training set, RF reached the highest F1-score (0.906) but needed about 12 times the "
    "estimated energy of KNN (F1 = 0.835) and 55 times that of LR (F1 = 0.741). KNN was cheap to train "
    "but had the highest inference cost.")

INTRO = [
    "Machine learning (ML) models are often compared by accuracy only. Accuracy does not show how much time, "
    "memory and energy a model needs, and these costs can differ greatly between algorithms. Earlier studies "
    "report that energy use depends on the algorithm and its implementation [1], [3], and that the most "
    "accurate model can also be the most expensive one [5].",
    "Algorithm analysis describes cost with asymptotic notation such as O(n log n). Real cost also depends on "
    "constant factors, memory access, the library and the hardware. For this reason we compare the "
    "theoretical complexity of three classifiers with measurements.",
    "We study Logistic Regression (LR), k-Nearest Neighbors (KNN) and Random Forest (RF) because they "
    "represent three different ideas: a linear model, a model that stores the training data, and an ensemble "
    "of decision trees. Their expected costs are therefore also different. All models solve the same binary "
    "classification task on the same computer. We (i) measure time, peak RAM and estimated energy separately "
    "for training and inference, (ii) derive the complexity of the scikit-learn implementations, (iii) compare "
    "expected and measured growth over three training-set sizes, and (iv) discuss the trade-off between "
    "performance and cost.",
]

RELATED = [
    "Yu et al. [2] compared LR, KNN, support vector machines, RF, extreme gradient boosting (XGB) and neural "
    "networks on two clinical laboratory datasets. RF and XGB had the highest AUROC values, while XGB and LR "
    "had the shortest inference times. They studied inference; we also measure training, peak RAM and the "
    "effect of the training-set size.",
    "Akpınar et al. [1] compared MergeSort, QuickSort and two matrix multiplication algorithms by time, "
    "CodeCarbon-estimated energy and carbon emissions. They used batched windows of about ten seconds and "
    "found that energy depends on the data distribution and implementation as well as on asymptotic "
    "complexity. We use the same batching idea for short ML operations.",
    "Penev et al. [3] studied the energy efficiency of heuristic search and optimisation algorithms. Çetinkaya "
    "and Sertbaş [6] compared CNN, RNN and LSTM models on CPU and GPU hardware with three datasets of "
    "different sizes. Koç and Çetintaş [5] compared three Turkish language models and reported that the most "
    "accurate one also had the highest memory use, runtime and estimated carbon cost. Iyer et al. [4] "
    "proposed a framework for selecting pruning and quantization settings by energy, latency, memory and "
    "carbon. Zhang and Li [7] reviewed AI on embedded devices with limited resources.",
    "Most of these studies examine deep learning, or only the inference phase. Our study covers both phases "
    "of three classical classifiers and relates the measurements to their asymptotic complexity.",
]

THEORY = [
    ("Notation", [
        "Let n be the number of training samples, d the number of features, m the number of test samples, k the "
        "number of neighbours, B the number of trees, K the number of features tried at each split and T the "
        "number of optimizer iterations. All models are used through scikit-learn [8].",
    ]),
    ("Logistic Regression", [
        "LR models the class probability as P(y=1|x) = σ(wᵀx + b), where σ is the sigmoid function. Training "
        "minimises the L2-regularised log-loss with the L-BFGS method [16]. Each iteration computes the loss and "
        "the gradient over all samples in O(n·d) time. The update of the search direction uses only a short "
        "history of vectors, so its O(d) cost is small in comparison. Training therefore costs O(T·n·d). The "
        "model stores d + 1 parameters, i.e. O(d). Prediction needs one dot product per sample, which gives "
        "O(m·d) for the test set, independent of n.",
    ]),
    ("k-Nearest Neighbors", [
        "KNN stores the training set and classifies a sample by the majority vote of its k nearest training "
        "samples [10]. We use Euclidean distance and a kd-tree index [11]. Building the tree with median splits "
        "takes O(d·n log n) time, and the model needs O(n·d) memory because it keeps the training data. In low "
        "dimension (here d = 8) one query takes about O(d·log n) on average, but it can grow to O(n·d) if few "
        "branches can be skipped. Inference therefore costs between O(m·d·log n) and O(m·n·d).",
    ]),
    ("Random Forest", [
        "RF trains B decision trees, each on a bootstrap sample of the training data, and considers only K random "
        "features at each split [9]. In scikit-learn, the class probabilities of the trees are averaged. The "
        "samples of a node are sorted to find the best split. If the splits are reasonably balanced, training "
        "costs Θ(B·K·n log² n) [12]. A bootstrap sample contains about 0.632n distinct samples, which changes "
        "only the constant factor in this expression. In the worst case (very unbalanced trees) the cost rises to "
        "O(B·K·n² log n). The trees have O(n) nodes each, so the forest needs O(B·n) memory. Prediction follows "
        "one path per tree, which gives O(m·B·log n) on average.",
    ]),
    ("Energy", [
        "Energy, average power and time are related by E = P_avg × T. If the average power is similar for all "
        "operations, energy grows in the same way as time, and the time complexity also describes the growth "
        "of energy.",
    ]),
]

COMPLEXITY_ROWS = [
    ["LR (L-BFGS)", "O(T·n·d)", "O(m·d)", "O(d)"],
    ["KNN (kd-tree)", "O(d·n log n)", "O(m·d·log n) avg., O(m·n·d) worst", "O(n·d)"],
    ["RF (B trees)", "Θ(B·K·n log² n) avg.", "O(m·B·log n) avg.", "O(B·n)"],
]
COMPLEXITY_NOTE = ("Assumptions: dense numeric data; d = 8, k = 5, B = 100, K = ⌊√d⌋ = 2; no depth limit; "
                   "average cases assume reasonably balanced trees. Median imputation and standardisation "
                   "add at most O(d·n log n) to training and O(m·d) to inference.")

METHOD = [
    ("Dataset", [
        "We used the OpenML electricity dataset (data_id 151) [13], [14]. It describes the electricity market of "
        "New South Wales, Australia, from May 1996 to December 1998. Each record covers 30 minutes, and the "
        "target class (UP/DOWN) shows whether the price is above or below its average over the last 24 hours. "
        "The dataset has {n_samples} samples, {n_features} input features ({features}) and {missing} missing "
        "values. The class distribution is {class_dist}. All features except the day were already scaled to 0–1 "
        "by the data provider; the day was used as a number from 1 to 7. "
        "The dataset is large enough to compare three training sizes and small enough for a laptop CPU.",
    ]),
    ("Preprocessing and Data Split", [
        "A stratified random 80/20 split with seed 42 produced {n_train_full} training and {n_test} test "
        "samples. The test set was the same in all runs. The 25% and 50% subsets were drawn only from the "
        "training set. All models used the same pipeline of median imputation and standardisation, which was "
        "fitted only on the training samples. The imputation step had no effect on the values because the data "
        "have no missing values.",
    ]),
    ("Models and Experimental Design", [
        "LR used the lbfgs solver with C = 1 and max_iter = 1000. KNN used k = 5 and a kd-tree. RF used 100 trees "
        "with default settings (max_features = sqrt, no depth limit). KNN and RF were run with n_jobs = 1, so "
        "scikit-learn used one worker. LR has no such setting here, because n_jobs has no effect on it in the "
        "version used. Threads inside the numerical libraries (e.g. BLAS) were not limited. The 3 models × "
        "3 training sizes were repeated 5 times with seeds 43–47, which gives 45 experiments. The seed changes "
        "the 25% and 50% subsets and the randomness of RF. A short warm-up preceded the measurements. We "
        "report the mean and the sample standard deviation of the five repetitions.",
    ]),
    ("Measurement Protocol", [
        "Time was measured with time.perf_counter for one fit on the training subset and one prediction of the "
        "full test set. During the same call, a background thread read the resident set size (RSS) of the "
        "process every 2 ms with psutil. We report the highest RSS and its increase over the value just before "
        "the call (ΔRAM). Performance was measured by accuracy and by macro-averaged precision, recall and "
        "F1-score.",
        "Energy was estimated with CodeCarbon [15], which takes one sample per second. Because many operations "
        "last only milliseconds, each operation was repeated k = ⌈10 s / t⌉ times in one window, where t is the "
        "time of the single measured call. The energy of one operation is E_window / k. The value k was between "
        "2 (RF training) and 5,821 (LR inference). Ten seconds was a target and not a minimum: the repeated calls "
        "were often faster than the first one, so the real windows lasted 1.8–15.5 s (median 10.4 s), and 41 of "
        "the 90 windows were shorter than 10 s.",
        "The reported energy is the sum of the CPU and RAM estimates of CodeCarbon. Its GPU estimate, about "
        "53% of the CodeCarbon total over all windows, was excluded because no experiment used the GPU. The "
        "console log (run_log.txt) was written before this correction and therefore shows CPU + RAM + GPU, "
        "while results.csv and summary.csv contain CPU + RAM. The GPU values remain in emissions.csv. All energy values "
        "are software estimates and not measurements of a power meter, so they are most useful for relative "
        "comparison.",
    ]),
]

FIGURES = [
    ("fig1_dataset_size_vs_time.png", "Training-set size vs. training and inference time "
                                      "(log scale; mean ± std over 5 runs)."),
    ("fig2_dataset_size_vs_peak_ram.png", "Training-set size vs. peak RAM increase during "
                                          "training and inference."),
    ("fig3_dataset_size_vs_energy.png", "Training-set size vs. CodeCarbon-estimated energy per "
                                        "fit and per test-set prediction (log scale)."),
    ("fig4_dataset_size_vs_performance.png", "Training-set size vs. accuracy, precision, recall "
                                             "and F1-score (macro average)."),
    ("fig5_performance_vs_cost_tradeoff.png", "F1-score vs. total estimated energy, total time "
                                              "and peak RAM increase (totals computed per run)."),
]

RESULTS = [
    ("Time", [
        "Table III and Fig. 1 show the measured times. All growth factors below compare 100% with 25% of the "
        "training set, i.e. about four times more samples. LR training time grew from 0.021 s to 0.072 s "
        "(3.4x), close to the 4x of a linear cost. RF was the slowest model to train and grew from 1.06 s to 4.39 s "
        "(4.1x). This is less than the 5.3x given by n log² n. KNN training grew from 0.030 s to 0.123 s (4.1x), "
        "but single runs varied strongly: at 50% one run took 0.301 s and the other four 0.036–0.067 s, so the "
        "standard deviation was larger than the mean.",
        "LR predicted the 9,063 test samples in 2.4–3.0 ms at all training sizes. KNN had the slowest inference "
        "and grew from 0.212 s to 0.298 s (1.4x). A brute-force search would grow by about 4x and log n by 1.15x, "
        "so the kd-tree avoided most distance computations, although growth was somewhat faster than "
        "logarithmic. RF inference grew from 0.138 s to 0.164 s (1.2x), close to the logarithmic expectation.",
    ]),
    ("Memory", [
        "Table IV lists the absolute peak RSS and ΔRAM. The absolute value includes the Python interpreter, the "
        "libraries and the dataset (about 210 MB before each phase), so Fig. 2 shows ΔRAM. RF training needed the "
        "most additional memory: 16.8 MB at 25% and 62.6 MB at 100% (3.7x). This is close to linear, as expected "
        "from O(B·n). LR and KNN needed about 9 MB at 100%. For KNN this includes the stored data and the tree. "
        "The LR model itself has only nine parameters, so its increase comes from temporary copies of the "
        "training data. The KNN value at 25% (0.03 MB) is too small to be a realistic size of the model; the "
        "process probably reused memory that it had already reserved. During inference ΔRAM was about 2 MB or "
        "less for all models and showed no clear trend.",
    ]),
    ("Energy", [
        "Fig. 3 shows the estimated energy. Training energy grew by 3.6x for LR, 4.6x for KNN and 3.9x for RF. "
        "The KNN value is close to the 4.6x given by n log n. However, the KNN ratio was between 3.9x and 5.4x in the "
        "five repetitions, so linear growth (4x) cannot be excluded. With all training data one RF fit needed "
        "122 J, compared with 2.9 J for KNN and 2.3 J for LR.",
        "Inference on the whole test set needed 0.05 J for LR, 3.5–4.4 J for RF and 5.8–7.4 J for KNN. With all "
        "training data this is about 0.8 mJ per KNN prediction and 6 µJ per LR prediction. KNN therefore moves "
        "its cost from training to inference.",
        "Energy followed time because the estimated CPU + RAM power changed little between the models: the "
        "average per model, phase and size was 25.7–30.1 W, and single windows were between 23.1 W and 39.0 W. "
        "This agreement is not independent evidence, because a software estimate with nearly constant "
        "power gives energy proportional to time.",
    ]),
    ("Classification Performance", [
        "Table V and Fig. 4 show that RF had the best scores at every training size. Its F1-score rose from 0.859 "
        "to 0.906 and its accuracy from 0.863 to 0.909. The F1-score of KNN rose from 0.789 to 0.835. LR stayed at "
        "0.741, which suggests that a linear decision boundary, and not the amount of data, limits this model. "
        "Always predicting DOWN would give an accuracy of about 0.575, so all models learned useful information. "
        "The standard deviations of all scores were about 0.003 or less.",
    ]),
    ("Performance–Cost Trade-off", [
        "Fig. 5 combines the F1-score with the total cost of one training and one prediction of the test set. "
        "With all training data the total estimated energy was 2.3 J for LR, 10.3 J for KNN and 126.6 J for RF. "
        "Compared with KNN, RF improved the F1-score by 0.071 and used about 12 times the energy. Compared with "
        "LR, it improved the F1-score by 0.165 and used about 55 times the energy.",
        "RF trained on 25% of the data (F1 = 0.859, 34.5 J) had a higher F1-score than KNN trained on all data (F1 = "
        "0.835, 10.3 J) and needed about 27% of the energy of the full RF. Using less training data is thus one "
        "way to reduce the cost of RF. For this dataset, RF is suitable when the F1-score is most important and "
        "LR when the lowest cost is most important. KNN lies between them, but its inference cost is paid again "
        "for every new prediction.",
    ]),
]

LIMITATIONS = [
    "*Energy.* The values are software estimates. In the CodeCarbon log, CPU power showed no correlation with "
    "the logged CPU utilization (r = −0.04), and the log does not state how the power was obtained. Absolute "
    "values should therefore be used with caution. The estimate also covers the whole computer, including "
    "background programs.",
    "*Repetitions.* The runs were not in random order. From the first to the fifth repetition the average "
    "estimated power fell from 32.7 W to 24.4 W, while RF training with all data became slower (3.4 s in the "
    "first and 4.5 s in the last repetition). The standard deviations include this drift. No statistical "
    "significance test was performed.",
    "*Time and memory.* Each time value comes from a single call that ran together with the RAM sampling "
    "thread. Memory peaks shorter than 2 ms can be missed.",
    "*Data split.* The records form a time series, but the split was random. Test records therefore have "
    "neighbours in time in the training set, and the date is an input feature. This can make the scores "
    "higher than for real future data, and KNN and RF may profit more than LR. The scores show performance on "
    "randomly held-out records and not the ability to forecast prices. A chronological split would be needed for that.",
    "*Scope.* We used one dataset, three training sizes, one computer and untuned models. The results may not "
    "hold for data with many features or for parallel execution.",
]

CONCLUSION = [
    "We compared LR, KNN and RF by time, memory, estimated energy and classification performance in 45 runs. RF "
    "had the highest F1-score (0.906) and the highest training cost. LR was the cheapest model but its F1-score "
    "stayed at 0.741. KNN was almost as cheap to train as LR and had the most expensive inference.",
    "The measured growth was compatible with the complexity analysis: LR inference hardly depended on the "
    "training-set size, KNN and RF inference grew much more slowly than linearly, and training cost grew roughly "
    "in proportion to the training-set size. In this experiment the time complexity was a useful first "
    "indicator of estimated energy.",
    "Future work could use a power meter, a chronological split, random run order, more training sizes and "
    "datasets with more features.",
]

ACK = (
    "An AI assistant (Claude, Anthropic) was used to edit the language of this paper, to simplify the source "
    "code and to check the reported numbers against the result files. It did not produce or change any "
    "experimental data. The authors are responsible for the final content.")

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
    "M. Harries, “SPLICE-2 comparative evaluation: Electricity pricing,” Univ. of New South Wales, "
    "Sydney, Australia, Tech. Rep. UNSW-CSE-TR-9905, 1999.",
    "CodeCarbon. Accessed: Dec. 2026. [Online]. Available: https://codecarbon.io/",
    "D. C. Liu and J. Nocedal, “On the limited memory BFGS method for large scale optimization,” "
    "*Math. Program.*, vol. 45, pp. 503–528, 1989, doi: 10.1007/BF01589116.",
]
