#############################################################################################################################
#############################################################################################################################
# Emission per capita
#############################################################################################################################
#############################################################################################################################

# PLEASE READ ME

#---------------------------------
# Emission per capita
#---------------------------------
# The emission per capita is the plastic to the environment divided by the number of inhabitants. 
# So E_per_cap = emission / inhabitants

#---------------------------------
# Cumulative emission per capita
#---------------------------------
# You can compute the emission per capita for a specific year, say y1, by dividing the emission in year y1 by the 
# number of inhabitants in year y1. But this is not so representative because not all emissions in y1 are due to 
# the inhabitants present in year y1. A part of the emissions are due to plastic use by the inhabitants of previous
# years. Therefore, if you have stock compartments that delay plastic emissions in time, it is better to compute a 
# cumulative emission per capita for each year since a start year (say 1950). The cumulative emission per capita of 
# year y1 is computed by summing, over all years from the start year up to y1, the annual emissions divided by the 
# population of year y1. In other words, for each year t ≤ y1, the total emission in year t is first normalized by
# the number of inhabitants in year t, and these per-capita annual emissions are then accumulated over time.

#--------------------------------------
# Mean cumulative emission per capita
#--------------------------------------
# Since we work with Monte Carlo iterations the annual plastic emission is a distribution, so we compute the mean 
# cumulative emission per capita along with a STD.


#---------------------------------
# Computation
#---------------------------------
# Here we compute the mean Cumulative Emission Per Capita (mean_CEPC) for each year y since 1950 (first_year).
#
# The total number of Monte Carlo iterations is denoted as N.
#
# Formula:
# mean_CEPC(t = y) = (1 / N) * sum_{i=1}^{N} ( sum_{t=first_year}^{y} ( E_{t,i} / P_t ) )
#
# where:
# E_{t,i} is the total emission in year t for Monte Carlo iteration i,
# P_t is the population in year t.
#
# Computational steps in words:
# To get the mean cumulative emission per capita of year y:
# 1. For each Monte Carlo iteration i, divide the annual total plastic emission to the environment in each year 
#    t by the population in that year to obtain annual per-capita emissions (E_{t,i} / P_t).
# 2. For each Monte Carlo iteration i, sum the annual per-capita emissions from the first year up to year y
#    to obtain the cumulative emission per capita, CEPC_i(t = y).
# 3. Compute the mean of all CEPC_i(t = y) across the N Monte Carlo iterations to obtain mean_CEPC(t = y).
#
# Standard deviation of the cumulative emission per capita (std_CEPC) for year y
#
# Formula:
# std_CEPC(t = y) = sqrt( (1 / (N - 1)) * sum_{i=1}^{N} ( CEPC_i(t = y) - mean_CEPC(t = y) )^2 )
#
# Explanation in words:
# 1. For each Monte Carlo iteration i, compute annual per-capita emissions by dividing annual emissions by the
#    corresponding year-specific population.
# 2. For each Monte Carlo iteration i, sum these annual per-capita emissions from the first year up to year y
#    to obtain CEPC_i(t = y).
# 3. Compute the mean of CEPC_i(t = y) across the N Monte Carlo iterations to obtain mean_CEPC(t = y).
# 4. For each CEPC_i(t = y), calculate its squared difference from the mean_CEPC(t = y).
# 5. Sum all squared differences, divide by (N - 1), and take the square root.
#    This gives std_CEPC(t = y), which represents the uncertainty in cumulative emission per capita
#    arising from emission uncertainty across Monte Carlo iterations.


#---------------------------------
# Input
#---------------------------------

# Plastic emission data
# ~~~~~~~~~~~~~~~~~~~~~~
# The plastic emission data is extracted from the dictionary MassContributionsInTargets (saved as a pickle file in the 
# Module 2 output folder).
# We first categorize the plastic emissions from that dictionary into micro and macroplastics in order to do additional 
# analyses where certain size classes are in- or excluded. For this we need the Excel file 'Divide_sources_in_categories
# _for_module_2_output.xlsx'.

# Population data
# ~~~~~~~~~~~~~~~~~~~~~~
# The population data is saved in a table in the Excel file 'Dutch_population_1950_2050.xlsx'.


#---------------------------------
# Output
#---------------------------------

# This script creates an array called "CEPC_mean_STD", which has the following format:
#
# | Year | mean CEPC | STD CEPC |
# |------|-----------|----------|
# | ...  | ...       | ...      |
# | ...  | ...       | ...      |
# | ...  | ...       | ...      |

# If you want to know the mean cumulative emission per capita for the period 1950 to 2022. That value is stored in the row
# of year 2022.

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
import numpy as np
import pandas as pd
import os
import pickle
from datetime import datetime
from pathlib import Path
import Config_set_output_base_directory
import Config_Module_2
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
# Fetch the path to the base directory for output storage
output_base_dir = Config_set_output_base_directory.output_base_dir

# Use the Module 1 run selected for Module 2. If this is None, use the most
# recent *completed Module 2 run*, because this analysis needs Module 2 output.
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


def load_original_module_1_settings(metadata_file):
    """Load the original Module 1 settings from the metadata workbook."""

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

        else:
            converted_value = setting_value

        run_settings[setting_name] = converted_value

    return run_settings


def normalized_name(name):
    """
    Return a comparison-only version of a compartment/source name.

    Stored names remain unchanged. Capitalization, underscores, spaces, and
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

original_module_1_settings = load_original_module_1_settings(
    metadata_file
)

required_module_1_settings = {
    "size_dep_TCs",
    "startyear",
    "endyear",
}

missing_module_1_settings = (
    required_module_1_settings
    - set(original_module_1_settings)
)

if missing_module_1_settings:
    raise KeyError(
        "The metadata file is missing these original Module 1 settings: "
        f"{sorted(missing_module_1_settings)}"
    )

sdtc = bool(original_module_1_settings["size_dep_TCs"])
model_startyear = int(original_module_1_settings["startyear"])
model_endyear = int(original_module_1_settings["endyear"])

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
# FIRST YEAR
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

first_year = 1950

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# PLASTIC EMISSION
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
# Below we create dict_mass_contributions_by_micro_macro which has recategorized all plastic flows to 
# micro and macro plastics. And we create dict_mass_contributions_by_product_category_10 which has
# recategorized all plastic flows to the 10 main plastic source categories.

df_source_micro_macro                 = pd.read_excel(project_folder / "Divide_sources_in_categories_for_module_2_output.xlsx", 
                                                      sheet_name = "Micro & macro categories")
df_source_product_categories_10_cats  = pd.read_excel(project_folder / "Divide_sources_in_categories_for_module_2_output.xlsx",
                                                      sheet_name = "10 categories")

dict_source_to_micro_macro            = dict(zip(df_source_micro_macro['Source compartment'], 
                                                 df_source_micro_macro['Source category']))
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

dict_mass_contributions_by_micro_macro          = group_mass_contributions_by_category(dict_mass_contributions, dict_source_to_micro_macro)
dict_mass_contributions_by_product_category_10  = group_mass_contributions_by_category(dict_mass_contributions, dict_source_to_product_categories_10)

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# EMISSION DATA
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# Pick any target and source to get the array shape
any_target    = next(iter(dict_mass_contributions))
any_source    = next(iter(dict_mass_contributions[any_target]))
example_array = dict_mass_contributions[any_target][any_source]

# Extract the years for which emission data is computed
emission_years = example_array.columns.to_numpy(dtype=int)

emission_y1 = emission_years.min()
emission_y2 = emission_years.max()

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# POPULATION
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# Read population data
df_population = pd.read_excel(project_folder / "Dutch_population_1950_2025.xlsx", usecols=["Year", "Number of inhabitants"])
df_population = df_population.set_index("Year")

population_years = df_population.index.to_numpy()

population_y1 = df_population.index.min()
population_y2 = df_population.index.max()

print("Population years from Excel:", df_population.index.values)

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# VALIDATE YEARS FOR "CUMULATIVE SINCE 1950"
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# This indicator is explicitly defined as cumulative emissions per capita
# since first_year (1950). Both datasets must therefore start in that year.

if emission_years[0] != first_year:
    raise ValueError(
        "We want to compute cumulative emissions per capita since 1950, "
        f"but the first year in the emission data is {emission_years[0]}. "
        "The modelled period must start in 1950."
    )

expected_emission_years = np.arange(
    first_year,
    emission_years[-1] + 1,
)

if not np.array_equal(
    emission_years,
    expected_emission_years,
):
    raise ValueError(
        "The cumulative calculation requires consecutive annual emission "
        f"data from {first_year} onward, but the emission data contain: "
        f"{emission_years.tolist()}"
    )

if (
    emission_years[0] != model_startyear
    or emission_years[-1] != model_endyear
):
    raise ValueError(
        f"The emission data cover {emission_years[0]}–"
        f"{emission_years[-1]}, but the metadata describe "
        f"{model_startyear}–{model_endyear}."
    )

if population_years[0] != first_year:
    raise ValueError(
        "We want to compute cumulative emissions per capita since 1950, "
        f"but the first year in the population data is "
        f"{population_years[0]}."
    )

expected_population_years = np.arange(
    first_year,
    population_years[-1] + 1,
)

if not np.array_equal(
    population_years,
    expected_population_years,
):
    raise ValueError(
        "The cumulative calculation requires consecutive annual population "
        f"data from {first_year} onward, but the population data contain: "
        f"{population_years.tolist()}"
    )

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# EFFECTIVE YEARS (years for which both emission and population data is available)
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

# The emission per capita can only be calculated for years for which both emission and popuation data are available

# Determine the effective period for emission-per-capita calculations
effective_start_year = max(emission_y1, population_y1)
effective_end_year   = min(emission_y2, population_y2)

# Create the array of effective years
effective_years = np.arange(effective_start_year, effective_end_year + 1)
print("Effective years = ", effective_years)

# Warnings for mismatched year ranges
if emission_y1 < population_y1:
    print(
        f"WARNING: Emission data starts in {emission_y1}, but population data "
        f"is only available from {population_y1}. "
        f"Cumulative emission per capita will therefore be computed for the "
        f"period {effective_start_year} – {effective_end_year}."
    )

if emission_y2 > population_y2:
    print(
        f"WARNING: Emission data ends in {emission_y2}, but population data "
        f"is only available until {population_y2}. "
        f"Cumulative emission per capita will therefore be computed for the "
        f"period {effective_start_year} – {effective_end_year}."
    )


# Slice each emission array to the effective years
arrays_to_sum = []
for target, sources_dict in dict_mass_contributions_by_micro_macro.items():
    for category, array in sources_dict.items():
        # Select only columns that are in effective_years
        idx_eff = np.where(np.isin(array.columns, effective_years))[0]
        arrays_to_sum.append(array.iloc[:, idx_eff].to_numpy())

# Sum over sources
total_emissions_eff = np.sum(arrays_to_sum, axis=0)
print(f"Total emissions array shape (MC runs x effective years): {total_emissions_eff.shape}")

# Slice population array
population_eff_years = df_population.loc[effective_years]["Number of inhabitants"].to_numpy()
print(f"Population array shape (effective years): {population_eff_years.shape}")


print("Effective years:", effective_years)


#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# MEAN CUMULATIVE EMISSION PER CAPITA
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

#==================================================================================================
# Function to compute mean cumulative emission per capita for given plastic categories
#==================================================================================================
def compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category,
                                                population_array_eff,
                                                cat_list,
                                                years_eff):
    """
    Computes cumulative emission per capita (CEPC) for given plastic categories
    over the effective period (years for which both emission and population data exist).
    """

    arrays_to_sum = []

    for target, sources_dict in dict_mass_contributions_by_category.items():
        missing_for_target = set(cat_list) - set(sources_dict.keys())
        if missing_for_target:
            print(f"Warning: Target '{target}' missing categories: {missing_for_target}")
        for category in cat_list:
            if category in sources_dict:
                # Only select the effective years columns
                idx_eff = np.where(np.isin(sources_dict[category].columns, years_eff))[0]
                arrays_to_sum.append(sources_dict[category].iloc[:, idx_eff].to_numpy())

    if not arrays_to_sum:
        raise ValueError("No arrays found for the requested categories across all targets.")

    # Total emissions (MC runs x effective years)
    total_emissions_eff = np.sum(arrays_to_sum, axis=0)

    mean_total_emissions = np.mean(total_emissions_eff, axis=0)
    std_total_emissions  = np.std(total_emissions_eff, axis=0, ddof=1)

    # Convert total emissions from kilotonnes (kt) to kilograms (kg) and divide by population to get per-capita annual emissions in kg/capita
    per_capita_annual_emissions = total_emissions_eff * 1e6 / population_array_eff[None, :]

    # Cumulative per-capita emissions
    CEPC_i    = np.cumsum(per_capita_annual_emissions, axis=1)
    mean_CEPC = np.mean(CEPC_i, axis=0)
    std_CEPC  = np.std(CEPC_i, axis=0, ddof=1)

    df_CEPC = pd.DataFrame({
        "Year":                                            years_eff,
        "Mean total plastic emissions (kt)":               mean_total_emissions,
        "STD total plastic emissions (kt)":                std_total_emissions,
        "Number of inhabitants":                           population_array_eff,
        "Mean cumulative emission per capita (kg/capita)": mean_CEPC,
        "STD cumulative emission per capita (kg/capita)":  std_CEPC
    })

    return df_CEPC

#%%

print("\nComputing cumulative emission per capita for all plastics sources")

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Micro- and macroplastic emissions
print("- Micro- and macroplastics")
size_cat_list_complete = ["Micro (<5 mm)", 
                          "Macro (>5 mm)"
                          ]
CEPC_mean_STD          = compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category = dict_mass_contributions_by_micro_macro,
                                                                     population_array_eff                = population_eff_years,
                                                                     cat_list                            = size_cat_list_complete,
                                                                     years_eff                           = effective_years)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Microplastic emissions only
print("- Microplastics")
size_cat_list_micro = ["Micro (<5 mm)"]
CEPC_mean_STD_micro = compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category = dict_mass_contributions_by_micro_macro,
                                                                  population_array_eff                = population_eff_years,
                                                                  cat_list                            = size_cat_list_micro,
                                                                  years_eff                           = effective_years)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Macroplastic emissions only
print("- Macroplastics")
size_cat_list_macro = ["Macro (>5 mm)"]
CEPC_mean_STD_macro = compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category = dict_mass_contributions_by_micro_macro,
                                                                  population_array_eff                = population_eff_years,
                                                                  cat_list                            = size_cat_list_macro,
                                                                  years_eff                           = effective_years)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

print("\nComputing cumulative emission per capita for all plastics sources excluding paint and tire wear")

# All plastic emissions excluding paint and tire wear
print("- Micro- and macroplastics")
cat_list_excl_p_tw = ["Agriculture", 
                      "Clothing", 
                      "Household textiles",
                      "Technical textiles", 
                      "Packaging", 
                      "Intentional microplastics",
                      "Infill material sports fields",
                      "Pre-production pellets"
                      ]
CEPC_mean_STD_excl_p_tw = compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category = dict_mass_contributions_by_product_category_10,
                                                                      population_array_eff                = population_eff_years,
                                                                      cat_list                            = cat_list_excl_p_tw,
                                                                      years_eff                           = effective_years)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#*************************************************************************************************************
#*************************************************************************************************************
# Exclude paint and tire wear and categorize to micro- and macroplastic emissions

# Step 1: Exclude paint and tyre wear from the 10-category mapping
categories_to_exclude = ["Paint", "Tire wear"]
df_product_categories_filtered = df_source_product_categories_10_cats[
    ~df_source_product_categories_10_cats['Source category'].isin(categories_to_exclude)
]

dict_source_to_product_categories_filtered = dict(
    zip(df_product_categories_filtered['Source compartment'], 
        df_product_categories_filtered['Source category'])
)

# Step 2: Filter dict_mass_contributions by surviving sources
normalized_filtered_product_sources = create_normalized_name_map(
    names=dict_source_to_product_categories_filtered.keys(),
    object_description="the filtered product-category mapping",
)

filtered_mass_contributions = {
    target: {
        source: array
        for source, array in sources.items()
        if normalized_name(source) in normalized_filtered_product_sources
    }
    for target, sources in dict_mass_contributions.items()
}

# Step 3: Map surviving sources directly to micro/macro (use original sources, not grouped categories)
normalized_micro_macro_sources = create_normalized_name_map(
    names=dict_source_to_micro_macro.keys(),
    object_description="the micro/macro source mapping",
)

dict_source_to_micro_macro_filtered = {
    source: dict_source_to_micro_macro[
        resolve_matching_name(
            requested_name=source,
            normalized_map=normalized_micro_macro_sources,
            object_description="the micro/macro source mapping",
        )
    ]
    for source in filtered_mass_contributions[next(iter(filtered_mass_contributions))].keys()
    if normalized_name(source) in normalized_micro_macro_sources
}

# Step 4: Group by micro/macro
dict_mass_contributions_by_micro_macro_excl_p_tw = group_mass_contributions_by_category(
    filtered_mass_contributions,
    dict_source_to_micro_macro_filtered
)

#*************************************************************************************************************
#*************************************************************************************************************

#%%

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Microplastic emissions only but no paint and tire wear emission included
print("- Microplastics")
size_cat_list_micro_excl_p_tw = ["Micro (<5 mm)"]
CEPC_mean_STD_micro_excl_p_tw = compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category = dict_mass_contributions_by_micro_macro_excl_p_tw,
                                                                            population_array_eff                = population_eff_years,
                                                                            cat_list                            = size_cat_list_micro_excl_p_tw,
                                                                            years_eff                           = effective_years)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Macroplastic emissions only but no paint and tire wear emission included
print("- Macroplastics")
size_cat_list_macro_excl_p_tw = ["Macro (>5 mm)"]
CEPC_mean_STD_macro_excl_p_tw = compute_mean_cumulative_emission_per_capita(dict_mass_contributions_by_category = dict_mass_contributions_by_micro_macro_excl_p_tw,
                                                                            population_array_eff                = population_eff_years,
                                                                            cat_list                            = size_cat_list_macro_excl_p_tw,
                                                                            years_eff                           = effective_years)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# SAVE TO EXCEL FILES
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

def export_emission_per_capita_tables_to_excel(
    dfs_by_sheet,
    output_folder,
    filename="Emission_Per_Capita_table.xlsx"
):
    """
    Export emission per capita table.
    """

    os.makedirs(output_folder, exist_ok=True)
    save_path = os.path.join(output_folder, filename)

    with pd.ExcelWriter(save_path, engine="xlsxwriter") as writer:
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
        numeric_percap_format = workbook.add_format({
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
                        col_name_lower = str(df.columns[col_num]).lower()
                        if col_num == 0:  # Year column
                            worksheet.write(row_num, col_num, value, year_format)
                        elif "per capita" in col_name_lower:  # kg/capita columns
                            worksheet.write(row_num, col_num, value, numeric_percap_format)
                        elif "(kt)" in col_name_lower:  # kt columns
                            worksheet.write(row_num, col_num, value, numeric_kt_format)
                        else:  # fallback for any other numeric/text columns
                            worksheet.write(row_num, col_num, value, text_format)
                    else:
                        worksheet.write(row_num, col_num, value, no_border_format)

    print(f"\nExcel file of emission per capita tables written to:\n{save_path}")





def get_datetimestamped_EpC_folder_SDTC(base_dir, datetime_str):
    """
    Returns the path to the output folder for the emissions per capita.
    """
    prefix = "My_emissions_per_capita_SDTC__"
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

def get_datetimestamped_EpC_folder_NSDTC(base_dir, datetime_str):
    """
    Returns the path to the output folder for the emissions per capita.
    """
    prefix = "My_emissions_per_capita_NSDTC__"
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
CEPC_output_folder = (
    Path(output_base_dir)
    / f"My_emissions_per_capita_{run_type}__{user_defined_datetime}"
)
CEPC_output_folder.mkdir(parents=True, exist_ok=True)


dfs_to_export = {"Mi&Ma_em_all_sources":      CEPC_mean_STD,
                 "Mi_em_all_sources":         CEPC_mean_STD_micro,
                 "Ma_em_all_sources":         CEPC_mean_STD_macro,
                 "Mi&Ma_em_excl_paint&tires": CEPC_mean_STD_excl_p_tw,
                 "Mi_em_excl_paint&tires":    CEPC_mean_STD_micro_excl_p_tw,
                 "Ma_em_excl_paint&tires":    CEPC_mean_STD_macro_excl_p_tw
                 }


export_emission_per_capita_tables_to_excel(dfs_by_sheet  = dfs_to_export,
                                           output_folder = CEPC_output_folder,
                                           filename      = "Cumulative_emissions_per_capita_since_1950.xlsx"
                                           )



