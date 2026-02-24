def mgL_to_kgm3(mg_per_l):
    return mg_per_l / 1000.0


def kgm3_to_mgL(kg_per_m3):
    return kg_per_m3 * 1000.0


def gpm_to_m3h(gpm):
    return gpm * 0.227125


def m3h_to_gpm(m3h):
    return m3h / 0.227125


def mgd_to_m3d(mgd):
    return mgd * 3785.41


def m3d_to_mgd(m3d):
    return m3d / 3785.41


def psi_to_kpa(psi):
    return psi * 6.89476


def kpa_to_psi(kpa):
    return kpa / 6.89476


def celsius_to_fahrenheit(c):
    return c * 9 / 5 + 32


def fahrenheit_to_celsius(f):
    return (f - 32) * 5 / 9


def meters_to_feet(m):
    return m * 3.28084


def feet_to_meters(ft):
    return ft / 3.28084


def lps_to_m3h(lps):
    """liters per second to cubic meters per hour"""
    return lps * 3.6


def m3h_to_lps(m3h):
    return m3h / 3.6


def grains_to_mgL(grains_per_gal):
    return grains_per_gal * 17.118
