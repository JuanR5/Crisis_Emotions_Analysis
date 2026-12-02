# Inter-evaluator agreement – batch 3

Evaluators: E1 (`batch_3_1.json`), E2 (`batch_3_2.json`), E3 (`batch_3_3.json`), E4 (`batch_3_4.json`)  
Items: 100. Empty labels count as missing. Scale (Landis & Koch): ≤0 poor, ≤.20 slight, ≤.40 fair, ≤.60 moderate, ≤.80 substantial, >.80 almost perfect.

## Emotion

| metric | value | interpretation | items used |
|---|---|---|---|
| Krippendorff's α (nominal) | 0.396 | fair | 100 (≥2 labels) |
| Fleiss' κ | 0.394 | fair | 100 (all 4 labelled) |

Labelled items per evaluator: E1 100, E2 100, E3 100, E4 100

### Pairwise Cohen's κ

| pair | κ | interpretation | observed agreement | items |
|---|---|---|---|---|
| E1 – E2 | 0.431 | moderate | 0.53 | 100 |
| E1 – E3 | 0.335 | fair | 0.44 | 100 |
| E1 – E4 | 0.510 | moderate | 0.60 | 100 |
| E2 – E3 | 0.259 | fair | 0.40 | 100 |
| E2 – E4 | 0.411 | moderate | 0.53 | 100 |
| E3 – E4 | 0.449 | moderate | 0.56 | 100 |

### Confusion matrix (pooled over all evaluator pairs)

Rows and columns are labels given to the same item by two different evaluators (symmetric). Full matrix: `confusion_emotion.csv`; per pair: `confusion_emotion_<A>_vs_<B>.csv`.

| | anxiety | fear | sadness | annoyed | anger | embarrassment | confusion | sympathy | gratitude | pride | hopeful | satisfied | neutral |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **anxiety** | 16 | 5 | 2 | 2 | · | 1 | 30 | 4 | · | · | · | · | 6 |
| **fear** | 5 | 8 | · | · | · | · | 5 | · | · | · | · | · | · |
| **sadness** | 2 | · | · | 2 | · | · | 1 | 4 | · | · | · | · | 3 |
| **annoyed** | 2 | · | 2 | 54 | 2 | · | 7 | 6 | 1 | · | 2 | 1 | 31 |
| **anger** | · | · | · | 2 | 2 | · | · | · | · | · | · | · | 2 |
| **embarrassment** | 1 | · | · | · | · | · | · | 1 | · | · | · | · | 1 |
| **confusion** | 30 | 5 | 1 | 7 | · | · | 120 | 2 | 3 | · | 5 | 1 | 30 |
| **sympathy** | 4 | · | 4 | 6 | · | 1 | 2 | 74 | 4 | · | 11 | 1 | 61 |
| **gratitude** | · | · | · | 1 | · | · | 3 | 4 | 28 | · | 2 | 13 | · |
| **pride** | · | · | · | · | · | · | · | · | · | 2 | · | 4 | 3 |
| **hopeful** | · | · | · | 2 | · | · | 5 | 11 | 2 | · | 36 | 10 | 21 |
| **satisfied** | · | · | · | 1 | · | · | 1 | 1 | 13 | 4 | 10 | 14 | 4 |
| **neutral** | 6 | · | 3 | 31 | 2 | 1 | 30 | 61 | · | 3 | 21 | 4 | 258 |

_1 unused categories hidden here; the CSV has the full matrix._

### Lowest / highest agreement items

![Emotion outliers](items_emotion.png)

#### 10 lowest agreement

| item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|
| post `gk0twv` | 0.00 | satisfied | annoyed | hopeful | confusion | Higher taxes next year- sign of improvement? Curious your views. Natu… |
| comment `gniwlth` | 0.00 | gratitude | annoyed | hopeful | sympathy | Thank you! I hope she will be okay. It’s crazy what this virus can do… |
| comment `gixmu83` | 0.00 | embarrassment | anxiety | neutral | sympathy | My brother still can’t smell and he had it in November. I do random s… |
| comment `fqouudv` | 0.17 | annoyed | confusion | anxiety | annoyed | If the rich will be the ones paying higher taxes, I'm all for it. If … |
| comment `fmz0931` | 0.17 | sympathy | neutral | anxiety | neutral | I've been showing symptoms for about 30 days, the county did clear me… |
| comment `gep1k44` | 0.17 | sympathy | confusion | anxiety | sympathy | Glad you made a quick and easy recovery. I’m on week 1 and 2 days of … |
| comment `fow3p0n` | 0.17 | anxiety | confusion | sadness | anxiety | We are trying to. If anything I think having to talk on the phone mor… |
| comment `gch1j6m` | 0.17 | hopeful | neutral | neutral | confusion | so basically you're saying that while the vaccine won't completely el… |
| comment `gch8aws` | 0.17 | annoyed | anger | neutral | anger | r/COVID19_support is a place for people to discuss their concerns and… |
| comment `ggt55xh` | 0.17 | sympathy | hopeful | neutral | sympathy | I have had the first round of vaccine (12/19) and have been having 2 … |

#### 10 highest agreement

| item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|
| comment `gizfih5` | 1.00 | neutral | neutral | neutral | neutral | I tested positive, and my wife did get tested. But she got sick also.… |
| comment `gj6kfmv` | 1.00 | sympathy | sympathy | sympathy | sympathy | My partner and I both tested positive, and are currently quarantining… |
| post `k74rw7` | 1.00 | confusion | confusion | confusion | confusion | Asthma became weaker Post-Covid I live with animals that I'm allergic… |
| comment `geoxy2s` | 1.00 | neutral | neutral | neutral | neutral | Immune system is retrained probably |
| comment `gepsys0` | 1.00 | neutral | neutral | neutral | neutral | That's a covid-19 positive if I've ever seen one! |
| post `jv0feg` | 1.00 | confusion | confusion | confusion | confusion | How will a vaccine be successful when there's been confirmed instance… |
| post `h7b5lb` | 1.00 | confusion | confusion | confusion | confusion | Covid more than once? Has anyone had covid more than once? I know the… |
| comment `gnhyr1o` | 1.00 | sympathy | sympathy | sympathy | sympathy | Sorry to hear about ur aunt , how old is ur aunt and did she have any… |
| comment `gniun2n` | 1.00 | neutral | neutral | neutral | neutral | It depends on how is she is doing day to day basis. If her condition … |
| comment `gdplmbc` | 1.00 | annoyed | annoyed | annoyed | annoyed | I just had some pumpkin pie with whipped cream and it was not the bes… |

## Emotional Target

| metric | value | interpretation | items used |
|---|---|---|---|
| Krippendorff's α (nominal) | 0.264 | fair | 100 (≥2 labels) |
| Fleiss' κ | 0.262 | fair | 100 (all 4 labelled) |

Labelled items per evaluator: E1 100, E2 100, E3 100, E4 100

### Pairwise Cohen's κ

| pair | κ | interpretation | observed agreement | items |
|---|---|---|---|---|
| E1 – E2 | 0.250 | fair | 0.38 | 100 |
| E1 – E3 | 0.375 | fair | 0.48 | 100 |
| E1 – E4 | 0.240 | fair | 0.32 | 100 |
| E2 – E3 | 0.292 | fair | 0.40 | 100 |
| E2 – E4 | 0.213 | fair | 0.30 | 100 |
| E3 – E4 | 0.275 | fair | 0.35 | 100 |

### Confusion matrix (pooled over all evaluator pairs)

Rows and columns are labels given to the same item by two different evaluators (symmetric). Full matrix: `confusion_emotional_target.csv`; per pair: `confusion_emotional_target_<A>_vs_<B>.csv`.

| | Crisis severity | Public Entities | Front line workers | Victims | Individual coping strategies | The self | The original poster (OP) | Other commenters | The platform | No target | Government crisis management | Official information |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Crisis severity** | 62 | 14 | · | 6 | 17 | 40 | 12 | 25 | · | 17 | 8 | 3 |
| **Public Entities** | 14 | 38 | · | · | · | 1 | · | 7 | · | 7 | 8 | · |
| **Front line workers** | · | · | · | · | · | 1 | · | · | · | 2 | · | · |
| **Victims** | 6 | · | · | 6 | 3 | 1 | 7 | 7 | · | 3 | · | · |
| **Individual coping strategies** | 17 | · | · | 3 | 20 | 9 | 14 | 13 | · | 11 | · | · |
| **The self** | 40 | 1 | 1 | 1 | 9 | 76 | 18 | 18 | · | 13 | · | · |
| **The original poster (OP)** | 12 | · | · | 7 | 14 | 18 | 136 | 35 | 2 | 32 | · | 5 |
| **Other commenters** | 25 | 7 | · | 7 | 13 | 18 | 35 | 84 | 1 | 14 | 2 | 1 |
| **The platform** | · | · | · | · | · | · | 2 | 1 | · | · | · | · |
| **No target** | 17 | 7 | 2 | 3 | 11 | 13 | 32 | 14 | · | 24 | · | · |
| **Government crisis management** | 8 | 8 | · | · | · | · | · | 2 | · | · | · | · |
| **Official information** | 3 | · | · | · | · | · | 5 | 1 | · | · | · | · |

_1 unused categories hidden here; the CSV has the full matrix._

### Lowest / highest agreement items

![Emotional Target outliers](items_emotional_target.png)

#### 10 lowest agreement

| item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|
| comment `geoxy2s` | 0.00 | Other commenters | Individual coping strategies | Crisis severity | No target | Immune system is retrained probably |
| comment `ggsrqur` | 0.00 | The original poster (OP) | Other commenters | Crisis severity | No target | Sounds like a mild case. I’ve read in some people loss of taste and s… |
| comment `gniun2n` | 0.00 | The original poster (OP) | Other commenters | Victims | No target | It depends on how is she is doing day to day basis. If her condition … |
| comment `gdpnxzy` | 0.00 | The original poster (OP) | Individual coping strategies | Crisis severity | The self | Smoothies, I could actually taste them |
| comment `g1sotc0` | 0.00 | The original poster (OP) | Other commenters | Crisis severity | Official information | I believe this test does not necessarily mean the virus is active, al… |
| comment `ga2iiwn` | 0.00 | The original poster (OP) | Crisis severity | Other commenters | No target | Yes! In day 13. I take a lot of hot showers or soak my feet. Feet and… |
| post `gk0twv` | 0.17 | Public Entities | Other commenters | Crisis severity | Other commenters | Higher taxes next year- sign of improvement? Curious your views. Natu… |
| comment `fqouxm9` | 0.17 | Public Entities | Public Entities | Crisis severity | No target | I wouldn't say so. If your lucky enough to be getting unemployment, f… |
| post `kvnoiu` | 0.17 | Crisis severity | Individual coping strategies | Individual coping strategies | The self | Bf and I both positive, should we still be keeping distance and weari… |
| comment `gizfih5` | 0.17 | Crisis severity | Individual coping strategies | Individual coping strategies | No target | I tested positive, and my wife did get tested. But she got sick also.… |

#### 10 highest agreement

| item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|
| comment `fqog40j` | 1.00 | Other commenters | Other commenters | Other commenters | Other commenters | Understood. Thanks for offering another perspective. |
| comment `fqouudv` | 1.00 | Public Entities | Public Entities | Public Entities | Public Entities | If the rich will be the ones paying higher taxes, I'm all for it. If … |
| comment `fqow1uo` | 1.00 | Other commenters | Other commenters | Other commenters | Other commenters | I see. Thanks for the perspective |
| comment `fms2io8` | 1.00 | The original poster (OP) | The original poster (OP) | The original poster (OP) | The original poster (OP) | Maybe google corona symptoms.... |
| comment `g74c61l` | 1.00 | The self | The self | The self | The self | I had COVID-19 in late April and was able to begin donating convalesc… |
| comment `fle5z32` | 1.00 | Public Entities | Public Entities | Public Entities | Public Entities | I’m a test negative presumed positive. It’s incredibly frustrating be… |
| comment `fnfrpde` | 1.00 | Other commenters | Other commenters | Other commenters | Other commenters | Thank you! |
| comment `gi38rkv` | 1.00 | The original poster (OP) | The original poster (OP) | The original poster (OP) | The original poster (OP) | Retest to be sure! My mom and brother are in the same boat because we… |
| comment `fqlv9kn` | 1.00 | The original poster (OP) | The original poster (OP) | The original poster (OP) | The original poster (OP) | Sorry, didn't lost my sense of smell and taste but it sure sounds lik… |
| comment `fqmf7hm` | 1.00 | The original poster (OP) | The original poster (OP) | The original poster (OP) | The original poster (OP) | Doesn’t sound like a bad thing. |
