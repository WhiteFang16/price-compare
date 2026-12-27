# price-compare
**Try it online:** https://price-compare-kwi5sbuxfcku3fhw86wsbx.streamlit.app/
Compares grocery products on total cost (price + delivery) **and** ratings, to answer one question: how much more is a better rating worth paying for?

I designed a ranking formula first, then used a survey both to test it and to refit four of its constants, and compared both with a model learned directly from the answers.

> All products in this repo have **made-up prices and ratings**. Brand and store names are only examples.

## Try it
The command-line demo needs no extra packages. For the web page:

```text
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
```

Needs Python 3.13

```text
python demo.py milk
python demo.py "tata salt" --ranker tuned
python demo.py maggi --per-unit
```

Example (`python demo.py milk`, lower is better):

```text
#  product                      store    price  +del  rating  reviews  adjusted Rs
1  Amul Taaza Milk 500 ml       Blinkit     29    15     4.5     1200        43.53
2  AMUL Taaza Toned Milk 500ML  Zepto       28    20     4.8        5        47.61
3  Amul Gold Milk 500 ml        Blinkit     35    15     4.6      980        48.80
4  Amul Taaza Milk 1 L          Amazon      62    40     4.3     3400       103.34
```

## The three rankers

| Ranker | How it works |
|---|---|
| `original` (default) | My formula, with constants I set by hand before the survey |
| `tuned` | The same formula with four constants refitted on survey answers |
| `learned` | Six weights learned from survey answers (logistic regression on pairs). A product's score is its average chance of being picked over each other product |

The toned milk above has a 4.8 rating from only 5 reviews. It ranks **2nd** with `original`, **3rd** with `tuned` and **4th (last)** with `learned`.

### The original formula

1. **Trust ratings by review count.** A rating with few reviews is pulled toward the average: `(reviews × rating + 30 × average) / (reviews + 30)`.
2. **Turn stars into rupees.** Each 0.1 star above or below average changes the cost by 1% (cheap items) to 6% (expensive items), with a midpoint at ₹300 and at least ₹0.75.
3. **Limit the effect.** The discount is at most 20%, the surcharge at most 45%, and neither exceeds ₹1000.
4. **Push very low ratings to the bottom.** The cut-off rises with price, from 1.5 to 3.0 stars.

The tuned version trusts ratings more slowly (80 reviews instead of 30), values 0.1 star at about 5% at every price, and treats unrated items as 1.5 stars below average.

## The survey

A Google Form with a few questions about shopping habits, then one of 8 sets of 10 "which would you buy?" pairs using made-up products from about ₹30 to ₹15,000. Each set has a sanity check and a repeated question. No names or emails were collected, and raw responses are not in this repo.

People repeated their own answer 79% of the time, so no ranker can be expected to get close to 100%.

## Results

How often each method guessed what a person chose. The tuned and learned versions were fitted on the first group only.

| Test | Original | Tuned | Learned | Always cheaper |
|---|---|---|---|---|
| First group (21 people), pairs hidden during fitting | 47.4% | 58.4% | **72.2%** | 50.0% |
| Second group (10 people, 83 answers) | 28.9% | 56.6% | **74.7%** | 32.5% |
| Third group (14 people, 113 answers) | 49.6% | 58.4% | **67.3%** | 49.6% |

- The margin of error is about ±7 to ±11 points per number.
- On the third group, the gap between original and tuned is within that margin.
- The second group came through SurveySwap. A problem with the copied form let people continue into extra sets, so the table counts only each person's first set. I made this choice after seeing the problem. Counting every answer (8 people, 381 answers) gives 42.8% / 57.7% / 66.9% / 43.3%.

## Limits
In the "Enter your own" tab, products are ranked together even if they are different kinds (for example milk and milk biscuits). The app shows a warning when the names look like different categories, but it does not separate them. Search on the sample data does separate them: items from other categories appear lower, labelled "Related item".
- **Small survey.** These results do not describe shoppers in general.
- **Hard questions on purpose.** Pairs were chosen to be near-ties for the original formula, so its score here understates how it does on ordinary product lists.
- **New people, mostly familiar questions.** The second and third groups answered the same 80 pairs used by the first.
- **Stated choices, not purchases.** Some respondents may not shop in India or in rupees.
- **No accuracy claim for real listings.** There is no data on what people would pick there.
- **A known flaw in `learned`.** Above about ₹650 it treats a higher star rating as slightly worse, all else equal. This is one reason it is experimental and not the default.

Future work: more responses, especially on expensive items.

## Related work

- [Watson, Ghosh and Trusov, Journal of Marketing, 2018](https://ama.org/2018/12/03/why-retailers-should-rethink-their-online-review-strategy): with few reviews, people prefer a lower-rated product with more reviews.
- [Sung, Chung and Lee, 2023](https://www.nature.com/articles/s41599-023-02277-7.pdf): in a study of 528 Korean consumers buying T-shirts, star rating mattered most.
- On GitHub: [AmazonWilsonScore](https://github.com/Pouria-Salekani/AmazonWilsonScore) ranks by rating confidence, a [conjoint pricing project](https://github.com/brinda1410/pricing-strategy-conjoint-analysis) learns from survey choices, and [trivagro](https://github.com/monizb/trivagro) compares grocery prices.

Published studies agree that both star ratings and review counts affect choices. They do not validate my specific constants, which I checked against a small survey of my own. Unlike projects that rank by rating confidence alone, mine also weighs price.

## Project layout


| Path | Contents |
|---|---|
| `demo.py` | Search and rank the sample products |
| `app.py` | The web page |
| `src/` | Reading quantities from titles, categories, and the three rankers |
| `data/` | Sample products, categories and fitted constants |
| `survey/` | The form script and the questions |
| `tools/` | Building the survey, training, tuning and testing |
| `tests/` | Tests for the scoring and the rankers |

## Tests

```text
python tests/test_scoring.py
python tests/test_rankers.py
```

The scripts in `tools/` that read survey answers need a response file, which is not included.
