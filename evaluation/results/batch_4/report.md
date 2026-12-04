# Inter-evaluator agreement – batch 4

Evaluators: E1 (batch_4_1.json), E2 (batch_4_2.json), E3 (batch_4_3.json), E4 (batch_4_4.json). Items: 100. Empty labels count as missing.

Scale (Landis & Koch): ≤0 poor, ≤.20 slight, ≤.40 fair, ≤.60 moderate, ≤.80 substantial, >.80 almost perfect.

## Summary

| dimension | Krippendorff's α | interpretation | Fleiss' κ | interpretation |
|---|---|---|---|---|
| Emotion | 0.367 | fair | 0.366 | fair |
| Emotional Target | 0.431 | moderate | 0.430 | moderate |

**Leave one evaluator out**

- Emotion: **E2 lowers agreement**. Without E2, α goes from 0.367 to 0.433 (Δα +0.066, 95% CI +0.019 to +0.115).
- Emotional Target: no single evaluator strongly affects agreement (largest Δα +0.025, when E2 is left out).

## Emotion

| metric | value | interpretation | items used |
|---|---|---|---|
| Krippendorff's α (nominal) | 0.367 | fair | 100 (≥2 labels) |
| Fleiss' κ | 0.366 | fair | 100 (all 4 labelled) |

Labelled items per evaluator: E1 100, E2 100, E3 100, E4 100

### Pairwise Cohen's κ

| pair | κ | interpretation | observed agreement | items |
|---|---|---|---|---|
| E1 – E2 | 0.241 | fair | 0.35 | 100 |
| E1 – E3 | 0.395 | fair | 0.47 | 100 |
| E1 – E4 | 0.401 | moderate | 0.49 | 100 |
| E2 – E3 | 0.370 | fair | 0.44 | 100 |
| E2 – E4 | 0.308 | fair | 0.39 | 100 |
| E3 – E4 | 0.520 | moderate | 0.59 | 100 |

### Leave one evaluator out

Emotion: **E2 lowers agreement**. Without E2, α goes from 0.367 to 0.433 (Δα +0.066, 95% CI +0.019 to +0.115).

Leave one evaluator out: agreement is recomputed without each evaluator. Δα > 0 means agreement rises without that evaluator, i.e. they lower it. The 95% CI comes from 1000 bootstrap resamples of the items (seed 0). Verdict: 'lowers agreement' if the whole CI is above 0, 'raises agreement' if it is below 0, otherwise 'no clear effect'. ⚑ = |Δα| ≥ 0.05. κ with others = mean Cohen's κ between the evaluator and each other evaluator; κ among others = mean Cohen's κ among the remaining evaluators.

| left out | α without | Δα | 95% CI of Δα | Fleiss κ w/o | Δκ | κ with others | κ among others | verdict |
|---|---|---|---|---|---|---|---|---|
| E1 | 0.393 | +0.026 | -0.021 to +0.075 | 0.391 | +0.025 | 0.345 | 0.399 | no clear effect |
| E2 | 0.433 | +0.066 | +0.019 to +0.115 | 0.431 | +0.065 | 0.306 | 0.439 | lowers agreement ⚑ |
| E3 | 0.310 | -0.058 | -0.089 to -0.025 | 0.307 | -0.059 | 0.428 | 0.316 | raises agreement ⚑ |
| E4 | 0.328 | -0.039 | -0.073 to +0.000 | 0.326 | -0.040 | 0.410 | 0.335 | no clear effect |

![Emotion: leave one out and pairwise κ](evaluators_emotion.png)

### Confusion matrix (pooled over all evaluator pairs)

Rows and columns are labels given to the same item by two different evaluators (symmetric). Full matrix: `confusion_emotion.csv`; per pair: `confusion_emotion_<A>_vs_<B>.csv`.

![Emotion confusion matrix](confusion_emotion.png)

| | anxiety | fear | sadness | annoyed | anger | embarrassment | confusion | sympathy | gratitude | pride | hopeful | satisfied | neutral |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **anxiety** | 28 | 22 | 4 | 14 | · | · | 9 | 9 | · | · | 1 | · | 9 |
| **fear** | 22 | 32 | 1 | 7 | · | · | 11 | 5 | · | · | 6 | 1 | 2 |
| **sadness** | 4 | 1 | 8 | 2 | · | · | · | 5 | · | · | 3 | 1 | 3 |
| **annoyed** | 14 | 7 | 2 | 72 | 17 | · | 7 | 20 | · | · | 4 | · | 31 |
| **anger** | · | · | · | 17 | 24 | · | · | 1 | · | · | · | · | · |
| **embarrassment** | · | · | · | · | · | 6 | · | 3 | · | · | · | · | · |
| **confusion** | 9 | 11 | · | 7 | · | · | 40 | 6 | 2 | · | · | · | 24 |
| **sympathy** | 9 | 5 | 5 | 20 | 1 | 3 | 6 | 110 | 4 | · | 33 | 1 | 31 |
| **gratitude** | · | · | · | · | · | · | 2 | 4 | 38 | · | · | · | 4 |
| **pride** | · | · | · | · | · | · | · | · | · | · | · | · | 3 |
| **hopeful** | 1 | 6 | 3 | 4 | · | · | · | 33 | · | · | 24 | 5 | 8 |
| **satisfied** | · | 1 | 1 | · | · | · | · | 1 | · | · | 5 | 2 | 8 |
| **neutral** | 9 | 2 | 3 | 31 | · | · | 24 | 31 | 4 | 3 | 8 | 8 | 162 |

_1 unused categories hidden here; the CSV has the full matrix._

### Lowest / highest agreement items

![Emotion outliers](items_emotion.png)

#### 10 lowest agreement

| # | item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|---|
| 11/100 | comment fqc3ax0 | 0.00 | annoyed | fear | anxiety | hopeful | yes! when i first felt it my first thought was 'omg its nerve damage'… |
| 17/100 | comment fqc15nc | 0.00 | sympathy | fear | satisfied | neutral | I'm pretty much recovered now but it's been a slow process. I still g… |
| 33/100 | comment getjdon | 0.00 | sadness | hopeful | satisfied | neutral | For me the 5th day was the worst (SOB). I’m on day 8 and feeling bett… |
| 45/100 | comment geu11jm | 0.00 | sympathy | fear | sadness | anxiety | Thank you! I get what you’re saying. You don’t know how much your com… |
| 5/100 | comment fz0ipvm | 0.17 | sympathy | confusion | neutral | neutral | It could be something else or a possible re infection? |
| 7/100 | comment fqblgd9 | 0.17 | sympathy | hopeful | annoyed | hopeful | Yes! All over my arms and chest even on my cheeks. It's like hot wate… |
| 9/100 | comment fqbntpz | 0.17 | annoyed | anxiety | anxiety | neutral | I'm on day 43. I think I have a moderate case? I keep getting relapsi… |
| 10/100 | comment fqc0y3n | 0.17 | annoyed | fear | anxiety | annoyed | huh, im still pretty early in my symptoms. its so wild i got this bur… |
| 12/100 | comment fr5wkqc | 0.17 | annoyed | anxiety | annoyed | neutral | i get this all the time feels like sunburn, my eyes are always red an… |
| 13/100 | comment fqcppfj | 0.17 | neutral | annoyed | anxiety | neutral | I've had hot water being poured over my foot off and on sensation for… |

#### 10 highest agreement

| # | item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|---|
| 1/100 | post hwkgmx | 1.00 | confusion | confusion | confusion | confusion | Symptoms after 30 days? It’s been 30 days since my exposure. I tested… |
| 15/100 | comment fqblrnp | 1.00 | neutral | neutral | neutral | neutral | Forearms legs and upper chest |
| 22/100 | comment fqc533e | 1.00 | neutral | neutral | neutral | neutral | Sensation started yesterday. I’m at Day 33. |
| 28/100 | comment gjbvkyx | 1.00 | neutral | neutral | neutral | neutral | No. She can test positive for months but most likely not infectious |
| 29/100 | comment gjbw689 | 1.00 | gratitude | gratitude | gratitude | gratitude | Thank you 🙏 |
| 36/100 | comment geub2x7 | 1.00 | neutral | neutral | neutral | neutral | You can be 100% sure you had it regardless of what the test tells you… |
| 40/100 | comment geuz4xw | 1.00 | fear | fear | fear | fear | I'm at day 5 right now and that's what's scaring me :(( |
| 42/100 | comment geto0ug | 1.00 | sympathy | sympathy | sympathy | sympathy | Docs usually say after that first week, if you haven’t gotten worse t… |
| 48/100 | comment geu01pk | 1.00 | sympathy | sympathy | sympathy | sympathy | I had a mild case (really only sick for days 3-4) and was the same wa… |
| 59/100 | comment geriah0 | 1.00 | anger | anger | anger | anger | "a community that would ask or demand of me to give up so much of wha… |

## Emotional Target

| metric | value | interpretation | items used |
|---|---|---|---|
| Krippendorff's α (nominal) | 0.431 | moderate | 100 (≥2 labels) |
| Fleiss' κ | 0.430 | moderate | 100 (all 4 labelled) |

Labelled items per evaluator: E1 100, E2 100, E3 100, E4 100

### Pairwise Cohen's κ

| pair | κ | interpretation | observed agreement | items |
|---|---|---|---|---|
| E1 – E2 | 0.397 | fair | 0.55 | 100 |
| E1 – E3 | 0.447 | moderate | 0.59 | 100 |
| E1 – E4 | 0.465 | moderate | 0.61 | 100 |
| E2 – E3 | 0.403 | moderate | 0.54 | 100 |
| E2 – E4 | 0.426 | moderate | 0.56 | 100 |
| E3 – E4 | 0.461 | moderate | 0.59 | 100 |

### Leave one evaluator out

Emotional Target: no single evaluator strongly affects agreement (largest Δα +0.025, when E2 is left out).

Leave one evaluator out: agreement is recomputed without each evaluator. Δα > 0 means agreement rises without that evaluator, i.e. they lower it. The 95% CI comes from 1000 bootstrap resamples of the items (seed 0). Verdict: 'lowers agreement' if the whole CI is above 0, 'raises agreement' if it is below 0, otherwise 'no clear effect'. ⚑ = |Δα| ≥ 0.05. κ with others = mean Cohen's κ between the evaluator and each other evaluator; κ among others = mean Cohen's κ among the remaining evaluators.

| left out | α without | Δα | 95% CI of Δα | Fleiss κ w/o | Δκ | κ with others | κ among others | verdict |
|---|---|---|---|---|---|---|---|---|
| E1 | 0.427 | -0.004 | -0.045 to +0.039 | 0.426 | -0.004 | 0.436 | 0.430 | no clear effect |
| E2 | 0.456 | +0.025 | -0.020 to +0.074 | 0.454 | +0.024 | 0.409 | 0.457 | no clear effect |
| E3 | 0.427 | -0.004 | -0.044 to +0.041 | 0.425 | -0.004 | 0.437 | 0.429 | no clear effect |
| E4 | 0.412 | -0.019 | -0.062 to +0.024 | 0.410 | -0.020 | 0.451 | 0.415 | no clear effect |

![Emotional Target: leave one out and pairwise κ](evaluators_emotional_target.png)

### Confusion matrix (pooled over all evaluator pairs)

Rows and columns are labels given to the same item by two different evaluators (symmetric). Full matrix: `confusion_emotional_target.csv`; per pair: `confusion_emotional_target_<A>_vs_<B>.csv`.

![Emotional Target confusion matrix](confusion_emotional_target.png)

| | Crisis severity | Public Entities | Private entities | Front line workers | Individual coping strategies | Crisis Individual Impact | The original poster (OP) | Other commenters | No target |
|---|---|---|---|---|---|---|---|---|---|
| **Crisis severity** | 24 | 11 | 1 | · | 6 | 16 | 17 | 9 | · |
| **Public Entities** | 11 | 14 | · | 2 | 3 | 3 | 1 | 3 | 2 |
| **Private entities** | 1 | · | · | · | 2 | · | · | · | · |
| **Front line workers** | · | 2 | · | · | 1 | · | · | · | · |
| **Individual coping strategies** | 6 | 3 | 2 | 1 | 16 | 42 | 23 | 9 | 3 |
| **Crisis Individual Impact** | 16 | 3 | · | · | 42 | 360 | 35 | 25 | 5 |
| **The original poster (OP)** | 17 | 1 | · | · | 23 | 35 | 84 | 31 | 1 |
| **Other commenters** | 9 | 3 | · | · | 9 | 25 | 31 | 182 | 5 |
| **No target** | · | 2 | · | · | 3 | 5 | 1 | 5 | 8 |

_2 unused categories hidden here; the CSV has the full matrix._

### Lowest / highest agreement items

![Emotional Target outliers](items_emotional_target.png)

#### 10 lowest agreement

| # | item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|---|
| 53/100 | comment g0dl3oa | 0.00 | Crisis Individual Impact | The original poster (OP) | Individual coping strategies | Crisis severity | I’m sorry you’re going through this- if it’s any help, a lot of peopl… |
| 54/100 | comment g0e1nvp | 0.00 | Crisis Individual Impact | Individual coping strategies | The original poster (OP) | Crisis severity | I’ve been feeling this way too. I took a long drive and instantly fel… |
| 61/100 | comment gerjkcj | 0.00 | Other commenters | Crisis severity | Public Entities | The original poster (OP) | I completely agree. I’d rather die than continue to live like this af… |
| 74/100 | comment gmo89y2 | 0.00 | Crisis Individual Impact | The original poster (OP) | Individual coping strategies | Other commenters | Go get checked out, this thing is a beast... uti can travel to your k… |
| 87/100 | post fhlzga | 0.00 | Crisis severity | Crisis Individual Impact | Public Entities | Individual coping strategies | How this is being treated is very discouraging As someone from a coun… |
| 96/100 | comment fqcbn0i | 0.00 | Other commenters | Individual coping strategies | Crisis Individual Impact | The original poster (OP) | Ahh makes sense. I suppose it’s worth a shot considering most of us a… |
| 4/100 | comment fz0j1bz | 0.17 | Crisis severity | The original poster (OP) | Crisis severity | Crisis Individual Impact | Plus sometimes when you get a positive test it can be due to the viru… |
| 20/100 | comment fqbqd8z | 0.17 | Crisis Individual Impact | Individual coping strategies | Crisis Individual Impact | No target | Yes. Burning in my tongue, throat and chest. Day 33. |
| 28/100 | comment gjbvkyx | 0.17 | Crisis Individual Impact | Crisis Individual Impact | Individual coping strategies | Other commenters | No. She can test positive for months but most likely not infectious |
| 34/100 | comment getkexl | 0.17 | Crisis Individual Impact | Other commenters | The original poster (OP) | Other commenters | Yea you're likely through the worst. Loss of smell happens near the e… |

#### 10 highest agreement

| # | item | agreement | E1 | E2 | E3 | E4 | text |
|---|---|---|---|---|---|---|---|
| 1/100 | post hwkgmx | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Symptoms after 30 days? It’s been 30 days since my exposure. I tested… |
| 6/100 | post ghyrm0 | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | anyone else have a burning sensation on their tongue or under their s… |
| 7/100 | comment fqblgd9 | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Yes! All over my arms and chest even on my cheeks. It's like hot wate… |
| 13/100 | comment fqcppfj | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | I've had hot water being poured over my foot off and on sensation for… |
| 14/100 | comment fqdfvfa | 1.00 | Other commenters | Other commenters | Other commenters | Other commenters | Near the end with healing! Sorry lol |
| 15/100 | comment fqblrnp | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Forearms legs and upper chest |
| 19/100 | comment fqc1y1r | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Yeah I had days where my eyeballs were sore. And I had days where I f… |
| 21/100 | comment fqc12dx | 1.00 | Other commenters | Other commenters | Other commenters | Other commenters | how bad has your case been overall? did the sensation start on day 33… |
| 22/100 | comment fqc533e | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Sensation started yesterday. I’m at Day 33. |
| 23/100 | comment fqchwtv | 1.00 | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | Crisis Individual Impact | My entire body — all of my skin — was incredibly sensitive while I wa… |
