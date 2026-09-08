# Validation

**No validation study has been run against this system. Its measurement
accuracy and its size-recommendation accuracy are unknown, and no figure for
either should be quoted.**

That sentence is what `GET /api/validation/status` returns today. The
machinery to replace it exists; the observations do not.

## Why build the framework before the data

Because the alternative is what usually happens. A number gets quoted in a
slide, nobody can say where it came from, and by the time anyone asks it has
been repeated three times. Building the aggregation first means that when real
observations arrive there is exactly one path from them to a published figure,
and that path refuses to produce one from too little data.

## What it measures

### Measurement agreement

Each observation pairs one estimate with one reference measurement of the same
site on the same subject.

| Metric | What it answers |
|---|---|
| Mean absolute error | How far out is a typical estimate? |
| Bias | Does the method run consistently high or low? |
| Spread | How much does the error vary between subjects? |
| Largest absolute error | What is the worst case? |
| Mean absolute percentage error | How far out relative to the size of the thing? |

**Bias and mean absolute error are both reported, and neither is sufficient
alone.** A method reading 3 cm high on half its subjects and 3 cm low on the
other half has a bias of zero and a mean absolute error of 3 cm: unbiased and
unreliable. A report showing only the first would flatter it, so this one
refuses to.

Spread is `None` for a single observation rather than `0.0`. One point has no
spread, and printing zero would imply perfect consistency from a sample of one.

### Recommendation agreement

Each observation pairs the size the system recommended with the size the
wearer reported as fitting, plus the product's size ladder so that "within one
size" is well defined.

Observations whose sizes are not on the ladder are excluded from the
numerator *and* the denominator. They are a data problem rather than a
disagreement, and counting them either way would misstate the rate.

## The reportability floor

A site needs **five** observations before `is_reportable` becomes true.
Below that the aggregation still computes — the arithmetic is valid — but the
interface is expected to show the status sentence instead of the numbers.
Two observations produce a mean and a standard deviation that are
arithmetically correct and evidentially worthless.

## Running a study

1. Capture front and side photographs, and record the system's estimates.
2. Tape-measure the same sites, ideally by someone who has not seen the
   estimates.
3. Record each pair as a `MeasurementObservation` with an opaque
   `subject_id` — never a name. Body measurements are personal data.
4. `POST /api/validation/summarise` with the collected observations.

The same applies to recommendations: record what the system said, let the
wearer try the sizes, record what actually fitted.

## What a result would and would not establish

It would establish how well **this** pipeline recovers **these** measurements
on **those** subjects, under whatever capture conditions the study used.

It would not establish anything about subjects unlike the sample, and this
project's model is built for adult male proportions only. A study of ten
subjects is a pilot, not a validation, and should be described as one.

## Related

- [LIMITATIONS.md](LIMITATIONS.md) — what is unvalidated, and the constants
  that are modelling assumptions rather than measurements.
- [NOVELTY.md](NOVELTY.md) — what is and is not claimed.
