import math

from aquaflow.core.enums import TreatmentStage, ChemicalType
from aquaflow.core.models import ChemicalDose, TreatmentResult
from aquaflow.core.constants import MW_LIME, MW_SODA_ASH, MW_CALCIUM_CARBONATE
from aquaflow.utils.validators import validate_sample, validate_ph, validate_positive


def lime_dose_for_target_ph(current_ph, target_ph, alkalinity):
    """Estimate lime (Ca(OH)2) dose to raise pH.
    Based on alkalinity buffering — higher alkalinity means more lime needed
    to shift the carbonate equilibrium.
    """
    validate_ph(current_ph)
    validate_ph(target_ph)

    if target_ph <= current_ph:
        return 0.0

    delta = target_ph - current_ph

    # meq/L of base needed, accounting for buffering
    # simple model: each pH unit ~ (alkalinity/50 + 0.4) meq/L of lime
    meq_needed = delta * (alkalinity / 50 + 0.4)

    # lime is Ca(OH)2, MW 74.09, 2 eq/mol
    dose_mg_l = meq_needed * MW_LIME / 2
    return round(dose_mg_l, 1)


def soda_ash_dose(current_ph, target_ph, alkalinity):
    """Na2CO3 dose for pH raise. Less effective than lime but adds alkalinity."""
    validate_ph(current_ph)
    validate_ph(target_ph)

    if target_ph <= current_ph:
        return 0.0

    delta = target_ph - current_ph
    meq_needed = delta * (alkalinity / 50 + 0.3)
    dose = meq_needed * MW_SODA_ASH / 2
    return round(dose, 1)


def co2_dose_for_ph_reduction(current_ph, target_ph, alkalinity):
    """CO2 addition to lower pH (recarbonation).
    Used after lime softening to bring pH back down.
    """
    validate_ph(current_ph)
    validate_ph(target_ph)

    if target_ph >= current_ph:
        return 0.0

    delta = current_ph - target_ph
    # CO2 reacts with OH- to form HCO3-
    # dose ~ delta * alk_factor * 44/100 (MW_CO2/MW_CaCO3)
    dose = delta * (alkalinity / 80 + 0.5) * 44 / MW_CALCIUM_CARBONATE
    return round(dose, 1)


def langelier_index(ph, temp_c, tds, calcium_mg_l, alkalinity_mg_l):
    """Langelier Saturation Index: LSI = pH - pHs
    Positive = scaling tendency, Negative = corrosive
    pHs = pK2 - pKs + p[Ca] + p[Alk]
    Using simplified Langelier formula with empirical constants.
    """
    # ionic strength from TDS
    I = tds / 40000

    # pHs components
    A = (math.log10(tds) - 1) / 10
    B = -13.12 * math.log10(temp_c + 273) + 34.55
    C = math.log10(calcium_mg_l) - 0.4
    D = math.log10(alkalinity_mg_l)

    pHs = (9.3 + A + B) - (C + D)
    lsi = ph - pHs

    return {
        "lsi": round(lsi, 3),
        "pHs": round(pHs, 2),
        "tendency": "scaling" if lsi > 0 else ("corrosive" if lsi < 0 else "balanced"),
    }


def ryznar_index(ph, pHs):
    """RSI = 2*pHs - pH. Values 6-7 indicate stable water."""
    rsi = 2 * pHs - ph
    if rsi < 6:
        tendency = "scaling"
    elif rsi > 7:
        tendency = "corrosive"
    else:
        tendency = "stable"
    return {"rsi": round(rsi, 2), "tendency": tendency}


def run_ph_adjustment(sample, target_ph, chemical=ChemicalType.LIME):
    validate_sample(sample)
    validate_ph(target_ph)

    if chemical == ChemicalType.LIME:
        if target_ph > sample.ph:
            dose = lime_dose_for_target_ph(sample.ph, target_ph, sample.alkalinity)
        else:
            dose = 0.0
    elif chemical == ChemicalType.SODA_ASH:
        dose = soda_ash_dose(sample.ph, target_ph, sample.alkalinity)
    elif chemical == ChemicalType.CARBON_DIOXIDE:
        dose = co2_dose_for_ph_reduction(sample.ph, target_ph, sample.alkalinity)
    else:
        # TODO: handle caustic soda
        dose = lime_dose_for_target_ph(sample.ph, target_ph, sample.alkalinity)

    new_alk = sample.alkalinity
    if chemical == ChemicalType.LIME:
        new_alk += dose * MW_CALCIUM_CARBONATE / MW_LIME
    elif chemical == ChemicalType.SODA_ASH:
        new_alk += dose * MW_CALCIUM_CARBONATE / MW_SODA_ASH
    elif chemical == ChemicalType.CARBON_DIOXIDE:
        new_alk += dose * 0.5

    outlet = sample.copy(ph=round(target_ph, 2), alkalinity=round(new_alk, 1))

    chem_dose = ChemicalDose(
        chemical=chemical,
        dose_mg_per_l=dose,
        flow_rate_m3h=0,
    )

    return TreatmentResult(
        stage=TreatmentStage.PH_ADJUSTMENT,
        inlet=sample,
        outlet=outlet,
        chemicals_used=[chem_dose],
        notes=f"{chemical.value} dose={dose} mg/L",
    )
