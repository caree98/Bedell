"""constants.py
-----------------------------------------------------------------
GUV Deployment Decision Engine — published constants.

All numerical values used by the engine are defined here.  Every
constant has a SOURCE field pointing to the primary literature it
was drawn from.

Do not introduce magic numbers in engine.py. If a value is needed,
add it here with a citation.

Units follow SI throughout unless explicitly noted.
-----------------------------------------------------------------
"""

# --- Pathogen UV susceptibility (k, the dose-rate constant) ---
# k is defined such that fractional survival S = exp(-k * D),
# where D is UV dose in J/m^2.  Dose for a target log reduction:
#   D_log = ln(10) * log / k      (J/m^2)
PATHOGENS = {
    "sars_cov_2": {
        "label": "SARS-CoV-2",
        "k_222": 0.18,
        "k_254": 0.052,
        "source": "Buonanno et al. 2020; Lytle & Sagripanti 2005",
    },
    "influenza_a": {
        "label": "Influenza A",
        "k_222": 0.29,
        "k_254": 0.12,
        "source": "Buonanno et al. 2020; Lytle & Sagripanti 2005",
    },
    "measles": {
        "label": "Measles virus",
        "k_222": 0.69,
        "k_254": 0.30,
        "source": "Buonanno et al. 2020; Lytle & Sagripanti 2005",
    },
    "tb_bovis": {
        "label": "M. bovis BCG (TB surrogate)",
        "k_222": 0.45,
        "k_254": 0.20,
        "source": "Buonanno et al. 2020; Riley & Nardell 1989",
    },
    "staph_aureus": {
        "label": "Staphylococcus aureus",
        "k_222": 0.91,
        "k_254": 0.40,
        "source": "Buonanno et al. 2020; Lytle & Sagripanti 2005",
    },
    "aspergillus": {
        "label": "Aspergillus fumigatus (spore)",
        "k_222": 0.18,
        "k_254": 0.045,
        "source": "Narita 2024; Mafla-Navarro 2023",
    },
    "general_respiratory": {
        "label": "General respiratory virus (planning surrogate)",
        "k_222": 0.20,
        "k_254": 0.06,
        "source": "Engineering consensus; NIOSH 2022; CIE 2024",
    },
}

TLV = {
    "far_uvc_222_8h_mJcm2": 22.0,
    "far_uvc_222_skin_8h_mJcm2": 22.0,
    "uv_254_eye_TWA_mJcm2": 6.0,
    "uv_254_skin_TWA_mJcm2": 10.0,
    "source": "ICNIRP 2023 (222 nm); ACGIH 2024 (254 nm)",
}

FIXTURES = {
    "far_uvc_222": {
        "label": "Far-UVC 222 nm ceiling fixture",
        "radiant_power_W": 15.0,
        "irradiance_at_2m_mWcm2": 0.0005,
        "source": "IES RP-44-23 (2023); Buonanno et al. 2023; ICNIRP 2023",
    },
    "upper_room_254": {
        "label": "Upper-room GUV 254 nm luminaire",
        "radiant_power_W": 9.0,
        "avg_upper_irradiance_mWcm2": 0.05,
        "source": "NIOSH/CDC 2009; Philips TUV 30W datasheet, 2024",
    },
    "in_duct_254": {
        "label": "In-duct GUV 254 nm fixture",
        "radiant_power_W": 8.0,
        "source": "UL 8803; ASHRAE 185.4; manufacturer data, 2024",
    },
}

ROOM_MODEL = {
    "upper_room_mixing_factor": 0.20,
    "reflection_factor": {"low": 1.00, "med": 1.20, "high": 1.45},
    "source": "NIOSH/CDC 2009; First et al. 2007",
}

DUCT_MODEL = {
    "coupling_efficiency": 0.30,
    "source": "UL 8803; ASHRAE RP-1503; Kujundzic et al. 2006",
}

UNIT = {
    "mJcm2_to_Jm2": 10,
    "ln10": 2.302585092994046,
}
