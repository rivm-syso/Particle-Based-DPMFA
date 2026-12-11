print("####################################################################################################################")
print("####################################################################################################################")
print("### P L O T  M A S S  C O N T R I B U T I O N S ####################################################################")
print("####################################################################################################################")
print("####################################################################################################################")
print(" ")

# This is a script written to plot the results of Module 2 - the mass contributions in target compartments from sources.
# The output of Module 2 is all in one large dictionary. This dictionary is stored in the file 
# 'MassContributionsInTargets_Module_2.pkl'.

########################################################################################
# Import
########################################################################################

import ast
import os
import numpy as np
import pandas as pd
import pickle
from datetime import datetime
from pathlib import Path
from collections import OrderedDict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from matplotlib.ticker import FuncFormatter
import seaborn as sns

from matplotlib.patches import Rectangle

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# Provide the timestamp of the Module 2 output that you want to plot.
# If you want the most recent run, then set user_defined_datetime = None
# If you want a specific run, then set user_defined_datetime = "yyyy-mm-dd--hh-mm"
# (for example: "2025-09-16--23-00")
user_defined_datetime = None

# Select which plot types must be generated during this execution.
# Set a plot type to False to skip both its calculations and its output files.
make_plot_type_1 = False   # Whisker bar plots for selected years
make_plot_type_2 = False   # Stacked bar time series
make_plot_type_3 = False   # Stacked bars for soil, water, and air
make_plot_type_4 = False   # Violin plots of total environmental emissions
make_plot_type_5 = False   # Multipanel time-series line plots
make_plot_type_6 = False   # Stacked area plot by receiving compartment
make_plot_type_7 = False   # Stacked area plots by emission category

# The combined plot is independent: it can be True while plot types 1-7 are False.
make_combined_4_panel_stacked_area_plots = True

# Select the categorizations for each applicable plot type. Use any combination
# of the names listed in available_categorizations below.
plot_type_1_categorizations = ["Product_categories_10"]
plot_type_2_categorizations = ["Product_categories_10"]
plot_type_3_categorizations = ["Product_categories_10"]
plot_type_4_categorizations = ["Product_categories_10"]
plot_type_5_categorizations = ["Product_categories_10"]
plot_type_7_categorizations = [
    "Product_categories_10",
    "In_use_vs_EoL",
    "Micro_vs_macro",
]

available_categorizations = [
    "Product_categories_all",
    "Product_categories_40",
    "Product_categories_10",
    "In_use_vs_EoL",
    "Micro_vs_macro",
]

# For which year(s) do you want to make the bar plots with whiskers (plot tpe 1), the stacked bars 
# (plot type 2), and the violins (plot type 4)? Provide the years in a list, even if you only want 
# one year (e.g., plot_years = [2025] or plot_years = [1960, 2025, 2040])
plot_years = [1950, 1951]
#plot_years = [1960,1970,1980,1990,2000,2010,2020,2025,2030,2040,2050]
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

plot_switches = {
    "Plot type 1": make_plot_type_1,
    "Plot type 2": make_plot_type_2,
    "Plot type 3": make_plot_type_3,
    "Plot type 4": make_plot_type_4,
    "Plot type 5": make_plot_type_5,
    "Plot type 6": make_plot_type_6,
    "Plot type 7": make_plot_type_7,
    "Combined_4_panel_stacked_area_plots": make_combined_4_panel_stacked_area_plots,
}

invalid_plot_switches = {
    name: value
    for name, value in plot_switches.items()
    if not isinstance(value, bool)
}

if invalid_plot_switches:
    raise TypeError(
        "All plot switches must be set to True or False. Invalid values: "
        f"{invalid_plot_switches}"
    )

categorization_selections = {
    1: plot_type_1_categorizations,
    2: plot_type_2_categorizations,
    3: plot_type_3_categorizations,
    4: plot_type_4_categorizations,
    5: plot_type_5_categorizations,
    7: plot_type_7_categorizations,
}

for plot_type, selected_categorizations in categorization_selections.items():
    if not isinstance(selected_categorizations, list):
        raise TypeError(
            f"plot_type_{plot_type}_categorizations must be a list."
        )

    invalid_categorizations = set(selected_categorizations) - set(
        available_categorizations
    )
    if invalid_categorizations:
        raise ValueError(
            f"Invalid categorization(s) for plot type {plot_type}: "
            f"{sorted(invalid_categorizations)}"
        )

print("\nPlot selection for this execution:")
for plot_name, enabled in plot_switches.items():
    print(f"- {plot_name}: {'make' if enabled else 'skip'}")

print("\nSelected categorizations:")
for plot_type, selected_categorizations in categorization_selections.items():
    print(f"- Plot type {plot_type}: {selected_categorizations}")


plot_type_switches = {
    1: make_plot_type_1,
    2: make_plot_type_2,
    3: make_plot_type_3,
    4: make_plot_type_4,
    5: make_plot_type_5,
    6: make_plot_type_6,
    7: make_plot_type_7,
}


def print_plot_status(plot_type, making_message):
    """Print the correct status for an entire plot type."""

    if plot_type_switches[plot_type]:
        print(f"\n{making_message}")
    else:
        print("\nSkipped")


def print_categorization_status(plot_type, categorization, making_message):
    """Print status only when the overall plot type is enabled."""

    if not plot_type_switches[plot_type]:
        return

    if categorization in categorization_selections[plot_type]:
        print(f"- {making_message}")
    else:
        print(f"- {categorization}: Skipped")

#%%
# We create the following types of plots here:
    
    # Plot #1:  a wisker plot for each environmental compartment for selected years. Tick marks on the x-axis
    #           correspond to the following categorizations:
    #           - all product categories
    #           - 40 product categories (grouped)
    #           - 10 product categories (grouped)
    #           - in-use and end-of-life type of emissions (grouped)
    #           - micro and microplastic types of emissions (grouped)
    
    # Plot #2:  a time series (all years) of stacked bars with MEAN or MEDIAN emissions to each environmental compartment. 
    #           The colors of the bars correspond to the following categorizations:
    #           - all product categories
    #           - 40 product categories (grouped)
    #           - 10 product categories (grouped)
    #           - in-use and end-of-life type of emissions (grouped)
    #           - micro and microplastic types of emissions (grouped)
    
    # Plot #3:  a stacked bar plot with MEAN or MEDIAN emissions to soil, water, and air. Done for selected years. 
    #           The colors of the bars correspond to the following categorizations:
    #           - all product categories
    #           - 40 product categories (grouped)
    #           - 10 product categories (grouped)
    #           - in-use and end-of-life type of emissions (grouped)
    #           - micro and microplastic types of emissions (grouped)
        
    # Plot #4:  a violin plot showing the total emissions to the entire environment. Done for selected years. 
    #           Tick marks on the y-axis correspond to the following categorizations:
    #           - all product categories
    #           - 40 product categories (grouped)
    #           - 10 product categories (grouped)
    #           - in-use and end-of-life type of emissions (grouped)
    #           - micro and microplastic types of emissions (grouped)    
    
    # Plot #5:  a multipanel time series (all years) line plot showing the MEAN or MEDIAN emissions to each environmental compartment.
    #           Each line has an uncertainty band around it (+/- STD or percentile, or min/max). The number of lines in each plot depends 
    #           on the categorization. We create these time series for the following categorizations:
    #           - all product categories
    #           - 40 product categories (grouped)
    #           - 10 product categories (grouped)
    #           - in-use and end-of-life type of emissions (grouped)
    #           - micro and microplastic types of emissions (grouped)
    
    # Plot #6:  a stacked area time series (all years) plot showing the MEAN or MEDIAN emission to the environment disaggregated
    #           by receiving environmental compartment.
    
    # Plot #7:  a stacked area time series (all years) plot showing the MEAN or MEDIAN emission to the environment disaggregated
    #           by:
    #           - 10 product categories (grouped)
    #           - in-use and end-of-life type of emissions (grouped)
    #           - micro and microplastic types of emissions (grouped)


#%%
# The metadata workbook and timestamped output folders are stored in the
# project folder, which is the current working directory.
project_folder = Path.cwd()
output_base_dir = project_folder

def convert_metadata_value(setting_name, setting_value, data_type):
    """Convert one value stored in the metadata workbook."""

    if pd.isna(setting_value):
        return None

    if data_type in {"bool", "bool_"}:

        if isinstance(setting_value, (bool, np.bool_)):
            return bool(setting_value)

        normalized_value = str(setting_value).strip().lower()

        if normalized_value not in {"true", "false"}:
            raise ValueError(
                f"Setting {setting_name!r} has invalid Boolean value "
                f"{setting_value!r}."
            )

        return normalized_value == "true"

    if data_type in {
        "int", "int8", "int16", "int32", "int64",
        "uint8", "uint16", "uint32", "uint64",
    }:
        return int(setting_value)

    if data_type in {
        "float", "float16", "float32", "float64",
    }:
        return float(setting_value)

    if data_type == "ndarray":

        text_values = [
            value.strip()
            for value in str(setting_value).split(",")
            if value.strip()
        ]

        return np.array([
            ast.literal_eval(value)
            for value in text_values
        ])

    if data_type in {"list", "tuple", "set", "range"}:

        text_values = [
            value.strip()
            for value in str(setting_value).split(",")
            if value.strip()
        ]

        converted_values = []

        for value in text_values:
            try:
                converted_values.append(ast.literal_eval(value))
            except (ValueError, SyntaxError):
                converted_values.append(value)

        if data_type == "tuple":
            return tuple(converted_values)
        if data_type == "set":
            return set(converted_values)
        if data_type == "range":
            return range(*converted_values)

        return converted_values

    return setting_value


def load_config_metadata(metadata_file):
    """
    Load settings from all compatible settings sheets in the metadata file.

    This supports workbooks with separate 'Module 1 settings' and
    'Module 2 settings' sheets. A compatible sheet contains the columns
    'Setting', 'Value', and 'Data type'.
    """

    metadata_file = Path(metadata_file)

    if not metadata_file.is_file():
        raise FileNotFoundError(
            "Could not find the metadata file for the selected run:\n"
            f"{metadata_file}"
        )

    workbook_sheets = pd.read_excel(
        metadata_file,
        sheet_name=None,
    )

    required_columns = {"Setting", "Value", "Data type"}
    run_settings = {}
    compatible_sheets = []

    def metadata_values_equal(first_value, second_value):
        """Compare scalar or array-like metadata values safely."""

        if isinstance(first_value, np.ndarray) or isinstance(
            second_value,
            np.ndarray,
        ):
            return np.array_equal(
                np.asarray(first_value),
                np.asarray(second_value),
            )

        return first_value == second_value

    for sheet_name, metadata_dataframe in workbook_sheets.items():

        if not required_columns.issubset(metadata_dataframe.columns):
            continue

        compatible_sheets.append(sheet_name)

        for _, metadata_row in metadata_dataframe.iterrows():

            setting_name = str(metadata_row["Setting"])
            setting_value = metadata_row["Value"]
            data_type = str(metadata_row["Data type"])

            converted_value = convert_metadata_value(
                setting_name=setting_name,
                setting_value=setting_value,
                data_type=data_type,
            )

            if (
                setting_name in run_settings
                and not metadata_values_equal(
                    run_settings[setting_name],
                    converted_value,
                )
            ):
                raise ValueError(
                    f"Setting {setting_name!r} occurs with conflicting "
                    f"values in the metadata workbook."
                )

            run_settings[setting_name] = converted_value

    if not compatible_sheets:
        raise ValueError(
            "The metadata workbook does not contain a settings sheet with "
            "the required columns 'Setting', 'Value', and 'Data type'."
        )

    return run_settings, compatible_sheets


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
            f"Not a model-run metadata filename: {filename!r}"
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


def select_module_2_metadata_file(
    project_folder,
    selected_datetime=None,
):
    """
    Select the Module 2 metadata file.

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
                f"Module 2 run:\n{metadata_path}"
            )

        return metadata_path, selected_datetime

    metadata_candidates = list(
        project_folder.glob(
            "Metadata_Run_*.xlsx"
        )
    )

    metadata_with_datetimes = []

    for metadata_path in metadata_candidates:
        try:
            parsed_datetime, datetime_text = (
                extract_metadata_datetime(metadata_path)
            )
        except ValueError:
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
            "No valid metadata files were found in:\n"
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
        "user_defined_datetime is None.\n"
        "Using the most recent metadata file:\n"
        f"{metadata_path}"
    )

    return metadata_path, selected_datetime


(
    metadata_file,
    selected_module_2_datetime,
) = select_module_2_metadata_file(
    project_folder=project_folder,
    selected_datetime=user_defined_datetime,
)

run_config, metadata_settings_sheets = load_config_metadata(metadata_file)

required_run_settings = {
    "size_dep_TCs",
    "modelled_years",
}
missing_run_settings = required_run_settings - set(run_config)

if missing_run_settings:
    raise KeyError(
        "The metadata file is missing these Module 1/2 settings: "
        f"{sorted(missing_run_settings)}\n"
        "Ensure that the metadata workbook contains both the original "
        "Module 1 settings and Module 2 settings for this run."
    )

sdtc = bool(run_config["size_dep_TCs"])
modelled_years = list(run_config["modelled_years"])

#%%
folder_type = "SDTC" if sdtc else "NSDTC"
selected_output_subfolder = (
    Path(output_base_dir)
    / (
        f"My_output_files_Module_2_{folder_type}__"
        f"{selected_module_2_datetime}"
    )
)

if not selected_output_subfolder.is_dir():
    raise FileNotFoundError(
        "The Module 2 output folder described by the metadata does "
        "not exist:\n"
        f"{selected_output_subfolder}"
    )

print(f"I'm going to plot Module 2 output data stored in:\n{selected_output_subfolder}\n")

#%%
# =====================================================================================
def load_pickle(path):
    
    """Load a pickle file safely."""
    
    if os.path.isfile(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    
    else:
        raise FileNotFoundError(f"Pickle file not found: {path}")


def normalized_name(name):
    """
    Return a comparison-only version of a compartment name.

    Stored names remain unchanged. Differences in capitalization,
    underscores, spaces, and hyphens are ignored during matching.
    """

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )


def create_normalized_key_map(keys, object_description):
    """Map normalized names to unique actual stored names."""

    normalized_key_map = {}

    for actual_key in keys:
        normalized_key = normalized_name(actual_key)

        if (
            normalized_key in normalized_key_map
            and normalized_key_map[normalized_key] != actual_key
        ):
            raise KeyError(
                f"Ambiguous names in {object_description}: "
                f"{normalized_key_map[normalized_key]!r} and "
                f"{actual_key!r} normalize to the same value."
            )

        normalized_key_map[normalized_key] = actual_key

    return normalized_key_map


def resolve_matching_name(requested_name, normalized_key_map, object_description):
    """Return the actual stored name corresponding to requested_name."""

    normalized_requested_name = normalized_name(requested_name)

    if normalized_requested_name not in normalized_key_map:
        raise KeyError(
            f"{requested_name!r} was not found in {object_description}."
        )

    return normalized_key_map[normalized_requested_name]
# =====================================================================================

# In the selected output folder there must be a folder called "Module_2_pickle_files"
pickle_dir_path = os.path.join(selected_output_subfolder, "Module_2_pickle_files")

# Create path to the pickle file
path_MassContributionsInTargets_Module_2 = os.path.join(pickle_dir_path, "MassContributionsInTargets_Module_2.pkl")

# Load the pickle file
dict_mass_contributions = load_pickle(path_MassContributionsInTargets_Module_2)

#%%
# =====================================================================================
# Create an output folder for the plots that we are about to generate
module_2_plots_folder_name = "Module_2_plots"
module_2_plots_folder_path = os.path.join(selected_output_subfolder, module_2_plots_folder_name)

os.makedirs(module_2_plots_folder_path, exist_ok=True)
print(f"Created plots folder: {module_2_plots_folder_path}")

print(" ")


def plot_output_folder(plot_type, categorization=None):
    """Return the output path using Plot_type first, then categorization."""

    folder = os.path.join(
        module_2_plots_folder_path,
        f"Plot_type_{plot_type}",
    )

    if categorization is not None:
        folder = os.path.join(folder, categorization)

    return folder


def categorization_is_selected(plot_type, output_folder):
    """Check whether the categorization encoded by output_folder is selected."""

    selected_categorizations = categorization_selections[plot_type]
    categorization = Path(output_folder).name
    return categorization in selected_categorizations


#%%
#####################################################################################################################################
# The dictionary 'dict_mass_contributions' contains for a specific target compartment the mass that it received from all particle
# sources defined in this study. No one likes a plot with many colors, so we group the particle-specific sources into 
# categories.

# The Excel file 'Divide_sources_in_categories.xlsx' contains a table with a few suggestions for categorizations. You can adjust
# this too your likings. We made three types of categorizations:
    # group by product category (for which we suggest 3 levels of detail)
    # group by in use, end of life, pre-consumer
    # group by micro- and macroplastic

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Group emissions into product category. We suggest three categorizations
# 1. no categorization (each emission has its own particle properties)
df_source_product_categories_all_cats = pd.read_excel("Divide_sources_in_categories_for_module_2_output.xlsx", sheet_name = "All categories")
# 2. sub-divide into 40 categories
df_source_product_categories_40_cats = pd.read_excel("Divide_sources_in_categories_for_module_2_output.xlsx", sheet_name = "40 categories")
# Comment two of the three lines below according to how many product groups you want to distinguish
# 3. sub-divide into 10 categories
df_source_product_categories_10_cats = pd.read_excel("Divide_sources_in_categories_for_module_2_output.xlsx", sheet_name = "10 categories")
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Group emissions into "pre-consumer", "in use" and "end of life"
df_source_iu_eol             = pd.read_excel("Divide_sources_in_categories_for_module_2_output.xlsx", sheet_name = "IU & EoL categories")
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Group emissions into "micro" and "macro"
df_source_micro_macro        = pd.read_excel("Divide_sources_in_categories_for_module_2_output.xlsx", sheet_name = "Micro & macro categories")
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Put the categorizations in dictionaries
dict_source_to_product_categories_all = dict(zip(df_source_product_categories_all_cats['Source compartment'], 
                                                 df_source_product_categories_all_cats['Source category']))
dict_source_to_product_categories_40  = dict(zip(df_source_product_categories_40_cats['Source compartment'], 
                                                 df_source_product_categories_40_cats['Source category']))
dict_source_to_product_categories_10  = dict(zip(df_source_product_categories_10_cats['Source compartment'], 
                                                 df_source_product_categories_10_cats['Source category']))

dict_source_to_iu_eol                 = dict(zip(df_source_iu_eol['Source compartment'], 
                                                 df_source_iu_eol['Source category']))

dict_source_to_micro_macro            = dict(zip(df_source_micro_macro['Source compartment'], 
                                                 df_source_micro_macro['Source category']))

#%%

# Plot type 6 has no categorization subfolder.
environmental_emissions_folder = plot_output_folder(6)


#%%

#####################################################################################################################################
# FUNTION TO REGROUP MASS CONTRIBUTIONS BASED ON PROVIDED CATEGORIZATION
    
def group_mass_contributions_by_category(dict_mass_contributions, dict_source_to_category):
    grouped_dict = {}
    normalized_category_sources = create_normalized_key_map(
        keys=dict_source_to_category.keys(),
        object_description="the source-categorization workbook",
    )

    for target, sources_dict in dict_mass_contributions.items():
        grouped_dict[target] = {}

        for source, mass_array in sources_dict.items():
            category_source = resolve_matching_name(
                requested_name=source,
                normalized_key_map=normalized_category_sources,
                object_description="the source-categorization workbook",
            )

            category = dict_source_to_category[category_source]

            if category not in grouped_dict[target]:
                grouped_dict[target][category] = mass_array.copy()
            else:
                grouped_dict[target][category] += mass_array  # Sum the mass contributions of all sources in the same category

    return grouped_dict

#####################################################################################################################################
# Create new versions of the 'dict_mass_contributions' dictionary following the categorizations as defined in the Excel
# file 'Divide_sources_in_categories.xlsx':

# For categorization by product:
dict_mass_contributions_by_product_category_all = group_mass_contributions_by_category(dict_mass_contributions, 
                                                                                       dict_source_to_product_categories_all)
dict_mass_contributions_by_product_category_40  = group_mass_contributions_by_category(dict_mass_contributions, 
                                                                                       dict_source_to_product_categories_40)
dict_mass_contributions_by_product_category_10  = group_mass_contributions_by_category(dict_mass_contributions, 
                                                                                       dict_source_to_product_categories_10)

# For categorization by in use, end of life, and accidential spillage emissions:
dict_mass_contributions_by_iu_eol      = group_mass_contributions_by_category(dict_mass_contributions, dict_source_to_iu_eol)

# For categorization by mirco- and macroplastic emissions:
dict_mass_contributions_by_micro_macro = group_mass_contributions_by_category(dict_mass_contributions, dict_source_to_micro_macro)

#%%
#========================================================================================================
# Define colormaps for all categorizations
cmap_dict = {
    "Product_categories_all"     : "gist_ncar",
    "Product_categories_40"      : "nipy_spectral",
    "Product_categories_10"      : "tab10",
    "Environmental_compartments" : "Set3",
    "In_use_vs_EoL"              : ["#E69F00", "#56B4E9", "#009E73"],
    "Micro_vs_macro"             : ["#0072B2", "#D55E00"]
}

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Modelled and plotted years")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print("\nModelled years:")
print(modelled_years)

print("\nFor plot types 1, 3, and 4 only these years are shown:")
print(plot_years)

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Statistic and uncertainty")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

statistic_to_plot = "mean_std"           # "median_iqr" or "mean_std"

if (statistic_to_plot == "mean_std"):
    print("\nPlotted values are the mean values across the Monte Carlo runs. Uncertainty range is ± standard deviation.")
else:
    print("\nPlotted values are the median values across the Monte Carlo runs. Uncertainty range is the inter quartile range (25th to 75th percentile)")
    

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Names of the environmental sink compartments")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

target_code_names = ['Agricultural_soil',
                     'Natural_soil',
                     'Roadside_soil',
                     'Residential_soil',
                     'Subsurface_soil',
                     'Surface_water',  
                     'Indoor_air', 
                     'Outdoor_air'
                     ]

normalized_mass_contribution_targets = create_normalized_key_map(
    keys=dict_mass_contributions.keys(),
    object_description="MassContributionsInTargets_Module_2.pkl",
)

resolved_target_code_names = []

for requested_target in target_code_names:

    actual_target = resolve_matching_name(
        requested_name=requested_target,
        normalized_key_map=normalized_mass_contribution_targets,
        object_description="MassContributionsInTargets_Module_2.pkl",
    )

    resolved_target_code_names.append(actual_target)

    if requested_target != actual_target:
        print(
            f"Matched requested target {requested_target!r} to "
            f"mass-contribution key {actual_target!r}."
        )

target_code_names = resolved_target_code_names

print("\nEnvironmental sink compartments:", target_code_names)

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #1")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print_plot_status(1, "Making whisker bar plots for each environmental compartment for selected years... Please be patient :)")

#--------------------------------------------------------------------------------------------------------
# Folders to save
plot_type_1_folders = {
    categorization: plot_output_folder(1, categorization)
    for categorization in available_categorizations
}
#--------------------------------------------------------------------------------------------------------

#========================================================================================================
def create_df_plot_type_1(dict_mass_contributions_by_category, target, year, categories_list):
    """
    Create a dataframe for whisker bar plot for one target and one year.
    Output: DataFrame with MC runs as rows and categories as columns.
    """
    if target not in dict_mass_contributions_by_category:
        raise ValueError(f"Target compartment '{target}' not found.")

    year_int = int(year)
    n_runs = None
    dict_plot_data = {}

    for category in categories_list:
        if category in dict_mass_contributions_by_category[target]:
            df_mc = dict_mass_contributions_by_category[target][category]
            try:
                year_index = df_mc.columns.get_loc(year_int)
            except KeyError:
                raise ValueError(f"Year '{year}' not found for category '{category}'.")
            values = df_mc.iloc[:, year_index].values
            n_runs = len(values)
        else:
            values = None

        dict_plot_data[category] = values

    if n_runs is None:
        raise ValueError("No categories contained data for the requested year.")

    # Fill missing categories with NaNs
    for category in dict_plot_data:
        if dict_plot_data[category] is None:
            dict_plot_data[category] = [np.nan] * n_runs

    return pd.DataFrame(dict_plot_data)

#========================================================================================================
def plot_whisker_bars(
    dict_grouped,
    target_code_names,
    years,
    output_folder,
    statistics_to_plot="mean_std",  
    dpi=1000
):
    if (
        not make_plot_type_1
        or not categorization_is_selected(1, output_folder)
    ):
        return

    """
    Create whisker bar plots for each target compartment and year.

    statistics_to_plot:
        - "median_iqr": bars = median, whiskers = 25th–75th percentile
        - "mean_std"  : bars = mean, whiskers = ±1 standard deviation
    """

    if statistics_to_plot not in {"median_iqr", "mean_std"}:
        raise ValueError("statistics_to_plot must be 'median_iqr' or 'mean_std'")

    os.makedirs(output_folder, exist_ok=True)

    categories_list = list(next(iter(dict_grouped.values())).keys())

    # ------------------------------------------------------------------
    def compute_center_and_errors(df):
        if statistics_to_plot == "median_iqr":
            center = df.median()
            lower = center - df.quantile(0.25)
            upper = df.quantile(0.75) - center
            yerr = np.array([lower, upper])
            stat_label = "Median (IQR)"
        else:  # mean_std
            center = df.mean()
            std = df.std(axis=0, ddof=1)
            yerr = np.array([std, std])
            stat_label = "Mean ± STD"

        return center, yerr, stat_label
    # ------------------------------------------------------------------

    for target_code_name in target_code_names:
        target_nice_name = target_code_name.replace("_", " ")

        # --------------------------------------------------------------
        # Determine global y-axis limits for this target
        global_min, global_max = float("inf"), float("-inf")

        for year in years:
            df_tmp = create_df_plot_type_1(
                dict_grouped, target_code_name, year, categories_list
            )
            center, yerr, _ = compute_center_and_errors(df_tmp)

            nonzero_mask = center > 0
            ymin = (center - yerr[0])[nonzero_mask]
            ymax = (center + yerr[1])[nonzero_mask]

            if not ymin.empty:
                global_min = min(global_min, ymin.min())
                global_max = max(global_max, ymax.max())

        global_min = max(global_min * 0.8, 1e-5)
        global_max *= 1.2
        # --------------------------------------------------------------

        # --------------------------------------------------------------
        # Generate one plot per year
        for year in years:
            df_plot = create_df_plot_type_1(
                dict_grouped, target_code_name, year, categories_list
            )

            center, yerr, stat_label = compute_center_and_errors(df_plot)
            nonzero_mask = center > 0

            labels = center.index.tolist()
            x_pos = np.arange(len(labels))

            fig, ax = plt.subplots(figsize=(16, 6))

            ax.bar(
                x_pos[nonzero_mask],
                center[nonzero_mask],
                yerr=yerr[:, nonzero_mask],
                capsize=5,
                color="skyblue",
                edgecolor="black",
                linewidth=1,
                zorder=3
            )

            ax.set_xticks(x_pos)
            ax.set_xticklabels(labels, rotation=90)
            ax.set_yscale("log")
            ax.set_xlim(-0.5, len(labels) - 0.5)
            ax.set_ylim(global_min, global_max)
            ax.set_ylabel("Mass (kt)")
            ax.set_title(
                f"Plastic emissions to {target_nice_name} ({year}) — {stat_label}"
            )
            ax.grid(axis="x", color="grey", linewidth=0.5, zorder=0)
            ax.grid(axis="y", color="grey", linewidth=0.5, zorder=0)

            plt.tight_layout()

            output_filename = os.path.join(output_folder, 
                                           f"Whisker_bars_mass_contr_{target_code_name}_{statistics_to_plot}_{year}.png"
                                           )
            fig.savefig(output_filename, dpi=dpi, bbox_inches="tight")
            plt.close(fig)
        # --------------------------------------------------------------

#========================================================================================================

print_categorization_status(1, "Product_categories_all", "Making bar plots with whiskers for categorization: Product_categories_all")
plot_whisker_bars(dict_grouped       = dict_mass_contributions_by_product_category_all,
                  target_code_names  = target_code_names,
                  years              = plot_years,
                  output_folder      = plot_type_1_folders["Product_categories_all"],
                  statistics_to_plot = statistic_to_plot,
                  dpi                = 1000
                  )

print_categorization_status(1, "Product_categories_40", "Making bar plots with whiskers for categorization: Product_categories_40")
plot_whisker_bars(dict_grouped       = dict_mass_contributions_by_product_category_40,
                  target_code_names  = target_code_names,
                  years              = plot_years,
                  output_folder      = plot_type_1_folders["Product_categories_40"],
                  statistics_to_plot = statistic_to_plot,
                  dpi                = 1000
                  )

print_categorization_status(1, "Product_categories_10", "Making bar plots with whiskers for categorization: Product_categories_10")
plot_whisker_bars(dict_grouped       = dict_mass_contributions_by_product_category_10,
                  target_code_names  = target_code_names,
                  years              = plot_years,
                  output_folder      = plot_type_1_folders["Product_categories_10"],
                  statistics_to_plot = statistic_to_plot,
                  dpi                = 1000
                  )

print_categorization_status(1, "In_use_vs_EoL", "Making bar plots with whiskers for categorization: In_use_vs_EoL")
plot_whisker_bars(dict_grouped       = dict_mass_contributions_by_iu_eol,
                  target_code_names  = target_code_names,
                  years              = plot_years,
                  output_folder      = plot_type_1_folders["In_use_vs_EoL"],
                  statistics_to_plot = statistic_to_plot,
                  dpi                = 1000
                  )

print_categorization_status(1, "Micro_vs_macro", "Making bar plots with whiskers for categorization: Micro_vs_macro")
plot_whisker_bars(dict_grouped       = dict_mass_contributions_by_micro_macro,
                  target_code_names  = target_code_names,
                  years              = plot_years,
                  output_folder      = plot_type_1_folders["Micro_vs_macro"],
                  statistics_to_plot = statistic_to_plot,
                  dpi                = 1000
                  )

if make_plot_type_1:
    print("All selected whisker bar plots done!")

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #2")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print_plot_status(2, "Making stacked bar plots for each environmental compartment for all modeled years... Please be patient :)")

#--------------------------------------------------------------------------------------------------------
# Folders to save
plot_type_2_folders = {
    categorization: plot_output_folder(2, categorization)
    for categorization in available_categorizations
}
#--------------------------------------------------------------------------------------------------------

# =========================================================================================
def plot_stacked_bars(
    dict_grouped,
    target_code_names,
    output_folder,
    cmap_name="husl",
    statistics_to_plot="mean_std"
):
    """
    Create stacked bar plots for each environmental compartment and save one PNG per compartment.
    Also creates a separate legend PNG.

    statistics_to_plot : str
        - "mean_std"   : bars show mean across Monte Carlo runs
        - "median_iqr" : bars show median across Monte Carlo runs
    """

    if (
        not make_plot_type_2
        or not categorization_is_selected(2, output_folder)
    ):
        return

    if statistics_to_plot not in {"mean_std", "median_iqr"}:
        raise ValueError("statistics_to_plot must be 'mean_std' or 'median_iqr'")

    os.makedirs(output_folder, exist_ok=True)

    legend_handles = []
    legend_labels = []

    for target_code_name in target_code_names:
        target_nice_name = target_code_name.replace("_", " ")
        dict_target_data = dict_grouped.get(target_code_name, {})
        if not dict_target_data:
            continue

        all_sources = list(dict_target_data.keys())
        all_years = dict_target_data[all_sources[0]].columns

        df_values = pd.DataFrame(index=all_years, columns=all_sources)

        # --------------------------------------------------
        # Compute statistic across Monte Carlo runs
        # --------------------------------------------------
        for source, df_mc in dict_target_data.items():
            if statistics_to_plot == "mean_std":
                df_values[source] = df_mc.mean(axis=0)
            else:  # median_iqr
                df_values[source] = df_mc.median(axis=0)

        df_values = df_values.fillna(0)
        # --------------------------------------------------

        # -----------------------
        # Generate colors
        # -----------------------
        if isinstance(cmap_name, str):
            cmap_obj = plt.get_cmap(cmap_name)
            colors = [
                cmap_obj(i / (len(df_values.columns) - 1))
                for i in range(len(df_values.columns))
            ]
        elif isinstance(cmap_name, (list, tuple)):
            if len(cmap_name) < len(df_values.columns):
                raise ValueError(
                    f"Color list has {len(cmap_name)} colors but "
                    f"{len(df_values.columns)} sources."
                )
            colors = cmap_name[:len(df_values.columns)]
        else:
            raise ValueError(
                "cmap_name must be a string (colormap name) or a list/tuple of colors."
            )

        # -----------------------
        # Plot
        # -----------------------
        fig, ax = plt.subplots(figsize=(16, 6))
        ax.grid(axis="x", color="grey", linewidth=0.5, zorder=0)
        ax.grid(axis="y", color="grey", linewidth=0.5, zorder=0)

        bottom = np.zeros(len(df_values.index))
        for color, source in zip(colors, df_values.columns):
            values = df_values[source].values
            ax.bar(
                df_values.index,
                values,
                bottom=bottom,
                label=source,
                color=color,
                edgecolor="black",
                linewidth=1,
                zorder=3
            )
            bottom += values

        ax.set_ylabel("Mass (kt)")
        ax.set_xlabel("Year")

        stat_label = "Mean" if statistics_to_plot == "mean_std" else "Median"
        ax.set_title(
            f"{stat_label} plastic mass contributions to {target_nice_name}"
        )

        tick_step = max(1, len(df_values) // 10)
        ax.set_xticks(df_values.index[::tick_step])
        ax.set_xticklabels(df_values.index[::tick_step], rotation=45)

        ax.set_yscale("linear")
        y_max = df_values.sum(axis=1).max()
        ax.set_ylim(0, y_max * 1.1)

        ax.legend([], [], frameon=False)
        plt.tight_layout()

        output_filename = os.path.join(output_folder, 
                                       f"Time_series_stacked_bars_{target_code_name}_{statistics_to_plot}.png"
                                       )
        fig.savefig(output_filename, dpi=1000, bbox_inches="tight")
        plt.close(fig)

        # -----------------------
        # Store legend entries
        # -----------------------
        if not legend_labels:
            legend_handles = [
                plt.Rectangle((0, 0), 1, 1, color=color)
                for color in colors
            ]
            legend_labels = all_sources

    # -----------------------
    # Separate legend
    # -----------------------
    if legend_labels:
        fig_legend, ax_legend = plt.subplots(
            figsize=(12, max(24, len(legend_labels) * 0.14))
        )
        ax_legend.axis("off")

        ncol = 3 if len(legend_labels) > 60 else 2
        ax_legend.legend(
            legend_handles,
            legend_labels,
            loc="center",
            frameon=False,
            fontsize=10,
            ncol=ncol,
            handlelength=1.5,
            handleheight=1.0,
            columnspacing=1.2
        )

        legend_path = os.path.join(output_folder, "Legend_Plot_type_2.png")
        fig_legend.savefig(legend_path, dpi=1000, bbox_inches="tight")
        plt.close(fig_legend)
# =========================================================================================

print_categorization_status(2, "Product_categories_all", "Making stacked bar plots for categorization: Product_categories_all")
plot_stacked_bars(
    dict_grouped       = dict_mass_contributions_by_product_category_all,
    target_code_names  = target_code_names,
    output_folder      = plot_type_2_folders["Product_categories_all"],
    cmap_name          = cmap_dict["Product_categories_all"],
    statistics_to_plot = statistic_to_plot
)

print_categorization_status(2, "Product_categories_40", "Making stacked bar plots for categorization: Product_categories_40")
plot_stacked_bars(
    dict_grouped       = dict_mass_contributions_by_product_category_40,
    target_code_names  = target_code_names,
    output_folder      = plot_type_2_folders["Product_categories_40"],
    cmap_name          = cmap_dict["Product_categories_40"],
    statistics_to_plot = statistic_to_plot
)

print_categorization_status(2, "Product_categories_10", "Making stacked bar plots for categorization: Product_categories_10")
plot_stacked_bars(
    dict_grouped       = dict_mass_contributions_by_product_category_10,
    target_code_names  = target_code_names,
    output_folder      = plot_type_2_folders["Product_categories_10"],
    cmap_name          = cmap_dict["Product_categories_10"],
    statistics_to_plot = statistic_to_plot
)

print_categorization_status(2, "In_use_vs_EoL", "Making stacked bar plots for categorization: In_use_vs_EoL")
plot_stacked_bars(
    dict_grouped       = dict_mass_contributions_by_iu_eol,
    target_code_names  = target_code_names,
    output_folder      = plot_type_2_folders["In_use_vs_EoL"],
    cmap_name          = cmap_dict["In_use_vs_EoL"],
    statistics_to_plot = statistic_to_plot
)

print_categorization_status(2, "Micro_vs_macro", "Making stacked bar plots for categorization: Micro_vs_macro")
plot_stacked_bars(
    dict_grouped       = dict_mass_contributions_by_micro_macro,
    target_code_names  = target_code_names,
    output_folder      = plot_type_2_folders["Micro_vs_macro"],
    cmap_name          = cmap_dict["Micro_vs_macro"],
    statistics_to_plot = statistic_to_plot
)

if make_plot_type_2:
    print("All selected stacked bar plots done!")

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #3")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

# We regroup all environmental compartments into three main environmental groups:
#   - Soil
#   - Water
#   - Air

print_plot_status(3, "Making stacked bar plots for soil/water/air for a selection of years... Please be patient :)")

#--------------------------------------------------------------------------------------------------------
# Folders to save
plot_type_3_folders = {
    categorization: plot_output_folder(3, categorization)
    for categorization in available_categorizations
}
#--------------------------------------------------------------------------------------------------------

# ===============================================================================================
# This function computes absolute (kt) and relative (%) data for all modelled years & plots 
# grouped bars for absolute emissions for a subset of years (plot_years)

def plot_grouped_bars_abs(
    dict_grouped,
    categories,
    modelled_years,
    plot_years,
    cmap_name,
    output_folder,
    title_prefix,
    legend_filename,
    statistics_to_plot="mean_std",
    dpi=1000
):
    if (
        not make_plot_type_3
        or not categorization_is_selected(3, output_folder)
    ):
        return None, None

    """
    Compute absolute and relative emissions for all modelled_years,
    but create stacked bar plots only for plot_years.
    Returns: dict_plot_data (all years), colors dictionary
    Titles now reflect mean ± STD or median, IQR.
    Grey gridlines appear behind bars.
    """
    import os
    import matplotlib.pyplot as plt
    import numpy as np

    os.makedirs(output_folder, exist_ok=True)

    # Determine colors from cmap_name
    if isinstance(cmap_name, str):
        cmap = plt.get_cmap(cmap_name)
        colors = {cat: cmap(i / (len(categories)-1)) for i, cat in enumerate(categories)}
    else:
        colors = {cat: cmap_name[i] for i, cat in enumerate(categories)}

    # Environmental grouping
    environment_groups = {
        "Soil": [
            "Agricultural_soil", "Natural_soil", "Roadside_soil",
            "Residential_soil", "Subsurface_soil", "Industrial_soil"
        ],
        "Water": ["Surface_water", "Seawater"],
        "Air": ["Indoor_air", "Outdoor_air"]
    }

    normalized_grouped_targets = create_normalized_key_map(
        keys=dict_grouped.keys(),
        object_description="the grouped mass-contribution dictionary",
    )

    if statistics_to_plot not in {"mean_std", "median_iqr"}:
        raise ValueError("statistics_to_plot must be 'mean_std' or 'median_iqr'")

    dict_plot_data = {}

    # Compute absolute and relative values for all years
    for year_idx, year in enumerate(modelled_years):
        grouped = {env: {cat: 0.0 for cat in categories} for env in environment_groups}

        for env, comps in environment_groups.items():
            for comp in comps:

                normalized_comp = normalized_name(comp)

                if normalized_comp not in normalized_grouped_targets:
                    continue

                actual_comp = normalized_grouped_targets[normalized_comp]

                for cat in categories:
                    if cat not in dict_grouped[actual_comp]:
                        continue
                    values = (
                        dict_grouped[actual_comp][cat]
                        .iloc[:, year_idx]
                    )
                    val = values.mean() if statistics_to_plot == "mean_std" else values.median()
                    grouped[env][cat] += val

        totals = {env: sum(grouped[env].values()) or 1e-9 for env in grouped}

        dict_plot_data[year] = {
            env: {
                cat: {
                    "absolute": grouped[env][cat],
                    "relative": grouped[env][cat] / totals[env] * 100
                }
                for cat in categories
            }
            for env in grouped
        }

    # -----------------------------
    # Plot only selected years
    for year in plot_years:
        if year not in dict_plot_data:
            continue

        env_dict = dict_plot_data[year]
        fig, ax = plt.subplots(figsize=(10, 5))
        x_pos = np.arange(len(env_dict))

        for i, env in enumerate(env_dict):
            bottom = 0
            for cat in categories:
                val = env_dict[env][cat]["absolute"]
                ax.bar(x_pos[i], val, bottom=bottom, color=colors[cat], edgecolor="black")
                bottom += val

        ax.set_xticks(x_pos)
        ax.set_xticklabels(env_dict.keys())
        ax.set_ylabel("Mass (kt)")

        # Title with mean ± STD or median, IQR
        if statistics_to_plot == "mean_std":
            title = f"Mean environmental emissions in {year}"
        else:
            title = f"Median environmental emissions in {year}"
        ax.set_title(title)

        # Grey gridlines behind bars
        ax.yaxis.grid(True, color='lightgrey', linestyle='-', linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)

        fig.savefig(
            os.path.join(output_folder, f"{title_prefix.replace(' ','_')}_{year}.png"),
            dpi=dpi, bbox_inches="tight"
        )
        plt.close(fig)

    # -----------------------------
    # Legend
    fig_leg, ax_leg = plt.subplots(figsize=(12, max(24, len(categories)*0.14)))
    ax_leg.axis("off")
    handles = [plt.Rectangle((0,0),1,1,color=colors[c]) for c in categories]
    ax_leg.legend(handles, categories, frameon=False)
    fig_leg.savefig(os.path.join(output_folder, legend_filename), dpi=dpi)
    plt.close(fig_leg)

    return dict_plot_data, colors

# ===============================================================================================
# This function takes the relative (%) data that was computed for all modelled years (see the 
# function 'plot_grouped_bars'& plots grouped bars for relative emissions for a subset of years
# (plot_years)

def plot_grouped_bars_rel(
    dict_plot_data,
    colors,
    categories,
    plot_years,
    output_folder,
    title_prefix,
    legend_filename,
    dpi=1000
):
    if (
        not make_plot_type_3
        or not categorization_is_selected(3, output_folder)
    ):
        return

    """
    Plot relative stacked bars (%) using colors from absolute plot.
    Titles now: 'Environmental emissions (%) in YEAR'
    Grey gridlines behind bars.
    """
    import os
    import matplotlib.pyplot as plt
    import numpy as np

    os.makedirs(output_folder, exist_ok=True)

    for year in plot_years:
        if year not in dict_plot_data:
            continue

        env_dict = dict_plot_data[year]
        fig, ax = plt.subplots(figsize=(10, 5))
        x_pos = np.arange(len(env_dict))

        for i, env in enumerate(env_dict):
            bottom = 0
            for cat in categories:
                val = env_dict[env][cat]["relative"]
                ax.bar(x_pos[i], val, bottom=bottom, color=colors[cat], edgecolor="black")
                bottom += val

        ax.set_xticks(x_pos)
        ax.set_xticklabels(env_dict.keys())
        ax.set_ylabel("Mass contribution (%)")
        ax.set_ylim(0, 100)

        # Title
        ax.set_title(f"Environmental emissions in {year}")

        # Grey gridlines
        ax.yaxis.grid(True, color='lightgrey', linestyle='-', linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)

        fig.savefig(
            os.path.join(output_folder, f"{title_prefix.replace(' ','_')}_{year}.png"),
            dpi=dpi, bbox_inches="tight"
        )
        plt.close(fig)

    # -----------------------------
    # Legend
    fig_leg, ax_leg = plt.subplots(figsize=(12, max(24, len(categories)*0.14)))
    ax_leg.axis("off")
    handles = [plt.Rectangle((0,0),1,1,color=colors[c]) for c in categories]
    ax_leg.legend(handles, categories, frameon=False)
    fig_leg.savefig(os.path.join(output_folder, legend_filename), dpi=dpi)
    plt.close(fig_leg)

# ===============================================================================================

# Categories for each grouping
product_categories_all = list(OrderedDict.fromkeys(dict_source_to_product_categories_all.values()))
product_categories_40  = list(OrderedDict.fromkeys(dict_source_to_product_categories_40.values()))
product_categories_10  = list(OrderedDict.fromkeys(dict_source_to_product_categories_10.values()))
iu_eol_categories      = ["Pre-consumer", "In use", "End of life"]
macro_micro_categories = ["Macro (>5 mm)", "Micro (<5 mm)"]

# Product_categories_all
print_categorization_status(3, "Product_categories_all", "Making absolute and relative stacked bar plots for categorization: Product_categories_all")
plot3_data_product_all, colors_product_all = plot_grouped_bars_abs(
    dict_grouped       = dict_mass_contributions_by_product_category_all,
    categories         = product_categories_all,
    modelled_years     = modelled_years,
    plot_years         = plot_years,
    cmap_name          = cmap_dict["Product_categories_all"],
    output_folder      = plot_type_3_folders["Product_categories_all"],
    title_prefix       = "Environmental_emissions_absolute",
    legend_filename    = "Mass_contr_legend_product_all.png",
    statistics_to_plot = statistic_to_plot
)

plot_grouped_bars_rel(
    dict_plot_data  = plot3_data_product_all,
    colors          = colors_product_all,
    categories      = product_categories_all,
    plot_years      = plot_years,
    output_folder   = plot_type_3_folders["Product_categories_all"],
    title_prefix    = "Environmental_emissions_relative",
    legend_filename = "Mass_contr_legend_product_all.png"
)

# Product_categories_40
print_categorization_status(3, "Product_categories_40", "Making absolute and relative stacked bar plots for categorization: Product_categories_40")
plot3_data_product_40, colors_product_40 = plot_grouped_bars_abs(
    dict_grouped       = dict_mass_contributions_by_product_category_40,
    categories         = product_categories_40,
    modelled_years     = modelled_years,
    plot_years         = plot_years,
    cmap_name          = cmap_dict["Product_categories_40"],
    output_folder      = plot_type_3_folders["Product_categories_40"],
    title_prefix       = "Environmental_emissions_absolute",
    legend_filename    = "Mass_contr_legend_product_40.png",
    statistics_to_plot = statistic_to_plot
)

plot_grouped_bars_rel(
    dict_plot_data  = plot3_data_product_40,
    colors          = colors_product_40,
    categories      = product_categories_40,
    plot_years      = plot_years,
    output_folder   = plot_type_3_folders["Product_categories_40"],
    title_prefix    = "Environmental_emissions_relative",
    legend_filename = "Mass_contr_legend_product_40.png"
)

# Product_categories_10
print_categorization_status(3, "Product_categories_10", "Making absolute and relative stacked bar plots for categorization: Product_categories_10")
plot3_data_product_10, colors_product_10 = plot_grouped_bars_abs(
    dict_grouped       = dict_mass_contributions_by_product_category_10,
    categories         = product_categories_10,
    modelled_years     = modelled_years,
    plot_years         = plot_years,
    cmap_name          = cmap_dict["Product_categories_10"],
    output_folder      = plot_type_3_folders["Product_categories_10"],
    title_prefix       = "Environmental_emissions_absolute",
    legend_filename    = "Mass_contr_legend_product_10.png",
    statistics_to_plot = statistic_to_plot
)

plot_grouped_bars_rel(
    dict_plot_data  = plot3_data_product_10,
    colors          = colors_product_10,
    categories      = product_categories_10,
    plot_years      = plot_years,
    output_folder   = plot_type_3_folders["Product_categories_10"],
    title_prefix    = "Environmental_emissions_relative",
    legend_filename = "Mass_contr_legend_product_10.png"
)

# In_use_vs_EoL
print_categorization_status(3, "In_use_vs_EoL", "Making absolute and relative stacked bar plots for categorization: In_use_vs_EoL")
plot3_data_iu_eol, colors_iu_eol = plot_grouped_bars_abs(
    dict_grouped       = dict_mass_contributions_by_iu_eol,
    categories         = iu_eol_categories,
    modelled_years     = modelled_years,
    plot_years         = plot_years,
    cmap_name          = cmap_dict["In_use_vs_EoL"],
    output_folder      = plot_type_3_folders["In_use_vs_EoL"],
    title_prefix       = "Environmental_emissions_absolute",
    legend_filename    = "Mass_contr_legend_iu_eol.png",
    statistics_to_plot = statistic_to_plot
)

plot_grouped_bars_rel(
    dict_plot_data  = plot3_data_iu_eol,
    colors          = colors_iu_eol,
    categories      = iu_eol_categories,
    plot_years      = plot_years,
    output_folder   = plot_type_3_folders["In_use_vs_EoL"],
    title_prefix    = "Environmental_emissions_relative",
    legend_filename = "Mass_contr_legend_iu_eol.png"
)

# Micro_vs_macro
print_categorization_status(3, "Micro_vs_macro", "Making absolute and relative stacked bar plots for categorization: Micro_vs_macro")
plot3_data_micro_macro, colors_micro_macro = plot_grouped_bars_abs(
    dict_grouped       = dict_mass_contributions_by_micro_macro,
    categories         = macro_micro_categories,
    modelled_years     = modelled_years,
    plot_years         = plot_years,
    cmap_name          = cmap_dict["Micro_vs_macro"],
    output_folder      = plot_type_3_folders["Micro_vs_macro"],
    title_prefix       = "Environmental_emissions_absolute",
    legend_filename    = "Mass_contr_legend_macro_micro.png",
    statistics_to_plot = statistic_to_plot
)

plot_grouped_bars_rel(
    dict_plot_data  = plot3_data_micro_macro,
    colors          = colors_micro_macro,
    categories      = macro_micro_categories,
    plot_years      = plot_years,
    output_folder   = plot_type_3_folders["Micro_vs_macro"],
    title_prefix    = "Environmental_emissions_relative",
    legend_filename = "Mass_contr_legend_macro_micro.png"
)

if make_plot_type_3:
    print("All selected stacked bar plots for soil/water/air done!")

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #4")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print_plot_status(4, "Making violin plots for total emissions to the entire environment for selected years... Please be patient :)")

# =========================================================================================
def plot_violins(
    dict_mass_contributions_by_product_category,
    years,
    output_folder,
    log_x=False
):
    if (
        not make_plot_type_4
        or not categorization_is_selected(4, output_folder)
    ):
        return

    """
    Plot violin plots of total mass per product category across selected years.
    Saves one PNG per year: Violin_Total_env_emissions_{year}.png
    """

    # Extract all product categories
    sample_compartment = next(iter(dict_mass_contributions_by_product_category.values()))
    product_categories = list(sample_compartment.keys())
    product_categories.sort()

    # Loop over years to save one plot per year
    for year in years:
        # Prepare DataFrame for this year
        df_long = pd.DataFrame(columns=["Product category", "Mass (kt)"])
        for category in product_categories:
            mass_values = []
            for compartment, comp_dict in dict_mass_contributions_by_product_category.items():
                if category in comp_dict and year in comp_dict[category].columns:
                    mass_values.append(comp_dict[category][year].values)
            if mass_values:
                total_mass = np.sum(np.column_stack(mass_values), axis=1)
                df_long = pd.concat([df_long, pd.DataFrame({
                    "Product category": [category]*len(total_mass),
                    "Mass (kt)": total_mass
                })], ignore_index=True)

        # Plotting
        plt.figure(figsize=(12, 6))
        ax = sns.violinplot(
            data=df_long,
            x="Mass (kt)",
            y="Product category",
            color='skyblue',  # single color per year
            inner="quartile",
            cut=0
        )

        # Labels and formatting
        ax.set_ylabel("")
        if log_x:
            ax.set_xscale("log")
            
        ax.grid(axis='x', color='grey', linewidth=0.5, zorder=0)
        ax.grid(axis='y', color='grey', linewidth=0.5, zorder=0)
        
        plt.xlabel("Mass (kt)")
        plt.title(f"Emissions to environment – {year}")
        plt.tight_layout()

        # Save PNG for this year
        png_filename = os.path.join(output_folder, f"Violin_Total_env_emissions_{year}.png")
        plt.savefig(png_filename, dpi=1000)
        plt.close()


# =========================================================================================

# Define Plot_type_4 folders
product_categories_all_plot4_folder = plot_output_folder(4, "Product_categories_all")
product_categories_40_plot4_folder  = plot_output_folder(4, "Product_categories_40")
product_categories_10_plot4_folder  = plot_output_folder(4, "Product_categories_10")
in_use_vs_eol_plot4_folder          = plot_output_folder(4, "In_use_vs_EoL")
micro_vs_macro_plot4_folder         = plot_output_folder(4, "Micro_vs_macro")


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# CALLING THE plot_violins FUNCTION FOR THE THREE PRODUCT CATEGORIZATIONS

#-----------------------------------------------------------------------------------------
print_categorization_status(4, "Product_categories_all", "Making violin plots for categorization: Product_categories_all")
plot_violins(dict_mass_contributions_by_product_category = dict_mass_contributions_by_product_category_all,
             years                                       = plot_years,
             output_folder                               = product_categories_all_plot4_folder,
             log_x                                       = True
             )

print_categorization_status(4, "Product_categories_40", "Making violin plots for categorization: Product_categories_40")
plot_violins(dict_mass_contributions_by_product_category = dict_mass_contributions_by_product_category_40,
             years                                       = plot_years,
             output_folder                               = product_categories_40_plot4_folder,
             log_x                                       = True
             )

print_categorization_status(4, "Product_categories_10", "Making violin plots for categorization: Product_categories_10")
plot_violins(dict_mass_contributions_by_product_category = dict_mass_contributions_by_product_category_10,
             years                                       = plot_years,
             output_folder                               = product_categories_10_plot4_folder,
             log_x                                       = True
             )

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# CALLING THE plot_violins FUNCTION FOR THE IN USE VS EOL CATEGORIZATION

print_categorization_status(4, "In_use_vs_EoL", "Making violin plots for categorization: In_use_vs_EoL")
plot_violins(dict_mass_contributions_by_product_category = dict_mass_contributions_by_iu_eol,
             years                                       = plot_years,
             output_folder                               = in_use_vs_eol_plot4_folder,
             log_x                                       = True
             )

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# CALLING THE plot_violins FUNCTION FOR THE MACRO VS MICRO CATEGORIZATION

print_categorization_status(4, "Micro_vs_macro", "Making violin plots for categorization: Micro_vs_macro")
plot_violins(dict_mass_contributions_by_product_category = dict_mass_contributions_by_micro_macro,
             years                                       = plot_years,
             output_folder                               = micro_vs_macro_plot4_folder,
             log_x                                       = True
             )

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

if make_plot_type_4:
    print("All selected violin plots for total emissions to the entire environment done!")


#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #5")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print_plot_status(5, "Making time series line plots for emissions to environmental compartments... Please be patient :)")

#--------------------------------------------------------------------------------------------------------
# Folders to save
plot_type_5_folders = {
    categorization: plot_output_folder(5, categorization)
    for categorization in available_categorizations
}
#--------------------------------------------------------------------------------------------------------

# =========================================================================================
def plot_timeseries_curve_and_uncertainty(
    dict_grouped,
    target_code_names,
    output_folder,
    categories_list=None,
    statistics_to_plot="mean_std",
    ncols=2,
    figsize=(15, 20),
    cmap_name="tab10",
    tick_step=10,
    dpi=1000,
    legend_fontsize=18,
    xtick_fontsize=15,
    ytick_fontsize=15
):
    if (
        not make_plot_type_5
        or not categorization_is_selected(5, output_folder)
    ):
        return None

    """
    Multi-panel line plots of central tendency with uncertainty bands.
    Returns the data used for plotting for Excel export.
    """

    if statistics_to_plot not in {"mean_std", "median_iqr"}:
        raise ValueError("statistics_to_plot must be 'mean_std' or 'median_iqr'")

    os.makedirs(output_folder, exist_ok=True)

    # Determine categories if not provided
    first_target = next(iter(dict_grouped))
    years = dict_grouped[first_target][next(iter(dict_grouped[first_target]))].columns.astype(int).tolist()
    if categories_list is None:
        categories_list = list(dict_grouped[first_target].keys())

    # Prepare colors
    if isinstance(cmap_name, str):
        cmap = plt.get_cmap(cmap_name)
        colors = {cat: cmap(i / (len(categories_list)-1)) for i, cat in enumerate(categories_list)}
    elif isinstance(cmap_name, (list, tuple)):
        colors = {cat: cmap_name[i] for i, cat in enumerate(categories_list)}
    else:
        raise ValueError("cmap_name must be a string or list/tuple of colors.")

    # Set up figure
    n_targets = len(target_code_names)
    nrows = int(np.ceil(n_targets / ncols))
    fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=figsize, sharex=False, sharey=False)
    axes = np.array(axes).reshape(-1)

    handles_dict = {}
    dict_plot_data = {}  # <-- stores all targets and categories with central/lower/upper

    # Main plotting loop
    for ax_idx, target in enumerate(target_code_names):
        ax = axes[ax_idx]

        if target not in dict_grouped:
            ax.axis("off")
            continue

        dict_target = dict_grouped[target]
        dict_plot_data[target] = {}

        for category in categories_list:
            if category not in dict_target:
                continue

            df_cat = dict_target[category]
            df_cat.columns = df_cat.columns.astype(int)
            years_to_plot = [y for y in years if y in df_cat.columns]
            if not years_to_plot:
                continue

            # Central tendency and uncertainty
            if statistics_to_plot == "median_iqr":
                central = df_cat.median(axis=0)
                lower = df_cat.quantile(0.25, axis=0)
                upper = df_cat.quantile(0.75, axis=0)
            else:  # mean_std
                central = df_cat.mean(axis=0)
                std_vals = df_cat.std(axis=0)
                lower = np.maximum(central - std_vals, 0)
                upper = central + std_vals

            central_vals = central.reindex(years_to_plot).values
            lower_vals = lower.reindex(years_to_plot).values
            upper_vals = upper.reindex(years_to_plot).values

            # Store for Excel export
            dict_plot_data[target][category] = {
                "central": central.reindex(years_to_plot),
                "lower": lower.reindex(years_to_plot),
                "upper": upper.reindex(years_to_plot)
            }

            # Plot
            line, = ax.plot(years_to_plot, central_vals, color=colors[category], linewidth=2, label=category)
            ax.fill_between(years_to_plot, lower_vals, upper_vals, color=colors[category], alpha=0.3)

            if category not in handles_dict:
                handles_dict[category] = line

        # Axis formatting
        label = target.replace("_", " ")

        ax.text(
            0.02, 0.95, label,
            transform=ax.transAxes, fontsize=18, fontweight="bold",
            va="top", ha="left", bbox=dict(facecolor="white", edgecolor="black", pad=5)
        )

        ax.set_ylabel("Mass (kt)", fontsize=18)
        ax.grid(axis="x", color="grey", linewidth=0.5)
        ax.grid(axis="y", color="grey", linewidth=0.5)
        ax.set_xticks(years[::tick_step])
        ax.set_xlim(years[0], years[-1])
        ax.tick_params(axis="x", labelsize = xtick_fontsize, pad = 10)
        ax.tick_params(axis="y", labelsize=ytick_fontsize)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.2f}"))
        ax.set_ylim(0, ax.get_ylim()[1])

    # Hide unused axes
    for j in range(ax_idx + 1, len(axes)):
        axes[j].axis("off")

 
    # Create the legend
    plt.tight_layout(rect=[0, 0.12, 1, 1])
    fig.legend(
        handles_dict.values(), handles_dict.keys(),
        loc="lower center", ncol=3, fontsize=legend_fontsize,
        frameon=False, bbox_to_anchor=(0.5, 0.02), handlelength=2
    )

    # Save figure
    safe_stat = statistics_to_plot
    filename = f"Timeseries_environmental_emissions_{safe_stat}.png"
    save_path = os.path.join(output_folder, filename)
    fig.savefig(save_path, bbox_inches="tight", dpi=dpi)
    plt.close(fig)

    return dict_plot_data
# =========================================================================================

print_categorization_status(5, "Product_categories_all", "Making time-series plots for categorization: Product_categories_all")
plot5_data_all = plot_timeseries_curve_and_uncertainty(dict_grouped      = dict_mass_contributions_by_product_category_all,
                                                       target_code_names = target_code_names,
                                                       output_folder     = plot_type_5_folders["Product_categories_all"],
                                                       statistics_to_plot= statistic_to_plot,
                                                       cmap_name         = cmap_dict["Product_categories_all"],
                                                       dpi               = 1000
                                                       )

print_categorization_status(5, "Product_categories_40", "Making time-series plots for categorization: Product_categories_40")
plot5_data_40 = plot_timeseries_curve_and_uncertainty(dict_grouped      = dict_mass_contributions_by_product_category_40,
                                                      target_code_names = target_code_names,
                                                      output_folder     = plot_type_5_folders["Product_categories_40"],
                                                      statistics_to_plot= statistic_to_plot,
                                                      cmap_name         = cmap_dict["Product_categories_40"],
                                                      dpi               = 1000
                                                      )

print_categorization_status(5, "Product_categories_10", "Making time-series plots for categorization: Product_categories_10")
plot5_data_10 = plot_timeseries_curve_and_uncertainty(dict_grouped      = dict_mass_contributions_by_product_category_10,
                                                      target_code_names = target_code_names,
                                                      output_folder     = plot_type_5_folders["Product_categories_10"],
                                                      statistics_to_plot= statistic_to_plot,
                                                      cmap_name         = cmap_dict["Product_categories_10"],
                                                      dpi               = 1000
                                                      )

print_categorization_status(5, "In_use_vs_EoL", "Making time-series plots for categorization: In_use_vs_EoL")
plot5_data_iu_eol = plot_timeseries_curve_and_uncertainty(dict_grouped      = dict_mass_contributions_by_iu_eol,
                                                          target_code_names = target_code_names,
                                                          output_folder     = plot_type_5_folders["In_use_vs_EoL"],
                                                          categories_list   = ["In use", "End of life", "Pre-consumer"],
                                                          statistics_to_plot= statistic_to_plot,
                                                          cmap_name         = cmap_dict["In_use_vs_EoL"],
                                                          dpi               = 1000
                                                          )

print_categorization_status(5, "Micro_vs_macro", "Making time-series plots for categorization: Micro_vs_macro")
plot5_data_micro_macro = plot_timeseries_curve_and_uncertainty(dict_grouped      = dict_mass_contributions_by_micro_macro,
                                                               target_code_names = target_code_names,
                                                               output_folder     = plot_type_5_folders["Micro_vs_macro"],
                                                               categories_list   = ["Macro (>5 mm)", "Micro (<5 mm)"],
                                                               statistics_to_plot= statistic_to_plot,
                                                               cmap_name         = cmap_dict["Micro_vs_macro"],
                                                               dpi               = 1000
                                                               )

if make_plot_type_5:
    print("All selected time-series line plots done!")
    
#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #6")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print_plot_status(6, "Making time-series stacked area plot showing environmental emissions... Please be patient :)")

def plot_stacked_area_mass_contributions(
    dict_mass_contributions,
    statistics_to_plot="mean_std",
    save_folder=None,
    filename="Stacked_area_plot_environmental_emissions.png",
    force_calculation=False
):
    if not (make_plot_type_6 or force_calculation):
        return None, None

    """
    Compute aggregated environmental mass emissions per target compartment
    and plot a stacked area chart.

    Parameters
    ----------
    dict_mass_contributions : dict
        Structure:
            dict[target][source] = DataFrame (Monte Carlo runs × years)

    statistics_to_plot : str
        "mean_std" or "median_iqr"

    save_folder : str, optional
        Path to folder where the plot will be saved. If None, plot is not saved.

    filename : str, optional
        Name of the output figure file.

    Returns
    -------
    df_plot : pandas.DataFrame
        Index   = years
        Columns = target compartments
        Values  = mean or median (depending on statistics_to_plot)

    summed_runs_per_target : dict
        summed_runs_per_target[target] = DataFrame (MC runs × years)
    """

    if statistics_to_plot not in {"mean_std", "median_iqr"}:
        raise ValueError("statistics_to_plot must be 'mean_std' or 'median_iqr'")

    # -------------------------------------------------
    # 1) Aggregate Monte Carlo runs per target
    # -------------------------------------------------
    summed_runs_per_target = {}
    results = {}

    for target, sources_dict in dict_mass_contributions.items():

        summed_runs = None
        for df in sources_dict.values():
            summed_runs = df.copy() if summed_runs is None else summed_runs + df

        summed_runs_per_target[target] = summed_runs

        # Central statistic for plotting
        if statistics_to_plot == "mean_std":
            stat_series = summed_runs.mean(axis=0)
        else:  # median_iqr
            stat_series = summed_runs.median(axis=0)

        results[target] = stat_series

    # DataFrame used for plotting
    df_plot = pd.DataFrame(results)
    df_plot.index = df_plot.index.astype(int)

    # -------------------------------------------------
    # 2) Create stacked area plot with black edges
    # -------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 6))

    # Legend labels
    legend_labels = [target.replace("_", " ") for target in df_plot.columns]

    # Colors
    cmap_name = cmap_dict["Environmental_compartments"]

    if isinstance(cmap_name, str):
        cmap = plt.get_cmap(cmap_name)
        colors = cmap(np.linspace(0, 1, len(df_plot.columns)))
    else:
        colors = cmap_name

    # Draw stacked layers
    bottom = np.zeros(len(df_plot.index))
    for i, col in enumerate(df_plot.columns):
        values = df_plot[col].values
        ax.fill_between(
            df_plot.index,
            bottom,
            bottom + values,
            facecolor=colors[i % len(colors)],
            edgecolor="black",
            linewidth=1,
            zorder=3
        )
        bottom += values

    # Legend
    ax.legend(
        legend_labels,
        loc="upper left",
        fontsize=15,
        framealpha=1,
        facecolor="white"
    )

    # Labels
    ax.set_ylabel("Mass emitted (kt)", fontsize=18, labelpad=15)

    # Gridlines
    ax.grid(axis="x", color="grey", linewidth=0.5, zorder=0)
    ax.grid(axis="y", color="grey", linewidth=0.5, zorder=0)

    # Axis limits
    ax.set_xlim(df_plot.index.min(), df_plot.index.max())
    ax.set_ylim(0, df_plot.sum(axis=1).max())

    # X ticks every 10 years
    years = df_plot.index
    ax.set_xticks(range(years.min(), years.max() + 1, 10))

    # Tick formatting
    ax.tick_params(axis="x", labelsize=15, pad=10)
    ax.tick_params(axis="y", labelsize=15)

    plt.tight_layout()

    # -------------------------------------------------
    # 3) Save figure if requested
    # -------------------------------------------------
    if save_folder is not None:
        os.makedirs(save_folder, exist_ok=True)
        save_path = os.path.join(save_folder, filename)
        fig.savefig(save_path, dpi=1000, bbox_inches="tight")
        plt.close(fig)
    else:
        plt.close(fig)

    return df_plot, summed_runs_per_target
# =========================================================================================

if make_plot_type_6:
    print("- Making stacked area plot for environmental emissions")
df_env_emissions, summed_runs_env = plot_stacked_area_mass_contributions(dict_mass_contributions = dict_mass_contributions,
                                                                         statistics_to_plot      = statistic_to_plot,
                                                                         save_folder             = environmental_emissions_folder,
                                                                         filename                = "Stacked_area_plot_environmental_emissions.png"
                                                                         )

if make_plot_type_6:
    print("Stacked area plot for environmental emissions done!")

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot #7")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

print_plot_status(7, "Making time-series stacked area plots showing environmental emissions for different types of emissions... Please be patient :)")

#--------------------------------------------------------------------------------------------------------
# Folders to save
plot_type_7_folders = {
    categorization: plot_output_folder(7, categorization)
    for categorization in available_categorizations
}
#--------------------------------------------------------------------------------------------------------

# =========================================================================================
def plot_stacked_area_mass_contributions_by_type(
    dict_mass_contributions_by_type,
    statistics_to_plot,
    save_folder=None,
    filename="stacked_area_emissions_by_type.png",
    cmap=None,
    dpi=1000,
    make_plot=True,
    force_calculation=False
):
    if not force_calculation and (
        not make_plot_type_7
        or not categorization_is_selected(7, save_folder)
    ):
        return None, None

    """
    Plot Type 7 – stacked area plot of environmental emissions by emission type.
    Fully aligned with Plot Type 6 logic. Can skip plotting with make_plot=False.

    Parameters
    ----------
    dict_mass_contributions_by_type : dict
        Structure: dict[target][emission_type] = DataFrame (MC runs x years)
    statistics_to_plot : str
        Either "mean_std" or "median_iqr".
    save_folder : str, optional
        Folder where the plot will be saved.
    filename : str
        Output filename.
    cmap : str or list, optional
        Colormap name or explicit list of colors.
    dpi : int
        DPI for saving the plot.
    make_plot : bool
        If True, the stacked area plot is generated and saved. If False, skip plotting.

    Returns
    -------
    df_plot : DataFrame
        Central values (years x emission types)
    summed_runs_per_type : dict
        summed_runs_per_type[emission_type] = DataFrame (MC runs x years)
    """

    if statistics_to_plot not in {"mean_std", "median_iqr"}:
        raise ValueError("statistics_to_plot must be 'mean_std' or 'median_iqr'")

    # -------------------------------------------------
    # Determine emission types from first target
    # -------------------------------------------------
    first_target = next(iter(dict_mass_contributions_by_type))
    emission_types = list(dict_mass_contributions_by_type[first_target].keys())

    summed_runs_per_type = {}
    central_results = {}

    # -------------------------------------------------
    # Aggregate MC runs per emission type
    # -------------------------------------------------
    for emission_type in emission_types:
        summed_runs = None
        for target, type_dict in dict_mass_contributions_by_type.items():
            df = type_dict[emission_type]
            summed_runs = df.copy() if summed_runs is None else summed_runs + df

        summed_runs_per_type[emission_type] = summed_runs

        if statistics_to_plot == "mean_std":
            central_results[emission_type] = summed_runs.mean(axis=0)
        else:  # median_iqr
            central_results[emission_type] = summed_runs.median(axis=0)

    df_plot = pd.DataFrame(central_results)

    # -------------------------------------------------
    # Plot (skip if make_plot=False)
    # -------------------------------------------------
    if make_plot:
        fig, ax = plt.subplots(figsize=(10, 6))

        # Colors
        if isinstance(cmap, str):
            cmap_obj = plt.get_cmap(cmap)
            colors = cmap_obj(np.linspace(0, 1, len(df_plot.columns)))
        elif isinstance(cmap, list):
            colors = cmap
        else:
            colors = plt.cm.tab10.colors

        bottom = np.zeros(len(df_plot.index))
        for i, col in enumerate(df_plot.columns):
            values = df_plot[col].values
            ax.fill_between(
                df_plot.index,
                bottom,
                bottom + values,
                facecolor=colors[i % len(colors)],
                edgecolor="black",
                linewidth=1
            )
            bottom += values

        legend_labels = [c.replace("_", " ") for c in df_plot.columns]
        ax.legend(legend_labels, loc="upper left", fontsize=15, framealpha=1)

        ax.set_ylabel("Mass emitted (kt)", fontsize=18)
        ax.grid(axis="x", color="grey", linewidth=0.5)
        ax.grid(axis="y", color="grey", linewidth=0.5)

        ax.set_xlim(df_plot.index.min(), df_plot.index.max())
        ax.set_ylim(0, df_plot.sum(axis=1).max())

        years = df_plot.index.astype(int)
        ax.set_xticks(range(years.min(), years.max() + 1, 10))
        ax.tick_params(axis="x", labelsize=15, pad=10)
        ax.tick_params(axis="y", labelsize=15)

        plt.tight_layout()

        if save_folder is not None:
            os.makedirs(save_folder, exist_ok=True)
            fig.savefig(os.path.join(save_folder, filename), dpi=dpi, bbox_inches="tight")
            plt.close(fig)
        else:
            plt.close(fig)

    return df_plot, summed_runs_per_type

# =========================================================================================

print_categorization_status(7, "Product_categories_all", "Making stacked area plot for categorization: Product_categories_all")
df_all, summed_all = plot_stacked_area_mass_contributions_by_type(dict_mass_contributions_by_type = dict_mass_contributions_by_product_category_all,
                                                                  statistics_to_plot              = statistic_to_plot,
                                                                  save_folder                     = None,  # skip plotting
                                                                  filename                        = f"Stacked_area_Product_categories_all_{statistic_to_plot}.png",
                                                                  cmap                            = cmap_dict["Product_categories_all"]
                                                                  )

print_categorization_status(7, "Product_categories_40", "Making stacked area plot for categorization: Product_categories_40")
df_40, summed_40 = plot_stacked_area_mass_contributions_by_type(dict_mass_contributions_by_type = dict_mass_contributions_by_product_category_40,
                                                                statistics_to_plot              = statistic_to_plot,
                                                                save_folder                     = None,  # skip plotting
                                                                filename                        = f"Stacked_area_Product_categories_40_{statistic_to_plot}.png",
                                                                cmap                            = cmap_dict["Product_categories_40"]
                                                                )

print_categorization_status(7, "Product_categories_10", "Making stacked area plot for categorization: Product_categories_10")
df_10, summed_10 = plot_stacked_area_mass_contributions_by_type(dict_mass_contributions_by_type = dict_mass_contributions_by_product_category_10,
                                                                statistics_to_plot              = statistic_to_plot,
                                                                save_folder                     = plot_type_7_folders["Product_categories_10"],
                                                                filename                        = f"Stacked_area_Product_categories_10_{statistic_to_plot}.png",
                                                                cmap                            = cmap_dict["Product_categories_10"]
                                                                )

print_categorization_status(7, "In_use_vs_EoL", "Making stacked area plot for categorization: In_use_vs_EoL")
df_iu_eol, summed_iu_eol = plot_stacked_area_mass_contributions_by_type(dict_mass_contributions_by_type = dict_mass_contributions_by_iu_eol,
                                                                        statistics_to_plot              = statistic_to_plot,
                                                                        save_folder                     = plot_type_7_folders["In_use_vs_EoL"],
                                                                        filename                        = f"Stacked_area_In_use_vs_EoL_{statistic_to_plot}.png",
                                                                        cmap                            = cmap_dict["In_use_vs_EoL"]
                                                                        )

print_categorization_status(7, "Micro_vs_macro", "Making stacked area plot for categorization: Micro_vs_macro")
df_micro_macro, summed_micro_macro = plot_stacked_area_mass_contributions_by_type(dict_mass_contributions_by_type = dict_mass_contributions_by_micro_macro,
                                                                                  statistics_to_plot              = statistic_to_plot,
                                                                                  save_folder                     = plot_type_7_folders["Micro_vs_macro"],
                                                                                  filename                        = f"Stacked_area_Micro_vs_macro_{statistic_to_plot}.png",
                                                                                  cmap                            = cmap_dict["Micro_vs_macro"]
                                                                                  )

if make_plot_type_7:
    print("All selected stacked area plots by emission type done!")

#%%
print(" ")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("Plot combined figure")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

if make_combined_4_panel_stacked_area_plots:
    print("\nMaking a combined plot of type 6 and three type 7 plots into one 4-panel figure... Please be patient :)")
else:
    print("\nSkipped")

# Path to save the combined 4-panel stacked area plot
combined_plot_folder = os.path.join(
    module_2_plots_folder_path,
    "Combined_4_panel_stacked_area_plots",
)
combined_output_file = os.path.join(
    combined_plot_folder,
    "Combined_4_panel_stacked_area_plots.png",
)

def plot_four_panel_stacked_area_plot_with_legends(
    dict_type6,
    dict_type7_1,
    dict_type7_2,
    dict_type7_3,
    statistic="mean_std",
    output_path=None,
    figsize=(18, 14),
    panel_letters=["A","B","C","D"],
    titles=None,
    letter_fontsize=25,
    title_fontsize=25,
    cmap_dict=None,
    legend_fontsize=15,
    legend_cols=3,
    vertical_offset=0.08
):
    if not make_combined_4_panel_stacked_area_plots:
        return

    os.makedirs(Path(output_path).parent, exist_ok=True)

    """
    Create a 2x2 figure with four stacked area plots, each with its own legend,
    panel letter, and title aligned on the same line.
    """
    fig, axes = plt.subplots(2, 2, figsize=figsize)
    axes = axes.flatten()

    # --- Panel A ---
    df_plot_a, _ = plot_stacked_area_mass_contributions(
        dict_mass_contributions=dict_type6,
        statistics_to_plot=statistic,
        save_folder=None,
        force_calculation=True
    )

    # --- Panels B-D ---
    dicts_type7 = [dict_type7_1, dict_type7_2, dict_type7_3]
    dfs_type7 = [
        plot_stacked_area_mass_contributions_by_type(
            dict_mass_contributions_by_type=d,
            statistics_to_plot=statistic,
            save_folder=None,
            force_calculation=True
        )[0]  # <-- take only the df_plot, ignore summed_runs_per_type
        for d in dicts_type7
    ]

    plot_data = [df_plot_a] + dfs_type7
    plot_cmaps = [
        cmap_dict["Environmental_compartments"],
        cmap_dict["Product_categories_10"],
        cmap_dict["In_use_vs_EoL"],
        cmap_dict["Micro_vs_macro"]
    ]

    # --- Plotting loop ---
    for i, ax in enumerate(axes):
        df_plot = plot_data[i]
        cmap = plot_cmaps[i]

        # Colors
        if isinstance(cmap, str):
            cmap_obj = plt.get_cmap(cmap)
            colors = [cmap_obj(j/(len(df_plot.columns)-1)) for j in range(len(df_plot.columns))]
        elif isinstance(cmap, list):
            colors = cmap[:len(df_plot.columns)]
        else:
            raise TypeError("cmap must be a string or list")

        # Draw stacked areas
        bottom = np.zeros(len(df_plot.index))
        for j, col in enumerate(df_plot.columns):
            vals = df_plot[col].values
            ax.fill_between(df_plot.index, bottom, bottom + vals,
                            facecolor=colors[j % len(colors)],
                            edgecolor='black', linewidth=1, zorder=3)
            bottom += vals

        ax.set_ylim(bottom=0)
        ax.set_xlim(df_plot.index.min(), df_plot.index.max())
        ax.margins(x=0)

        # Panel letter + title
        full_text = panel_letters[i]
        if titles is not None:
            full_text += f"  {titles[i]}"
        ax.text(0, 1.03, full_text, transform=ax.transAxes,
                fontsize=title_fontsize, fontweight="bold",
                va="bottom", ha="left", zorder=10, clip_on=False)

        # Legend
        labels = [c.replace("_"," ") for c in df_plot.columns]
        handles = [Rectangle((0,0),1,1, facecolor=colors[j], edgecolor='black', linewidth=0.8)
                   for j in range(len(df_plot.columns))]
        if i < 2:
            # Draw grid behind the legend and stacked areas in front of it.
            legend = ax.legend(
                handles, labels, loc="upper left", fontsize=legend_fontsize,
                ncol=2, frameon=True, facecolor="white", framealpha=1,
                edgecolor="grey", columnspacing=0.8, handletextpad=0.4
            )
            legend.set_zorder(2)
        else:
            ax.legend(handles, labels, loc="upper left", fontsize=legend_fontsize, ncol=1,
                      frameon=True, facecolor="white", framealpha=1, edgecolor="grey")

        # Axes labels and grid
        ax.set_ylabel("Mass emitted (kt)", fontsize=18, labelpad=10)
        ax.grid(axis='x', color='grey', linewidth=0.5, zorder=0)
        ax.grid(axis='y', color='grey', linewidth=0.5, zorder=0)
        ax.set_xticks(range(df_plot.index.min(), df_plot.index.max()+1, 10))
        ax.tick_params(axis='x', labelsize=15, pad=10)
        ax.tick_params(axis='y', labelsize=15)

    fig.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.05,
                        hspace=0.25, wspace=0.15)

    if output_path is not None:
        fig.savefig(output_path, dpi=1000, bbox_inches='tight')
        plt.close(fig)

#==============================================================================
plot_four_panel_stacked_area_plot_with_legends(dict_type6    = dict_mass_contributions,
                                               dict_type7_1  = dict_mass_contributions_by_product_category_10,
                                               dict_type7_2  = dict_mass_contributions_by_iu_eol,
                                               dict_type7_3  = dict_mass_contributions_by_micro_macro,
                                               statistic     = statistic_to_plot,        # "mean_std" or "median_iqr"
                                               output_path   = combined_output_file,
                                               figsize       = (18, 10),
                                               panel_letters = ["(A)", "(B)", "(C)", "(D)"],
                                               titles        = ["Environment",
                                                                "Source",
                                                                "Emission type",
                                                                "Size class"],
                                               letter_fontsize = 20,
                                               title_fontsize  = 18,
                                               cmap_dict     = cmap_dict,
                                               legend_fontsize = 15,
                                               vertical_offset = 0.05
                                               )
#==============================================================================

print("\n~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
#%%
#######################################################################################################################
#######################################################################################################################
# Saving the grouped dictionaries
#######################################################################################################################
#######################################################################################################################

# Define names for the pickle files in which the dict_mass_contribution dictionaries must be saved
name_by_product_category_all = "MassContr_grouped_by_Prod_Cat_all_Mod_2.pkl"
name_by_product_category_40  = "MassContr_grouped_by_Prod_Cat_40_Mod_2.pkl"
name_by_product_category_10  = "MassContr_grouped_by_Prod_Cat_10_Mod_2.pkl"
name_by_iu_eol               = "MassContr_grouped_by_IU_EoL_Mod_2.pkl"
name_by_micro_macro          = "MassContr_grouped_by_Micro_Macro_Mod_2.pkl"

# Map each file name to the corresponding dictionary
dicts_to_save = {
    name_by_product_category_all: dict_mass_contributions_by_product_category_all,
    name_by_product_category_40:  dict_mass_contributions_by_product_category_40,
    name_by_product_category_10:  dict_mass_contributions_by_product_category_10,
    name_by_iu_eol:               dict_mass_contributions_by_iu_eol,
    name_by_micro_macro:          dict_mass_contributions_by_micro_macro
}

path_grouped_mass_contr_dicts = os.path.join(pickle_dir_path, "Grouped_MassContributions_pickles")

# Create subfolder for grouped dictionaries if it does not exist
os.makedirs(path_grouped_mass_contr_dicts, exist_ok=True)

# Loop through and save all pickle files
for filename, dictionary in dicts_to_save.items():
    filepath = os.path.join(path_grouped_mass_contr_dicts, filename)
    with open(filepath, "wb") as f:
        pickle.dump(dictionary, f)

#%%
print("#############################################################################################################################")
print("#############################################################################################################################")
print("Storing the plotted values in Excel tables")
print("#############################################################################################################################")
print("#############################################################################################################################")

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 1")
if make_plot_type_1:
    print("Data from the bar plots with whiskers can be found in the Excel files saved in the Plot type 5 folders")
else:
    print("Skipped")
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 2")
if make_plot_type_2:
    print("Data from the time-series stacked bars can be found in the Excel files saved in the Plot type 5 folders")
else:
    print("Skipped")
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 3")
if not make_plot_type_3:
    print("Skipped")

import pandas as pd
import os

# ===============================================================================================
def export_plot_type_3_to_excel(
    dict_plot_data,
    categories,
    output_folder,
    statistics_to_plot="mean_std",
    filename="Plot_type_3_data.xlsx"
):
    if (
        not make_plot_type_3
        or not categorization_is_selected(3, output_folder)
    ):
        return

    """
    Export Plot Type 3 data to Excel in long format with formatting and automatic column widths.
    Absolute sheet: "(kt)" added to all category columns
    Relative sheet: "(%)" added to all category columns
    Number formatting:
        - Absolute: display 4 decimals, full precision stored
        - Relative: display 1 decimal, full precision stored
        - Year: 0 decimals
    Borders only on non-empty cells
    Alignment: left horizontal, center vertical
    Column widths determined by header labels
    Sheet names reflect statistics (Mean/Median)
    """
    import os
    import pandas as pd

    os.makedirs(output_folder, exist_ok=True)
    save_path = os.path.join(output_folder, filename)

    # Prepare lists for building DataFrames
    abs_rows = []
    rel_rows = []

    for year in sorted(dict_plot_data.keys()):
        for compartment, cat_dict in dict_plot_data[year].items():
            abs_row = {"Year": year, "Compartment": compartment}
            rel_row = {"Year": year, "Compartment": compartment}
            for cat in categories:
                abs_row[cat] = cat_dict[cat]["absolute"]
                rel_row[cat] = cat_dict[cat]["relative"]
            abs_rows.append(abs_row)
            rel_rows.append(rel_row)

    # Create DataFrames
    abs_df = pd.DataFrame(abs_rows)
    rel_df = pd.DataFrame(rel_rows)

    # Adjust column names
    abs_columns = ["Year", "Compartment"] + [f"{cat} (kt)" for cat in categories]
    rel_columns = ["Year", "Compartment"] + [f"{cat} (%)" for cat in categories]

    abs_df.columns = abs_columns
    rel_df.columns = rel_columns

    # Set sheet names based on statistics_to_plot
    if statistics_to_plot == "mean_std":
        abs_sheet_name = "Mean absolute value"
        rel_sheet_name = "Mean relative value"
    else:
        abs_sheet_name = "Median absolute value"
        rel_sheet_name = "Median relative value"

    # Write to Excel with formatting
    with pd.ExcelWriter(save_path, engine="xlsxwriter") as writer:
        abs_df.to_excel(writer, sheet_name=abs_sheet_name, index=False)
        rel_df.to_excel(writer, sheet_name=rel_sheet_name, index=False)

        for sheet_name, df, is_relative in [
            (abs_sheet_name, abs_df, False),
            (rel_sheet_name, rel_df, True)
        ]:
            worksheet = writer.sheets[sheet_name]
            workbook = writer.book

            # Define formats
            year_format = workbook.add_format({
                "border": 1,
                "align": "left",
                "valign": "vcenter",
                "num_format": "0"  # 0 decimals for Year
            })

            numeric_format = workbook.add_format({
                "border": 1,
                "align": "left",
                "valign": "vcenter",
                "num_format": "0.0" if is_relative else "0.0000"  # display format only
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

            # Set column widths based on header length
            for col_num, col_name in enumerate(df.columns):
                width = max(len(str(col_name)) + 2, 8)  # minimum width of 8
                worksheet.set_column(col_num, col_num, width)

            # Write headers
            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, header_format)

            # Write data with conditional formatting
            for row_num, row in enumerate(df.values, start=1):
                for col_num, value in enumerate(row):
                    if pd.notnull(value) and value != "":
                        if col_num == 0:  # Year column
                            worksheet.write(row_num, col_num, value, year_format)
                        elif isinstance(value, (int, float)):
                            worksheet.write(row_num, col_num, value, numeric_format)
                        else:
                            worksheet.write(row_num, col_num, value, text_format)
                    else:
                        worksheet.write(row_num, col_num, value, no_border_format)

    print(f"\nExcel file written to: {save_path}")


# ----------------------- Product_categories_all -----------------------
export_plot_type_3_to_excel(dict_plot_data = plot3_data_product_all,
                            categories     = product_categories_all,
                            output_folder  = plot_type_3_folders["Product_categories_all"],
                            filename       = f"Plot_type_3_Product_categories_all_{statistic_to_plot}.xlsx"
                            )

# ----------------------- Product_categories_40 -----------------------
export_plot_type_3_to_excel(dict_plot_data = plot3_data_product_40,
                            categories     = product_categories_40,
                            output_folder  = plot_type_3_folders["Product_categories_40"],
                            filename       = f"Plot_type_3_Product_categories_40_{statistic_to_plot}.xlsx"
                            )

# ----------------------- Product_categories_10 -----------------------
export_plot_type_3_to_excel(dict_plot_data = plot3_data_product_10,
                            categories     = product_categories_10,
                            output_folder  = plot_type_3_folders["Product_categories_10"],
                            filename       = f"Plot_type_3_Product_categories_10_{statistic_to_plot}.xlsx"
                            )

# ----------------------- In_use_vs_EoL -----------------------
export_plot_type_3_to_excel(dict_plot_data = plot3_data_iu_eol,
                            categories     = iu_eol_categories,
                            output_folder  = plot_type_3_folders["In_use_vs_EoL"],
                            filename       = f"Plot_type_3_In_use_vs_EoL_{statistic_to_plot}.xlsx"
                            )

# ----------------------- Micro_vs_macro -----------------------
export_plot_type_3_to_excel(dict_plot_data = plot3_data_micro_macro,
                            categories     = macro_micro_categories,
                            output_folder  = plot_type_3_folders["Micro_vs_macro"],
                            filename       = f"Plot_type_3_Micro_vs_macro_{statistic_to_plot}.xlsx"
                            )


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 4")
if make_plot_type_4:
    print("No Excel files with data were created for the violin plots.")
else:
    print("Skipped")

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 5")
if not make_plot_type_5:
    print("Skipped")

def export_plot_type_5_to_excel(dict_plot_data, statistics_to_plot, output_folder, filename="Plot_type_5_data.xlsx"):
    if (
        not make_plot_type_5
        or not categorization_is_selected(5, output_folder)
    ):
        return

    """
    Export central and uncertainty values from Plot Type 5 to Excel.
    Each target compartment gets its own sheet.
    Excel layout and style matches Plot Type 3 absolute sheet:
        - "(kt)" added to category columns
        - Borders only on non-empty cells
        - Left-horizontal, center-vertical alignment
        - Year column: 0 decimals
        - Numeric columns: 4 decimals (central/absolute)
        - Column widths auto-adjusted to header
        - Header row bold, left-aligned, center-vertical
        - Sheet names:
            - Mean/IQR: "<Target> - means" / "<Target> - medians"
            - STD/P25/P75: "<Target> - STD" / "<Target> - P25" / "<Target> - P75"
            - Underscores in target names replaced with spaces
    """
    import os
    import pandas as pd

    os.makedirs(output_folder, exist_ok=True)
    save_path = os.path.join(output_folder, filename)

    with pd.ExcelWriter(save_path, engine="xlsxwriter") as writer:
        for target, categories_dict in dict_plot_data.items():
            # Clean target name for sheet
            target_clean = target.replace("_", " ")

            # Get list of category names
            categories = list(categories_dict.keys())

            # Prepare central values sheet
            df_central = pd.DataFrame({"Year": next(iter(categories_dict.values()))["central"].index})
            for cat, vals_dict in categories_dict.items():
                df_central[cat] = vals_dict["central"].values

            # Append "(kt)" to category columns
            df_central.columns = ["Year"] + [f"{cat} (kt)" for cat in categories]

            # Determine central sheet name
            if statistics_to_plot == "mean_std":
                sheet_name = f"{target_clean} - means"[:31]
            else:
                sheet_name = f"{target_clean} - medians"[:31]

            df_central.to_excel(writer, sheet_name=sheet_name, index=False)
            worksheet = writer.sheets[sheet_name]
            workbook = writer.book

            # Define formats
            year_format = workbook.add_format({
                "border": 1, "align": "left", "valign": "vcenter", "num_format": "0"
            })
            numeric_format = workbook.add_format({
                "border": 1, "align": "left", "valign": "vcenter", "num_format": "0.0000"
            })
            text_format = workbook.add_format({
                "border": 1, "align": "left", "valign": "vcenter"
            })
            no_border_format = workbook.add_format({
                "align": "left", "valign": "vcenter"
            })
            header_format = workbook.add_format({
                "bold": True, "align": "left", "valign": "vcenter", "border": 1
            })

            # Set column widths based on header
            for col_num, col_name in enumerate(df_central.columns):
                width = max(len(str(col_name)) + 2, 8)
                worksheet.set_column(col_num, col_num, width)

            # Write headers
            for col_num, col_name in enumerate(df_central.columns):
                worksheet.write(0, col_num, col_name, header_format)

            # Write data with conditional formatting
            for row_num, row in enumerate(df_central.values, start=1):
                for col_num, value in enumerate(row):
                    if pd.notnull(value) and value != "":
                        if col_num == 0:  # Year column
                            worksheet.write(row_num, col_num, value, year_format)
                        elif isinstance(value, (int, float)):
                            worksheet.write(row_num, col_num, value, numeric_format)
                        else:
                            worksheet.write(row_num, col_num, value, text_format)
                    else:
                        worksheet.write(row_num, col_num, value, no_border_format)

            # Handle uncertainties
            if statistics_to_plot == "mean_std":
                df_std = pd.DataFrame({"Year": next(iter(categories_dict.values()))["central"].index})
                for cat, vals_dict in categories_dict.items():
                    df_std[cat] = vals_dict["upper"].values - vals_dict["central"].values  # 1 std

                # Append "(kt)" to category columns
                df_std.columns = ["Year"] + [f"{cat} (kt)" for cat in categories]

                sheet_name = f"{target_clean} - STD"[:31]
                df_std.to_excel(writer, sheet_name=sheet_name, index=False)
                worksheet = writer.sheets[sheet_name]

                # Apply same formatting as central sheet
                for col_num, col_name in enumerate(df_std.columns):
                    width = max(len(str(col_name)) + 2, 8)
                    worksheet.set_column(col_num, col_num, width)
                    worksheet.write(0, col_num, col_name, header_format)

                for row_num, row in enumerate(df_std.values, start=1):
                    for col_num, value in enumerate(row):
                        if pd.notnull(value) and value != "":
                            if col_num == 0:
                                worksheet.write(row_num, col_num, value, year_format)
                            elif isinstance(value, (int, float)):
                                worksheet.write(row_num, col_num, value, numeric_format)
                            else:
                                worksheet.write(row_num, col_num, value, text_format)
                        else:
                            worksheet.write(row_num, col_num, value, no_border_format)

            else:  # median_iqr
                df_p25 = pd.DataFrame({"Year": next(iter(categories_dict.values()))["central"].index})
                df_p75 = pd.DataFrame({"Year": next(iter(categories_dict.values()))["central"].index})
                for cat, vals_dict in categories_dict.items():
                    df_p25[cat] = vals_dict["lower"].values
                    df_p75[cat] = vals_dict["upper"].values

                for df_iqr, suffix in zip([df_p25, df_p75], ["P25", "P75"]):
                    # Append "(kt)" to category columns
                    df_iqr.columns = ["Year"] + [f"{cat} (kt)" for cat in categories]

                    sheet_name = f"{target_clean} - {suffix}"[:31]
                    df_iqr.to_excel(writer, sheet_name=sheet_name, index=False)
                    worksheet = writer.sheets[sheet_name]

                    # Apply formatting
                    for col_num, col_name in enumerate(df_iqr.columns):
                        width = max(len(str(col_name)) + 2, 8)
                        worksheet.set_column(col_num, col_num, width)
                        worksheet.write(0, col_num, col_name, header_format)

                    for row_num, row in enumerate(df_iqr.values, start=1):
                        for col_num, value in enumerate(row):
                            if pd.notnull(value) and value != "":
                                if col_num == 0:
                                    worksheet.write(row_num, col_num, value, year_format)
                                elif isinstance(value, (int, float)):
                                    worksheet.write(row_num, col_num, value, numeric_format)
                                else:
                                    worksheet.write(row_num, col_num, value, text_format)
                            else:
                                worksheet.write(row_num, col_num, value, no_border_format)

    print(f"\nExcel file of plot type 5 written to:\n{save_path}")


# ----------------------- Product_categories_all -----------------------
export_plot_type_5_to_excel(
    dict_plot_data    = plot5_data_all,
    statistics_to_plot = statistic_to_plot,
    output_folder     = plot_type_5_folders["Product_categories_all"],
    filename          = f"Emissions_per_env_sink_per_product_all_table_{statistic_to_plot}.xlsx"
)

# ----------------------- Product_categories_40 -----------------------
export_plot_type_5_to_excel(
    dict_plot_data    = plot5_data_40,
    statistics_to_plot = statistic_to_plot,
    output_folder     = plot_type_5_folders["Product_categories_40"],
    filename          = f"Emissions_per_env_sink_per_product_40_table_{statistic_to_plot}.xlsx"
)

# ----------------------- Product_categories_10 -----------------------
export_plot_type_5_to_excel(
    dict_plot_data    = plot5_data_10,
    statistics_to_plot = statistic_to_plot,
    output_folder     = plot_type_5_folders["Product_categories_10"],
    filename          = f"Emissions_per_env_sink_per_product_10_table_{statistic_to_plot}.xlsx"
)

# ----------------------- In_use_vs_EoL -----------------------
export_plot_type_5_to_excel(
    dict_plot_data    = plot5_data_iu_eol,
    statistics_to_plot = statistic_to_plot,
    output_folder     = plot_type_5_folders["In_use_vs_EoL"],
    filename          = f"Emissions_per_env_sink_per_iu_eol_table_{statistic_to_plot}.xlsx"
)

# ----------------------- Micro_vs_macro -----------------------
export_plot_type_5_to_excel(
    dict_plot_data    = plot5_data_micro_macro,
    statistics_to_plot = statistic_to_plot,
    output_folder     = plot_type_5_folders["Micro_vs_macro"],
    filename          = f"Emissions_per_env_sink_per_micro_macro_table_{statistic_to_plot}.xlsx"
)

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 6")
if not make_plot_type_6:
    print("Skipped")

def export_plot_type_6_to_excel(
    df_plot,
    summed_runs_per_target,
    statistics_to_plot,
    output_folder,
    filename="Environmental_emission_receiving_comp_table.xlsx"
):
    if not make_plot_type_6:
        return

    """
    Export Plot Type 6 values to Excel using precomputed summed MC runs.
    Layout matches Plot Types 3/5 absolute sheets:
        - Central sheet named 'Mean value' or 'Median value'
        - "(kt)" appended to numeric columns except Year
        - Underscores in column names replaced with spaces
        - Borders only on non-empty cells
        - Left-horizontal, center-vertical alignment
        - Year column: 0 decimals
        - Numeric columns: 4 decimals displayed
        - Column widths auto-adjusted based on header
        - Header bold, left-aligned, center-vertical
    """
    import os
    import pandas as pd

    os.makedirs(output_folder, exist_ok=True)

    years = df_plot.index.astype(int)

    # Central values
    df_central = df_plot.copy()
    df_central.insert(0, "Year", years)

    # Compute 'Total' column
    total_per_run = sum(summed_runs_per_target.values())
    if statistics_to_plot == "mean_std":
        df_central["Total"] = total_per_run.mean(axis=0)
    else:  # median_iqr
        df_central["Total"] = total_per_run.median(axis=0)

    # Compute uncertainty sheets
    if statistics_to_plot == "mean_std":
        df_std = pd.DataFrame({"Year": years})
        for target, summed_runs in summed_runs_per_target.items():
            df_std[target] = summed_runs.std(axis=0).values
        df_std["Total"] = total_per_run.std(axis=0).values
    else:
        df_p25 = pd.DataFrame({"Year": years})
        df_p75 = pd.DataFrame({"Year": years})
        for target, summed_runs in summed_runs_per_target.items():
            df_p25[target] = summed_runs.quantile(0.25, axis=0).values
            df_p75[target] = summed_runs.quantile(0.75, axis=0).values
        df_p25["Total"] = total_per_run.quantile(0.25, axis=0).values
        df_p75["Total"] = total_per_run.quantile(0.75, axis=0).values

    # Replace underscores with spaces and append "(kt)" to numeric columns except Year
    numeric_cols = [col for col in df_central.columns if col != "Year"]
    df_central.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]
    if statistics_to_plot == "mean_std":
        df_std.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]
    else:
        df_p25.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]
        df_p75.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]

    # Determine central sheet name
    central_sheet_name = "Mean value" if statistics_to_plot == "mean_std" else "Median value"

    # Save Excel with formatting
    save_path = os.path.join(output_folder, filename)
    with pd.ExcelWriter(save_path, engine="xlsxwriter") as writer:
        sheets = [(central_sheet_name, df_central)]
        if statistics_to_plot == "mean_std":
            sheets.append(("STD", df_std))
        else:
            sheets.append(("P25", df_p25))
            sheets.append(("P75", df_p75))

        for sheet_name, df in sheets:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            worksheet = writer.sheets[sheet_name]
            workbook = writer.book

            # Define formats
            year_format = workbook.add_format({
                "border": 1,
                "align": "left",
                "valign": "vcenter",
                "num_format": "0"
            })
            numeric_format = workbook.add_format({
                "border": 1,
                "align": "left",
                "valign": "vcenter",
                "num_format": "0.0000"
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

            # Set column widths based on header
            for col_num, col_name in enumerate(df.columns):
                width = max(len(str(col_name)) + 2, 8)
                worksheet.set_column(col_num, col_num, width)

            # Write headers
            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, header_format)

            # Write data with conditional formatting
            for row_num, row in enumerate(df.values, start=1):
                for col_num, value in enumerate(row):
                    if pd.notnull(value) and value != "":
                        if col_num == 0:  # Year column
                            worksheet.write(row_num, col_num, value, year_format)
                        elif isinstance(value, (int, float)):
                            worksheet.write(row_num, col_num, value, numeric_format)
                        else:
                            worksheet.write(row_num, col_num, value, text_format)
                    else:
                        worksheet.write(row_num, col_num, value, no_border_format)

    print(f"\nExcel file of plot type 6 written to:\n{save_path}")



#============================================================================
export_plot_type_6_to_excel(df_plot                = df_env_emissions,
                            summed_runs_per_target = summed_runs_env,
                            statistics_to_plot     = statistic_to_plot,
                            output_folder          = environmental_emissions_folder,
                            filename               = f"Environmental_emission_per_receiving_comp_table_{statistic_to_plot}.xlsx"
                            )
#============================================================================

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nPlot type 7")
if not make_plot_type_7:
    print("Skipped")

def export_plot_type_7_to_excel(
    df_plot,
    summed_runs_per_type,
    statistics_to_plot,
    output_folder,
    filename="Environmental_emission_plot_type_7_table.xlsx"
):
    if (
        not make_plot_type_7
        or not categorization_is_selected(7, output_folder)
    ):
        return

    """
    Export Plot Type 7 values to Excel using precomputed summed MC runs.
    Layout matches Plot Types 3/5/6 absolute sheets:
        - Central sheet named 'Mean value' or 'Median value'
        - "(kt)" appended to numeric columns except Year
        - Underscores in column names replaced with spaces
        - Borders only on non-empty cells
        - Left-horizontal, center-vertical alignment
        - Year column: 0 decimals
        - Numeric columns: 4 decimals displayed
        - Column widths auto-adjusted based on header
        - Header bold, left-aligned, center-vertical
    """
    import os
    import pandas as pd

    if statistics_to_plot not in {"mean_std", "median_iqr"}:
        raise ValueError("statistics_to_plot must be 'mean_std' or 'median_iqr'")

    os.makedirs(output_folder, exist_ok=True)

    years = df_plot.index.astype(int)

    # Central values
    df_central = df_plot.copy()
    df_central.insert(0, "Year", years)

    # Compute uncertainty sheets
    if statistics_to_plot == "mean_std":
        df_std = pd.DataFrame({"Year": years})
        for emission_type, summed_runs in summed_runs_per_type.items():
            df_std[emission_type] = summed_runs.std(axis=0).values
    else:
        df_p25 = pd.DataFrame({"Year": years})
        df_p75 = pd.DataFrame({"Year": years})
        for emission_type, summed_runs in summed_runs_per_type.items():
            df_p25[emission_type] = summed_runs.quantile(0.25, axis=0).values
            df_p75[emission_type] = summed_runs.quantile(0.75, axis=0).values

    # Replace underscores and append "(kt)" to numeric columns except Year
    numeric_cols = [col for col in df_central.columns if col != "Year"]
    df_central.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]
    if statistics_to_plot == "mean_std":
        df_std.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]
    else:
        df_p25.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]
        df_p75.columns = ["Year"] + [f"{col.replace('_', ' ')} (kt)" for col in numeric_cols]

    # Determine central sheet name
    central_sheet_name = "Mean value" if statistics_to_plot == "mean_std" else "Median value"

    # Save Excel with formatting
    save_path = os.path.join(output_folder, filename)
    with pd.ExcelWriter(save_path, engine="xlsxwriter") as writer:
        sheets = [(central_sheet_name, df_central)]
        if statistics_to_plot == "mean_std":
            sheets.append(("STD", df_std))
        else:
            sheets.append(("P25", df_p25))
            sheets.append(("P75", df_p75))

        for sheet_name, df in sheets:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            worksheet = writer.sheets[sheet_name]
            workbook = writer.book

            # Define formats
            year_format = workbook.add_format({
                "border": 1,
                "align": "left",
                "valign": "vcenter",
                "num_format": "0"
            })
            numeric_format = workbook.add_format({
                "border": 1,
                "align": "left",
                "valign": "vcenter",
                "num_format": "0.0000"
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

            # Set column widths based on header
            for col_num, col_name in enumerate(df.columns):
                width = max(len(str(col_name)) + 2, 8)
                worksheet.set_column(col_num, col_num, width)

            # Write headers
            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, header_format)

            # Write data with conditional formatting
            for row_num, row in enumerate(df.values, start=1):
                for col_num, value in enumerate(row):
                    if pd.notnull(value) and value != "":
                        if col_num == 0:  # Year column
                            worksheet.write(row_num, col_num, value, year_format)
                        elif isinstance(value, (int, float)):
                            worksheet.write(row_num, col_num, value, numeric_format)
                        else:
                            worksheet.write(row_num, col_num, value, text_format)
                    else:
                        worksheet.write(row_num, col_num, value, no_border_format)

    print(f"\nExcel file for plot type 7 written to:\n{save_path}")



# ----------------------- Product_categories_all -----------------------
export_plot_type_7_to_excel(df_plot              = df_all,
                            summed_runs_per_type = summed_all,
                            statistics_to_plot   = statistic_to_plot,
                            output_folder        = plot_type_7_folders["Product_categories_all"],
                            filename             = f"Environmental_emission_per_product_all_table_{statistic_to_plot}.xlsx"
                            )

# ----------------------- Product_categories_40 -----------------------
export_plot_type_7_to_excel(df_plot              = df_40,
                            summed_runs_per_type = summed_40,
                            statistics_to_plot   = statistic_to_plot,
                            output_folder        = plot_type_7_folders["Product_categories_40"],
                            filename             = f"Environmental_emission_per_product_40_table_{statistic_to_plot}.xlsx"
                            )

# ----------------------- Product_categories_10 -----------------------
export_plot_type_7_to_excel(df_plot              = df_10,
                            summed_runs_per_type = summed_10,
                            statistics_to_plot   = statistic_to_plot,
                            output_folder        = plot_type_7_folders["Product_categories_10"],
                            filename             = f"Environmental_emission_per_product_10_table_{statistic_to_plot}.xlsx"
                            )

# ----------------------- In_use_vs_EoL -----------------------
export_plot_type_7_to_excel(df_plot              = df_iu_eol,
                            summed_runs_per_type = summed_iu_eol,
                            statistics_to_plot   = statistic_to_plot,
                            output_folder        = plot_type_7_folders["In_use_vs_EoL"],
                            filename             = f"Environmental_emission_per_iu_eol_table_{statistic_to_plot}.xlsx"
                            )

# ----------------------- Micro_vs_macro -----------------------
export_plot_type_7_to_excel(df_plot              = df_micro_macro,
                            summed_runs_per_type = summed_micro_macro,
                            statistics_to_plot   = statistic_to_plot,
                            output_folder        = plot_type_7_folders["Micro_vs_macro"],
                            filename             = f"Environmental_emission_per_micro_macro_table_{statistic_to_plot}.xlsx"
                            )


