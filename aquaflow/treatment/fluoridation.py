from aquaflow.core.enums import TreatmentStage, ChemicalType
from aquaflow.core.models import ChemicalDose, TreatmentResult
from aquaflow.core.constants import WHO_FLUORIDE
from aquaflow.utils.validators import validate_sample, validate_positive


# HFS = hydrofluorosilicic acid (H2SiF6), most common fluoridation chemical
HFS_FLUORIDE_CONTENT = 0.792  # kg F per kg pure H2SiF6
HFS_SPECIFIC_GRAVITY = 1.23


def fluoride_dose(natural_f, target_f=0.7):
    """mg/L of fluoride ion to add. WHO recommends 0.5-1.0 mg/L total."""
    validate_positive(natural_f, "natural_fluoride")
    if natural_f >= target_f:
        return 0.0
    return round(target_f - natural_f, 3)


def hfs_feed_rate(dose_mg_l, flow_rate_m3h, solution_strength_pct=23):
    """HFS solution feed rate in L/h.
    dose = fluoride ion needed (mg/L)
    solution_strength = % H2SiF6 by weight (typical 23-25%)
    """
    validate_positive(dose_mg_l, "dose")
    validate_positive(flow_rate_m3h, "flow_rate")

    # mass of F needed per hour
    f_mass_kg_h = dose_mg_l * flow_rate_m3h / 1e6

    # mass of pure HFS needed
    hfs_pure_kg_h = f_mass_kg_h / HFS_FLUORIDE_CONTENT

    # volume of solution
    solution_density = HFS_SPECIFIC_GRAVITY * 1000  # kg/m3
    fraction = solution_strength_pct / 100
    hfs_solution_kg_h = hfs_pure_kg_h / fraction
    volume_l_h = hfs_solution_kg_h / solution_density * 1000

    return round(volume_l_h, 4)


def sodium_fluoride_feed(dose_mg_l, flow_rate_m3h):
    """NaF saturator feed rate. NaF is 45.2% fluoride by weight.
    Saturator solution is typically 4% (18,000 mg/L F).
    """
    naf_f_content = 0.452
    saturator_conc = 40000 * naf_f_content  # mg/L F in saturator

    f_needed_mg_h = dose_mg_l * flow_rate_m3h * 1000  # mg/h
    feed_l_h = f_needed_mg_h / saturator_conc
    return round(feed_l_h, 3)


def check_fluoride_compliance(fluoride_level):
    return {
        "fluoride_mg_l": fluoride_level,
        "who_limit": WHO_FLUORIDE,
        "compliant": fluoride_level <= WHO_FLUORIDE,
        "optimal_range": "0.5-1.0 mg/L",
        "in_optimal": 0.5 <= fluoride_level <= 1.0,
    }


def run_fluoridation(sample, target_fluoride, flow_rate_m3h):
    validate_sample(sample)
    validate_positive(target_fluoride, "target_fluoride")

    dose = fluoride_dose(sample.fluoride, target_fluoride)

    if dose <= 0:
        outlet = sample.copy()
        return TreatmentResult(
            stage=TreatmentStage.FLUORIDATION,
            inlet=sample,
            outlet=outlet,
            notes="No fluoride addition needed",
        )

    feed = hfs_feed_rate(dose, flow_rate_m3h)

    outlet = sample.copy(fluoride=round(target_fluoride, 3))

    chem = ChemicalDose(
        chemical=ChemicalType.FLUOROSILICIC_ACID,
        dose_mg_per_l=dose,
        flow_rate_m3h=flow_rate_m3h,
    )

    return TreatmentResult(
        stage=TreatmentStage.FLUORIDATION,
        inlet=sample,
        outlet=outlet,
        chemicals_used=[chem],
        notes=f"HFS feed={feed} L/h, dose={dose} mg/L F",
    )
