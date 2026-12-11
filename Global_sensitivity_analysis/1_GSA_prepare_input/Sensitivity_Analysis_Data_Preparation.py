###############################################################################
###############################################################################
# DATA PREPARATION FOR SENSITIVITY ANALYSIS
###############################################################################
###############################################################################

import ast
import sys
import pickle
import numpy as np
import pandas as pd
from pathlib import Path

# Folder in which this script is located
SA_folder = Path(__file__).resolve().parent

# Parent folder containing the configuration files and Module 1 output folders
project_folder = SA_folder.parent.parent

# Add the parent folder to the Python import path
sys.path.insert(0, str(project_folder))

print(f"Sensitivity analysis folder:\n{SA_folder}\n")
print(f"Project/output base folder:\n{project_folder}\n")

# Module 1 output folders are located in the parent folder
output_base_dir = project_folder

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Input

# The input file contains the transfer coefficients (TCs) and external inputs
# (EIs) that were used in the (D)PMFA calculations in a set of Monte Carlo
# runs for a specific year

# File name:
# Input_SA_External_mass_input_and_TCs_used_for_year_{...}_and_{...}_MCs.csv
#
# Format:
#
# | Monte Carlo run | EI1 | EI2 | EI3 | ... | TC1 | TC2 | TC3 | TC4 | ... |
# |-----------------|-----|-----|-----|-----|-----|-----|-----|-----|-----|
# | 1               | ... | ... | ... | ... | ... | ... | ... | ... | ... |
# | 2               | ... | ... | ... | ... | ... | ... | ... | ... | ... |
# | ...             | ... | ... | ... | ... | ... | ... | ... | ... | ... |
# | RUNS            | ... | ... | ... | ... | ... | ... | ... | ... | ... |
#
# To avoid long column names TCs are numbered (TC1, TC2, etc.). In the file
# "Transfer_Coefficient_lookup.xlsx" you can find the compartment names of the "from" and "to"
# compartment that is connected with that TC


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Settings for sensitivity analysis (SA)
#
# Year to use for SA
SA_year = 1952

# Monte Carlo runs to use for SA
#
# Options:
#   "all"      -> use all available Monte Carlo runs
#   (1, 500)   -> use Monte Carlo runs 1 up to and including 500
#   (101, 200) -> use Monte Carlo runs 101 up to and including 200
SA_MCs = "all"

# Example:
# SA_MCs = (1, 500) 

# Provide the datetimestamp of the model run to load. The matching metadata
# file must be named Metadata_Run_{datetimestamp}.xlsx and must be stored in
# the current working directory.
#
# Example: user_defined_datetime = "2025-09-16--23-00"
# IMPORTANT: replace the value below with the timestamp of the new Module 1
# and Module 2 run that created TransferCoefficients.pkl containing TC_used.
user_defined_datetime = "2026-10-30--10-20"

# Environmental compartments for which the total emitted mass should be
# included in the sensitivity-analysis output file.
SA_output_compartments = [
    "Outdoor_air",
    "Indoor_air",
    "Surface_water",
    "Industrial_soil",
    "Agricultural_soil",
    "Seawater",
    "Residential_soil",
    "Roadside_soil",
    "Sub_surface_soil",
    "Natural_soil",
]

# Environmental compartments for which source-specific mass contributions
# should be exported.
SA_mass_contribution_compartments = [
    "Outdoor_air",
    "Indoor_air",
    "Surface_water",
    "Industrial_soil",
    "Agricultural_soil",
    "Seawater",
    "Residential_soil",
    "Roadside_soil",
    "Sub_surface_soil",
    "Natural_soil",
]

# =============================================================================
# Load the configuration used for the selected model run
# =============================================================================

def load_config_metadata(metadata_file):
    """Load the original model settings from a metadata Excel file."""

    metadata_file = Path(metadata_file)

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Could not find the metadata file for the selected run:\n"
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
            f"The metadata file is missing these required columns: "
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
                        f"Setting '{setting_name}' has invalid Boolean "
                        f"value {setting_value!r}."
                    )
                converted_value = normalized_value == "true"

        elif data_type in {
            "int", "int8", "int16", "int32", "int64",
            "uint8", "uint16", "uint32", "uint64",
        }:
            converted_value = int(setting_value)

        elif data_type in {"float", "float16", "float32", "float64"}:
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
            converted_value = [
                ast.literal_eval(value)
                for value in text_values
            ]

            if data_type == "tuple":
                converted_value = tuple(converted_value)
            elif data_type == "set":
                converted_value = set(converted_value)

        else:
            converted_value = setting_value

        run_settings[setting_name] = converted_value

    return run_settings


def normalize_name(name):
    """
    Normalize a compartment name for safe comparison.

    Capitalization, underscores, spaces, and surrounding whitespace are
    ignored. For example, 'Subsurface_soil' and 'Sub_surface_soil' match.
    """

    return (
        str(name)
        .strip()
        .lower()
        .replace("_", "")
        .replace(" ", "")
    )


def resolve_dictionary_key(
    requested_key,
    dictionary,
    dictionary_description,
):
    """
    Return the actual dictionary key matching the requested name.

    Exact matches are preferred. Otherwise, normalized names are compared.
    Ambiguous normalized matches raise an error rather than being merged.
    """

    if requested_key in dictionary:
        return requested_key

    normalized_requested_key = normalize_name(requested_key)

    matching_keys = [
        existing_key
        for existing_key in dictionary.keys()
        if normalize_name(existing_key) == normalized_requested_key
    ]

    if not matching_keys:
        raise KeyError(
            f"{requested_key!r} was not found in "
            f"{dictionary_description}.\n"
            "Available keys are:\n"
            + "\n".join(
                f"  - {key!r}"
                for key in sorted(dictionary.keys())
            )
        )

    if len(matching_keys) > 1:
        raise KeyError(
            f"{requested_key!r} matches multiple keys in "
            f"{dictionary_description}: {matching_keys}. "
            "The match is ambiguous."
        )

    actual_key = matching_keys[0]

    print(
        f"Matched requested compartment {requested_key!r} to "
        f"{dictionary_description} key {actual_key!r}."
    )

    return actual_key


if not user_defined_datetime:
    raise ValueError(
        "user_defined_datetime must contain the timestamp of the model run "
        "to analyse. The sensitivity analysis deliberately does not use the "
        "current configuration file or automatically select a run."
    )

metadata_file = (
    project_folder
    / f"Metadata_Run_{user_defined_datetime}.xlsx"
)

run_config = load_config_metadata(metadata_file)

required_run_settings = {
    "size_dep_TCs",
    "startyear",
    "endyear",
    "RUNS",
}
missing_run_settings = required_run_settings - set(run_config)

if missing_run_settings:
    raise KeyError(
        f"The metadata file is missing these settings: "
        f"{sorted(missing_run_settings)}"
    )

sdtc = run_config["size_dep_TCs"]
first_model_year = run_config["startyear"]

print(
    "Original model settings loaded from:\n"
    f"{metadata_file}\n"
)


# =============================================================================
# Locate the Module 1 output folder
# =============================================================================

tc_type = "SDTC" if sdtc else "NSDTC"

selected_output_subfolder = (
    Path(output_base_dir)
    / (
        f"My_output_files_Module_1_{tc_type}__"
        f"{user_defined_datetime}"
    )
)

if not selected_output_subfolder.is_dir():
    raise FileNotFoundError(
        f"Could not find the Module 1 output folder corresponding to "
        f"the metadata file:\n{selected_output_subfolder}"
    )

print(f"I'm going to load Module 1 output data stored in:\n{selected_output_subfolder}\n")


# =============================================================================
# Load the transfer coefficients used by the DPMFA simulator
# =============================================================================

pickle_dir_path = Path(selected_output_subfolder) / "Module_1_pickle_files"

transfer_coefficients_file = (
    pickle_dir_path
    / "TransferCoefficients.pkl"
)

if not transfer_coefficients_file.exists():
    raise FileNotFoundError(
        "Could not find the transfer-coefficient output file:\n"
        f"{transfer_coefficients_file}"
    )

with open(transfer_coefficients_file, "rb") as f:
    dict_Transfer_Coefficients = pickle.load(f)

if not isinstance(dict_Transfer_Coefficients, dict):
    raise TypeError(
        "TransferCoefficients.pkl was expected to contain a dictionary, "
        f"but contains a {type(dict_Transfer_Coefficients).__name__}."
    )

if not dict_Transfer_Coefficients:
    raise ValueError(
        "The transfer-coefficient dictionary is empty."
    )


def validate_tc_dataframes(transfer_coefficient_dictionary):
    """Validate the structure, axes, and values of every TC DataFrame."""

    reference_index = None
    reference_columns = None

    for flow, tc_dataframe in transfer_coefficient_dictionary.items():

        if not isinstance(tc_dataframe, pd.DataFrame):
            raise TypeError(
                f"The TC data for flow {flow} must be a pandas DataFrame, "
                f"but is a {type(tc_dataframe).__name__}."
            )

        if tc_dataframe.empty:
            raise ValueError(
                f"The TC DataFrame for flow {flow} is empty."
            )

        tc_values = tc_dataframe.to_numpy()

        if not np.issubdtype(tc_values.dtype, np.number):
            raise TypeError(
                f"The TC DataFrame for flow {flow} is not numeric."
            )

        if not np.isfinite(tc_values).all():
            raise ValueError(
                f"The TC DataFrame for flow {flow} contains missing or "
                "non-finite values."
            )

        if reference_index is None:
            reference_index = tc_dataframe.index
            reference_columns = tc_dataframe.columns
            continue

        if not tc_dataframe.index.equals(reference_index):
            raise ValueError(
                f"The TC DataFrame for flow {flow} does not have the same "
                "Monte Carlo row labels as the other TC DataFrames."
            )

        if not tc_dataframe.columns.equals(reference_columns):
            raise ValueError(
                f"The TC DataFrame for flow {flow} does not have the same "
                "year columns as the other TC DataFrames."
            )


validate_tc_dataframes(dict_Transfer_Coefficients)

print(
    "Loaded and validated the TCs used by the DPMFA simulator:\n"
    f"  - {transfer_coefficients_file}\n"
)


# =============================================================================
# Extract the Monte Carlo runs for the sensitivity analysis
# =============================================================================

# Use the first transfer-coefficient DataFrame to determine which Monte Carlo
# runs are available
first_tc_dataframe = next(
    iter(dict_Transfer_Coefficients.values())
)

available_mc_runs = len(first_tc_dataframe.index)


if SA_MCs == "all":

    selected_mc_runs = list(range(1, available_mc_runs + 1))

elif (
    isinstance(SA_MCs, tuple)
    and len(SA_MCs) == 2
    and all(isinstance(value, int) for value in SA_MCs)
):

    first_mc_run, last_mc_run = SA_MCs

    if first_mc_run < 1:
        raise ValueError(
            f"The first Monte Carlo run must be at least 1, "
            f"but {first_mc_run} was provided."
        )

    if last_mc_run > available_mc_runs:
        raise ValueError(
            f"The requested final Monte Carlo run is {last_mc_run}, but only "
            f"{available_mc_runs} Monte Carlo runs are available."
        )

    if first_mc_run > last_mc_run:
        raise ValueError(
            f"The first Monte Carlo run ({first_mc_run}) cannot be larger than "
            f"the final Monte Carlo run ({last_mc_run})."
        )

    # The final Monte Carlo run is included
    selected_mc_runs = list(range(first_mc_run, last_mc_run + 1))

else:
    raise ValueError(
        "SA_MCs must be either 'all' or a tuple containing the first and last "
        "Monte Carlo run, for example SA_MCs = (1, 500)."
    )


# =============================================================================
# Create the transfer-coefficient lookup using FromTo.pkl
# =============================================================================

# FromTo.pkl is authoritative for the model flows.
from_to_file = pickle_dir_path / "FromTo.pkl"

if not from_to_file.exists():
    raise FileNotFoundError(
        f"Could not find the FromTo pickle file:\n"
        f"{from_to_file}"
    )

with open(from_to_file, "rb") as file:
    from_to_data = pickle.load(file)


# -----------------------------------------------------------------------------
# Extract ordered (from_compartment, to_compartment) flow tuples from FromTo
# -----------------------------------------------------------------------------

def extract_from_to_flows(from_to_object):
    """
    Extract ordered (from_compartment, to_compartment) tuples from FromTo.pkl.

    Supported structures:
      - dictionary with flow tuples as keys
      - dictionary with flow tuples as values
      - list, tuple, or set containing flow tuples
      - pandas DataFrame containing from/to columns
    """

    extracted_flows = []

    if isinstance(from_to_object, dict):

        # Common structure: dictionary keys are flow tuples
        tuple_keys = [
            key
            for key in from_to_object.keys()
            if isinstance(key, tuple) and len(key) == 2
        ]

        if tuple_keys:
            extracted_flows = tuple_keys

        else:
            # Alternative structure: dictionary values are flow tuples
            tuple_values = [
                value
                for value in from_to_object.values()
                if isinstance(value, tuple) and len(value) == 2
            ]

            if tuple_values:
                extracted_flows = tuple_values

    elif isinstance(from_to_object, pd.DataFrame):

        possible_column_pairs = [
            ("From_compartment", "To_compartment"),
            ("From compartment", "To compartment"),
            ("From", "To"),
            ("from", "to"),
        ]

        matching_column_pair = None

        for from_column, to_column in possible_column_pairs:
            if {
                from_column,
                to_column,
            }.issubset(from_to_object.columns):
                matching_column_pair = (
                    from_column,
                    to_column,
                )
                break

        if matching_column_pair is None:
            raise ValueError(
                "FromTo.pkl contains a pandas DataFrame, but no recognized "
                "from/to columns were found.\n"
                f"Available columns: {list(from_to_object.columns)}"
            )

        from_column, to_column = matching_column_pair

        extracted_flows = list(
            from_to_object[
                [from_column, to_column]
            ].itertuples(
                index=False,
                name=None,
            )
        )

    elif isinstance(from_to_object, (list, tuple, set)):

        extracted_flows = [
            flow
            for flow in from_to_object
            if isinstance(flow, tuple) and len(flow) == 2
        ]

    else:
        raise TypeError(
            "FromTo.pkl must contain a dictionary, DataFrame, list, tuple, "
            f"or set, but contains a {type(from_to_object).__name__}."
        )

    if not extracted_flows:
        raise ValueError(
            "No valid (from_compartment, to_compartment) flow tuples could "
            "be extracted from FromTo.pkl."
        )

    # Convert compartment names to strings while preserving their exact spelling
    # apart from accidental leading or trailing whitespace.
    cleaned_flows = [
        (
            str(from_compartment).strip(),
            str(to_compartment).strip(),
        )
        for from_compartment, to_compartment in extracted_flows
    ]

    # Remove duplicate flows while preserving the original FromTo order.
    unique_flows = list(dict.fromkeys(cleaned_flows))

    return unique_flows


all_from_to_flows = extract_from_to_flows(from_to_data)


# -----------------------------------------------------------------------------
# Select the FromTo flows that have transfer coefficients
# -----------------------------------------------------------------------------

transfer_coefficient_flows = []

for flow in all_from_to_flows:

    if flow in dict_Transfer_Coefficients:
        transfer_coefficient_flows.append(flow)


if not transfer_coefficient_flows:
    raise ValueError(
        "None of the flows in FromTo.pkl were found in "
        "TransferCoefficients.pkl."
    )


# Every logged TC flow must also occur in FromTo.pkl.
flows_missing_from_fromto = sorted(
    set(dict_Transfer_Coefficients) - set(all_from_to_flows)
)

if flows_missing_from_fromto:
    formatted_missing_flows = "\n".join(
        f"  - {from_compartment} -> {to_compartment}"
        for from_compartment, to_compartment
        in flows_missing_from_fromto
    )

    raise ValueError(
        "TransferCoefficients.pkl contains transfer-coefficient flows "
        "that are not present in FromTo.pkl.\n\n"
        "FromTo.pkl is the authoritative source for model flows, so this "
        "inconsistency must be corrected before continuing.\n\n"
        "Flows missing from FromTo.pkl:\n"
        f"{formatted_missing_flows}"
    )


# -----------------------------------------------------------------------------
# Load the manually maintained flow information
# -----------------------------------------------------------------------------

flow_information_filename = (
    SA_folder / "TC_flows_types_descriptions.xlsx"
)

if not flow_information_filename.exists():
    raise FileNotFoundError(
        "Could not find the manually maintained transfer-coefficient flow "
        "information file:\n"
        f"{flow_information_filename}"
    )

df_flow_information = pd.read_excel(
    flow_information_filename
)

required_flow_information_columns = [
    "From_compartment",
    "To_compartment",
    "From compartment",
    "To compartment",
    "TC type",
    "Description",
]

missing_flow_information_columns = (
    set(required_flow_information_columns)
    - set(df_flow_information.columns)
)

if missing_flow_information_columns:
    raise ValueError(
        f"{flow_information_filename.name} is missing the following "
        "required columns:\n"
        + "\n".join(
            f"  - {column}"
            for column in sorted(
                missing_flow_information_columns
            )
        )
    )


# Retain only the required columns.
df_flow_information = df_flow_information[
    required_flow_information_columns
].copy()


# Rows without both code names cannot be matched to FromTo flows.
df_flow_information = df_flow_information.dropna(
    subset=[
        "From_compartment",
        "To_compartment",
    ]
).copy()


# The code-name matching is exact after removing accidental surrounding spaces.
df_flow_information["From_compartment"] = (
    df_flow_information["From_compartment"]
    .astype(str)
    .str.strip()
)

df_flow_information["To_compartment"] = (
    df_flow_information["To_compartment"]
    .astype(str)
    .str.strip()
)


# -----------------------------------------------------------------------------
# Check that each code-name combination occurs only once
# -----------------------------------------------------------------------------

duplicate_flow_mask = df_flow_information.duplicated(
    subset=[
        "From_compartment",
        "To_compartment",
    ],
    keep=False,
)

if duplicate_flow_mask.any():

    duplicated_flows = (
        df_flow_information.loc[
            duplicate_flow_mask,
            [
                "From_compartment",
                "To_compartment",
            ],
        ]
        .drop_duplicates()
    )

    formatted_duplicated_flows = "\n".join(
        f"  - {row.From_compartment} -> {row.To_compartment}"
        for row in duplicated_flows.itertuples(index=False)
    )

    raise ValueError(
        f"{flow_information_filename.name} contains duplicate rows for "
        "the following flow combinations:\n"
        f"{formatted_duplicated_flows}\n\n"
        "Each From_compartment and To_compartment combination must occur "
        "exactly once."
    )


# Use the two code-name columns as the lookup index.
df_flow_information_indexed = (
    df_flow_information.set_index(
        [
            "From_compartment",
            "To_compartment",
        ]
    )
)


# -----------------------------------------------------------------------------
# Match every transfer-coefficient flow to its manually supplied information
# -----------------------------------------------------------------------------

lookup_rows = []
missing_flow_information = []

for from_compartment, to_compartment in transfer_coefficient_flows:

    flow = (
        from_compartment,
        to_compartment,
    )

    if flow not in df_flow_information_indexed.index:

        missing_flow_information.append(flow)
        continue

    matched_information = df_flow_information_indexed.loc[flow]

    lookup_rows.append({
        "From_compartment": from_compartment,
        "To_compartment": to_compartment,
        "From compartment": matched_information["From compartment"],
        "To compartment": matched_information["To compartment"],
        "TC type": matched_information["TC type"],
        "Description": matched_information["Description"],
    })


if missing_flow_information:

    formatted_missing_flows = "\n".join(
        f"  - {from_compartment} -> {to_compartment}"
        for from_compartment, to_compartment
        in missing_flow_information
    )

    raise ValueError(
        "One or more transfer-coefficient flows taken from FromTo.pkl could "
        f"not be found in {flow_information_filename.name}.\n\n"
        "Please add each missing flow to "
        f"{flow_information_filename.name}, including its:\n"
        "  - From compartment\n"
        "  - To compartment\n"
        "  - TC type\n"
        "  - Description\n\n"
        "Missing flows:\n"
        f"{formatted_missing_flows}"
    )


# -----------------------------------------------------------------------------
# Create the TC codes and the mapping used by the sensitivity-analysis table
# -----------------------------------------------------------------------------

# TC numbering follows the authoritative order of the flows in FromTo.pkl.
# The same ordered list is used for both the Excel lookup and tc_mapping, so a
# TC code can never be paired with a different flow because of row ordering.
transfer_coefficient_codes = [
    f"TC{tc_number}"
    for tc_number in range(
        1,
        len(transfer_coefficient_flows) + 1,
    )
]

tc_mapping = dict(zip(
    transfer_coefficient_codes,
    transfer_coefficient_flows,
))


# -----------------------------------------------------------------------------
# Create the lookup Excel file, including the TC code used in the input CSV
# -----------------------------------------------------------------------------

df_TC_lookup = pd.DataFrame(
    lookup_rows,
    columns=required_flow_information_columns,
)

df_TC_lookup.insert(
    0,
    "Transfer coefficient code",
    transfer_coefficient_codes,
)

# Final one-to-one verification before writing the lookup to Excel.
lookup_flows_in_saved_order = list(zip(
    df_TC_lookup["From_compartment"],
    df_TC_lookup["To_compartment"],
))

if lookup_flows_in_saved_order != transfer_coefficient_flows:
    raise RuntimeError(
        "The TC lookup row order no longer matches the authoritative "
        "FromTo flow order. The lookup was not saved."
    )

if list(tc_mapping) != transfer_coefficient_codes:
    raise RuntimeError(
        "The TC codes in tc_mapping do not match the TC codes prepared for "
        "the Excel lookup. The lookup was not saved."
    )

TC_lookup_filename = (
    SA_folder / "Transfer_Coefficient_lookup.xlsx"
)

df_TC_lookup.to_excel(
    TC_lookup_filename,
    index=False,
)


print(
    "Created transfer-coefficient lookup table:\n"
    f"{TC_lookup_filename}\n"
)

print(
    f"The lookup contains {len(df_TC_lookup)} "
    "transfer-coefficient flows.\n"
)


# =============================================================================
# Load the manually created external-input lookup table
# =============================================================================

EI_lookup_filename = SA_folder / "External_Input_lookup.xlsx"

if not EI_lookup_filename.exists():
    raise FileNotFoundError(
        f"Could not find the external-input lookup table:\n"
        f"{EI_lookup_filename}"
    )

df_EI_lookup = pd.read_excel(EI_lookup_filename)

required_lookup_columns = {
    "External input code",
    "Compartment",
}

missing_lookup_columns = (
    required_lookup_columns - set(df_EI_lookup.columns)
)

if missing_lookup_columns:
    raise ValueError(
        "The external-input lookup table is missing the following "
        f"columns: {sorted(missing_lookup_columns)}"
    )

# Remove rows for which the external input code or compartment is missing
df_EI_lookup = df_EI_lookup.dropna(
    subset=["External input code", "Compartment"]
).copy()

# Convert entries to strings and remove accidental spaces
df_EI_lookup["External input code"] = (
    df_EI_lookup["External input code"]
    .astype(str)
    .str.strip()
)

df_EI_lookup["Compartment"] = (
    df_EI_lookup["Compartment"]
    .astype(str)
    .str.strip()
)

# Check that each external input code occurs only once
if df_EI_lookup["External input code"].duplicated().any():

    duplicated_codes = (
        df_EI_lookup.loc[
            df_EI_lookup["External input code"].duplicated(keep=False),
            "External input code",
        ]
        .unique()
        .tolist()
    )

    raise ValueError(
        "The following external-input codes occur more than once in "
        f"{EI_lookup_filename.name}: {duplicated_codes}"
    )

# =============================================================================
# Load the external-input dictionary
# =============================================================================

logged_total_inflows_file = pickle_dir_path / "LoggedTotalInflows.pkl"

if not logged_total_inflows_file.exists():
    raise FileNotFoundError(
        f"Could not find:\n{logged_total_inflows_file}"
    )

with open(logged_total_inflows_file, "rb") as f:
    dict_Logged_Total_Inflows = pickle.load(f)

if not isinstance(dict_Logged_Total_Inflows, dict):
    raise TypeError(
        "LoggedTotalInflows.pkl was expected to contain a dictionary, "
        f"but contains a {type(dict_Logged_Total_Inflows).__name__}."
    )

if not dict_Logged_Total_Inflows:
    raise ValueError("The LoggedTotalInflows dictionary is empty.")


# =============================================================================
# Determine the column position corresponding to the selected SA year
# =============================================================================

# These columns contain the actual model years, for example:
# 1950, 1951, ..., 2050
modelled_years_from_tc = list(first_tc_dataframe.columns)

# Convert year labels to integers where possible
try:
    modelled_years_from_tc = [
        int(year) for year in modelled_years_from_tc
    ]
except (TypeError, ValueError) as error:
    raise ValueError(
        "The year columns in the transfer-coefficient DataFrame could not "
        "be converted to integer years."
    ) from error

if SA_year not in modelled_years_from_tc:
    raise ValueError(
        f"SA_year {SA_year} is not available. Available years range from "
        f"{modelled_years_from_tc[0]} to "
        f"{modelled_years_from_tc[-1]}."
    )

# Zero-based column position
sa_year_column_position = modelled_years_from_tc.index(SA_year)


# =============================================================================
# Extract external inputs for the selected year and Monte Carlo runs
# =============================================================================

# Start the table with the selected Monte Carlo run numbers
df_external_inputs_SA = pd.DataFrame({
    "Monte Carlo run": selected_mc_runs
})

for _, lookup_row in df_EI_lookup.iterrows():

    ei_name = lookup_row["External input code"]
    compartment_name = lookup_row["Compartment"]

    logged_inflow_compartment_key = resolve_dictionary_key(
        requested_key=compartment_name,
        dictionary=dict_Logged_Total_Inflows,
        dictionary_description="LoggedTotalInflows.pkl",
    )

    inflow_data = dict_Logged_Total_Inflows[
        logged_inflow_compartment_key
    ]

    # Convert arrays or other two-dimensional objects to a DataFrame
    if not isinstance(inflow_data, pd.DataFrame):
        inflow_data = pd.DataFrame(inflow_data)

    if inflow_data.ndim != 2:
        raise ValueError(
            f"The inflow data for compartment '{compartment_name}' must "
            "be two-dimensional."
        )

    if sa_year_column_position >= inflow_data.shape[1]:
        raise IndexError(
            f"The inflow data for compartment '{compartment_name}' has "
            f"only {inflow_data.shape[1]} year columns, but SA year "
            f"{SA_year} requires column position "
            f"{sa_year_column_position}."
        )

    if max(selected_mc_runs) > inflow_data.shape[0]:
        raise IndexError(
            f"Monte Carlo run {max(selected_mc_runs)} was requested, but "
            f"the inflow data for compartment '{compartment_name}' "
            f"contains only {inflow_data.shape[0]} rows."
        )

    # selected_mc_runs uses human-readable numbering starting at 1.
    # iloc uses zero-based row positions, so subtract 1.
    selected_row_positions = [
        mc_run - 1 for mc_run in selected_mc_runs
    ]

    ei_values = inflow_data.iloc[
        selected_row_positions,
        sa_year_column_position,
    ].to_numpy()

    df_external_inputs_SA[f"{ei_name} (kt)"] = ei_values


# =============================================================================
# Create the sensitivity-analysis input DataFrame
# =============================================================================

expected_mc_runs = pd.Series(
    selected_mc_runs,
    name="Monte Carlo run",
)

actual_mc_runs = (
    df_external_inputs_SA["Monte Carlo run"]
    .reset_index(drop=True)
)

if not actual_mc_runs.equals(expected_mc_runs):
    raise ValueError(
        "The Monte Carlo runs in df_external_inputs_SA do not match "
        "selected_mc_runs."
    )

# Convert the selected Monte Carlo run numbers to the row labels used in the
# transfer-coefficient DataFrames.
selected_mc_row_labels = [
    f"TC (for Monte Carlo run {mc_run})"
    for mc_run in selected_mc_runs
]

def create_sensitivity_input_dataframe(
    external_inputs_dataframe,
    transfer_coefficient_dictionary,
):
    """Combine the external inputs with the TCs used by the simulator."""

    # Start with the Monte Carlo run and EI columns. This ensures that the
    # external-input columns appear before the TC columns in the output file.
    sensitivity_input_dataframe = (
        external_inputs_dataframe.copy().reset_index(drop=True)
    )

    # Collect all TC columns first to avoid DataFrame fragmentation.
    tc_columns = {}

    for tc_name, flow in tc_mapping.items():

        if flow not in transfer_coefficient_dictionary:
            raise KeyError(
                f"Flow {flow} from tc_mapping was not found in the "
                "transfer-coefficient dictionary."
            )

        tc_dataframe = transfer_coefficient_dictionary[flow]

        if not isinstance(tc_dataframe, pd.DataFrame):
            raise TypeError(
                f"The TC data for flow {flow} must be a "
                f"pandas DataFrame, but is a "
                f"{type(tc_dataframe).__name__}."
            )

        # The year columns may be stored as integers or strings.
        if SA_year in tc_dataframe.columns:
            year_column = SA_year

        elif str(SA_year) in tc_dataframe.columns:
            year_column = str(SA_year)

        else:
            raise KeyError(
                f"Year {SA_year} was not found in the "
                f"TC DataFrame for flow {flow}."
            )

        missing_mc_rows = [
            row_label
            for row_label in selected_mc_row_labels
            if row_label not in tc_dataframe.index
        ]

        if missing_mc_rows:
            raise KeyError(
                f"The TC DataFrame for flow {flow} is "
                f"missing {len(missing_mc_rows)} requested Monte Carlo "
                f"rows. First missing rows: {missing_mc_rows[:10]}"
            )

        tc_values = (
            tc_dataframe.loc[
                selected_mc_row_labels,
                year_column,
            ]
            .to_numpy()
        )

        if len(tc_values) != len(sensitivity_input_dataframe):
            raise ValueError(
                f"The number of extracted values for "
                f"{tc_name} does not match the number of selected Monte "
                "Carlo runs."
            )

        if not np.issubdtype(tc_values.dtype, np.number):
            raise TypeError(
                f"The extracted values for {tc_name} "
                "are not numeric."
            )

        if not np.isfinite(tc_values).all():
            raise ValueError(
                f"The extracted values for {tc_name} "
                "contain missing or non-finite values."
            )

        tc_columns[f"{tc_name} (-)"] = tc_values

    tc_values_dataframe = pd.DataFrame(
        tc_columns,
        index=sensitivity_input_dataframe.index,
    )

    sensitivity_input_dataframe = pd.concat(
        [
            sensitivity_input_dataframe,
            tc_values_dataframe,
        ],
        axis=1,
    )

    if sensitivity_input_dataframe.columns.duplicated().any():
        duplicated_columns = (
            sensitivity_input_dataframe.columns[
                sensitivity_input_dataframe.columns.duplicated(
                    keep=False
                )
            ]
            .unique()
            .tolist()
        )

        raise ValueError(
            "The sensitivity-input DataFrame contains "
            f"duplicate column names: {duplicated_columns}"
        )

    if sensitivity_input_dataframe.isna().any().any():
        columns_with_missing_values = (
            sensitivity_input_dataframe.columns[
                sensitivity_input_dataframe.isna().any()
            ]
            .tolist()
        )

        raise ValueError(
            "The sensitivity-input DataFrame contains "
            f"missing values in these columns: "
            f"{columns_with_missing_values}"
        )

    actual_mc_run_column = (
        sensitivity_input_dataframe["Monte Carlo run"]
        .reset_index(drop=True)
    )

    if not actual_mc_run_column.equals(expected_mc_runs):
        raise ValueError(
            "The Monte Carlo run column in the "
            "sensitivity-input DataFrame does not match selected_mc_runs."
        )

    return sensitivity_input_dataframe


df_SA_input = create_sensitivity_input_dataframe(
    external_inputs_dataframe=df_external_inputs_SA,
    transfer_coefficient_dictionary=dict_Transfer_Coefficients,
)


# =============================================================================
# Save the sensitivity-analysis input table
# =============================================================================

if SA_MCs == "all":
    mc_description = "all"
else:
    mc_description = (
        f"{selected_mc_runs[0]}-{selected_mc_runs[-1]}"
    )

SA_input_filename = (
    SA_folder
    / (
        "Input_SA_External_mass_input_and_TCs_used_"
        f"for_year_{SA_year}_and_{mc_description}_MCs.csv"
    )
)

df_SA_input.to_csv(
    SA_input_filename,
    index=False,
)

print(
    "Created the sensitivity-analysis input table using the TCs actually "
    "used by the simulator:\n"
    f"  - {SA_input_filename}\n"
)


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Output

# The output file contains the mass emissions to the ten environmental
# compartments computed by the (D)PMFA in a set of Monte Carlo runs
# for a specific year.

# File name: 
# Output_SA_Total_mass_emissions_for_year_{...}_and_{...}_MCs.csv
#
# Format:
#
# | Monte Carlo run | Total mass emitted to ... (kt) | Total mass emitted to ... (kt) | ... |
# |-----------------|--------------------------------|--------------------------------|-----|
# | 1               | ...                            | ...                            | ... |
# | 2               | ...                            | ...                            | ... |
# | ...             | ...                            | ...                            | ... |
# | RUNS            | ...                            | ...                            | ... |


# =============================================================================
# Create the sensitivity-analysis output DataFrame
# =============================================================================

df_SA_output = pd.DataFrame({
    "Monte Carlo run": selected_mc_runs
})

# Row labels used in the LoggedTotalInflows DataFrames
selected_mass_row_labels = [
    f"Run {mc_run}"
    for mc_run in selected_mc_runs
]

#%%

output_columns = {}

for compartment_name in SA_output_compartments:

    logged_inflow_compartment_key = resolve_dictionary_key(
        requested_key=compartment_name,
        dictionary=dict_Logged_Total_Inflows,
        dictionary_description="LoggedTotalInflows.pkl",
    )

    inflow_array = dict_Logged_Total_Inflows[
        logged_inflow_compartment_key
    ]

    if not isinstance(inflow_array, np.ndarray):
        raise TypeError(
            f"The LoggedTotalInflows data for compartment "
            f"'{compartment_name}' must be a NumPy array, but is a "
            f"{type(inflow_array).__name__}."
        )

    if inflow_array.ndim != 2:
        raise ValueError(
            f"The array for compartment '{compartment_name}' must be "
            f"two-dimensional, but has shape {inflow_array.shape}."
        )

    # Convert model years and MC runs to zero-based array positions using
    # the start year stored in the metadata for this model run.
    year_position = SA_year - first_model_year

    mc_positions = [
        mc_run - 1
        for mc_run in selected_mc_runs
    ]

    if year_position < 0 or year_position >= inflow_array.shape[1]:
        raise IndexError(
            f"Year {SA_year} corresponds to column position "
            f"{year_position}, but the array for '{compartment_name}' "
            f"has only {inflow_array.shape[1]} columns."
        )

    if max(mc_positions) >= inflow_array.shape[0]:
        raise IndexError(
            f"The highest requested Monte Carlo run is "
            f"{max(selected_mc_runs)}, but the array for "
            f"'{compartment_name}' contains only "
            f"{inflow_array.shape[0]} runs."
        )

    mass_values = inflow_array[
        mc_positions,
        year_position,
    ]

    output_column_name = (
        f"Total mass emitted to {compartment_name} (kt)"
    )

    output_columns[output_column_name] = mass_values


# =============================================================================
# Add the mass-emission columns
# =============================================================================

df_mass_outputs = pd.DataFrame(
    output_columns,
    index=df_SA_output.index,
)

df_SA_output = pd.concat(
    [
        df_SA_output,
        df_mass_outputs,
    ],
    axis=1,
)


# =============================================================================
# Validate the sensitivity-analysis output DataFrame
# =============================================================================

if df_SA_output.columns.duplicated().any():
    duplicated_columns = (
        df_SA_output.columns[
            df_SA_output.columns.duplicated(keep=False)
        ]
        .unique()
        .tolist()
    )

    raise ValueError(
        "The sensitivity-analysis output DataFrame contains duplicate "
        f"column names: {duplicated_columns}"
    )

if df_SA_output.isna().any().any():
    columns_with_missing_values = (
        df_SA_output.columns[
            df_SA_output.isna().any()
        ]
        .tolist()
    )

    raise ValueError(
        "The sensitivity-analysis output DataFrame contains missing "
        f"values in these columns: {columns_with_missing_values}"
    )


# =============================================================================
# Save the sensitivity-analysis output tables
# =============================================================================

SA_output_filename = (
    SA_folder
    / f"Output_SA_Total_mass_emissions_for_year_{SA_year}_and_{mc_description}_MCs.csv"
)

df_SA_output.to_csv(
    SA_output_filename,
    index=False,
)

# =============================================================================
# Locate the Module 2 output folder
# =============================================================================

selected_output_subfolder_module_2 = (
    Path(output_base_dir)
    / (
        f"My_output_files_Module_2_{tc_type}__"
        f"{user_defined_datetime}"
    )
)

if not selected_output_subfolder_module_2.is_dir():
    raise FileNotFoundError(
        f"Could not find the Module 2 output folder corresponding to "
        f"the metadata file:\n{selected_output_subfolder_module_2}"
    )

print(
    "I'm going to load Module 2 output data stored in:\n"
    f"{selected_output_subfolder_module_2}\n"
)

# =============================================================================
# Load the mass-contribution dictionary
# =============================================================================

module_2_pickle_dir_path = (
    Path(selected_output_subfolder_module_2)
    / "Module_2_pickle_files"
)

mass_contributions_file = (
    module_2_pickle_dir_path
    / "MassContributionsInTargets_Module_2.pkl"
)

if not mass_contributions_file.exists():
    raise FileNotFoundError(
        f"Could not find:\n{mass_contributions_file}"
    )

with open(mass_contributions_file, "rb") as f:
    dict_Mass_Contributions = pickle.load(f)

if not isinstance(dict_Mass_Contributions, dict):
    raise TypeError(
        "MassContributionsInTargets_Module_2.pkl was expected to contain "
        f"a dictionary, but contains a "
        f"{type(dict_Mass_Contributions).__name__}."
    )

if not dict_Mass_Contributions:
    raise ValueError(
        "The mass-contribution dictionary is empty."
    )


# =============================================================================
# Create source-specific mass-contribution output files
# =============================================================================

selected_mass_contribution_row_labels = [
    f"Mass contribution (kt) for Monte Carlo run {mc_run}"
    for mc_run in selected_mc_runs
]

for target_compartment in SA_mass_contribution_compartments:

    mass_contribution_compartment_key = resolve_dictionary_key(
        requested_key=target_compartment,
        dictionary=dict_Mass_Contributions,
        dictionary_description=(
            "MassContributionsInTargets_Module_2.pkl"
        ),
    )

    source_dictionary = dict_Mass_Contributions[
        mass_contribution_compartment_key
    ]

    if not isinstance(source_dictionary, dict):
        raise TypeError(
            f"The data stored for target compartment "
            f"'{target_compartment}' must be a dictionary, but is a "
            f"{type(source_dictionary).__name__}."
        )

    if not source_dictionary:
        raise ValueError(
            f"No source contributions were stored for target compartment "
            f"'{target_compartment}'."
        )

    # Start with the Monte Carlo run column.
    df_mass_contributions_SA = pd.DataFrame({
        "Monte Carlo run": selected_mc_runs
    })

    # Collect all source columns first to avoid DataFrame fragmentation.
    source_columns = {}

    for source_name, contribution_dataframe in source_dictionary.items():

        if not isinstance(contribution_dataframe, pd.DataFrame):
            raise TypeError(
                f"The mass-contribution data for source '{source_name}' "
                f"and target '{target_compartment}' must be a pandas "
                f"DataFrame, but is a "
                f"{type(contribution_dataframe).__name__}."
            )

        # The year columns may be stored as integers or strings.
        if SA_year in contribution_dataframe.columns:
            year_column = SA_year

        elif str(SA_year) in contribution_dataframe.columns:
            year_column = str(SA_year)

        else:
            raise KeyError(
                f"Year {SA_year} was not found for source "
                f"'{source_name}' and target "
                f"'{target_compartment}'."
            )

        missing_mc_rows = [
            row_label
            for row_label in selected_mass_contribution_row_labels
            if row_label not in contribution_dataframe.index
        ]

        if missing_mc_rows:
            raise KeyError(
                f"The contribution DataFrame for source '{source_name}' "
                f"and target '{target_compartment}' is missing "
                f"{len(missing_mc_rows)} requested Monte Carlo rows. "
                f"First missing rows: {missing_mc_rows[:10]}"
            )

        contribution_values = (
            contribution_dataframe.loc[
                selected_mass_contribution_row_labels,
                year_column,
            ]
            .to_numpy()
        )

        if len(contribution_values) != len(
            df_mass_contributions_SA
        ):
            raise ValueError(
                f"The number of extracted values for source "
                f"'{source_name}' and target '{target_compartment}' does "
                "not match the number of selected Monte Carlo runs."
            )

        source_column_name = (
            f"Mass contribution from {source_name} (kt)"
        )

        source_columns[source_column_name] = contribution_values

    # Convert all source columns into one DataFrame.
    df_source_values = pd.DataFrame(
        source_columns,
        index=df_mass_contributions_SA.index,
    )

    # Add all source columns in one operation.
    df_mass_contributions_SA = pd.concat(
        [
            df_mass_contributions_SA,
            df_source_values,
        ],
        axis=1,
    )

    # -------------------------------------------------------------------------
    # Validate the completed DataFrame
    # -------------------------------------------------------------------------

    if df_mass_contributions_SA.columns.duplicated().any():
        duplicated_columns = (
            df_mass_contributions_SA.columns[
                df_mass_contributions_SA.columns.duplicated(
                    keep=False
                )
            ]
            .unique()
            .tolist()
        )

        raise ValueError(
            f"The mass-contribution output for "
            f"'{target_compartment}' contains duplicate column names: "
            f"{duplicated_columns}"
        )

    if df_mass_contributions_SA.isna().any().any():
        columns_with_missing_values = (
            df_mass_contributions_SA.columns[
                df_mass_contributions_SA.isna().any()
            ]
            .tolist()
        )

        raise ValueError(
            f"The mass-contribution output for "
            f"'{target_compartment}' contains missing values in these "
            f"columns: {columns_with_missing_values}"
        )

    # -------------------------------------------------------------------------
    # Save the CSV
    # -------------------------------------------------------------------------

    mass_contribution_output_filename = (
        SA_folder
        / (
            f"Output_SA_Mass_contributions_to_{target_compartment}_"
            f"for_year_{SA_year}_and_{mc_description}_MCs.csv"
        )
    )

    df_mass_contributions_SA.to_csv(
        mass_contribution_output_filename,
        index=False,
    )
