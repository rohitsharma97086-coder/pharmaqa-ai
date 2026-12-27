"""QC calculation support. Educational aids - always follow the validated
method/monograph and site SOP for reported results."""
import math, statistics

def assay_percent(sample_response, standard_response, standard_conc,
                  sample_conc, standard_purity_percent=100.0):
    """% of nominal by single-point comparison (simplified teaching formula)."""
    if standard_response == 0 or sample_conc == 0:
        raise ValueError("Standard response and sample concentration must be non-zero")
    return (sample_response / standard_response) * (standard_conc / sample_conc) \
        * standard_purity_percent

def rsd_percent(values):
    vals = [float(v) for v in values]
    if len(vals) < 2:
        raise ValueError("Need at least 2 values for %RSD")
    mean = statistics.mean(vals)
    if mean == 0:
        raise ValueError("Mean is zero")
    return statistics.stdev(vals) / mean * 100.0

def dilution(c1, v1=None, c2=None, v2=None):
    """C1V1 = C2V2. Supply exactly one unknown as None."""
    known = [x is not None for x in (v1, c2, v2)]
    if sum(known) != 2:
        raise ValueError("Supply exactly two of v1, c2, v2")
    if v1 is None:
        return c2 * v2 / c1
    if c2 is None:
        return c1 * v1 / v2
    return c1 * v1 / c2

def percent_dissolved(amount_found, label_claim):
    if label_claim == 0:
        raise ValueError("Label claim must be non-zero")
    return amount_found / label_claim * 100.0

def beer_lambert_conc(absorbance, absorptivity, path_length_cm=1.0):
    if absorptivity == 0 or path_length_cm == 0:
        raise ValueError("Absorptivity and path length must be non-zero")
    return absorbance / (absorptivity * path_length_cm)

LIMITATIONS = ("Teaching calculation only. Reported results must use the validated "
               "analytical procedure, qualified reference standards, system "
               "suitability and second-person review per site SOP.")
