#########################################################################################
# Size-dependent transfer coefficients
#########################################################################################
#########################################################################################

### PLEASE READ ME
#
# This script calculates size-dependent partitioning transfer coefficients for
# selected flows in the material flow analysis model.
#
#----------------------------------------------------------------------------------------
# WHAT ARE SIZE-DEPENDENT PARTITIONING TRANSFER COEFFICIENTS?
#----------------------------------------------------------------------------------------
#
# Plastic particles flowing out of compartment i are divided between destination
# compartments j and k according to their particle length.
#
# A cutoff size separates the particles into two groups:
#
# - particles with a length smaller than or equal to the cutoff size flow to
# compartment j;
# - particles with a length larger than the cutoff size flow to compartment k.
#
# General flow diagram:
#
#                         TC_ij
#                       ---------->  _______
#                      /            |       |
#              _______/             |   j   |
#             |       |             |_______|
#             |   i   |
#             |_______|             _______
#                     \             |       |
#                      \---------->  |   k   |
#                         TC_ik      |_______|
#
# The transfer coefficients are calculated from particle volumes:
#
# TC_ij = total volume of particles flowing to j
# / total volume of particles flowing out of i
#
# TC_ik = total volume of particles flowing to k
# / total volume of particles flowing out of i
#
# Therefore:
#
# TC_ij + TC_ik = 1
#
# This script explicitly calculates TC_ij. TC_ik can subsequently be calculated
# as:
#
# TC_ik = 1 - TC_ij
#
#----------------------------------------------------------------------------------------
# CALCULATION WORKFLOW
#----------------------------------------------------------------------------------------
#
# Size-dependent transfer coefficients are calculated for each MP source category.
#
# For every MP source category, the script:
#
# 1) generates a defined number of in silico plastic particles using the shared
# functions from 'In_Silico_Plastic_Particles_Generator.py';
#
# 2) samples M cutoff sizes from the category-specific triangular cutoff-size
# distribution;
#
# 3) divides the generated particles into a small-particle group and a
# large-particle group for each sampled cutoff size;
#
# 4) calculates TC_ij as the fraction of the total particle volume contained in
# the small-particle group;
#
# 5) fits a triangular distribution to the M calculated TC_ij values;
#
# 6) assigns the fitted TC distribution for each MP source category to all MFA
# flows belonging to that category.
#
# The same generated particle population is used for all M cutoff-size draws for
# a given MP source category.
#
#----------------------------------------------------------------------------------------
# INPUT FOR THIS SCRIPT
#----------------------------------------------------------------------------------------
#
# 1) MP source categories
#
# The categories for which size-dependent transfer coefficients are calculated.
#
# Provided in the Excel sheet:
# 'Size dependent TC categories'
#
# in:
# 'Input_for_size_dependent_TCs.xlsx'
#
#
# 2) Size-dependent MFA flows
#
# The origin and destination compartments of all MFA flows that require a
# size-dependent transfer coefficient, together with the MP source category
# assigned to each flow.
#
# Provided in the Excel sheet:
# 'Size dependent TC flows'
#
# in:
# 'Input_for_size_dependent_TCs.xlsx'
#
#
# 3) Cutoff-size distributions
#
# Each MP source category has a triangular cutoff-size distribution described
# by:
#
# - CO_min  = minimum cutoff size in µm
# - CO_mode = modal cutoff size in µm
# - CO_max  = maximum cutoff size in µm
#
# For each sampled cutoff size:
#
# - particles with length <= cutoff size flow to compartment j;
# - particles with length > cutoff size flow to compartment k.
#
# Provided in the Excel sheet:
# 'Cutoff range'
#
# in:
# 'Input_for_size_dependent_TCs.xlsx'
#
#
# 4) Particle-property distributions
#
# The particle-property settings used to generate in silico particles for each
# MP source category. These include polymer composition, particle shape, and
# distributions or relationships for particle length, width, height, and wall
# thickness.
#
# Provided in the Excel sheet:
# 'Particle properties - MP source'
#
# in:
# 'Input_for_size_dependent_TCs.xlsx'
#
# The particle-property table is converted from one row per MP source category
# into one row per MP source-category–polymer combination before particles are
# generated.
#
#
# 5) Polymer-density distributions
#
# Distribution parameters describing the density ranges of the plastic
# polymers.
#
# Provided in:
# 'Plastic_polymer_density_distributions.xlsx'
#
# Polymer density is used by the shared particle generator to produce complete
# particle descriptions. The size-dependent TC calculation itself uses particle
# length and particle volume.
#
#
# 6) Model settings
#
# The following original run settings are obtained from the timestamped
# Module 1 metadata workbook:
#
# - number of particles generated per MP source category;
# - number of Monte Carlo cutoff-size draws, M.
#
#----------------------------------------------------------------------------------------
# OUTPUT OF THIS SCRIPT
#----------------------------------------------------------------------------------------
#
# The main output is a table with one row for every size-dependent MFA flow:
#
# ______________________________________________________________________________________
# | From           | To             | Triangle_min   | Triangle_mode   | Triangle_max  |
# |----------------|----------------|----------------|-----------------|---------------|
# | compartment i  | compartment j  | minimum value  | modal value     | maximum value |
# | ...            | ...            | ...            | ...             | ...           |
# | ...            | ...            | ...            | ...             | ...           |
# | ...            | ...            | ...            | ...             | ...           |
#
# The first two columns contain the origin and destination compartments of the
# size-dependent MFA flows.
#
# The remaining columns describe the triangular distribution fitted to the M
# calculated TC_ij values for the MP source category assigned to that flow.
#
# The final table is saved:
#
# 1) as a timestamped CSV file in the size-dependent TC output folder; and
#
# 2) in the current working directory as:
# 'TC_triangular_params.csv'
#
# Histograms of the calculated TC_ij values and their fitted triangular
# distributions are saved in the 'TC histograms' subfolder.
#
# Summary statistics of the calculated TC_ij values are saved in a separate
# timestamped Excel workbook. For every MP source category, this workbook
# contains the number of draws, number of unique TC values, minimum, P5, Q1,
# median, mean, Q3, P95, maximum, interquartile range, and standard deviation.
#
# A cutoff-length versus TC_ij scatter plot is also saved as a PNG file for
# each MP source category in the 'TC vs CO scatter plots' subfolder.
#
# Two combined horizontal box plots compare the TC_ij distributions of all MP
# source categories: one uses the full 0-1 range and one zooms in to 0-0.1.
# The wrapped y-axis tick labels use the 'TC description' column. The whiskers
# show the full minimum-to-maximum TC range. In addition, a vertical box plot
# is saved for every individual MP source category. All box plots are saved in
# the 'TC boxplots' subfolder.

#########################################################################################

#
#%%
# Import libraries
import pandas as pd
import numpy as np
import os
import pickle
import re
import textwrap

from pathlib import Path
from scipy.stats import triang
from pyDOE import lhs

import matplotlib
import matplotlib.pyplot as plt
matplotlib.use('Agg')                    # Use a non-interactive backend

import Create_datetimestamped_output_folder_paths

from In_Silico_Plastic_Particles_Generator import (
    prepare_ppp_per_polymer,
    prepare_polymer_density_table,
    validate_all_ppp_inputs,
    generate_particles_for_source,
)

SDTC_subfolder = Create_datetimestamped_output_folder_paths.SDTCs_folder_path

print("I will store the size dependent TCs that I'm about to generate in the folder:", SDTC_subfolder)

#%%
# Load original Module 1 settings from the metadata file for this exact run

run_datetimestamp = (
    Create_datetimestamped_output_folder_paths.datetime_stamp
)

project_folder = Path.cwd()
metadata_file = (
    project_folder
    / f"Metadata_Run_{run_datetimestamp}.xlsx"
)

if not metadata_file.is_file():
    raise FileNotFoundError(
        "Could not find the metadata file for the current Module 1 run:\n"
        f"{metadata_file}\n"
        "Create the metadata file before running this script."
    )

df_metadata = pd.read_excel(
    metadata_file,
    sheet_name="Module 1 settings",
)

required_metadata_columns = {"Setting", "Value", "Data type"}
missing_metadata_columns = (
    required_metadata_columns
    - set(df_metadata.columns)
)

if missing_metadata_columns:
    raise ValueError(
        "The metadata file is missing these required columns: "
        f"{sorted(missing_metadata_columns)}"
    )

metadata_settings = (
    df_metadata
    .set_index("Setting")["Value"]
    .to_dict()
)

required_module_1_settings = {
    "number_of_particles_to_generate_in_size_dep_TC_code",
    "number_of_Monte_Carlos_in_size_dep_TC_code",
}
missing_module_1_settings = (
    required_module_1_settings
    - set(metadata_settings)
)

if missing_module_1_settings:
    raise KeyError(
        "The metadata file is missing these original Module 1 settings: "
        f"{sorted(missing_module_1_settings)}"
    )

number_particles_to_generate = int(
    metadata_settings[
        "number_of_particles_to_generate_in_size_dep_TC_code"
    ]
)

M = int(
    metadata_settings[
        "number_of_Monte_Carlos_in_size_dep_TC_code"
    ]
)

print(
    "Original Module 1 settings loaded from:\n"
    f"{metadata_file}\n"
)


def normalized_name(name):
    """Return a comparison-only version of an MP source-category name."""

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )


def create_canonical_category_map(category_names):
    """Map normalized category names to unique master-sheet names."""

    canonical_map = {}

    for category_name in category_names:

        normalized_category = normalized_name(category_name)

        if (
            normalized_category in canonical_map
            and canonical_map[normalized_category] != category_name
        ):
            raise ValueError(
                "The master SDTC category sheet contains ambiguous names: "
                f"{canonical_map[normalized_category]!r} and "
                f"{category_name!r} normalize to the same value."
            )

        canonical_map[normalized_category] = category_name

    return canonical_map


def resolve_category_name(
    requested_name,
    canonical_category_map,
    sheet_name,
):
    """Return the exact master-sheet category matching requested_name."""

    normalized_requested_name = normalized_name(requested_name)

    if normalized_requested_name not in canonical_category_map:
        raise KeyError(
            f"MP source category {requested_name!r} from sheet "
            f"{sheet_name!r} was not found in the master "
            "'Size dependent TC categories' sheet, even after ignoring "
            "capitalization, underscores, spaces, and hyphens."
        )

    return canonical_category_map[normalized_requested_name]

#%%
#$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$
# Import KDE pickle files
def load_and_check_files(file_paths):
    """
    Load and check multiple files using pickle. If a file does not exist, it is skipped.

    Parameters:
    - file_paths (list): List of file paths to load.

    Returns:
    - dict: Dictionary with file paths as keys and loaded objects as values.
    """
    loaded_objects = {}
    
    for file_path in file_paths:
        if os.path.exists(file_path):
            try:
                with open(file_path, 'rb') as file:
                    # Load both kde_values and x_points from the pickle file
                    kde_data                  = pickle.load(file)
                    loaded_objects[file_path] = kde_data                       
                print(f"{file_path} --> Successfully loaded")
            except Exception as e:
                print(f"Error loading {file_path}: {e}")
        else:
            print(f"{file_path} --> File does not exist.")
    
    return loaded_objects


# Import pickle files (assuming they are located in the current working directory)
file_paths = ['KDE_paint_weathering.pkl',
              'KDE_textile_drying.pkl',
              'Exp_distr_textile_wear.pkl',
              'KDE_textile_washing.pkl',
              'CDF_tyre_wear.pkl']

loaded_pickle_files = load_and_check_files(file_paths)

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# FUNCTIONS

#------------------------------------------------------------------------------------------------
# Function to fit a triangular distribution through the computed TC values per MP source
#------------------------------------------------------------------------------------------------
def fit_triangular_distribution(df):
    """
    Fits a triangular distribution to the TC values in each row of the DataFrame.
    
    Parameters:
    df (pd.DataFrame): The DataFrame containing TC values.
    
    Returns:
    pd.DataFrame: A DataFrame containing the fitted triangular distribution parameters.
    """
    
    columns = ['MP source category', 'Triangle_min', 'Triangle_mode', 'Triangle_max']
    results = []

    for indx, row in df.iterrows():
        MP_source_cat = row['MP source category']
        TC_values = row[2:].values

        # Ensure TC_values is a numeric array
        TC_values = pd.to_numeric(TC_values, errors='coerce')

        # Remove any NaN values (if conversion failed)
        TC_values = TC_values[np.isfinite(TC_values)]

        # Count the number of TC values that are equal to 0 or 1
        count_zeros = (TC_values == 0).sum()
        count_ones = (TC_values == 1).sum()

        if count_zeros == len(TC_values):
            # All values are zero
            triangle_min = 0
            triangle_mode = 0
            triangle_max = 0
            #print(f"All TC values are zero for row {indx}, setting triangular distribution to zeros.")
        
        elif count_ones == len(TC_values):
            # All values are one
            triangle_min = 1
            triangle_mode = 1
            triangle_max = 1
            #print(f"All TC values are one for row {indx}, setting triangular distribution to ones.")

        elif len(TC_values) >= 3:
            try:
                # Fit the triangular distribution
                c, loc, scale = triang.fit(TC_values)
                
                # Adjust loc and scale to enforce limits within [0, 1]
                loc = max(0, loc)
                scale = min(1 - loc, scale)
                
                # Calculate min, mode, and max based on adjusted fit
                triangle_min = loc
                triangle_mode = loc + c * scale
                triangle_max = loc + scale
            except Exception as e:
                print(f"Error fitting triangular distribution for row {indx}: {e}")
                triangle_min = triangle_mode = triangle_max = np.nan
        else:
            print(f"Not enough valid values to fit a distribution for row {indx}.")
            triangle_min = triangle_mode = triangle_max = np.nan

        # Collect results in a dictionary
        results.append({
            'MP source category': MP_source_cat,
            'Triangle_min': triangle_min,
            'Triangle_mode': triangle_mode,
            'Triangle_max': triangle_max
        })

    # Create a DataFrame from the results
    return pd.DataFrame(results, columns=columns)


#------------------------------------------------------------------------------------------------
# Function to plot a histogram and the fitted distribution
#------------------------------------------------------------------------------------------------
def load_traditional_TCs(workbook):
    """Read reference distributions for scatter plots; empty unused cells are allowed."""
    table = pd.read_excel(workbook)
    table.columns = table.columns.str.strip()
    required = {"MP source category", "Distribution type", "Min", "Mode",
                "Max", "Lower mode", "Upper mode"}
    missing = required - set(table.columns)
    if missing:
        raise ValueError(f"Missing columns in {workbook}: {sorted(missing)}")
    table = table.dropna(subset=["MP source category"]).copy()
    table["MP source category"] = table["MP source category"].apply(
        lambda name: resolve_category_name(name, canonical_category_map, "Traditional TCs")
    )
    if table["MP source category"].duplicated().any():
        raise ValueError("Traditional TCs must contain one row per MP source category.")
    for category, row in table.set_index("MP source category").iterrows():
        kind = str(row["Distribution type"]).strip().lower()
        fields = {
            "constant": ["Mode"],
            "triangular": ["Min", "Mode", "Max"],
            "trapezoidal": ["Min", "Lower mode", "Upper mode", "Max"],
        }
        if kind not in fields:
            raise ValueError(f"Unknown distribution type for {category}: {kind}")
        values = pd.to_numeric(row[fields[kind]], errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(values).all() or not ((values >= 0) & (values <= 1)).all():
            raise ValueError(f"Missing or invalid {kind} parameters for {category}.")
        if np.any(np.diff(values) < 0):
            raise ValueError(f"Distribution parameters are out of order for {category}.")
    return table.set_index("MP source category")


def plot_traditional_TC(ax, reference):
    """Overlay non-constant distribution bounds and modes; bands are not confidence intervals."""
    kind = str(reference["Distribution type"]).strip().lower()
    if kind == "constant":
        return
    color = "#59A14F"
    if kind != "constant":
        ax.axhspan(float(reference["Min"]), float(reference["Max"]),
                   color=color, alpha=0.18, linewidth=0, zorder=1,
                   label="Traditional TC range (min–max)")
    if kind == "trapezoidal":
        ax.axhspan(float(reference["Lower mode"]), float(reference["Upper mode"]),
                   color=color, alpha=0.35, linewidth=0, zorder=2,
                   label="Traditional TC plateau")
    else:
        ax.axhline(float(reference["Mode"]), color=color, linewidth=2,
                   zorder=2, label="Traditional TC mode")


def plot_histogram_with_fitted_distribution(
    df,
    fit_results_df,
    save_folder,
    TC_description_by_category,
):
    """
    Plots normalized histograms with their fitted probability density.

    For the MP source category 'Textile washing with external filter', a
    trapezoidal distribution with a plateau from 0 to 0.53 and maximum 0.6 is plotted instead of the fitted
    triangular distribution.
    
    Parameters:
    df (pd.DataFrame):               The DataFrame containing all TC values.
    fit_results_df (pd.DataFrame):   The DataFrame containing the fitted triangular distribution parameters.
    save_folder (str):               Folder where the figures will be saved.
    """

    for indx, row in df.iterrows():
        MP_source_cat = row['MP source category']
        TC_values     = row[2:].values                                             

        # Ensure TC_values is a numeric array
        TC_values = pd.to_numeric(TC_values, errors='coerce')
        
        # Remove any NaN values (if conversion failed)
        TC_values = TC_values[np.isfinite(TC_values)]
        
        # Get the fitted parameters for this row
        params = fit_results_df[(fit_results_df['MP source category'] == MP_source_cat)]
        
        if not params.empty:
            triangle_min  = params.iloc[0]['Triangle_min']
            triangle_mode = params.iloc[0]['Triangle_mode']
            triangle_max  = params.iloc[0]['Triangle_max']

            # Normalize the histogram to probability density so that its area
            # equals 1 and it can be compared directly with the fitted PDF.
            fig, ax1 = plt.subplots(figsize=(7, 5))
            ax1.hist(
                TC_values,
                bins=max(10, int(len(TC_values) / 10)),
                density=True,
                alpha=1.0,
                color="#59A14F",
                edgecolor="none",
                linewidth=0,
            )
            ax1.set_xlabel("TC")
            ax1.set_ylabel("Probability density")

            if MP_source_cat == "Textile washing with external filter":
                # Trapezoidal PDF with a vertical cutoff at 0.
                trap_min, trap_upper_mode, trap_max = 0.0, 0.53, 0.6
                height = 1.0 / ((trap_upper_mode - trap_min)
                                + 0.5 * (trap_max - trap_upper_mode))
                x = np.array([trap_min, trap_min, trap_upper_mode, trap_max])
                pdf = np.array([0.0, height, height, 0.0])
                ax1.plot(x, pdf, color="black", lw=2)
            else:
                # Plot the unscaled fitted triangular PDF on the same axis.
                scale = triangle_max - triangle_min

                if scale > 0:
                    c = (triangle_mode - triangle_min) / scale
                    x = np.linspace(triangle_min, triangle_max, 1000)
                    pdf = triang.pdf(
                        x,
                        c,
                        loc=triangle_min,
                        scale=scale,
                    )
                    ax1.plot(x, pdf, color="black", lw=2)
                else:
                    # A fixed TC has a degenerate fitted distribution. Show
                    # its location without dividing by a zero range.
                    ax1.axvline(triangle_min, color="black", lw=2)
        
            # Use the same descriptive title and wrapping as the scatter plot.
            ax1.set_title(
                textwrap.fill(
                    TC_description_by_category[MP_source_cat],
                    width=55,
                ),
                pad=12,
            )
            # Draw the horizontal grid behind the histogram bars.
            ax1.set_axisbelow(True)
            ax1.grid(
                True,
                axis="y",
                linestyle="-",
                linewidth=0.5,
                color="lightgrey",
                alpha=0.7,
            )
            fig.tight_layout()
        
            # Create filename and save
            file_category = re.sub(
                r"[\\/*?:\[\]]",
                "_",
                str(MP_source_cat),
            ).strip()
            filename  = f"TC distr for {file_category}.png"
            save_path = os.path.join(save_folder, filename)
            fig.savefig(save_path, format="png", dpi=300)
            plt.close(fig)

            #print("Saved figure!")
        
        else:
            print(f"No fitting parameters available for row {indx}")


#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# INPUT

print("Messages from Size_dependent_partitioning_TCs_WURIVM.py:")
print("________________________________________________________")
print(" ")

# Path to the SDTC Excel input file
file_path = "./Input_for_size_dependent_TCs.xlsx"

# Read all required SDTC sheets
dfs = pd.read_excel(
    file_path,
    sheet_name=[
        "Size dependent TC categories",
        "Size dependent TC flows",
        "Cutoff range",
        "Particle properties - MP source",
    ],
)

# Remove accidental spaces around column names in every imported sheet
for df in dfs.values():
    df.columns = df.columns.str.strip()


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# SDTC INPUT TABLES
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# MP source categories for which size-dependent TCs are calculated
df_MP_categories = dfs["Size dependent TC categories"]

required_MP_category_columns = {
    "MP source category",
    "TC description",
}
missing_MP_category_columns = (
    required_MP_category_columns
    - set(df_MP_categories.columns)
)

if missing_MP_category_columns:
    raise ValueError(
        "The sheet 'Size dependent TC categories' is missing these "
        f"required columns: {sorted(missing_MP_category_columns)}"
    )

if (
    df_MP_categories["TC description"].isna().any()
    or
    df_MP_categories["TC description"].astype(str).str.strip().eq("").any()
):
    raise ValueError(
        "The column 'TC description' in the sheet "
        "'Size dependent TC categories' contains empty cells."
    )

TC_description_by_category = (
    df_MP_categories
    .set_index("MP source category")["TC description"]
    .astype(str)
    .str.strip()
    .to_dict()
)

# MFA flows to which the resulting size-dependent TCs are assigned
df_flows_info = dfs["Size dependent TC flows"]

# Cutoff-size distributions for each MP source category
df_cutoff_range = dfs["Cutoff range"]

# Resolve category spellings in all supporting sheets to the exact category
# names used by the master category sheet.
canonical_category_map = create_canonical_category_map(
    df_MP_categories["MP source category"].dropna()
)

for sheet_name, dataframe in [
    ("Size dependent TC flows", df_flows_info),
    ("Cutoff range", df_cutoff_range),
    (
        "Particle properties - MP source",
        dfs["Particle properties - MP source"],
    ),
]:

    original_categories = dataframe["MP source category"].copy()

    dataframe["MP source category"] = original_categories.apply(
        lambda category: resolve_category_name(
            requested_name=category,
            canonical_category_map=canonical_category_map,
            sheet_name=sheet_name,
        )
    )

    name_changes = sorted(set(zip(
        original_categories,
        dataframe["MP source category"],
    )))

    for original_name, resolved_name in name_changes:

        if original_name != resolved_name:
            print(
                f"Matched MP source category {original_name!r} from "
                f"sheet {sheet_name!r} to master category "
                f"{resolved_name!r}."
            )


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# PARTICLE-PROPERTY INPUT
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Make a copy because additional generator-compatible columns are added below
df_ppp_original = dfs["Particle properties - MP source"].copy()

# Add the source-name columns expected by the shared particle generator
df_ppp_original["Compartment code name"] = (
    df_ppp_original["MP source category"]
)

df_ppp_original["Compartment full name"] = (
    df_ppp_original["MP source category"]
)

# Convert one row per MP source category into one row per
# MP source category-polymer combination
df_ppp_per_polymer = prepare_ppp_per_polymer(
    df_ppp_original=df_ppp_original,
)


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# POLYMER-DENSITY INPUT
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

df_polymer_densities = pd.read_excel(
    "Plastic_polymer_density_distributions.xlsx"
)

df_polymer_densities = prepare_polymer_density_table(
    df_polymer_densities=df_polymer_densities,
)


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# VALIDATE PARTICLE-PROPERTY INPUT
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

validate_all_ppp_inputs(
    df_ppp_per_polymer=df_ppp_per_polymer,
)


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# MODEL SETTINGS
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# number_particles_to_generate and M were loaded from the current run's
# metadata workbook above.

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# OUTPUT

# Specify the folder name in which the csv files with the parameters of the triangular TC distributions must be saved
TC_params_save_folder = SDTC_subfolder

# Store each plot type in its own subfolder.
TC_scatter_plots_folder = os.path.join(
    TC_params_save_folder,
    "TC vs CO scatter plots",
)
TC_histograms_folder = os.path.join(
    TC_params_save_folder,
    "TC histograms",
)
TC_boxplots_folder = os.path.join(
    TC_params_save_folder,
    "TC boxplots",
)

for TC_plot_folder in [
    TC_scatter_plots_folder,
    TC_histograms_folder,
    TC_boxplots_folder,
]:
    os.makedirs(
        TC_plot_folder,
        exist_ok=True,
    )

# Prepare the DataFrame in which the TCs will be stored
ROWS          = len(df_MP_categories)                                # number of rows for the TC DataFrame
columns_TC_ij = ['MP source category', 'Smallest particles go to'] + [f'TC_ij_{m}' for m in range(M)]
df_TC_ij      = pd.DataFrame(index = range(ROWS), columns = columns_TC_ij)

# Store each cutoff-size draw together with its corresponding transfer
# coefficients for the scatter plots and box plots.
cutoff_TC_tables = {}

#%%
################################################################################################################
# Calculate the TC_ij's #
#########################

# Loop through the MP source categories
for indx, row in df_MP_categories.iterrows():

    MP_category = row["MP source category"]

    print(" ")
    print(
        "--------------- MP source category:",
        MP_category,
        "-------------------------------------------------",
    )
    print(" ")

    df_TC_ij.at[indx, "MP source category"] = MP_category

    df_TC_ij.at[indx, "Smallest particles go to"] = (
        row["Smallest particles go to"]
    )

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Check particle-property input
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    matching_ppp_rows = df_ppp_per_polymer[
        df_ppp_per_polymer["Compartment code name"] == MP_category
    ]

    if matching_ppp_rows.empty:

        print(
            f"  Warning: The MP source category '{MP_category}' "
            "was not found in the particle-property input."
        )

        continue

    print(
        f"  Found particle-property input for MP source category: "
        f"{MP_category}."
    )

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Get cutoff-size distribution parameters
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    matching_row_for_CO = df_cutoff_range[
        df_cutoff_range["MP source category"] == MP_category
    ]

    if matching_row_for_CO.empty:

        print(
            f"  Warning: No cutoff-size parameters were found for "
            f"MP source category: {MP_category}"
        )

        continue

    if len(matching_row_for_CO) > 1:

        raise ValueError(
            f"Multiple cutoff-size rows were found for "
            f"MP source category '{MP_category}'."
        )

    matched_row_for_CO = matching_row_for_CO.iloc[0]

    CO_min = float(
        matched_row_for_CO["CO_min"]
    )

    CO_mode = float(
        matched_row_for_CO["CO_mode"]
    )

    CO_max = float(
        matched_row_for_CO["CO_max"]
    )

    print(" ")
    print(f"  Cutoff size minimum:     {CO_min:.3f}")
    print(f"  Cutoff size mode:        {CO_mode:.3f}")
    print(f"  Cutoff size maximum:     {CO_max:.3f}")
    print(" ")

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Generate particles for this MP source category
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    df_particles = generate_particles_for_source(
        df_ppp_per_polymer   = df_ppp_per_polymer,
        df_polymer_densities = df_polymer_densities,
        source_code_name     = MP_category,
        n_particles_total    = number_particles_to_generate,
    )

    print(
        f"  Generated {len(df_particles):,} particles for "
        f"MP source category: {MP_category}"
    )

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Draw cutoff sizes with Latin Hypercube sampling
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    lhs_samples_CO = lhs(
        1,
        samples=M,
    ).flatten()

    cutoff_sizes = triang.ppf(
        lhs_samples_CO,
        c=(CO_mode - CO_min) / (CO_max - CO_min),
        loc=CO_min,
        scale=CO_max - CO_min,
    )

    print(" ")
    print(f"  Selected {M} cutoff sizes.")
    print(" ")

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Divide particles and calculate transfer coefficients
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    for m, CO_m in enumerate(cutoff_sizes):

        group_1 = df_particles[
            df_particles["Length_µm"] <= CO_m
        ]

        group_2 = df_particles[
            df_particles["Length_µm"] > CO_m
        ]

        sum_volume_group_1 = (
            group_1["Volume_cm3"].sum()
        )

        sum_volume_group_2 = (
            group_2["Volume_cm3"].sum()
        )

        total_volume = (
            sum_volume_group_1
            +
            sum_volume_group_2
        )

        if total_volume <= 0:

            raise ValueError(
                f"Total particle volume is zero for MP source category "
                f"'{MP_category}'."
            )

        TC_ij = (
            sum_volume_group_1
            /
            total_volume
        )

        column_name = f"TC_ij_{m}"

        df_TC_ij.at[
            indx,
            column_name,
        ] = TC_ij

        cutoff_TC_tables.setdefault(MP_category, []).append({
            "Draw": m + 1,
            "Cutoff length (µm)": CO_m,
            "TC_ij": TC_ij,
            "TC_ik": 1 - TC_ij,
        })

#%%
#################################################################################################
# Save summary statistics of the calculated TC values
#################################################################################################

if cutoff_TC_tables:

    TC_statistics_records = []

    for MP_category, records in cutoff_TC_tables.items():

        TC_values = pd.Series(
            [record["TC_ij"] for record in records],
            dtype=float,
        ).dropna()

        first_quartile = TC_values.quantile(0.25)
        third_quartile = TC_values.quantile(0.75)

        TC_statistics_records.append({
            "MP source category": MP_category,
            "TC description": TC_description_by_category[MP_category],
            "Number of draws": int(TC_values.count()),
            "Number of unique TC values": int(TC_values.nunique()),
            "Minimum": TC_values.min(),
            "P5": TC_values.quantile(0.05),
            "Q1 (P25)": first_quartile,
            "Median (P50)": TC_values.median(),
            "Mean": TC_values.mean(),
            "Q3 (P75)": third_quartile,
            "P95": TC_values.quantile(0.95),
            "Maximum": TC_values.max(),
            "Interquartile range": third_quartile - first_quartile,
            "Standard deviation": TC_values.std(ddof=1),
        })

    df_TC_statistics = pd.DataFrame(TC_statistics_records)

    TC_statistics_workbook = os.path.join(
        TC_params_save_folder,
        f"TC_value_statistics_{run_datetimestamp}.xlsx",
    )

    with pd.ExcelWriter(
        TC_statistics_workbook,
        engine="openpyxl",
    ) as writer:

        df_TC_statistics.to_excel(
            writer,
            sheet_name="TC statistics",
            index=False,
        )

        worksheet = writer.sheets["TC statistics"]
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        worksheet.column_dimensions["A"].width = 28
        worksheet.column_dimensions["B"].width = 65
        worksheet.column_dimensions["C"].width = 18
        worksheet.column_dimensions["D"].width = 28

        for column_letter in "EFGHIJKLMN":
            worksheet.column_dimensions[column_letter].width = 22

        for row in worksheet.iter_rows(
            min_row=2,
            min_col=5,
            max_col=14,
        ):
            for cell in row:
                cell.number_format = "0.000000"

    print(
        "Saved the TC summary statistics to:",
        TC_statistics_workbook,
    )

#%%
#################################################################################################
# Plot drawn cutoff lengths and corresponding transfer coefficients
#################################################################################################

# Place Traditional_TCs.xlsx in the working directory used to run this script.
# Expected columns: MP source category, Distribution type, Min, Mode, Max,
# Lower mode, Upper mode. Use Trapezoidal for the Tyre wear row with two modes.
traditional_TC_workbook = "Traditional_TCs.xlsx"
df_traditional_TCs = load_traditional_TCs(traditional_TC_workbook)

if cutoff_TC_tables:

    for MP_category, records in cutoff_TC_tables.items():

        # Make the category safe for use in output filenames.
        file_category = re.sub(
            r"[\\/*?:\[\]]",
            "_",
            str(MP_category),
        ).strip()

        if not file_category:
            file_category = "MP source category"

        df_cutoff_TC = pd.DataFrame(records)

        # Each point represents one cutoff-size draw and its resulting TC.
        fig, ax = plt.subplots(figsize=(7, 5))
        has_reference = MP_category in df_traditional_TCs.index
        if has_reference:
            plot_traditional_TC(ax, df_traditional_TCs.loc[MP_category])
        else:
            print(f"No traditional TC reference for {MP_category!r}; plotting points only.")
        ax.scatter(
            df_cutoff_TC["Cutoff length (µm)"],
            df_cutoff_TC["TC_ij"],
            zorder=3,
            s=28,
            alpha=1.0,
            color="black",
            edgecolors="none",
        )
        ax.set_xlabel("Drawn cutoff length (µm)")
        ax.set_ylabel("TC")
        ax.set_ylim(bottom=0)

        # Use the configured cutoff-size distribution limits as the exact
        # x-axis boundaries and divide that interval into five ticks.
        cutoff_parameters = df_cutoff_range.loc[
            df_cutoff_range["MP source category"] == MP_category
        ].iloc[0]
        cutoff_min = float(cutoff_parameters["CO_min"])
        cutoff_max = float(cutoff_parameters["CO_max"])
        x_ticks = np.linspace(
            cutoff_min,
            cutoff_max,
            5,
        )
        ax.set_xticks(x_ticks)
        ax.set_xlim(
            cutoff_min,
            cutoff_max,
        )
        ax.set_title(
            textwrap.fill(
                TC_description_by_category[MP_category],
                width=55,
            ),
            pad=12,
        )
        # Draw the grid behind the scatter points.
        ax.set_axisbelow(True)
        ax.grid(
            True,
            linestyle="-",
            linewidth=0.5,
            color="lightgrey",
            alpha=0.7,
        )
        if has_reference:
            ax.legend(fontsize=8)
        fig.tight_layout()

        scatter_file = os.path.join(
            TC_scatter_plots_folder,
            f"Cutoff_length_vs_TC_{file_category}.png",
        )
        fig.savefig(
            scatter_file,
            dpi=300,
        )
        plt.close(fig)

        # Save one vertical box plot for this MP source category.
        fig, ax = plt.subplots(figsize=(7, 5))
        individual_boxplot = ax.boxplot(
            df_cutoff_TC["TC_ij"],
            vert=True,
            patch_artist=True,
            whis=(0, 100),
            showfliers=False,
        )

        for box in individual_boxplot["boxes"]:
            box.set_facecolor("#4C78A8")
            box.set_alpha(1.0)

        for median in individual_boxplot["medians"]:
            median.set_color("black")
            median.set_linewidth(1.5)

        ax.set_xticks([])
        ax.set_ylabel("TC")
        ax.set_ylim(bottom=0)
        ax.set_title(
            textwrap.fill(
                TC_description_by_category[MP_category],
                width=55,
            ),
            pad=12,
        )
        # Draw the horizontal grid behind the box plot.
        ax.set_axisbelow(True)
        ax.grid(
            True,
            axis="y",
            linestyle="-",
            linewidth=0.5,
            color="lightgrey",
            alpha=0.7,
        )
        fig.tight_layout()

        individual_boxplot_file = os.path.join(
            TC_boxplots_folder,
            f"TC_boxplot_{file_category}.png",
        )
        fig.savefig(
            individual_boxplot_file,
            dpi=300,
        )
        plt.close(fig)

    # Compare the TC_ij distributions of all MP source categories in one
    # horizontal box plot. Whiskers show the full minimum-to-maximum range.
    boxplot_categories = list(cutoff_TC_tables.keys())
    boxplot_descriptions = [
        textwrap.fill(
            TC_description_by_category[category],
            width=65,
        )
        for category in boxplot_categories
    ]
    boxplot_values = [
        [record["TC_ij"] for record in cutoff_TC_tables[category]]
        for category in boxplot_categories
    ]

    boxplot_height = max(
        7,
        0.75 * len(boxplot_categories) + 1.5,
    )

    def save_TC_boxplot(x_max, file_name):

        fig, ax = plt.subplots(
            # Use a very wide figure so the wrapped TC descriptions still
            # leave a large plotting area for comparing the TC distributions.
            figsize=(20, boxplot_height),
        )
        boxplot = ax.boxplot(
            boxplot_values,
            vert=False,
            patch_artist=True,
            whis=(0, 100),
            showfliers=False,
        )

        for box in boxplot["boxes"]:
            box.set_facecolor("#4C78A8")
            box.set_alpha(1.0)

        for median in boxplot["medians"]:
            median.set_color("black")
            median.set_linewidth(1.5)

        ax.set_yticks(
            range(1, len(boxplot_categories) + 1),
        )
        ax.set_yticklabels(
            boxplot_descriptions,
            fontsize=20,
        )
        ax.set_xlim(0, x_max)

        tick_step = 0.1 if x_max == 1 else 0.01
        ax.set_xticks(
            np.arange(
                0,
                x_max + tick_step / 2,
                tick_step,
            )
        )
        ax.tick_params(
            axis="x",
            labelsize=20,
        )

        ax.invert_yaxis()
        # Draw the vertical grid behind the horizontal box plots.
        ax.set_axisbelow(True)
        ax.grid(
            True,
            axis="x",
            linestyle="-",
            linewidth=0.5,
            color="lightgrey",
            alpha=0.7,
        )

        # Reserve substantial space for the wrapped descriptions. The figure
        # is also saved with a tight bounding box below, which guarantees that
        # no label extending beyond this margin is cut off in the PNG.
        fig.subplots_adjust(
            left=0.38,
            right=0.985,
            bottom=0.08,
            top=0.98,
        )

        output_file = os.path.join(
            TC_boxplots_folder,
            file_name,
        )
        fig.savefig(
            output_file,
            dpi=300,
            bbox_inches="tight",
            pad_inches=0.15,
        )
        plt.close(fig)

        return output_file

    TC_boxplot_file = save_TC_boxplot(
        x_max=1,
        file_name="TC_ij_ranges_per_MP_source_category.png",
    )

    TC_boxplot_zoomed_file = save_TC_boxplot(
        x_max=0.1,
        file_name="TC_ij_ranges_per_MP_source_category_0_to_0.1.png",
    )

    print(
        "Saved the cutoff-length versus TC scatter plots to:",
        TC_scatter_plots_folder,
    )
    print(
        "Saved the individual vertical TC box plots to:",
        TC_boxplots_folder,
    )
    print(
        "Saved the TC_ij box plot for all MP source categories to:",
        TC_boxplot_file,
    )
    print(
        "Saved the zoomed TC_ij box plot (0-0.1) to:",
        TC_boxplot_zoomed_file,
    )

else:

    print(
        "Warning: No cutoff-length and TC results were available to save."
    )
        
#%%        
#################################################################################################
# Checks
#################################################################################################

print(" ")

for index, row in df_TC_ij.iterrows():
    
    print(f"INFO about the TC values that are computed for particles from the category {row['MP source category']}:")
    
    # Extract all the computed TC values
    TC_values = row[2:]  
    
    # Count the number of TC values equal to 0 and 1
    count_zeros = (TC_values == 0).sum()
    count_ones  = (TC_values == 1).sum()

    # Check unique TC values
    unique_TC_values              = TC_values.unique()
    number_of_unique_TC_values    = len(unique_TC_values)
    
    # Calculate minimum, maximum, and mean TC values
    minimum_TC_value = TC_values.min()
    mean_TC_value    = TC_values.mean()
    maximum_TC_value = TC_values.max()

    print(f'  Unique TC values: {number_of_unique_TC_values}')
    print(f'  Number of TC = 0: {count_zeros}')
    print(f'  Number of TC = 1: {count_ones}')
    print(f'  Minimum TC value: {minimum_TC_value}')
    print(f'  Mean TC value   : {mean_TC_value}')
    print(f'  Maximum TC value: {maximum_TC_value}')
    print(' ')

print('~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~') 
print('~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~') 
print('~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~')   
print(' ') 

#%%
#################################################################################################
# Fit triangular distribution through all the M T_ij's
#################################################################################################

# Fit a triangular distribution 
df_TC_ij_triangular_params = fit_triangular_distribution(df_TC_ij)


#%%
# Merge the df_flows_info and df_TC_ij_triangular_params dataframes on the 'MP source category' column
final_TC_ij_triangular_params = pd.merge(df_flows_info, 
                                         df_TC_ij_triangular_params, 
                                         on = 'MP source category', 
                                         how = 'inner')

Final_TC_ij_triangular_params = final_TC_ij_triangular_params.drop(columns = ['MP source category'])

#%%
timestamp_str = Create_datetimestamped_output_folder_paths.datetime_stamp

# Create the file name
TC_triangular_params_file_name = f"TC_triangular_params_{timestamp_str}.csv"

# Create the full file path (folder + filename)
full_file_path = os.path.join(TC_params_save_folder, TC_triangular_params_file_name)

# Save the minimum, mode, and maximum values of the triangular distributions to the CSV file
Final_TC_ij_triangular_params.to_csv(full_file_path, index=False)

# Also save this file to the current working directory as "TC_triangular_params.csv"
Final_TC_ij_triangular_params.to_csv("TC_triangular_params.csv", index = False)

print("********")
print(df_flows_info.columns)
print(df_TC_ij_triangular_params.columns)

#%%
#################################################################################################
# Plots of the TCs
#################################################################################################

# Plot a histogram of the TCs and the fitted triangular distribution
plot_histogram_with_fitted_distribution(
    df_TC_ij,
    df_TC_ij_triangular_params,
    TC_histograms_folder,
    TC_description_by_category,
)

