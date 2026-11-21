# Prompt 9 alternative calibration rules

## Fit

Use the frozen five-component fit rubric on calibration observations. An
eligible candidate must come from a completed, validated evaluation with a
finite score of at least **80/100**. Compare candidates within the same
dataset, reference, objective, and bounds profile. Use unrounded scores.

The similar-fit band extends **5.0 rubric points** below the best eligible
score in the comparison group, inclusive. Anchoring to the top score keeps
the gap between any two selected scores at five points or less. Five points
represents one quarter of the 20-point span from the acceptance cutoff to a
perfect score. The tolerance is a practical comparison margin.

## Parameter diversity

For each free parameter, divide the difference between two fitted values by
the parameter's range in the bounds file used for the comparison. Take the
Euclidean norm of these normalized differences:

`distance(a,b) = sqrt(sum(((a[i] - b[i]) / (upper[i] - lower[i]))^2))`

Require **distance >= 0.25** from every previously selected profile. A
quarter-range difference in one parameter meets the threshold. Several
smaller differences can meet it together. Each parameter contributes in
proportion to its allowed range. Include every free parameter in the
comparison, and report which parameters the sensitivity gate found
non-identifiable. Report normalized distances separately for the standard
and unconstrained bounds profiles.

## Selection and NT1

Sort eligible candidates by descending score, then ascending calibration ID
and trial number. Select the top candidate, then walk the sorted list and add
each candidate inside the similar-fit band that meets the pairwise distance
threshold against the entire selected set. Record every attempted candidate,
with its evaluation failure or rejection reason where applicable.

The target is **at least three selected parameter sets** per comparison
group, counting the top-scoring profile. Report the observed count and
rejection reasons if the budget ends with fewer than three. Repeated seed
runs of one parameter set count as one profile.

Set the NT1 **underdetermined** flag when the unconstrained bounds search
yields at least two selected profiles. The flag reports evidence of multiple
distinct, similarly fitting solutions under the study conditions.
