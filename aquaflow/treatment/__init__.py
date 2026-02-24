from .coagulation import calculate_alum_dose, calculate_ferric_dose, run_coagulation
from .flocculation import design_flocculator, run_flocculation
from .sedimentation import stokes_velocity, check_overflow_rate, run_sedimentation
from .filtration import kozeny_carman_headloss, filter_loading_rate, run_filtration
from .disinfection import calculate_ct, required_chlorine_dose, check_ct_compliance, run_disinfection
from .ph_adjustment import langelier_index, lime_dose_for_target_ph, run_ph_adjustment
from .fluoridation import fluoride_dose, hfs_feed_rate, run_fluoridation
