from aquaflow.core.constants import WATER_DENSITY


def alum_sludge_production(dose_mg_l, turbidity_removed, flow_m3_day):
    """Empirical: S = Q * (0.44*Al + SS + A)
    where Al = alum dose, SS ~ turbidity * factor, A = additional organics.
    Returns kg/day of dry sludge.
    """
    # alum generates ~0.44 kg sludge per kg alum (as Al2(OH)6 precipitate)
    # TSS removal roughly 1.5x turbidity in mg/L for typical surface water
    ss_removed = turbidity_removed * 1.5  # mg/L approx

    sludge_conc = 0.44 * dose_mg_l + ss_removed  # mg/L
    return sludge_conc * flow_m3_day / 1000  # kg/day


def ferric_sludge_production(dose_mg_l, tss_removed_mg_l, flow_m3_day):
    """Ferric sludge: ~2.88 kg Fe(OH)3 per kg Fe3+.
    FeCl3 is ~34% Fe by weight, so factor is ~0.98 kg sludge per kg FeCl3.
    """
    sludge_from_chem = 0.98 * dose_mg_l
    total_conc = sludge_from_chem + tss_removed_mg_l
    return total_conc * flow_m3_day / 1000


def lime_sludge_production(dose_mg_l, hardness_removed_mg_l, flow_m3_day):
    """Lime softening sludge. CaCO3 precipitate is primary component.
    Roughly 2.5 kg sludge per kg hardness removed (as CaCO3).
    """
    # hardness removal produces CaCO3 + Mg(OH)2
    sludge_conc = 2.5 * hardness_removed_mg_l + 0.5 * dose_mg_l
    return sludge_conc * flow_m3_day / 1000


def total_daily_sludge(chemical_sludge_kg, suspended_solids_removed_kg):
    return chemical_sludge_kg + suspended_solids_removed_kg


def sludge_volume(dry_mass_kg, solids_pct=3.0):
    """Wet sludge volume in m3. Typical WTP sludge is 1-5% solids."""
    if solids_pct <= 0 or solids_pct > 100:
        raise ValueError("Solids percentage must be between 0 and 100")
    # V = M / (rho * Cs)
    return dry_mass_kg / (WATER_DENSITY * solids_pct / 100)
