#############################################################################################################################
#############################################################################################################################
# Emission Factors
#############################################################################################################################
#############################################################################################################################

# PLEASE READ ME

#---------------------------------
# Emission Factor
#---------------------------------
# An emission factor is the fraction of the used mass that is emitted to the environment. So EF = emission / use

#---------------------------------
# Cumulative emission factor
#---------------------------------
# You can compute the EF for a specific year, say y1, by dividing the emission in year y1 by the use (consumption)
# in year y1. But this is not so representative because not all emissions in y1 are due to the plastic that is
# newly consumed ("new plastic input") in year y1. Therefore, if you have stock compartments that delay plastic
# emissions in time, it is better to compute a cumulative emission factor. The cumulative emission factor of year y1
# is the cumulative plastic emitted since a start year (say 1950) until y1, divided by the cumulative plastic use 
# for that same period (1950 - y1). 

#---------------------------------
# Mean cumulative emission factor
#---------------------------------
# Since we work with Monte Carlo iterations both the annual plastic use and emissions are a distribution, so we
# compute the mean cumulative emission factor along with a STD.


#---------------------------------
# Computation
#---------------------------------
# Here we compute the mean Cumulative Emission Factor (mean_CEF) for each year y since 1950 (first_year).
#
# The total number of Monte Carlo iterations is denoted as N.
#
# Formula:
# mean_CEF(t = y) = (1 / N) * sum_{i=1}^{N} (sum_{t=first_year}^{y} E_{t,i} / sum_{t=first_year}^{y} U_{t,i})
#
# Computational steps in words:
# To get the mean CEF of year y:
# 1. For each Monte Carlo iteration i, sum all annual emissions from the first year up to year y (cumulative emissions).
# 2. For each Monte Carlo iteration i, sum all annual uses from the first year up to year y (cumulative use).
# 3. For each Monte Carlo iteration i, divide the cumulative emissions by the cumulative use to get CEF_i.
# 4. Compute the mean of all CEF_i across the N Monte Carlo iterations to obtain mean_CEF(t = y).
#
# Standard deviation of the cumulative emission factor (std_CEF) for year y
#
# Formula:
# std_CEF(t = y) = sqrt( (1 / (N - 1)) * sum_{i=1}^{N} (CEF_i - mean_CEF(t = y))^2 )
#
# Explanation in words:
# 1. For each Monte Carlo iteration i, sum all annual emissions from the first year up to year y (cumulative emissions).
# 2. For each Monte Carlo iteration i, sum all annual uses from the first year up to year y (cumulative use).
# 3. For each Monte Carlo iteration i, divide the cumulative emissions by the cumulative use to get CEF_i.
# 4. Compute the mean of all CEF_i across the N Monte Carlo iterations to obtain mean_CEF(t = y).
# 5. For each CEF_i, calculate its squared difference from the mean_CEF: (CEF_i - mean_CEF)^2.
# 6. Sum all squared differences, divide by (N - 1), and take the square root.
#    This gives std_CEF(t = y), which represents the uncertainty in the cumulative emission factor
#    due to variability in emissions and use across Monte Carlo iterations.


#---------------------------------
# Input
#---------------------------------

# Plastic use data
# ~~~~~~~~~~~~~~~~~~~~~~
# The plastic use data is extracted from the dictionary LoggedTotalInflows (saved as a pickle file in the Module 1 output folder)

# Plastic emission data
# ~~~~~~~~~~~~~~~~~~~~~~
# The plastic emission data is extracted from the dictionary MassContributionsInTargets (saved as a pickle file in the 
# Module 2 output folder).
# We first categorize the sources from that dictionary into the 10 main categories in order to do additional 
# analyses where certain sources are in- or excluded. For this we need the Excel file 'Divide_sources_in_categories_for
# _module_2_output.xlsx'.


#---------------------------------
# Output
#---------------------------------

# This script creates an array called "CEF_mean_STD", which has the following format:
#
# | Year | Mean total plastic inflow | STD total plastic inflow | Mean total plastic emissions | STD total plastic emissions | Mean CEF | STD CEF |
# |------|---------------------------|--------------------------|------------------------------|-----------------------------|----------|---------|
# | ...  | ...                       | ...                      | ...                          | ...                         | ...      | ...     |
# | ...  | ...                       | ...                      | ...                          | ...                         | ...      | ...     |
# | ...  | ...                       | ...                      | ...                          | ...                         | ...      | ...     |

# The mean cumulative emission factor (mean CEF) for - for example - the period 1950 to 2022 is stored in the row of year 2022.

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
import ast
import numpy as np
import pandas as pd
import os
import pickle
from datetime import datetime
from pathlib import Path
import Config_set_output_base_directory
import Config_Module_2
import warnings

warnings.filterwarnings("ignore", category=RuntimeWarning)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
# Fetch the path to the base directory for output storage
output_base_dir = Config_set_output_base_directory.output_base_dir

# Use the Module 1 run selected for Module 2. If this is None, use the most
# recent *completed Module 2 run*, because this analysis needs both Module 1
# inflows and Module 2 emissions.
requested_datetime = Config_Module_2.user_defined_datetime


def select_analysis_datetime(base_dir, requested_datetime):
    """Return the requested timestamp or that of the newest Module 2 output."""

    if requested_datetime is not None:
        datetime.strptime(requested_datetime, "%Y-%m-%d--%H-%M")
        return requested_datetime

    base_path = Path(base_dir)
    prefixes = (
        "My_output_files_Module_2_SDTC__",
        "My_output_files_Module_2_NSDTC__",
    )
    candidates = []

    for folder in base_path.iterdir():
        if not folder.is_dir():
            continue
        for prefix in prefixes:
            if folder.name.startswith(prefix):
                timestamp = folder.name[len(prefix):]
                try:
                    parsed_timestamp = datetime.strptime(
                        timestamp,
                        "%Y-%m-%d--%H-%M",
                    )
                except ValueError:
                    continue
                candidates.append((parsed_timestamp, timestamp, folder))

    if not candidates:
        raise FileNotFoundError(
            "No completed Module 2 output folders were found in:\n"
            f"{base_path}"
        )

    _, timestamp, folder = max(candidates, key=lambda item: item[0])
    print(f"Using most recent completed Module 2 run: {folder.name}")
    return timestamp


user_defined_datetime = select_analysis_datetime(
    output_base_dir,
    requested_datetime,
)


def load_config_metadata(metadata_file):
    """Load the original Module 1 run settings from metadata."""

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


def normalized_name(name):
    """
    Return a comparison-only version of a compartment/source name.

    Stored names are not changed. Capitalization, underscores, spaces, and
    hyphens are ignored during matching.
    """

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )


def create_normalized_name_map(names, object_description):
    """Map normalized names to unique actual stored names."""

    normalized_map = {}

    for actual_name in names:

        comparison_name = normalized_name(actual_name)

        if (
            comparison_name in normalized_map
            and normalized_map[comparison_name] != actual_name
        ):
            raise KeyError(
                f"Ambiguous names in {object_description}: "
                f"{normalized_map[comparison_name]!r} and "
                f"{actual_name!r} normalize to the same value."
            )

        normalized_map[comparison_name] = actual_name

    return normalized_map


def resolve_matching_name(requested_name, normalized_map, object_description):
    """Return the unique actual stored name matching requested_name."""

    comparison_name = normalized_name(requested_name)

    if comparison_name not in normalized_map:
        raise KeyError(
            f"{requested_name!r} was not found in {object_description}, "
            "even after ignoring capitalization, underscores, spaces, "
            "and hyphens."
        )

    return normalized_map[comparison_name]


project_folder = Path(__file__).resolve().parent
metadata_name = f"Metadata_Run_{user_defined_datetime}.xlsx"
metadata_candidates = (
    project_folder / metadata_name,
    Path(output_base_dir) / metadata_name,
    Path(output_base_dir)
    / f"My_output_files_Module_1_SDTC__{user_defined_datetime}"
    / metadata_name,
    Path(output_base_dir)
    / f"My_output_files_Module_1_NSDTC__{user_defined_datetime}"
    / metadata_name,
)
metadata_file = next(
    (path for path in metadata_candidates if path.is_file()),
    metadata_candidates[0],
)

run_config = load_config_metadata(metadata_file)

required_run_settings = {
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

sdtc = bool(run_config["size_dep_TCs"])
model_startyear = int(run_config["startyear"])
model_endyear = int(run_config["endyear"])

print(
    "Original Module 1 settings loaded from:\n"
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


#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# PLASTIC USE DATA
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# Get the path of the folder that you want to use for the plastic use
if sdtc:
    selected_output_subfolder_use = get_datetimestamped_output_folder_SDTC(base_dir      = output_base_dir, 
                                                                           datetime_str  = user_defined_datetime,
                                                                           module_number = 1)

else:
    selected_output_subfolder_use = get_datetimestamped_output_folder_NSDTC(base_dir      = output_base_dir, 
                                                                            datetime_str  = user_defined_datetime,
                                                                            module_number = 1)

print(f"Get plastic emissions from:\n{selected_output_subfolder_use}\n")


# Path to the pickle directory
pickle_dir_path_use = Path(selected_output_subfolder_use) / "Module_1_pickle_files"

if not pickle_dir_path_use.is_dir():
    raise FileNotFoundError(
        f"'Module_1_pickle_files' subfolder not found in: {pickle_dir_path_use}"
    )

print(f"\nUsing pickle folder: {pickle_dir_path_use}\n")

# Path to the specific pickle file
pickle_file = pickle_dir_path_use / "LoggedTotalInflows.pkl"

if not pickle_file.is_file():
    raise FileNotFoundError(f"Required pickle file not found: {pickle_file}")

# Load the pickle file
with open(pickle_file, "rb") as f:
    LoggedTotalInflows = pickle.load(f)

print(f"Loaded 'LoggedTotalInflows': {type(LoggedTotalInflows).__name__}")

print("\nNote: Arrays in the dictionaries have a column for each modelled year and a row for each Monte Carlo run.\n")


#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# PLASTIC EMISSION DATA
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# Get the path of the folder that you want to use for the plastic emissions
if sdtc:
    selected_output_subfolder_emission = get_datetimestamped_output_folder_SDTC(base_dir      = output_base_dir, 
                                                                                datetime_str  = user_defined_datetime,
                                                                                module_number = 2)

else:
    selected_output_subfolder_emission = get_datetimestamped_output_folder_NSDTC(base_dir      = output_base_dir, 
                                                                                 datetime_str  = user_defined_datetime,
                                                                                 module_number = 2)

print(f"Get plastic emissions from:\n{selected_output_subfolder_emission}\n")

# In the selected output folder there must be a folder called "Module_2_pickle_files"
pickle_dir_path_emis = os.path.join(selected_output_subfolder_emission, "Module_2_pickle_files")
pickle_dir_path_emis = Path(selected_output_subfolder_emission) / "Module_2_pickle_files"

if pickle_dir_path_emis.is_dir():
    print(f"\nUsing pickle folder: {pickle_dir_path_emis}\n")
    loaded_objects_emis = {}

    for file in pickle_dir_path_emis.glob("*.pkl"):
        with open(file, "rb") as f:
            obj                           = pickle.load(f)
            var_name                      = file.stem          # filename without .pkl extension
            loaded_objects_emis[var_name] = obj
            print(f"Loaded '{var_name}': {type(obj).__name__}")

else:
    raise FileNotFoundError(f"'Pickle files' subfolder not found in: {pickle_dir_path_emis}")

required_emission_object = "MassContributionsInTargets_Module_2"
if required_emission_object not in loaded_objects_emis:
    raise FileNotFoundError(
        f"Required pickle file not found: "
        f"{pickle_dir_path_emis / (required_emission_object + '.pkl')}"
    )

dict_mass_contributions = loaded_objects_emis[required_emission_object]

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# MassContributionsInTargets_Module_2 is the original dictionary with no source categorizations.
# Below we create dict_mass_contributions_by_product_category_10 which has recategorized all plastic sources to the 10
# main plastic source categories.

df_source_product_categories_10_cats  = pd.read_excel(project_folder / "Divide_sources_in_categories_for_module_2_output.xlsx", 
                                                      sheet_name = "10 categories")

dict_source_to_product_categories_10  = dict(zip(df_source_product_categories_10_cats['Source compartment'], 
                                                 df_source_product_categories_10_cats['Source category']))

# =====================================================================================
# Function to regroup the mass contributions based on a provided categorization
# =====================================================================================
    
def group_mass_contributions_by_category(dict_mass_contributions, dict_source_to_category):
    grouped_dict = {}
    normalized_category_sources = create_normalized_name_map(
        names=dict_source_to_category.keys(),
        object_description="the source-categorization workbook",
    )

    for target, sources_dict in dict_mass_contributions.items():
        grouped_dict[target] = {}

        for source, mass_array in sources_dict.items():
            category_source = resolve_matching_name(
                requested_name=source,
                normalized_map=normalized_category_sources,
                object_description="the source-categorization workbook",
            )

            category = dict_source_to_category[category_source]

            if category not in grouped_dict[target]:
                grouped_dict[target][category] = mass_array.copy()
            else:
                grouped_dict[target][category] += mass_array

    return grouped_dict

# =====================================================================================

dict_mass_contributions_by_product_category_10  = group_mass_contributions_by_category(dict_mass_contributions, 
                                                                                       dict_source_to_product_categories_10)
  

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# MODELLED YEARS
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# Select one mass-contribution DataFrame
any_target = next(iter(dict_mass_contributions))
any_source = next(iter(dict_mass_contributions[any_target]))
example_df = dict_mass_contributions[any_target][any_source]

# Read the actual modelled years from the DataFrame columns
years = example_df.columns.to_numpy(dtype=int)

# The cumulative emission factor is defined from 1950 onward
if years[0] != 1950:
    raise ValueError(
        "We want to compute cumulative emission-factor since 1950, "
        f"but the first year in the mass-contribution data is {years[0]}."
        "The modelled period must start in 1950."
    )

expected_years = np.arange(1950, years[-1] + 1)

if not np.array_equal(years, expected_years):
    raise ValueError(
        "The cumulative calculation requires consecutive annual data "
        f"from 1950 onward, but the DataFrame contains: {years.tolist()}"
    )

# Check agreement with the original model settings
if years[0] != model_startyear or years[-1] != model_endyear:
    raise ValueError(
        f"The mass-contribution data cover {years[0]}–{years[-1]}, "
        f"but the metadata describe {model_startyear}–{model_endyear}."
    )

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# MEAN CUMULATIVE EMISSION FACTOR
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

#==================================================================================================
# Function to compute mean cumulative emission factors for given plastic categories
#==================================================================================================
def compute_mean_cumulative_emission_factor_from_lists(input_list,
                                                       source_cat_list,
                                                       LoggedTotalInflows,
                                                       dict_mass_contributions_by_category,
                                                       years,
                                                       warn_zero_cumulative=True):
    """
    Computes mean cumulative emission factor (CEF) per year, summing plastic use and environmental emissions
    based on provided input compartments and source categories.
    Raises an error if any compartment or source category is missing.

    Returns a DataFrame with:
    Year,
    Mean total plastic inflow,
    STD total plastic inflow,
    Mean total plastic emissions,
    STD total plastic emissions,
    Mean cumulative emission factor,
    STD cumulative emission factor
    """

    # ----------------------------
    # Check that all input compartments exist
    # ----------------------------
    normalized_inflow_compartments = create_normalized_name_map(
        names=LoggedTotalInflows.keys(),
        object_description="LoggedTotalInflows",
    )

    resolved_input_compartments = []

    for requested_compartment in input_list:

        actual_compartment = resolve_matching_name(
            requested_name=requested_compartment,
            normalized_map=normalized_inflow_compartments,
            object_description="LoggedTotalInflows",
        )

        resolved_input_compartments.append(actual_compartment)

        if requested_compartment != actual_compartment:
            print(
                f"Matched requested input compartment "
                f"{requested_compartment!r} to LoggedTotalInflows key "
                f"{actual_compartment!r}."
            )

    # ----------------------------
    # Compute annual total plastic use
    # ----------------------------
    arrays_to_sum_use = [
        LoggedTotalInflows[comp]
        for comp in resolved_input_compartments
    ]
    annual_total_use = np.sum(arrays_to_sum_use, axis=0)  # shape: (MC, years)

    # ----------------------------
    # Check that all source categories exist
    # ----------------------------
    available_sources = {
        source
        for target_dict in dict_mass_contributions_by_category.values()
        for source in target_dict.keys()
    }

    normalized_available_sources = create_normalized_name_map(
        names=available_sources,
        object_description=(
            "the grouped mass-contribution source categories"
        ),
    )

    resolved_source_categories = []

    for requested_source in source_cat_list:

        actual_source = resolve_matching_name(
            requested_name=requested_source,
            normalized_map=normalized_available_sources,
            object_description=(
                "the grouped mass-contribution source categories"
            ),
        )

        resolved_source_categories.append(actual_source)

        if requested_source != actual_source:
            print(
                f"Matched requested source category "
                f"{requested_source!r} to grouped mass-contribution "
                f"category {actual_source!r}."
            )

    # ----------------------------
    # Compute annual total environmental emissions
    # ----------------------------
    arrays_to_sum_emissions = []
    for target in dict_mass_contributions_by_category:
        for source in resolved_source_categories:
            if source in dict_mass_contributions_by_category[target]:
                arrays_to_sum_emissions.append(
                    dict_mass_contributions_by_category[target][source]
                )

    annual_total_env_emissions = np.sum(arrays_to_sum_emissions, axis=0)  # shape: (MC, years)

    # ----------------------------
    # Annual statistics
    # ----------------------------
    mean_total_use = np.mean(annual_total_use, axis=0)
    std_total_use  = np.std(annual_total_use, axis=0, ddof=1)

    mean_total_emissions = np.mean(annual_total_env_emissions, axis=0)
    std_total_emissions  = np.std(annual_total_env_emissions, axis=0, ddof=1)

    # ----------------------------
    # Cumulative emission factor
    # ----------------------------
    cum_use = np.cumsum(annual_total_use, axis=1)
    cum_emissions = np.cumsum(annual_total_env_emissions, axis=1)

    if warn_zero_cumulative and np.any(np.all(cum_use == 0, axis=0)):
        print("Warning: Some years have zero cumulative use for all Monte Carlo runs.")

    with np.errstate(divide="ignore", invalid="ignore"):
        CEF_array = np.where(
            cum_use > 0,
            cum_emissions / cum_use,
            np.nan
        )

    valid_counts = np.sum(~np.isnan(CEF_array), axis=0)

    mean_CEF = np.where(valid_counts > 0, np.nanmean(CEF_array, axis=0), np.nan)

    std_CEF  = np.where(valid_counts > 1, np.nanstd(CEF_array, axis=0, ddof=1), np.nan)


    # ----------------------------
    # Assemble DataFrame
    # ----------------------------
    df_CEF = pd.DataFrame({
        "Year":                            years,
        "Mean total plastic inflow (kt)":       mean_total_use,
        "STD total plastic inflow (kt)":        std_total_use,
        "Mean total plastic emissions (kt)":    mean_total_emissions,
        "STD total plastic emissions (kt)":     std_total_emissions,
        "Mean cumulative emission factor": mean_CEF,
        "STD cumulative emission factor":  std_CEF
    })

    return df_CEF


# =====================================================================================
# Compute CEF for total plastics AND each individual source category
# =====================================================================================

def compute_CEFs_total_and_per_category(
        input_list_complete,
        source_cat_list_complete,
        LoggedTotalInflows,
        dict_mass_contributions_by_product_category_10,
        years):

    dfs_by_sheet = {}

    # ------------------------------------------------------------------
    # TOTAL plastics (all categories combined)
    # ------------------------------------------------------------------
    df_total = compute_mean_cumulative_emission_factor_from_lists(
        input_list                          = input_list_complete,
        source_cat_list                     = source_cat_list_complete,
        LoggedTotalInflows                  = LoggedTotalInflows,
        dict_mass_contributions_by_category = dict_mass_contributions_by_product_category_10,
        years                               = years
    )

    dfs_by_sheet["Total"] = df_total


    # ------------------------------------------------------------------
    # CEF per individual source category
    # ------------------------------------------------------------------
    for input_comp, source_cat in zip(input_list_complete, source_cat_list_complete):

        df_cat = compute_mean_cumulative_emission_factor_from_lists(
            input_list                          = [input_comp],
            source_cat_list                     = [source_cat],
            LoggedTotalInflows                  = LoggedTotalInflows,
            dict_mass_contributions_by_category = dict_mass_contributions_by_product_category_10,
            years                               = years
        )

        # Excel sheet names must be ≤ 31 characters
        sheet_name = source_cat[:31]

        dfs_by_sheet[sheet_name] = df_cat


    # ------------------------------------------------------------------
    # CEF excluding Paint and Tyre wear
    # ------------------------------------------------------------------
    exclude_sources = ["Paint", "Tyre wear"]

    input_list_excl = [
        comp for comp in input_list_complete
        if comp not in ["Paint", "Tyre_wear_produced"]
    ]

    source_cat_list_excl = [
        src for src in source_cat_list_complete
        if src not in exclude_sources
    ]

    df_excl = compute_mean_cumulative_emission_factor_from_lists(
        input_list                          = input_list_excl,
        source_cat_list                     = source_cat_list_excl,
        LoggedTotalInflows                  = LoggedTotalInflows,
        dict_mass_contributions_by_category = dict_mass_contributions_by_product_category_10,
        years                               = years
    )

    dfs_by_sheet["No paint & tyre wear"] = df_excl


    return dfs_by_sheet

# List of input compartments 
input_list_complete = ["Agriculture", 
                       "Clothing", 
                       "Household_textiles", 
                       "Technical_textiles", 
                       "Packaging", 
                       "Intentional_microplastics", 
                       "Infill_material_sports_fields_total_demand", 
                       "Tyre_wear_produced", 
                       "Imported_pellets", 
                       "Domestic_pellet_production_factory", 
                       "Paint"]

# List of sources
source_cat_list_complete = ["Agriculture", 
                            "Clothing", 
                            "Household textiles", 
                            "Technical textiles", 
                            "Packaging", 
                            "Intentional microplastics", 
                            "Infill material sports fields", 
                            "Tire wear", 
                            "Pre-production pellets",
                            "Paint"]

# =====================================================================================
# RUN calculation
# =====================================================================================

dfs_to_export = compute_CEFs_total_and_per_category(
    input_list_complete                         = input_list_complete,
    source_cat_list_complete                    = source_cat_list_complete,
    LoggedTotalInflows                          = LoggedTotalInflows,
    dict_mass_contributions_by_product_category_10 = dict_mass_contributions_by_product_category_10,
    years                                       = years
)

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# SAVE TO EXCEL FILES
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

def export_emission_factor_tables_to_excel(
    dfs_by_sheet,
    output_folder,
    filename="Emission_Factor_table.xlsx"
):
    """
    Export emission factor table.
    """

    import os
    import pandas as pd

    os.makedirs(output_folder, exist_ok=True)
    save_path = os.path.join(output_folder, filename)

    with pd.ExcelWriter(save_path, engine="xlsxwriter",engine_kwargs={"options": {"nan_inf_to_errors": True}}) as writer:
        workbook = writer.book

        # Define formats
        year_format = workbook.add_format({
            "border": 1,
            "align": "left",
            "valign": "vcenter",
            "num_format": "0"
        })
        numeric_kt_format = workbook.add_format({
            "border": 1,
            "align": "left",
            "valign": "vcenter",
            "num_format": "0.0000"
        })
        numeric_ef_format = workbook.add_format({
            "border": 1,
            "align": "left",
            "valign": "vcenter",
            "num_format": "0.00"
        })
        text_format = workbook.add_format({
            "border": 1,
            "align": "left",
            "valign": "vcenter"
        })
        no_border_format = workbook.add_format({
            "align": "left",
            "valign": "vcenter"
        })
        header_format = workbook.add_format({
            "bold": True,
            "align": "left",
            "valign": "vcenter",
            "border": 1
        })

        for sheet_name, df in dfs_by_sheet.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            worksheet = writer.sheets[sheet_name]

            # Set column widths based on header
            for col_num, col_name in enumerate(df.columns):
                width = max(len(str(col_name)) + 2, 8)
                worksheet.set_column(col_num, col_num, width)

            # Write headers
            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, header_format)

            # Write data cells
            for row_num, row in enumerate(df.values, start=1):
                for col_num, value in enumerate(row):
                    if pd.notnull(value) and value != "":
                        if col_num == 0:  # Year column
                            worksheet.write(row_num, col_num, value, year_format)
                        elif "emission factor" in str(df.columns[col_num]).lower():
                            worksheet.write(row_num, col_num, value, numeric_ef_format)
                        else:  # all other numeric columns
                            worksheet.write(row_num, col_num, value, numeric_kt_format)
                    else:
                        worksheet.write(row_num, col_num, value, no_border_format)

    print(f"\nExcel file of emission factors written to:\n{save_path}")

def get_datetimestamped_EF_folder_SDTC(base_dir, datetime_str):
    """
    Returns the path to the output folder for the emission factors.
    """
    prefix = "My_emission_factors_SDTC__"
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
        return datetime.strptime(dt_str, "%Y-%m-%d--%H-%M")

    most_recent_folder = sorted(matching_folders, key=folder_datetime, reverse=True)[0]
    print(f"Using most recent output folder based on name: {most_recent_folder.name}")
    return most_recent_folder

def get_datetimestamped_EF_folder_NSDTC(base_dir, datetime_str):
    """
    Returns the path to the output folder for the emission factors.
    """
    prefix = "My_emission_factors_NSDTC__"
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
        return datetime.strptime(dt_str, "%Y-%m-%d--%H-%M")

    most_recent_folder = sorted(matching_folders, key=folder_datetime, reverse=True)[0]
    print(f"Using most recent output folder based on name: {most_recent_folder.name}")
    return most_recent_folder



run_type = "SDTC" if sdtc else "NSDTC"
CEF_output_folder = (
    Path(output_base_dir)
    / f"My_emission_factors_{run_type}__{user_defined_datetime}"
)
CEF_output_folder.mkdir(parents=True, exist_ok=True)


export_emission_factor_tables_to_excel(
    dfs_by_sheet   = dfs_to_export,
    output_folder  = CEF_output_folder,
    filename       = "Cumulative_emission_factors_since_1950.xlsx"
)


 
