################################################################################
# CREATE POLYMER-SPECIFIC MASS CONTRIBUTIONS
#
# This script converts source-specific total annual mass contributions into
# polymer-specific annual mass contributions.
#
# Input dictionary structure:
#
# dict_mass_contr[environmental_compartment][source] = DataFrame
#
# Each DataFrame contains:
#   rows    = Monte Carlo runs
#   columns = years
#   values  = annual emitted mass in kt
#
# Output dictionary structure:
#
# dict_mass_contr_polymer[
#     environmental_compartment
# ][
#     source
# ][
#     polymer
# ] = DataFrame
#
# The polymer fractions are read from:
#   ../Particle_properties_of_the_sources.xlsx
#
# The source-name column in that Excel file is:
#   "Compartment code name"
#
# Polymer-fraction columns must start with:
#   "Fraction "
#
# Examples:
#   Fraction HDPE
#   Fraction PP
#   Fraction PET
################################################################################

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

import pandas as pd


################################################################################
# USER SETTINGS
################################################################################

# Set to None to use the most recent matching Module 2 output folder.
# Alternatively, provide a specific timestamp, for example:
# user_defined_datetimestamp = "2026-07-28--17-29"
user_defined_datetimestamp = None

# Select which type of transfer coefficients was used:
#   "SDTC"  = size-dependent transfer coefficients
#   "NSDTC" = non-size-dependent transfer coefficients
TC_type = "SDTC"


################################################################################
# INPUT AND OUTPUT FILES
################################################################################

# Directory containing this script:
# Project/Link_2_SB
script_directory = Path(__file__).resolve().parent

# Main project directory containing the Module 2 output folders:
# Project
main_working_directory = script_directory

# Fixed parts of the Module 2 folder and file names.
module_2_folder_prefix = "My_output_files_Module_2_"

module_2_pickle_subfolder = "Module_2_pickle_files"

mass_contribution_pickle_name = (
    "MassContributionsInTargets_Module_2.pkl"
)

# Particle-properties Excel file in the main project directory.
particle_properties_file = (
    main_working_directory
    / "Particle_properties_of_the_sources.xlsx"
)

# Excel sheet containing the source-specific polymer fractions.
particle_properties_sheet: str | int = 0

# Column containing the source names.
source_column = "Compartment code name"

# Prefix used by the polymer-fraction columns.
polymer_fraction_prefix = "Mass fraction "

# Allowed numerical deviation of the polymer-fraction sum from 1.
fraction_sum_tolerance = 1e-6


################################################################################
# FUNCTIONS
################################################################################

def find_module_2_mass_contribution_file(
    working_directory: str | Path,
    TC_type: str,
    user_defined_datetimestamp: str | None = None,
    folder_prefix: str = "My_output_files_Module_2_",
    pickle_subfolder: str = "Module_2_pickle_files",
    pickle_filename: str = "MassContributionsInTargets_Module_2.pkl",
) -> Path:
    """
    Locate the Module 2 mass-contribution pickle file for either an SDTC
    or NSDTC run.

    Parameters
    ----------
    working_directory
        Directory containing the timestamped Module 2 output folders.

    TC_type
        Transfer-coefficient type. Must be either "SDTC" or "NSDTC".

    user_defined_datetimestamp
        Timestamp of a specific Module 2 run, formatted as:

            YYYY-MM-DD--HH-MM

        When set to None, the most recent folder matching the selected
        TC_type is used.

    folder_prefix
        Fixed beginning of the Module 2 output-folder name.

    pickle_subfolder
        Name of the pickle subfolder inside the Module 2 output folder.

    pickle_filename
        Name of the mass-contribution pickle file.

    Returns
    -------
    pathlib.Path
        Full path to the selected mass-contribution pickle file.

    Expected folder structure
    -------------------------
    My_output_files_Module_2_SDTC__YYYY-MM-DD--HH-MM/
        Module_2_pickle_files/
            MassContributionsInTargets_Module_2.pkl

    or:

    My_output_files_Module_2_NSDTC__YYYY-MM-DD--HH-MM/
        Module_2_pickle_files/
            MassContributionsInTargets_Module_2.pkl
    """
    working_directory = Path(working_directory).resolve()

    if not working_directory.exists():
        raise FileNotFoundError(
            "The main working directory does not exist:\n"
            f"{working_directory}"
        )

    # Normalize and validate the user's TC-type selection.
    TC_type = str(TC_type).strip().upper()

    allowed_TC_types = {"SDTC", "NSDTC"}

    if TC_type not in allowed_TC_types:
        raise ValueError(
            "Invalid TC_type setting.\n\n"
            f"Received: {TC_type!r}\n"
            "Allowed values are:\n"
            "  - 'SDTC'\n"
            "  - 'NSDTC'"
        )

    # The two underscores are intentional:
    #
    # My_output_files_Module_2_SDTC__2026-07-28--17-29
    #                                    ^^
    selected_folder_prefix = f"{folder_prefix}{TC_type}__"

    if user_defined_datetimestamp is not None:
        user_defined_datetimestamp = (
            str(user_defined_datetimestamp).strip()
        )

        selected_output_folder = working_directory / (
            f"{selected_folder_prefix}"
            f"{user_defined_datetimestamp}"
        )

        if not selected_output_folder.is_dir():
            raise FileNotFoundError(
                "The requested Module 2 output folder was not found.\n\n"
                f"TC type: {TC_type}\n"
                f"Timestamp: {user_defined_datetimestamp}\n"
                f"Expected folder:\n"
                f"{selected_output_folder}"
            )

    else:
        folder_search_pattern = f"{selected_folder_prefix}*"

        candidate_folders = [
            folder
            for folder in working_directory.glob(
                folder_search_pattern
            )
            if folder.is_dir()
        ]

        if not candidate_folders:
            raise FileNotFoundError(
                "No matching Module 2 output folders were found.\n\n"
                f"Main working directory:\n"
                f"{working_directory}\n\n"
                f"TC type: {TC_type}\n"
                f"Expected folder pattern:\n"
                f"{folder_search_pattern}"
            )

        # The timestamp format YYYY-MM-DD--HH-MM sorts chronologically
        # when the complete folder names are sorted alphabetically.
        selected_output_folder = max(
            candidate_folders,
            key = lambda folder: folder.name,
        )

    pickle_file = (
        selected_output_folder
        / pickle_subfolder
        / pickle_filename
    )

    if not pickle_file.is_file():
        raise FileNotFoundError(
            "The mass-contribution pickle file was not found.\n\n"
            f"Selected Module 2 output folder:\n"
            f"{selected_output_folder}\n\n"
            f"Expected pickle file:\n"
            f"{pickle_file}"
        )

    print("Selected transfer-coefficient type:")
    print(TC_type)
    print()

    print("Selected Module 2 output folder:")
    print(selected_output_folder)
    print()

    print("Selected mass-contribution pickle file:")
    print(pickle_file)
    print()

    return pickle_file

def load_polymer_fractions(
    excel_path: str | Path,
    source_column_name: str,
    sheet_name: str | int = 0,
    fraction_prefix: str = "Fraction ",
    fraction_sum_tolerance: float = 1e-6,
) -> dict[str, dict[str, float]]:
    """
    Read source-specific polymer fractions from an Excel file.

    Returns
    -------
    dict[str, dict[str, float]]
        Structure:

        polymer_fraction_lookup[source][polymer] = fraction

    Example
    -------
    {
        "Packaging": {
            "HDPE": 0.4,
            "PP": 0.5,
            "PS": 0.1,
        }
    }
    """
    excel_path = Path(excel_path)

    if not excel_path.exists():
        raise FileNotFoundError(
            "The particle-properties Excel file was not found:\n"
            f"{excel_path.resolve()}"
        )

    particle_properties = pd.read_excel(
        excel_path,
        sheet_name = sheet_name,
    )

    if source_column_name not in particle_properties.columns:
        raise ValueError(
            f"Column {source_column_name!r} was not found in:\n"
            f"{excel_path.resolve()}\n\n"
            "Available columns are:\n"
            + "\n".join(
                f"  - {column}"
                for column in particle_properties.columns
            )
        )

    fraction_columns = [
        column
        for column in particle_properties.columns
        if str(column).startswith(fraction_prefix)
    ]

    if not fraction_columns:
        raise ValueError(
            f"No columns starting with {fraction_prefix!r} were found in:\n"
            f"{excel_path.resolve()}"
        )

    # Keep only rows with a source name.
    particle_properties = particle_properties.loc[
        particle_properties[source_column_name].notna()
    ].copy()

    # Remove leading/trailing spaces from source names.
    particle_properties[source_column_name] = (
        particle_properties[source_column_name]
        .astype(str)
        .str.strip()
    )

    # The source column should contain one row per source.
    duplicated_sources = particle_properties.loc[
        particle_properties[source_column_name].duplicated(keep=False),
        source_column_name,
    ].unique()

    if len(duplicated_sources) > 0:
        raise ValueError(
            "The particle-properties Excel file contains multiple rows for "
            "the following source names:\n"
            + "\n".join(
                f"  - {source}"
                for source in duplicated_sources
            )
        )

    polymer_fraction_lookup: dict[str, dict[str, float]] = {}

    for _, row in particle_properties.iterrows():
        source = row[source_column_name]

        source_fractions: dict[str, float] = {}

        for fraction_column in fraction_columns:
            polymer = str(fraction_column)[
                len(fraction_prefix):
            ].strip()

            fraction_value = pd.to_numeric(
                row[fraction_column],
                errors = "coerce",
            )

            # Empty fraction cells are treated as zero.
            if pd.isna(fraction_value):
                fraction_value = 0.0

            fraction_value = float(fraction_value)

            if fraction_value < 0:
                raise ValueError(
                    "A negative polymer fraction was found.\n\n"
                    f"Source: {source}\n"
                    f"Polymer: {polymer}\n"
                    f"Fraction: {fraction_value}"
                )

            # Zero-fraction polymers do not need to be stored.
            if fraction_value > 0:
                source_fractions[polymer] = fraction_value

        fraction_sum = sum(source_fractions.values())

        if abs(fraction_sum - 1.0) > fraction_sum_tolerance:
            raise ValueError(
                "The polymer fractions do not sum to 1.\n\n"
                f"Source: {source}\n"
                f"Fraction sum: {fraction_sum:.12g}\n"
                f"Allowed tolerance: {fraction_sum_tolerance}"
            )

        polymer_fraction_lookup[source] = source_fractions

    return polymer_fraction_lookup


def create_polymer_specific_mass_contributions(
    dict_mass_contr: dict[
        str,
        dict[str, pd.DataFrame],
    ],
    polymer_fraction_lookup: dict[
        str,
        dict[str, float],
    ],
) -> dict[
    str,
    dict[str, dict[str, pd.DataFrame]],
]:
    """
    Split source-specific total masses into polymer-specific masses.

    Input structure
    ---------------
    dict_mass_contr[environment][source] = DataFrame

    Output structure
    ----------------
    dict_mass_contr_polymer[environment][source][polymer] = DataFrame
    """
    if not isinstance(dict_mass_contr, dict):
        raise TypeError(
            "dict_mass_contr must be a dictionary."
        )

    dict_mass_contr_polymer: dict[
        str,
        dict[str, dict[str, pd.DataFrame]],
    ] = {}

    missing_fraction_sources: set[str] = set()

    for environment, source_dictionary in dict_mass_contr.items():
        if not isinstance(source_dictionary, dict):
            raise TypeError(
                "Each environmental-compartment entry in dict_mass_contr "
                "must contain another dictionary.\n\n"
                f"Environmental compartment: {environment}\n"
                f"Received type: {type(source_dictionary).__name__}"
            )

        dict_mass_contr_polymer[environment] = {}

        for source, mass_dataframe in source_dictionary.items():
            if source not in polymer_fraction_lookup:
                missing_fraction_sources.add(source)
                continue

            if not isinstance(mass_dataframe, pd.DataFrame):
                raise TypeError(
                    "Each source entry must contain a pandas DataFrame.\n\n"
                    f"Environmental compartment: {environment}\n"
                    f"Source: {source}\n"
                    f"Received type: {type(mass_dataframe).__name__}"
                )

            # Convert values to numeric while preserving the original
            # index and columns.
            numeric_mass_dataframe = mass_dataframe.apply(
                pd.to_numeric,
                errors = "coerce",
            )

            # Detect non-empty cells that could not be converted to numeric.
            invalid_cells = (
                mass_dataframe.notna()
                & numeric_mass_dataframe.isna()
            )

            if invalid_cells.any().any():
                invalid_locations = list(
                    zip(
                        *invalid_cells.to_numpy().nonzero()
                    )
                )

                first_row_position, first_column_position = (
                    invalid_locations[0]
                )

                invalid_row_label = mass_dataframe.index[
                    first_row_position
                ]

                invalid_column_label = mass_dataframe.columns[
                    first_column_position
                ]

                invalid_value = mass_dataframe.iloc[
                    first_row_position,
                    first_column_position,
                ]

                raise ValueError(
                    "A mass-contribution value could not be converted "
                    "to a number.\n\n"
                    f"Environmental compartment: {environment}\n"
                    f"Source: {source}\n"
                    f"Row: {invalid_row_label}\n"
                    f"Column: {invalid_column_label}\n"
                    f"Value: {invalid_value!r}"
                )

            dict_mass_contr_polymer[environment][source] = {}

            for polymer, fraction in (
                polymer_fraction_lookup[source].items()
            ):
                polymer_mass_dataframe = (
                    numeric_mass_dataframe * fraction
                )

                # Copy the DataFrame so each polymer has an independent
                # object.
                dict_mass_contr_polymer[
                    environment
                ][
                    source
                ][
                    polymer
                ] = polymer_mass_dataframe.copy()

    if missing_fraction_sources:
        raise KeyError(
            "No polymer fractions were found for the following sources:\n"
            + "\n".join(
                f"  - {source}"
                for source in sorted(missing_fraction_sources)
            )
            + "\n\n"
            "The source names in dict_mass_contr must match the values in "
            "the Excel column 'Compartment code name'."
        )

    return dict_mass_contr_polymer


def validate_polymer_mass_totals(
    dict_mass_contr: dict[
        str,
        dict[str, pd.DataFrame],
    ],
    dict_mass_contr_polymer: dict[
        str,
        dict[str, dict[str, pd.DataFrame]],
    ],
    tolerance: float = 1e-10,
) -> None:
    """
    Check that polymer splitting preserves the original total mass.
    """
    for environment, source_dictionary in dict_mass_contr.items():
        for source, original_dataframe in source_dictionary.items():
            reconstructed_dataframe = sum(
                dict_mass_contr_polymer[
                    environment
                ][
                    source
                ].values()
            )

            original_numeric = original_dataframe.apply(
                pd.to_numeric,
                errors="coerce",
            )

            difference = (
                reconstructed_dataframe - original_numeric
            ).abs()

            maximum_difference = difference.max().max()

            if pd.isna(maximum_difference):
                maximum_difference = 0.0

            if maximum_difference > tolerance:
                raise ValueError(
                    "Polymer-specific masses do not reconstruct the "
                    "original mass contributions.\n\n"
                    f"Environmental compartment: {environment}\n"
                    f"Source: {source}\n"
                    f"Maximum absolute difference: "
                    f"{maximum_difference:.12g}\n"
                    f"Allowed tolerance: {tolerance}"
                )


################################################################################
# MAIN SCRIPT
################################################################################

def main() -> None:
    print("Locating the Module 2 mass-contribution dictionary...")

    input_dictionary_file = find_module_2_mass_contribution_file(working_directory          = main_working_directory,
                                                                 TC_type                    = TC_type,
                                                                 user_defined_datetimestamp = user_defined_datetimestamp,
                                                                 folder_prefix              = module_2_folder_prefix,
                                                                 pickle_subfolder           = module_2_pickle_subfolder,
                                                                 pickle_filename            = mass_contribution_pickle_name,
                                                                 )

    output_dictionary_file = (
        script_directory
        / "MassContributionsInTargets_Module_2_by_polymer.pkl"
    )

    print("Loading source-specific polymer fractions...")

    polymer_fraction_lookup = load_polymer_fractions(excel_path             = particle_properties_file,
                                                     source_column_name     = source_column,
                                                     sheet_name             = particle_properties_sheet,
                                                     fraction_prefix        = polymer_fraction_prefix,
                                                     fraction_sum_tolerance = fraction_sum_tolerance,
                                                     )

    print(
        f"Loaded polymer fractions for "
        f"{len(polymer_fraction_lookup)} sources."
    )
    print()

    print("Loading the total mass-contribution dictionary...")

    with input_dictionary_file.open("rb") as file:
        dict_mass_contr: Any = pickle.load(file)

    print("Creating polymer-specific mass contributions...")

    dict_mass_contr_polymer = (
        create_polymer_specific_mass_contributions(dict_mass_contr         = dict_mass_contr,
                                                   polymer_fraction_lookup = polymer_fraction_lookup,
                                                   )
    )

    print("Validating preservation of total emitted mass...")

    validate_polymer_mass_totals(dict_mass_contr         = dict_mass_contr,
                                 dict_mass_contr_polymer = dict_mass_contr_polymer,
                                 )

    with output_dictionary_file.open("wb") as file:
        pickle.dump(
            dict_mass_contr_polymer,
            file,
            protocol = pickle.HIGHEST_PROTOCOL,
        )

    print()
    print(
        "Polymer-specific mass-contribution dictionary saved to:"
    )
    print(output_dictionary_file.resolve())
    
if __name__ == "__main__":
    main()

