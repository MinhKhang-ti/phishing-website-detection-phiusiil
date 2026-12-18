# PhishLens presentation script

Team N23DCAT034 · 21 slides · 2081 words. Estimated duration is 15.9 minutes at 131 words per minute, excluding the demo and questions.

The speaking order is a plan. The workload shares appear on page 2 of the course report.

## SPEAKER 1 · LƯƠNG CHÍ VINH

### Slide 01 · PhishLens
Approx. 46 seconds. Introduce the team and the research question.

Good morning. I’m Lương Chí Vinh, presenting with Phạm Minh Khang and Dư Hoàng Phi. Our team built PhishLens for Introduction to Data Science at PTIT. We wanted to know what a high phishing detection score actually measures. Does the model recognize risky links, or does it recognize how the researchers collected those links? We started by checking the original URLs in PhiUSIIL and comparing their formats. We then tested several classifiers and investigated the cases they missed. Finally, we built a local application that gives separate scores for a host and a page path. I’ll start with the data.

*Evidence*  Course report N23DCAT034.pdf, pages 1–2. The speaking order is a presentation plan.

### Slide 02 · Can a host score tell us whether a specific page is safe?
Approx. 45 seconds. Point to the shared host and then to /docs.

Both links use the same host. The first points to its homepage, and the second adds the path /docs. In our demo, the host score stays at 5.86 out of 100 for both links. The second link also gets a path score of 28.64, which falls in the review band. These reserved examples illustrate what the application does. They do not establish the safety of a real page. The workflow below shows how we moved from auditing the dataset to testing a model, querying mistakes in SQLite and building the demo. The benchmark and the demo use different models.

*Evidence*  Report, Table 6. Demo examples in src/demo_server.py and web/smoke.mjs.

### Slide 03 · Why we chose PhiUSIIL (UCI 967) as our core benchmark
Approx. 45 seconds. Compare the three UCI entries with the selected dataset.

We looked for labeled examples with the original URL string. The other two UCI datasets in the table provide encoded features. PhiUSIIL preserves the URL, so we can check the protocol, host and path ourselves. Prasad and Chandra published the dataset in 2024. The CSV has 235,795 records and 56 columns, including an identifier and a label. We verified the downloaded archive with SHA-256 and compared the extracted CSV with our project copy. That check confirms the file version. Reproducing the model results also depends on the code, data splits and software environment. We discuss the external datasets later.

*Evidence*  UCI datasets 967, 327 and 379. src/download_data.py and data/raw/phiusiil_uci_967.zip.

### Slide 04 · Which fields could reveal the label?
Approx. 44 seconds. Compare CSV rows 2 and 333. Row 1 is the first observation after the header.

Rows 2 and 333 have a recorded length of 23 and the same HTTPS flag, but their labels differ. We also checked two fields that could make classification artificially easy. Every legitimate URL had a similarity index of 100. Another 786 phishing URLs also had that value. We could not verify the reference list used to compute the index, so we excluded it. The filename prefix mw appeared in 36,286 of the 100,945 phishing records and in no legitimate records. We excluded filenames as well. Separately, we changed the target encoding so that one means phishing.

*Evidence*  Raw PhiUSIIL CSV, data rows 1, 2, 12 and 333, counted after the header, plus a full count of FILENAME starting with mw. reports/logs/phase1_audit_summary.json.

### Slide 05 · All legitimate URLs shared one format in PhiUSIIL
Approx. 44 seconds. Distinguish URL format from the recorded HTML length.

Every legitimate URL in PhiUSIIL was an HTTPS homepage with a www prefix and no query or fragment. We allowed a trailing slash. Only 1,038 of 100,945 phishing URLs shared that format. We found another difference in the HTML records. None of the legitimate records had fewer than 102 lines, while 77,508 phishing records did. Exactly 26,357 phishing records had two lines. The dataset cannot tell us why each record was short or whether the site was offline. Restricting the comparison to records with at least 102 lines reduced the AUC of LargestLineLength from 0.8163 to 0.5201.

*Evidence*  Raw CSV, LineOfCode and URL. reports/logs/phase2_eda_summary.json. The original EDA figure uses the supplied IsHTTPS flag.

### Slide 06 · The supplied IsHTTPS flag disagreed with 493 phishing URLs
Approx. 44 seconds. Contrast the field in the CSV with the protocol at the start of each URL.

The supplied HTTPS flag was positive on 49,689 phishing records. Only 49,196 phishing URLs actually began with HTTPS. The remaining 493 started with HTTP and contained the letters https later in the URL. We found the literal string https followed by a colon and two slashes inside the query in 305 cases. That observation does not establish how the original extractor worked. We also found 187,151 discrepancies between URLLength and the raw string length. In 187,149 of those cases the raw string was one character longer. We excluded the HTTPS flag and documented the separate length issue.

*Evidence*  Raw CSV fields URL, URLLength, IsHTTPS and label. Report, Table 3. URLLength remains among the benchmark features.

### Slide 07 · Separating related URLs by approximate domain group
Approx. 46 seconds. Compare the row split with the grouped split, then hand over to Khang.

We removed the scheme, the leading www and a trailing slash from lowercased URLs while keeping the path. We found 43 normalized keys with conflicting labels and removed all 86 affected rows. Dropping another 3,962 redundant rows left 231,747 records. In the random split, 9,316 test rows shared a domain group with a training example. We instead used seven stratified group folds, assigning five to training, one to validation and one to testing. The resulting splits shared no groups under the project’s approximate domain key. Related sites that the key fails to connect can still exist. Khang will explain feature selection.

*Evidence*  src/phase3_cleaning_split.py, reports/logs/phase3_cleaning_summary.json and phase8_bias_study.json.

## SPEAKER 2 · PHẠM MINH KHANG

### Slide 08 · How removing webpage features changed validation F1
Approx. 44 seconds. Follow the Random Forest column without switching model families.

Thank you, Vinh. I’m Phạm Minh Khang. We started with 50 numeric features. Removing the similarity index left 49. We then removed the HTTPS flag and two redundant fields to obtain the 46 features in Track A. The Random Forest still reached validation F1 of 0.9985. When we removed the 27 webpage features, the same experiment produced 0.9342 on the 19 URL features in Track B. That is the comparison in this table. The experiments on the next slide use different model settings. We also tested a 17-feature variant because two supplied probability features had uncertain provenance.

*Evidence*  reports/logs/phase4_feature_selection.json, ablation_validation. Phase 8 also excludes TLDLegitimateProb and URLCharProb.

### Slide 09 · Non-linear boosted trees beat linear baselines on 19 URL features
Approx. 42 seconds. Compare validation F1 at the selected thresholds.

In Phase 5 we compared five classifiers using the same 19 URL features and 33,108 validation examples. The majority classifier predicted no phishing cases, so its phishing F1 was zero. Logistic regression reached 95.17 percent after threshold selection. The decision tree reached 98.33 percent, and the Random Forest reached 99.49 percent. HistGradientBoosting had the highest validation F1 at 99.75 percent. It can represent interactions among the URL features, although the experiment does not isolate why it won. We used a threshold of 0.38 for the subsequent test, based on the validation results.

*Evidence*  reports/logs/phase5_model_development.json, track_b_url_only_19. PR-AUC is the project label for average precision.

### Slide 10 · Test results on 33,110 URLs from 24,331 domain groups
Approx. 42 seconds. Point to the URL-only model and its confusion matrix.

The test set contained 33,110 URLs from 24,331 approximate domain groups. With webpage features, HistGradientBoosting achieved 99.91 percent F1. Using the 19 URL features, it achieved 99.71 percent F1. The model detected 13,801 of the 13,850 phishing URLs and missed 49. It also flagged 32 legitimate URLs. The validation and test scores were close, but both sets came from the same collection. This comparison cannot rule out overfitting or establish how the model handles a different data source. To understand what the overall score might hide, we examined the 49 misses.

*Evidence*  reports/logs/phase6_test_evaluation.json, test_at_val_best_f1. SQLite test_scores, model url19. The reported metrics are rounded.

### Slide 11 · 43 of 49 misses (87.76%) were https://www. phishing homepages
Approx. 45 seconds. Contrast recall on the 119 matching homepages with recall on all other phishing URLs.

Of the 1,038 phishing homepages in the raw data, 744 remained after cleaning. The test split contained 119. Our URL model detected 76 and missed 43, so recall for this group was 63.87 percent. We estimated an interval of 53.51 to 73.11 percent by resampling 103 domain groups. On the other 13,731 phishing URLs, recall was 99.96 percent. The format rule made the problem especially clear. It labeled every matching homepage legitimate, missed all 119 phishing homepages and still reached 99.57 percent overall F1. The shared format is observable. We did not establish the attack technique for every case.

*Evidence*  reports/logs/phase8_bias_study.json, 10,000 bootstrap repetitions. SQL test_scores. Report, Figure 5 and Table 9.

### Slide 12 · Three additional datasets supplied 1,242,541 raw rows
Approx. 46 seconds. Distinguish the raw source counts from the final test populations.

All legitimate URLs in PhiUSIIL were homepages. We needed examples of legitimate paths, so we added two Kaggle datasets. The table counts raw observations before filtering. The first Kaggle set also includes malware and defacement. We kept only benign and phishing records. The second set provided domain age and DNS fields for a separate experiment. We reserved Mendeley for testing. Its observations did not determine the training weights or thresholds. The path result pools 44,530 cases from Kaggle and Mendeley. We checked the 2,061 phishing paths from PhiUSIIL separately. A dataset’s publication year does not establish when each URL was collected.

*Evidence*  reports/external_study.md, infrastructure_study.md, scope_study.md and reports/logs/scope_study.json. The 130,195 hosts refer to infrastructure preparation.

### Slide 13 · What did the missing age and DNS records reveal?
Approx. 46 seconds. Keep the two age and DNS experiments separate from the SSL study.

On 19,196 test records, the baseline using host features and Tranco reached 90.02 percent F1. Adding two indicators of whether age and DNS data were available raised F1 to 96.37 percent. Missing values alone carried information about the labels. To reduce that effect, we used complete cases, with 42,618 training records, 9,418 validation records and 8,818 test records. Adding age and DNS raised test F1 from 88.84 to 90.37 percent. The unrounded difference was 1.54 percentage points. Separately, adding the recorded SSL field on UCI 327 raised F1 from 78.45 to 90.53 percent. The demo does not check live certificates.

*Evidence*  reports/logs/infrastructure_study.json, experiments.new_test, matched and ssl_control. The SSL comparison uses five folds on UCI 327.

### Slide 14 · The subdomain model reduced false high-risk alerts by 74%
Approx. 52 seconds. Separate the v2 effect from the v2.1 adjustment. Hand over to Phi.

The base host model uses 21 structural features and four rank fields. The path model uses 18 features and receives no host score. For subdomains, we combine a tree model with character TF-IDF logistic regression. On 12,184 test subdomains, the separate v2 model cut false high-risk alerts from 360 to 92 but raised the review count from 987 to 1,837. Version 2.1 lets a low-risk parent influence eligible uncertain cases. Both historical ranks must be within the top 10,000, and shared platforms are excluded. The rule moved one legitimate case from review to low risk. We reviewed test results while refining it, so a fresh evaluation is needed. Phi will explain the SQL checks.

*Evidence*  src/subdomains.py, inherit. reports/logs/scope_study.json. Binary F1 uses a single threshold. The interface uses separate low and high cutoffs.

## SPEAKER 3 · DƯ HOÀNG PHI

### Slide 15 · Auditing 231,747 cases & 132,440 predictions with relational SQL
Approx. 43 seconds. Point to the recorded SQL result for the format rule and the URL model.

Thank you, Khang. I’m Dư Hoàng Phi. We used SQLite to check the results independently of the charts. The cases table contains 231,747 cleaned records. Four variants each produced 33,110 test predictions, giving 132,440 prediction rows. The test_scores view joins the cases, variants and predictions. The query shown here counts detections and misses on the 119 phishing homepages. We verified that the format rule detected none and that the 19-feature model detected 76. The study database stores derived fields and identifiers. A separate database for the application keeps up to 100 host results.

*Evidence*  sql/schema.sql, sql/metrics.sql, src/phase8_bias_study.py and src/demo_server.py. Local study database data/processed/phiusiil.sqlite.

### Slide 16 · How often do the five nearest records share a label?
Approx. 44 seconds. Compare the two query sets, then explain why examples do not decide the score.

We selected one reference record from each of 121,702 training groups. After transforming and normalizing 17 URL features, we used cosine similarity to find five neighbors per query. Across 1,000 sampled validation queries, 4,890 of 5,000 pairs shared the same label. For the 104 phishing homepages, 317 of 520 pairs matched. That is 60.96 percent. Query 170345 illustrates the difference between similarity and classification. All five cosine scores exceeded 0.99, yet only two neighbors carried the phishing label. The application uses a separate 14-feature host comparison. Those example labels do not affect the risk score.

*Evidence*  src/case_recommendations.py, src/demo_model.py and recommendations joined to cases. Expected random values use the training gallery class distribution.

### Slide 17 · Host F1 ranged from 60.33% to 93.05% across sources
Approx. 45 seconds. Emphasize the small sample in the popularity check.

Across 49,904 host test cases, F1 was 81.42 percent. It ranged from 60.33 percent on Mendeley to 93.05 percent on the Kaggle URL Features source. The path model achieved 63.76 percent on a different set of 44,530 test paths. We also looked at observed root homepages in the top 10,000 of the 2026 Tranco list. The low-risk band included 320 of 323 legitimate examples and seven of eight phishing examples. Eight cases are too few for a stable error estimate. This check shows that a popular host can receive a low score even when its archived label is phishing.

*Evidence*  reports/logs/scope_study.json and scope_audit.json, observed_homepages. src/audit_scopes.py. Test results were reviewed during development.

### Slide 18 · One URL produces separate host and path scores
Approx. 50 seconds. Use the two reserved example addresses in the local demo.

For the first example, the host score is 5.86 out of 100. The path /docs receives 28.64 and goes to review. Removing the path leaves the host score unchanged. In the second example, the subdomain scores 78.59 and the path scores 32.72. The interface therefore shows a high-risk host and a path that needs review. The table shows two decimals and the screen rounds to one. The application compares unrounded values with the cutoffs. In the browser workflow, the browser sends the origin and 18 numeric features to the local server. We checked that it omitted the raw path and query text and made no request to the destination.

*Evidence*  web/app.js (source), web/public/app.js (served), web/smoke.mjs, src/demo_server.py and reports/logs/scope_study.json. Synthetic examples, not independently labeled websites.

### Slide 19 · Team responsibilities and project checks
Approx. 45 seconds. Use the report for the workload shares and distinguish them from speaking time.

Our team confirmed the work allocation in the course report. Vinh coordinated the project and prepared the data, accounting for 40 percent. Khang worked on the models and GitHub, accounting for 30 percent. I handled SQL, the interface and testing for the remaining 30 percent. The speaking order is our presentation plan. We ran 31 Python tests across seven test modules and checked the browser workflow in Chrome. We also verified the evidence files against their recorded hashes. These checks cover specific behavior and reported results. They do not guarantee that every future installation will produce identical measurements.

*Evidence*  Course report, page 2. tests/, web/smoke.mjs, requirements-demo.txt, PhishLens.cmd and the evidence archive.

### Slide 20 · Current Limitations & Future Improvements
Approx. 49 seconds. Read across each row. End with the trade-off between fewer reviews and missed phishing cases.

Our demo can score a link without opening it. That also means it cannot see a fake sign-in form on the page. We could test whether archived page content and infrastructure records help us catch these cases. We also need a stronger test of how the model handles new data. Host F1 varied across sources, and some popularity ranks came from a later date than the URLs. We would freeze the model and use only information available at the time. Finally, more than half of the paths went to review. We want to reduce that workload while tracking how many phishing links receive a low score.

*Evidence*  Course report, Table 10 and Figure 6. Review counts were 22,723 of 49,904 hosts and 23,404 of 44,530 paths. See reports/logs/scope_study.json and reports/infrastructure_study.md. The right column lists proposals for future evaluation.

### Slide 21 · What a low risk score means
Approx. 45 seconds. Close with the distinction between an archived label and a current safety judgment.

A low risk score cannot verify a website. On PhiUSIIL, 43 of our 49 missed phishing URLs shared the homepage format of legitimate examples. In the application tests, the low-risk band contained 331 phishing hosts and 1,473 phishing paths. The seven low-risk phishing examples from the popularity check are already included in the host count. We propose a future test using newer observations and only the information available on each collection date. This would address the risk of using later rank data to evaluate older URLs. Thank you for listening. We are ready for questions and the demo.

*Evidence*  Report, Tables 9–12, scope_audit.json and reports/scope_study.md. The time-based evaluation is a proposed next step.
