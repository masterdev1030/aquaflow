WATER_DENSITY = 998.2  # kg/m3 at 20C
GRAVITY = 9.81  # m/s2
KINEMATIC_VISCOSITY_20C = 1.004e-6  # m2/s

# molecular weights (g/mol)
MW_ALUM = 342.15
MW_FERRIC_CHLORIDE = 162.2
MW_LIME = 74.09
MW_SODA_ASH = 105.99
MW_CHLORINE = 70.91
MW_NAOH = 40.0
MW_CALCIUM_CARBONATE = 100.09

# typical coagulant doses range (mg/L)
ALUM_DOSE_MIN = 5.0
ALUM_DOSE_MAX = 150.0
FERRIC_DOSE_MIN = 5.0
FERRIC_DOSE_MAX = 100.0

# CT values for 3-log inactivation of Giardia at various temps (mg*min/L)
# keys are temp in celsius
CT_GIARDIA_3LOG = {
    5: 134,
    10: 101,
    15: 67,
    20: 50,
    25: 38,
}

# free chlorine CT for 4-log virus inactivation
CT_VIRUS_4LOG = {
    5: 8.0,
    10: 6.0,
    15: 4.0,
    20: 3.0,
    25: 2.0,
}

HAZEN_WILLIAMS_C = {
    "cast_iron_new": 130,
    "cast_iron_old": 100,
    "ductile_iron": 140,
    "pvc": 150,
    "concrete": 120,
    "steel": 140,
}

# filter loading rates (m3/m2/h)
RAPID_GRAVITY_FILTER_RATE_MIN = 5.0
RAPID_GRAVITY_FILTER_RATE_MAX = 15.0
SLOW_SAND_FILTER_RATE = 0.2  # m3/m2/h

# sedimentation
OVERFLOW_RATE_CONVENTIONAL = 1.5  # m3/m2/h typical
OVERFLOW_RATE_TUBE_SETTLER = 4.0

# WHO guideline values
WHO_PH_MIN = 6.5
WHO_PH_MAX = 8.5
WHO_TURBIDITY = 1.0  # NTU
WHO_CHLORINE_RESIDUAL_MIN = 0.2  # mg/L
WHO_CHLORINE_RESIDUAL_MAX = 5.0
WHO_FLUORIDE = 1.5  # mg/L
WHO_IRON = 0.3
WHO_MANGANESE = 0.1
WHO_TDS = 1000
WHO_HARDNESS = 500
WHO_COLOR = 15  # Pt-Co
