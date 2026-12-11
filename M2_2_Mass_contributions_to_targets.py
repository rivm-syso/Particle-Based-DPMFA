###########################################################################################
# Code to compute the mass contribution in a target compartment from a source compartment
###########################################################################################

# READ ME
# This script can be used to compute the mass that a (target) compartment has received
# from a (source) compartment. It does so by first finding all the unique routes from 
# the source to the target compartment. Next, it computes the mass transfer for each
# route. And finally, it sums up the mass transfers from all unique routes.

# Example:
    # We want to compute the mass that the 'soil' (target) receives from 'tyre wear' (source).
    # Say, the year is 1955 and the Monte Carlo run is 500.
    # Say, there are 3 routes via which 'tyre wear' particles can reach the 'soil'.
        # Say, via route 1 the 'soil' receives 3 kt of 'tyre wear'
        # Say, via route 2 the 'soil' receives 1 kt of 'tyre wear'
        # Say, via route 3 the 'soil' receives 5 kt of 'tyre wear'
    # Then the total mass contribution of 'tyre wear' to 'soil' is 3 + 1 + 5 = 9 kt
    # The '9 kt' value is what we call the "mass contribution of tyre wear to soil"

# The user must provide the source-target combination(s) for which the mass contributions
# must be computed (the "requested" source-target combinations). If the requested source-
# target combination is one of the "standard" source-target combinations, then the
# unique routes have already been computed in another script ('Routes for standard
# source-target combinations.py') and saved to a pickle file named 'Routes for 
# standard source-target combinations.pkl'. If the source-target combination requested
# by the user is not one of the standard source-target combinations, then the current 
# script will compute all unique routes and add it to the pickle file 
# 'Routes for standard source-target combinations.pkl' for future uses.

#
# INPUT
#
# This script requires 5 types of input:
#    1. Total mass outflows                       (pickle file)
#    2. Transfer coefficients                     (pickle file)
#    3. Flow definitions (from .. to ...)         (pickle file)
#    4. Requested source-target combinations      (Excel file)
#    5. Standard source-target combinations       (pickle file)
#
# 1. The total mass outflow data must provide all mass that flows out of each compartment
#    as computed for all Monte Carlo runs and for all modelled years. This is an
#    output from the (D)PMFA emission model. 
#
#    The dictionary will be called 'dict_total_mass_outflows' and it is loaded from the 
#    pickle file 'LoggedTotalOutflows.pkl'. The dictionary has this format:
#
#   |--------------------------------|---------------------------------------------------|
#   | key                            | value                                             |
#   |--------------------------------|---------------------------------------------------|
#   |                                |            _____________________________________  |
#   | compartment 1                  | ___________| year 1 | year 2 | year 3 | ...     | |
#   |                                | | MC run 1 | ... kt | ... kt | ... kt | ... kt  | |
#   |                                | | MC run 2 | ... kt | ... kt | ... kt | ... kt  | |
#   |                                | | MC run 3 | ... kt | ... kt | ... kt | ... kt  | |
#   |                                | | MC run . | ... kt | ... kt | ... kt | ... kt  | |
#   |                                |                                                   |
#   |                                |            _____________________________________  |
#   | compartment 1                  | ___________| year 1 | year 2 | year 3 | ...     | |
#   |                                | | MC run 1 | ... kt | ... kt | ... kt | ... kt  | |
#   |                                | | MC run 2 | ... kt | ... kt | ... kt | ... kt  | |
#   |                                | | MC run 3 | ... kt | ... kt | ... kt | ... kt  | |
#   |                                | | MC run . | ... kt | ... kt | ... kt | ... kt  | |
#   |                                |                                                   |
#
# 2. The transfer coefficients. This is an output from the (D)PMFA model
#    and is stored in the pickle file TransferCoefficients.pkl. This is 
#    a dictionary of which the keys are "[from compartment, to compartment]"
#    and attached to each key is a 2D array in which the transfer coefficients
#    are stored that were computed for each year and Monte Carlo run.
#
#    The dictionary will be called 'dict_transfer_coefficients' and it is loaded from 
#    the pickle file 'TransferCoefficients.pkl'. The dictionary has this format:
#
#   |--------------------------------|---------------------------------------------------|
#   | key                            | value                                             |
#   |--------------------------------|---------------------------------------------------|
#   |                                |            _____________________________________  |
#   | compartment 1 , compartment 2  | ___________| year 1 | year 2 | year 3 | ...     | |
#   |                                | | MC run 1 | ...    | ...    | ...    | ...     | |
#   |                                | | MC run 2 | ...    | ...    | ...    | ...     | |
#   |                                | | MC run 3 | ...    | ...    | ...    | ...     | |
#   |                                | | MC run . | ...    | ...    | ...    | ...     | |
#   |                                |                                                   |
#   |                                |            _____________________________________  |
#   | compartment 1 , compartment 3  | ___________| year 1 | year 2 | year 3 | ...     | |
#   |                                | | MC run 1 | ...    | ...    | ...    | ...     | |
#   |                                | | MC run 2 | ...    | ...    | ...    | ...     | |
#   |                                | | MC run 3 | ...    | ...    | ...    | ...     | |
#   |                                | | MC run . | ...    | ...    | ...    | ...     | |
#   |                                |                                                   |
#
# 3. The flow definitions must provide all flows that are defined between all
#    compartments. This information is needed when a requested source-target
#    combination is not one of the standard comtinations and thus the routes
#    still need to be computed in the current script using the funtion 
#    'find_routes'. 
#
#    The dataframe will be called 'df_from_to' and it is loaded from the 
#    pickle file 'FromTo.pkl'. The dataframe has this format:
#
#    |-------|-------|
#    | From  | To    |
#    |-------|-------|
#    | ...   | ...   |
#    | ...   | ...   |
#    | ...   | ...   |
#    | ...   | ...   |
#    |       |       |
#  
# 4. The requested source-target combinations lists the source-target combinations for
#    which the user wants the mass contributions to be computed.
#    
#    The dataframe will be called 'df_requested_source_target_combos' and it is 
#    loaded from the Exel file 'Requested_source_target_combinations_for_module_2.xlsx'.
#    The dataframe has this format:
#
#    |--------------------|--------------------|
#    | Source compartment | Target compartment |
#    |--------------------|--------------------|
#    | ...                | ...                |
#    | ...                | ...                |
#    | ...                | ...                |
#    | ...                | ...                |
#    |                    |                    |
#
# 5. The routes of standard source-target combinations have already been computed.
#
#    The dictionary will be called 'dict_Routes_original' and it is loaded from  
#    the pickle file 'Computed_routes_for_source_target_combinations.pkl'. When
#    the routes of a new source-target combination is computed in the current code
#    then they are added to the dictionary. This updated version is called 
#    'dict_Routes_updated'

# OUTPUT
# This script creates a dictionary called 'dict_mass_contributions_in_targets_module_2' 
# with as keys the name of the target compartment. And attached to each key 
# another dictionary of which the keys are the source compartments. Attached
# to those keys is a 2D array with the mass flows from the source to the target
# for all modelled years (columns in the array) and Monte Carlo runs (rows in
# the array)
#
# |----------------------------------------------------------------------------------------------|
# | Key                     | Value                                                              |
# |-------------------------|--------------------------------------------------------------------|
# |                         |                                                                    |
# |                         | -------------------------------------------------------------------|
# |                         | Key                   | Value                                      |
# |                         | ----------------------|--------------------------------------------|
# |                         |                       |             ____________________________   |
# | target compartment 1    | source compartment 1  | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                       |             ____________________________   |
# |                         | source compartment 2  | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                       |             ____________________________   |
# |                         | source compartment 3  | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                                                                    |
# |                         |                       |             ____________________________   |
# |                         | source compartment .. | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                                                                    |
# |                         | -------------------------------------------------------------------|
# |                         | Key                   | Value                                      |
# |                         | ----------------------|--------------------------------------------|
# |                         |                       |             ____________________________   |
# | target compartment 2    | source compartment 1  | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                       |             ____________________________   |
# |                         | source compartment 2  | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                       |             ____________________________   |
# |                         | source compartment 3  | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                       |             ____________________________   |
# |                         | source compartment .. | |___________| year 1 | year 2 | year .. |  |
# |                         |                       | | MC run 1  | ...    | ...    | ...     |  |
# |                         |                       | | MC run 2  | ...    | ...    | ...     |  |
# |                         |                       | | MC run .. | ...    | ...    | ...     |  |
# |                         |                       |                                            |
# |                         |                                                                    |
# | target compartment ...  | 
# |                         |


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

import ast
import os
import numpy as np
import pickle
from datetime import datetime
from pathlib import Path
import pandas as pd
import sqlite3

import Config_Module_2
import Config_set_output_base_directory

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Select the original model run

# Metadata workbooks are stored in the project/current working directory.
# Timestamped input and output folders can also be stored elsewhere.
project_folder = Path.cwd()
output_base_dir = Path(
    Config_set_output_base_directory.output_base_dir
)

# The run-selection timestamp is a current Module 2 setting.
user_defined_datetime = Config_Module_2.user_defined_datetime

if user_defined_datetime is not None:
    user_defined_datetime = str(
        user_defined_datetime
    ).strip()

    if not user_defined_datetime:
        user_defined_datetime = None


def load_config_metadata(metadata_file):
    """Load the original Module 1 model settings from metadata."""

    metadata_file = Path(metadata_file)

    if not metadata_file.is_file():
        raise FileNotFoundError(
            "Could not find the metadata file for the selected run:\n"
            f"{metadata_file}"
        )

    metadata_dataframe = pd.read_excel(
        metadata_file,
        sheet_name="Module 1 settings",
    )

    required_columns = {"Setting", "Value", "Data type"}
    missing_columns = required_columns - set(metadata_dataframe.columns)

    if missing_columns:
        raise ValueError(
            "The metadata file is missing these required columns: "
            f"{sorted(missing_columns)}"
        )

    run_settings = {}

    for _, metadata_row in metadata_dataframe.iterrows():

        setting_name = str(metadata_row["Setting"])
        setting_value = metadata_row["Value"]
        data_type = str(metadata_row["Data type"])

        if pd.isna(setting_value):
            converted_value = None

        elif data_type in {"bool", "bool_"}:

            if isinstance(setting_value, (bool, np.bool_)):
                converted_value = bool(setting_value)
            else:
                normalized_value = str(setting_value).strip().lower()

                if normalized_value not in {"true", "false"}:
                    raise ValueError(
                        f"Setting {setting_name!r} has invalid Boolean "
                        f"value {setting_value!r}."
                    )

                converted_value = normalized_value == "true"

        elif data_type in {
            "int", "int8", "int16", "int32", "int64",
            "uint8", "uint16", "uint32", "uint64",
        }:
            converted_value = int(setting_value)

        elif data_type in {
            "float", "float16", "float32", "float64",
        }:
            converted_value = float(setting_value)

        elif data_type == "ndarray":

            text_values = [
                value.strip()
                for value in str(setting_value).split(",")
                if value.strip()
            ]

            converted_value = np.array([
                ast.literal_eval(value)
                for value in text_values
            ])

        elif data_type in {"list", "tuple", "set"}:

            text_values = [
                value.strip()
                for value in str(setting_value).split(",")
                if value.strip()
            ]

            converted_value = []

            for value in text_values:
                try:
                    converted_value.append(ast.literal_eval(value))
                except (ValueError, SyntaxError):
                    converted_value.append(value)

            if data_type == "tuple":
                converted_value = tuple(converted_value)
            elif data_type == "set":
                converted_value = set(converted_value)

        else:
            converted_value = setting_value

        run_settings[setting_name] = converted_value

    return run_settings


def normalize_compartment_name(name):
    """
    Normalize a compartment name for comparison only.

    Capitalization, underscores, spaces, and hyphens are ignored. Thus,
    for example, 'Sub_surface_soil' and 'Subsurface_soil' match.
    """

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )


def create_canonical_compartment_map(compartment_names):
    """
    Map normalized names to exact MFA-network names.

    Ambiguous duplicate spellings are rejected rather than silently choosing
    one of them.
    """

    canonical_map = {}

    for compartment_name in compartment_names:

        normalized_name = normalize_compartment_name(compartment_name)

        if (
            normalized_name in canonical_map
            and canonical_map[normalized_name] != compartment_name
        ):
            raise ValueError(
                "The MFA network contains ambiguous compartment names: "
                f"{canonical_map[normalized_name]!r} and "
                f"{compartment_name!r}. Both normalize to "
                f"{normalized_name!r}."
            )

        canonical_map[normalized_name] = compartment_name

    return canonical_map


def resolve_compartment_name(requested_name, canonical_compartment_map):
    """Return the exact MFA-network name matching requested_name."""

    normalized_requested_name = normalize_compartment_name(requested_name)

    if normalized_requested_name not in canonical_compartment_map:
        raise KeyError(
            f"Compartment {requested_name!r} was not found in the MFA "
            "network, even after ignoring capitalization, underscores, "
            "spaces, and hyphens."
        )

    return canonical_compartment_map[normalized_requested_name]


def extract_metadata_datetime(metadata_path):
    """Extract and validate the timestamp in a metadata filename."""

    prefix = "Metadata_Run_"
    suffix = ".xlsx"
    filename = metadata_path.name

    if not (
        filename.startswith(prefix)
        and filename.endswith(suffix)
    ):
        raise ValueError(
            f"Not a Module 1 metadata filename: {filename!r}"
        )

    datetime_text = filename[
        len(prefix):-len(suffix)
    ]

    try:
        parsed_datetime = datetime.strptime(
            datetime_text,
            "%Y-%m-%d--%H-%M",
        )
    except ValueError as error:
        raise ValueError(
            "Could not extract a valid timestamp from metadata file:\n"
            f"{metadata_path}"
        ) from error

    return parsed_datetime, datetime_text


def select_module_1_metadata_file(
    project_folder,
    selected_datetime=None,
):
    """
    Select a Module 1 metadata file.

    If selected_datetime is None, select the most recent valid metadata file.
    """

    project_folder = Path(project_folder)

    if not project_folder.is_dir():
        raise FileNotFoundError(
            f"Project folder does not exist:\n{project_folder}"
        )

    if selected_datetime is not None:
        metadata_path = (
            project_folder
            / f"Metadata_Run_{selected_datetime}.xlsx"
        )

        if not metadata_path.is_file():
            raise FileNotFoundError(
                "Could not find the metadata file for the selected "
                f"Module 1 run:\n{metadata_path}"
            )

        return metadata_path, selected_datetime

    metadata_with_datetimes = []

    for metadata_path in project_folder.glob(
        "Metadata_Run_*.xlsx"
    ):
        try:
            parsed_datetime, datetime_text = (
                extract_metadata_datetime(metadata_path)
            )
        except ValueError:
            # Ignore matching filenames without a valid timestamp.
            continue

        metadata_with_datetimes.append(
            (
                parsed_datetime,
                datetime_text,
                metadata_path,
            )
        )

    if not metadata_with_datetimes:
        raise FileNotFoundError(
            "No valid Module 1 metadata files were found in:\n"
            f"{project_folder}"
        )

    (
        _,
        selected_datetime,
        metadata_path,
    ) = max(
        metadata_with_datetimes,
        key=lambda item: item[0],
    )

    print(
        "Config_Module_2.user_defined_datetime is None.\n"
        "Using the most recent Module 1 metadata file:\n"
        f"{metadata_path}"
    )

    return metadata_path, selected_datetime


# Select the metadata before selecting an output folder. The metadata tells
# the script whether the corresponding run used SDTCs or NSDTCs.
(
    metadata_file,
    selected_module_1_datetime,
) = select_module_1_metadata_file(
    project_folder=project_folder,
    selected_datetime=user_defined_datetime,
)


run_config = load_config_metadata(metadata_file)

required_run_settings = {
    "RUNS",
    "size_dep_TCs",
    "startyear",
    "endyear",
}
missing_run_settings = required_run_settings - set(run_config)

if missing_run_settings:
    raise KeyError(
        "The metadata file is missing these original Module 1 settings: "
        f"{sorted(missing_run_settings)}"
    )

RUNS = int(run_config["RUNS"])
sdtc = bool(run_config["size_dep_TCs"])
startyear = int(run_config["startyear"])
endyear = int(run_config["endyear"])

all_modelled_years = np.arange(startyear, endyear + 1)
MC_rows = [
    f"Mass contribution (kt) for Monte Carlo run {i + 1}"
    for i in range(RUNS)
]

print(
    "Original Module 1 model settings loaded from:\n"
    f"{metadata_file}\n"
)

#%%
# =====================================================================================
def get_datetimestamped_output_folder_SDTC(base_dir, datetime_str, module_number):
    """
    Returns the path to the output folder for the given module with a datetime stamp.
    If datetime_str is None, it automatically selects the most recent output folder
    based on the datetime in the folder name.
    """
    prefix = f"My_output_files_Module_{module_number}_SDTC__"
    base_path = Path(base_dir)

    if not base_path.is_dir():
        raise FileNotFoundError(f"Base directory '{base_dir}' not found.")

    # If a specific datetime is provided, use it directly
    if datetime_str is not None:
        folder_name = f"{prefix}{datetime_str}"
        folder_path = base_path / folder_name
        if not folder_path.is_dir():
            raise FileNotFoundError(f"No folder found for datetime '{datetime_str}' in {base_dir}")
        print(f"Using user-defined output folder: {folder_path.name}")
        return folder_path

    # Otherwise, find the most recent folder based on the datetime in the name
    matching_folders = [p for p in base_path.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if not matching_folders:
        raise FileNotFoundError(f"No output folders found in {base_dir}.")

    def folder_datetime(folder_path):
        dt_str = folder_path.name.replace(prefix, "")
        return datetime.strptime(dt_str, "%Y-%m-%d--%H-%M")  # ✅ uses datetime class

    most_recent_folder = sorted(matching_folders, key=folder_datetime, reverse=True)[0]
    print(f"Using most recent output folder based on name: {most_recent_folder.name}")
    return most_recent_folder

def get_datetimestamped_output_folder_NSDTC(base_dir, datetime_str, module_number):
    """
    Returns the path to the output folder for the given module with a datetime stamp.
    If datetime_str is None, it automatically selects the most recent output folder
    based on the datetime in the folder name.
    """
    prefix = f"My_output_files_Module_{module_number}_NSDTC__"
    base_path = Path(base_dir)

    if not base_path.is_dir():
        raise FileNotFoundError(f"Base directory '{base_dir}' not found.")

    # If a specific datetime is provided, use it directly
    if datetime_str is not None:
        folder_name = f"{prefix}{datetime_str}"
        folder_path = base_path / folder_name
        if not folder_path.is_dir():
            raise FileNotFoundError(f"No folder found for datetime '{datetime_str}' in {base_dir}")
        print(f"Using user-defined output folder: {folder_path.name}")
        return folder_path

    # Otherwise, find the most recent folder based on the datetime in the name
    matching_folders = [p for p in base_path.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if not matching_folders:
        raise FileNotFoundError(f"No output folders found in {base_dir}.")

    def folder_datetime(folder_path):
        dt_str = folder_path.name.replace(prefix, "")
        return datetime.strptime(dt_str, "%Y-%m-%d--%H-%M")  # ✅ uses datetime class

    most_recent_folder = sorted(matching_folders, key=folder_datetime, reverse=True)[0]
    print(f"Using most recent output folder based on name: {most_recent_folder.name}")
    return most_recent_folder

# =====================================================================================

# Get the path of the folder that you want to use
if sdtc:
    selected_output_subfolder = get_datetimestamped_output_folder_SDTC(base_dir      = output_base_dir, 
                                                                       datetime_str  = selected_module_1_datetime,
                                                                       module_number = 1)

else:
    selected_output_subfolder = get_datetimestamped_output_folder_NSDTC(base_dir      = output_base_dir, 
                                                                        datetime_str  = selected_module_1_datetime,
                                                                        module_number = 1)


print(f"I'm going to use Module 1 output data stored in:\n{selected_output_subfolder}\n")

# In the selected output folder there must be a folder called "Module_1_pickle_files"
pickle_dir_path = os.path.join(selected_output_subfolder, "Module_1_pickle_files")

# Provide the names of the pickle files to load
FromTo_pickle               = "FromTo.pkl"
LoggedTotalOutflows_pickle  = "LoggedTotalOutflows.pkl"
TransferCoefficients_pickle = "TransferCoefficients.pkl"

# Create full paths to the pickle files that must be loaded
FromTo_pickle_path               = os.path.join(pickle_dir_path, FromTo_pickle) 
LoggedTotalOutflows_pickle_path  = os.path.join(pickle_dir_path, LoggedTotalOutflows_pickle) 
TransferCoefficients_pickle_path = os.path.join(pickle_dir_path, TransferCoefficients_pickle) 

# =============================================================================
def load_pickle_file(pickle_path):
    """
    Loads and returns a Python object from a pickle file.

    Parameters
    ----------
    pickle_path : str or Path
        Full path to the pickle file to load.

    Returns
    -------
    object
        The unpickled Python object.
    """
    if not pickle_path:
        raise ValueError("A valid pickle file path must be provided.")
    if not os.path.isfile(pickle_path):
        raise FileNotFoundError(f"Pickle file not found at: {pickle_path}")

    with open(pickle_path, "rb") as f:
        obj = pickle.load(f)

    print(f"Successfully loaded pickle file: {os.path.basename(pickle_path)}")
    return obj
# =============================================================================

df_from_to                 = load_pickle_file(FromTo_pickle_path)
dict_total_mass_outflows   = load_pickle_file(LoggedTotalOutflows_pickle_path)
dict_Transfer_Coefficients = load_pickle_file(TransferCoefficients_pickle_path)


# Read the requested source-target combinations
df_requested_source_target_combos = pd.read_excel('Requested_source_target_combinations_for_module_2.xlsx')

# Resolve requested source and target names to the exact names stored in the
# MFA network before route lookup and mass-contribution calculation.
network_compartment_names = set(
    df_from_to["From"].dropna()
).union(
    set(df_from_to["To"].dropna())
)

canonical_compartment_map = create_canonical_compartment_map(
    network_compartment_names
)

for column_name in [
    "Source compartment",
    "Target compartment",
]:

    if column_name not in df_requested_source_target_combos.columns:
        raise KeyError(
            "The requested source-target workbook is missing column "
            f"{column_name!r}."
        )

    original_names = (
        df_requested_source_target_combos[column_name].copy()
    )

    df_requested_source_target_combos[column_name] = (
        original_names.apply(
            lambda name: resolve_compartment_name(
                requested_name=name,
                canonical_compartment_map=canonical_compartment_map,
            )
        )
    )

    name_changes = sorted(set(zip(
        original_names,
        df_requested_source_target_combos[column_name],
    )))

    for original_name, resolved_name in name_changes:

        if original_name != resolved_name:
            print(
                f"Matched requested {column_name.lower()} "
                f"{original_name!r} to MFA-network name "
                f"{resolved_name!r}."
            )


# =============================================================================
# Function to load routes from pickle file
def load_routes_from_pickle(filename):

    try:
        with open(filename, 'rb') as f:
            dict_Routes = pickle.load(f)
        print(f"Routes loaded from {filename}.")
        return dict_Routes
    
    except FileNotFoundError:
        print(f"No existing routes file found at {filename}. So will have to compute the routes.")
        return {}
# =============================================================================

# Get the path to the 'Computed_routes_for_source_target_combinations.pkl' file
scripts_main_dir        = project_folder
routes_pickle_file_name = "Computed_routes_for_source_target_combinations.pkl"
routes_pickle_path      = os.path.join(scripts_main_dir, routes_pickle_file_name)

# Load precomputed routes if they exist
dict_Routes_original = load_routes_from_pickle(routes_pickle_path)
dict_Routes_updated  = dict_Routes_original


#------------------------------------------------------
# Function to find all routes between two compartments
#------------------------------------------------------
def find_routes(df_from_to, source, target, visited=None):
    
    """
    Recursively finds all unique routes from source compartment to target compartment.
    """
    if visited is None:
        visited = set()

    # Base case: if source is the target, return the route
    if source == target:
        return [[target]]

    visited.add(source)
    routes = []

    # Find all outflows from the current source
    outflows = df_from_to[df_from_to['From'] == source]

    for _, row in outflows.iterrows():
        next_compartment = row['To']
        if next_compartment not in visited:
            sub_routes = find_routes(df_from_to, next_compartment, target, visited.copy())
            for sub_route in sub_routes:
                routes.append([source] + sub_route)

    return routes


#----------------------------------------------
# Function to save all routes to a pickle file
#----------------------------------------------
def save_routes_to_pickle(dict_Routes, filename):
    try:
        if not os.path.exists(os.path.dirname(filename)):  # Check if directory exists
            os.makedirs(os.path.dirname(filename))
        with open(filename, 'wb') as f:
            pickle.dump(dict_Routes, f)
        print(f"Routes saved to {filename}.")
    except PermissionError:
        print(f"Permission denied: Cannot write to {filename}. Please check file permissions.")
    except Exception as e:
        print(f"An error occurred: {e}")

  
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# COMPUTATION

# Initialize the main dictionary
dict_mass_contributions_in_targets_module_2 = {}
 
# Iterate through each source-target pair
for _, row in df_requested_source_target_combos.iterrows():
    
    source = row['Source compartment']
    target = row['Target compartment']
    key_1  = (source, target)
    
    print(" ")
    
    print("######################################################################################################")
    print(f"For the source '{source}' to the target '{target}':")
    
    # **********************************************************************************************************
    # Ensure there is a dictionary for this target compartment
    if target not in dict_mass_contributions_in_targets_module_2:
        
        dict_mass_contributions_in_targets_module_2[target] = {}
    # **********************************************************************************************************
    
    # ******** Find all unique routes **************************************************************************
    if key_1 in dict_Routes_updated:
        #print("This source-target combination is one of the standard combinations or has been computed before.")
        #print("I will load the unique routes from the 'dict_Routes' dictionary.")
        routes = dict_Routes_updated[key_1]
        
    else:
        #print("This source-target combination has not been computed yet.")
        #print("I will compute the unique routes now...")
        # Compute all unique routes
        routes = find_routes(df_from_to, source, target)
        #print("Found all routes!")
        dict_Routes_updated[key_1] = routes
        #print("Added these newly computed routes to the 'dict_Routes_updated' dictionary.")
        save_routes_to_pickle(dict_Routes_updated, routes_pickle_path)
        #print("Updated the pickle file. It now also includes all unique routes from", source, "to", target)
    # **********************************************************************************************************
    
    if not routes:
        print(f"No routes found from {source} to {target}.")
    
        # Create a zero array with the Monte Carlo runs as number of rows and the years as number of columns
        zero_array = np.zeros((RUNS, len(all_modelled_years)))
    
        # Ensure the outer key (target) exists
        if target not in dict_mass_contributions_in_targets_module_2:
            dict_mass_contributions_in_targets_module_2[target] = {}
    
        # Store the zero array under the [target][source] key
        dict_mass_contributions_in_targets_module_2[target][source] = zero_array
        
        # Skip the rest of the loop for this source-target combination
        continue
    
    # **********************************************************************************************************
    for route in routes:
        
        print(" ")
        print("~~~~~~")
        print("route:", route)
        print("~~~~~~")
        print(" ")
        
        # Generate compartment keys for each arrow in the route
        flow_keys = [f"{route[i]}, {route[i+1]}" for i in range(len(route) - 1)]
        #print("flow_keys:            ", flow_keys)
        
        # The key that describes the first arrow in the route
        fkey0 = flow_keys[0]
        #print("fkey0:                ", fkey0)
        
        # Get the transfer coefficients array (columns are modelled years and rows are Monte Carlo runs)
        # of the first arrow in the route
        fkey0_tuple = tuple(map(str.strip, fkey0.split(',')))
        #print("fkey0_tuple:          ", fkey0_tuple)
        df_TC       = dict_Transfer_Coefficients.get(fkey0_tuple)
        
        # Convert the DataFrame to a numpy array (matrix)    
        TC_matrix = np.array(df_TC)                                          

        # The keys that describe the remaining arrows in the route
        remaining_flow_keys = flow_keys[1:]
        #print("remaining_flow_keys:  ", remaining_flow_keys)
        
        # Get the final transfer coeffients array by multipling the TC arrays of all arrows in the route
        for fkey in remaining_flow_keys:
            fkey_tuple     = tuple(map(str.strip, fkey.split(',')))
            df_next_TC     = dict_Transfer_Coefficients.get(fkey_tuple)
            
            # Convert the DataFrame to a numpy array (matrix)
            next_TC_matrix = np.array(df_next_TC)                              
            
            # Element-wise multiplication
            TC_matrix = np.multiply(TC_matrix, next_TC_matrix)

        # Get the total mass that flows out of the first compartment in the route (i.e., out of the "source")
        total_mass_outflow_from_source_matrix = dict_total_mass_outflows.get(source)
        
        # Get the mass that flows from the source to the target via this route by multipling
        # the total mass that flows out of the source with the final TC matrix
        mass_contribution_matrix = np.multiply(total_mass_outflow_from_source_matrix, TC_matrix) 
        
        # Store the result in the dictionary
        if source not in dict_mass_contributions_in_targets_module_2[target]:
            #print(f"The source is not yet in dict_mass_contributions_in_targets_module_2[{target}]. Adding it now.")
            dict_mass_contributions_in_targets_module_2[target][source] = np.zeros_like(mass_contribution_matrix)
        
        # Aggregate the contribution from this route
        dict_mass_contributions_in_targets_module_2[target][source] += mass_contribution_matrix
        
        
    # **********************************************************************************************************

# The mass contributions in dict_mass_contributions are numpy arrays. Convert them to DataFrames
for target in dict_mass_contributions_in_targets_module_2:
    for source in dict_mass_contributions_in_targets_module_2[target]:
        array                                                       = dict_mass_contributions_in_targets_module_2[target][source]
        df                                                          = pd.DataFrame(array, index = MC_rows, columns = all_modelled_years)
        dict_mass_contributions_in_targets_module_2[target][source] = df
 
print(" ")    

#%%


print(" ")
print("Mass contribution computations finished!")
print(" ")


#############################################################################################################################
# Save 
#############################################################################################################################

# Get the path of the folder where the output from Module 2 must be stored
if sdtc:
    outputfolder_module_2 = get_datetimestamped_output_folder_SDTC(base_dir      = output_base_dir, 
                                                                   datetime_str  = selected_module_1_datetime,
                                                                   module_number = 2)
else:
    outputfolder_module_2 = get_datetimestamped_output_folder_NSDTC(base_dir      = output_base_dir, 
                                                                    datetime_str  = selected_module_1_datetime,
                                                                    module_number = 2)

# Create a folder name
pickle_files_folder_name = "Module_2_pickle_files"

# Provide name for the pickle file
pickle_name = "MassContributionsInTargets_Module_2.pkl"

# Create the folder path
pickle_files_folder_path = os.path.join(outputfolder_module_2, pickle_files_folder_name)

# Ensure the folder exists
os.makedirs(pickle_files_folder_path, exist_ok=True)


# =====================================================================================
# Save the dictionary dict_mass_contributions_in_targets_module_2 in a pickle file
# =====================================================================================

# Full path to the pickle file
pickle_file_fullpath = os.path.join(pickle_files_folder_path, pickle_name)

with open(pickle_file_fullpath, "wb") as f:
    pickle.dump(dict_mass_contributions_in_targets_module_2, f)

# =====================================================================================
# Save the dictionary dict_mass_contributions_in_targets_module_2 in a SQLite database
# =====================================================================================

# Full path to the databse file file
sqlite_db_path = os.path.join(outputfolder_module_2, "Mass_Contr_M2.db")

# Create connection
conn   = sqlite3.connect(sqlite_db_path)
cursor = conn.cursor()

# ----------------------------------------------------------------------------------
# Speed optimizations for large inserts
# ----------------------------------------------------------------------------------
cursor.execute("PRAGMA journal_mode = WAL;")
cursor.execute("PRAGMA synchronous = NORMAL;")

# ----------------------------------------------------------------------------------
# Create table
# ----------------------------------------------------------------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS mass_contributions (
    environment TEXT,
    source TEXT,
    run INTEGER,
    year INTEGER,
    mass REAL
)
""")

# Index for faster filtering
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_environment_source
ON mass_contributions (environment, source)
""")

conn.commit()

# ----------------------------------------------------------------------------------
# Batched insert setup
# ----------------------------------------------------------------------------------
print("Writing to SQLite database (batched)...")

batch_size     = 50000
rows_to_insert = []

# ----------------------------------------------------------------------------------
# MAIN LOOP THAT CREATES THE SQLITE DATABASE
# ----------------------------------------------------------------------------------
for environment in dict_mass_contributions_in_targets_module_2:

    for source in dict_mass_contributions_in_targets_module_2[environment]:

        df = dict_mass_contributions_in_targets_module_2[environment][source]

        values = df.values
        years  = df.columns

        # iterate over Monte Carlo runs (rows)
        for run_idx in range(values.shape[0]):

            # iterate over years (columns)
            for col_idx, year in enumerate(years):

                rows_to_insert.append((
                    environment,
                    source,
                    run_idx,
                    int(year),
                    float(values[run_idx, col_idx])
                ))

                # Flush batch when full
                if len(rows_to_insert) >= batch_size:
                    cursor.executemany("""
                        INSERT INTO mass_contributions (environment, source, run, year, mass)
                        VALUES (?, ?, ?, ?, ?)
                    """, rows_to_insert)
                    conn.commit()
                    rows_to_insert = []

# ----------------------------------------------------------------------------------
# Insert remaining rows
# ----------------------------------------------------------------------------------
if rows_to_insert:
    cursor.executemany("""
        INSERT INTO mass_contributions (environment, source, run, year, mass)
        VALUES (?, ?, ?, ?, ?)
    """, rows_to_insert)
    conn.commit()

# ----------------------------------------------------------------------------------
# Close DB
# ----------------------------------------------------------------------------------
conn.close()

print(f"SQLite database saved at: {sqlite_db_path}")

#%%




