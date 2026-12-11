#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# This file is a modified and extended version of plotting code originally
# based on the visualization section of Kawecki’s Case_study_runner.py
# (https://github.com/empa-tsl/plastic-dpmfa/blob/master/CaseStudy_Runner.py).
#
# Modifications include generalization to all compartments, flexible statistical summaries
# (median–IQR or mean ± std), and improved figure formatting and modular output handling.
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

print("####################################################################################################################")
print("####################################################################################################################")
print("### P L O T  M A S S  F L O W S ####################################################################################")
print("####################################################################################################################")
print("####################################################################################################################")
print(" ")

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

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from matplotlib.backends.backend_pdf import PdfPages

import Config_set_output_base_directory

#%%
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
# Provide the timestamp of the Module 1 output that you want to plot.
# If you want the most recent run, then set user_defined_datetime = None
# If you want a specific run, then set user_defined_datetime = "yyyy-mm-dd--hh-mm"
# (for example: "2025-09-16--23-00")
user_defined_datetime = None
#@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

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

print(" ")
#%%
# The metadata workbook is stored in the project folder.
project_folder = Path.cwd()

# Timestamped model-output folders may be stored in the project folder or at
# another location, such as an external drive.
output_base_dir = Path(
    Config_set_output_base_directory.output_base_dir
)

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
    Select the Module 1 metadata file.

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
        "user_defined_datetime is None\n"
        "Using the most recent Module 1 metadata file:\n"
        f"{metadata_path}"
    )

    return metadata_path, selected_datetime


(
    metadata_file,
    selected_module_1_datetime,
) = select_module_1_metadata_file(
    project_folder=project_folder,
    selected_datetime=user_defined_datetime,
)

run_config = load_config_metadata(metadata_file)

required_run_settings = {
    "OS_env",
    "model_type",
    "reg",
    "startyear",
    "endyear",
    "modelled_years",
    "RUNS",
    "mat",
    "seed",
    "size_dep_TCs",
}
missing_run_settings = required_run_settings - set(run_config)

if missing_run_settings:
    raise KeyError(
        "The metadata file is missing these settings: "
        f"{sorted(missing_run_settings)}"
    )

OS_env = run_config["OS_env"]
model_type = run_config["model_type"]
reg = run_config["reg"]
startYear = int(run_config["startyear"])
endYear = int(run_config["endyear"])
modelledYears = run_config["modelled_years"]
RUNS = int(run_config["RUNS"])
mat = run_config["mat"]
seed = int(run_config["seed"])
sdtc = bool(run_config["size_dep_TCs"])
Tperiods = endYear - startYear + 1

folder_type = "SDTC" if sdtc else "NSDTC"
selected_output_subfolder = (
    Path(output_base_dir)
    / (
        f"My_output_files_Module_1_{folder_type}__"
        f"{selected_module_1_datetime}"
    )
)

if not selected_output_subfolder.is_dir():
    raise FileNotFoundError(
        "The Module 1 output folder described by the metadata does "
        "not exist:\n"
        f"{selected_output_subfolder}"
    )

print(f"I'm going to plot Module 1 output data stored in:\n{selected_output_subfolder}\n")

#%%
# =====================================================================================
def load_pickle(path):
    
    """Load a pickle file safely."""
    
    if os.path.isfile(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    
    else:
        raise FileNotFoundError(f"Pickle file not found: {path}")
# =====================================================================================

# In the selected output folder there must be a folder called "Module_1_pickle_files"
pickle_dir_path         = os.path.join(selected_output_subfolder, "Module_1_pickle_files")

# Create paths to the pickle files
path_loggedtotalinflows = os.path.join(pickle_dir_path, "LoggedTotalInflows.pkl")
path_loggedoutflows     = os.path.join(pickle_dir_path, "LoggedOutflows.pkl")
path_stocks             = os.path.join(pickle_dir_path, "Stocks.pkl")
path_sinks              = os.path.join(pickle_dir_path, "Sinks.pkl")

# Load the pickle files
LoggedTotalInflows      = load_pickle(path_loggedtotalinflows)
LoggedOutflows          = load_pickle(path_loggedoutflows)
Stocks                  = load_pickle(path_stocks)
Sinks                   = load_pickle(path_sinks)

#%%
# =====================================================================================
# Create an output folder for the plots that we are about to generate
module_1_plots_folder_name = "Module_1_plots"
module_1_plots_folder_path = os.path.join(selected_output_subfolder, module_1_plots_folder_name)

os.makedirs(module_1_plots_folder_path, exist_ok=True)
print(f"Created plots folder: {module_1_plots_folder_path}")

#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

print(" ")
print("Making plots... Please be patient :)")
print(" ")

#%%
##########################################
# Plot total inflow for all compartments #
##########################################

# Create a pdf document with multiple pages
pp = PdfPages(
    module_1_plots_folder_path
    + '/TimeSeries_TOTAL_INFLOWS_' + reg + '_' + mat + '.pdf'
)

# Set the scale for the x axis
xScale = np.arange(startYear, startYear + Tperiods)

for compartmentname, loggedtotalinflows in LoggedTotalInflows.items():

    # loggedtotalinflows has shape: (n_runs, n_years)

    central = []
    lower   = []
    upper   = []

    for i in range(np.shape(loggedtotalinflows)[1]):

        data = loggedtotalinflows[:, i]

        if statistic_to_plot == "median_iqr":
            central.append(np.median(data))
            lower.append(np.percentile(data, 25))
            upper.append(np.percentile(data, 75))

        elif statistic_to_plot == "mean_std":
            mean_val = np.mean(data)
            std_val  = np.std(data)

            central.append(mean_val)
            lower.append(mean_val - std_val)
            upper.append(mean_val + std_val)

        else:
            raise ValueError(
                "statistic_to_plot must be 'median_iqr' or 'mean_std'"
            )

    # Create a new figure
    fig = plt.figure('INFLOW_' + compartmentname)

    plt.title(
        'Total mass inflow into:\n' + compartmentname,
        fontsize=12
    )

    plt.xlabel('Year', fontsize=11)
    plt.ylabel('Mass (kt)', fontsize=11)

    plt.xticks(np.arange(startYear, startYear + Tperiods, 10))

    # Shaded uncertainty band
    plt.fill_between(
        xScale,
        lower,
        upper,
        color='lightgrey',
        alpha=0.5,
        label=(
            '25–75% range'
            if statistic_to_plot == "median_iqr"
            else 'Mean ± 1 STD'
        )
    )

    # Central tendency and bounds
    if statistic_to_plot == "median_iqr":
        plt.plot(
            xScale, central,
            color='black', linewidth=1.5,
            label='Median'
        )
        plt.plot(
            xScale, lower,
            color='blue', linestyle='dashed', linewidth=1,
            label='25% quantile'
        )
        plt.plot(
            xScale, upper,
            color='red', linestyle='dashed', linewidth=1,
            label='75% quantile'
        )

    elif statistic_to_plot == "mean_std":
        plt.plot(
            xScale, central,
            color='black', linewidth=1.5,
            label='Mean'
        )
        plt.plot(
            xScale, lower,
            color='blue', linestyle='dashed', linewidth=1,
            label='Mean − 1 STD'
        )
        plt.plot(
            xScale, upper,
            color='red', linestyle='dashed', linewidth=1,
            label='Mean + 1 STD'
        )

    plt.grid(which='both', axis='both')

    plt.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.25),
        ncol=2,
        frameon=False
    )

    plt.tight_layout()
    pp.savefig()
    plt.close(fig)

# Close the multipage pdf object
pp.close()

print(
    "I plotted the total inflow for all compartments and saved it to a pdf file "
    "whose name starts with: TimeSeries_TOTAL_INFLOWS_"
)

#%%
##################
# Plot all flows #
##################

from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import matplotlib.pyplot as plt

# Create a pdf document with multiple pages
pp = PdfPages(
    module_1_plots_folder_path
    + '/TimeSeries_ALL_FLOWS_' + reg + '_' + mat + '.pdf'
)

# Set the scale for the x axis
xScale = np.arange(startYear, startYear + Tperiods)

for Comp in LoggedOutflows:

    for comp, outflowrecord in Comp.outflowRecord.items():

        # outflowrecord has shape: (n_runs, n_years)

        central = []
        lower   = []
        upper   = []

        for i in range(np.shape(outflowrecord)[1]):

            data = outflowrecord[:, i]

            if statistic_to_plot == "median_iqr":
                central.append(np.median(data))
                lower.append(np.percentile(data, 25))
                upper.append(np.percentile(data, 75))

            elif statistic_to_plot == "mean_std":
                mean_val = np.mean(data)
                std_val  = np.std(data)

                central.append(mean_val)
                lower.append(mean_val - std_val)
                upper.append(mean_val + std_val)

            else:
                raise ValueError(
                    "statistic_to_plot must be 'median_iqr' or 'mean_std'"
                )

        # Create a new figure
        fig = plt.figure('FLOW from ' + Comp.name + ' to ' + comp)

        plt.title(
            'Flow from\n' + Comp.name + ' -->\n' + comp,
            fontsize=12
        )

        plt.xlabel('Year', fontsize=11)
        plt.ylabel('Mass (kt)', fontsize=11)

        plt.xticks(np.arange(startYear, startYear + Tperiods, 10))

        # Shaded uncertainty band
        plt.fill_between(
            xScale,
            lower,
            upper,
            color='lightgrey',
            alpha=0.5,
            label=(
                '25–75% range'
                if statistic_to_plot == "median_iqr"
                else 'Mean ± 1 STD'
            )
        )

        # Central tendency and bounds
        if statistic_to_plot == "median_iqr":
            plt.plot(
                xScale, central,
                color='black', linewidth=1.5,
                label='Median'
            )
            plt.plot(
                xScale, lower,
                color='blue', linestyle='dashed', linewidth=1,
                label='25% quantile'
            )
            plt.plot(
                xScale, upper,
                color='red', linestyle='dashed', linewidth=1,
                label='75% quantile'
            )

        elif statistic_to_plot == "mean_std":
            plt.plot(
                xScale, central,
                color='black', linewidth=1.5,
                label='Mean'
            )
            plt.plot(
                xScale, lower,
                color='blue', linestyle='dashed', linewidth=1,
                label='Mean − 1 STD'
            )
            plt.plot(
                xScale, upper,
                color='red', linestyle='dashed', linewidth=1,
                label='Mean + 1 STD'
            )

        plt.grid(which='both', axis='both')

        plt.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.25),
            ncol=2,
            frameon=False
        )

        plt.tight_layout()
        pp.savefig()
        plt.close(fig)

# Close the multipage pdf object
pp.close()

print(
    "I plotted all flows and saved it to a pdf file whose name starts with: "
    "TimeSeries_ALL_FLOWS_"
)

#%%
#################################################
# Plot mass inventory in the stock compartments #
#################################################

from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import matplotlib.pyplot as plt

# Create pdf document with multiple pages
pp = PdfPages(
    module_1_plots_folder_path
    + '/TimeSeries_MASS_in_STOCKS_' + reg + '_' + mat + '.pdf'
)

# Set the scale for the x axis
xScale = np.arange(startYear, startYear + Tperiods)

for stock in Stocks:

    stockinventory = stock.inventory  # shape: (n_runs, n_years)

    central = []
    lower   = []
    upper   = []

    for i in range(np.shape(stockinventory)[1]):

        data = stockinventory[:, i]

        if statistic_to_plot == "median_iqr":
            central.append(np.median(data))
            lower.append(np.percentile(data, 25))
            upper.append(np.percentile(data, 75))

        elif statistic_to_plot == "mean_std":
            mean_val = np.mean(data)
            std_val  = np.std(data)

            central.append(mean_val)
            lower.append(mean_val - std_val)
            upper.append(mean_val + std_val)

        else:
            raise ValueError(
                "statistic_to_plot must be 'median_iqr' or 'mean_std'"
            )

    # Create a new figure
    fig = plt.figure('STOCK_' + stock.name)

    plt.title('Mass in ' + stock.name, fontsize=12)

    plt.xlabel('Year', fontsize=11)
    plt.ylabel('Mass (kt)', fontsize=11)

    plt.xticks(np.arange(startYear, startYear + Tperiods, 10))

    # Shaded uncertainty band
    plt.fill_between(
        xScale,
        lower,
        upper,
        color='lightgrey',
        alpha=0.5,
        label=(
            '25–75% range'
            if statistic_to_plot == "median_iqr"
            else 'Mean ± 1 STD'
        )
    )

    # Central tendency and bounds
    if statistic_to_plot == "median_iqr":
        plt.plot(
            xScale, central,
            color='black', linewidth=1.5,
            label='Median'
        )
        plt.plot(
            xScale, lower,
            color='blue', linestyle='dashed', linewidth=1,
            label='25% quantile'
        )
        plt.plot(
            xScale, upper,
            color='red', linestyle='dashed', linewidth=1,
            label='75% quantile'
        )

    elif statistic_to_plot == "mean_std":
        plt.plot(
            xScale, central,
            color='black', linewidth=1.5,
            label='Mean'
        )
        plt.plot(
            xScale, lower,
            color='blue', linestyle='dashed', linewidth=1,
            label='Mean − 1 STD'
        )
        plt.plot(
            xScale, upper,
            color='red', linestyle='dashed', linewidth=1,
            label='Mean + 1 STD'
        )

    plt.grid(which='both', axis='both')

    plt.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.25),
        ncol=2,
        frameon=False
    )

    plt.tight_layout()
    pp.savefig()
    plt.close(fig)

# Close the multipage pdf object
pp.close()

print(
    "I plotted the mass inventory in the stock compartments and saved it to a "
    "pdf file whose name starts with: TimeSeries_MASS_in_STOCKS_"
)

#%%
################################################
# Plot mass inventory in the sink compartments #
################################################

from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import matplotlib.pyplot as plt

# Create pdf document with multiple pages
pp = PdfPages(
    module_1_plots_folder_path
    + '/TimeSeries_MASS_in_SINKS_' + reg + '_' + mat + '.pdf'
)

# Set the scale for the x axis
xScale = np.arange(startYear, startYear + Tperiods)

for sink in Sinks:

    sinkinventory = sink.inventory  # shape: (n_runs, n_years)

    central = []
    lower   = []
    upper   = []

    for i in range(np.shape(sinkinventory)[1]):

        data = sinkinventory[:, i]

        if statistic_to_plot == "median_iqr":
            central.append(np.median(data))
            lower.append(np.percentile(data, 25))
            upper.append(np.percentile(data, 75))

        elif statistic_to_plot == "mean_std":
            mean_val = np.mean(data)
            std_val  = np.std(data)

            central.append(mean_val)
            lower.append(mean_val - std_val)
            upper.append(mean_val + std_val)

        else:
            raise ValueError(
                "statistic_to_plot must be 'median_iqr' or 'mean_std'"
            )

    # Create a new figure
    fig = plt.figure('SINK_' + sink.name)

    plt.title('Mass in ' + sink.name, fontsize=12)

    plt.xlabel('Year', fontsize=14)
    plt.ylabel('Mass (kt)', fontsize=14)

    plt.xticks(np.arange(startYear, startYear + Tperiods, 10))

    # Shaded uncertainty band
    plt.fill_between(
        xScale,
        lower,
        upper,
        color='lightgrey',
        alpha=0.5,
        label=(
            '25–75% range'
            if statistic_to_plot == "median_iqr"
            else 'Mean ± 1 STD'
        )
    )

    # Central tendency and bounds
    if statistic_to_plot == "median_iqr":
        plt.plot(
            xScale, central,
            color='black', linewidth=1.5,
            label='Median'
        )
        plt.plot(
            xScale, lower,
            color='blue', linestyle='dashed', linewidth=1,
            label='25% quantile'
        )
        plt.plot(
            xScale, upper,
            color='red', linestyle='dashed', linewidth=1,
            label='75% quantile'
        )

    elif statistic_to_plot == "mean_std":
        plt.plot(
            xScale, central,
            color='black', linewidth=1.5,
            label='Mean'
        )
        plt.plot(
            xScale, lower,
            color='blue', linestyle='dashed', linewidth=1,
            label='Mean − 1 STD'
        )
        plt.plot(
            xScale, upper,
            color='red', linestyle='dashed', linewidth=1,
            label='Mean + 1 STD'
        )

    plt.grid(which='both', axis='both')

    plt.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.25),
        ncol=2,
        frameon=False
    )

    plt.tight_layout()
    pp.savefig()
    plt.close(fig)

# Close the multipage pdf object
pp.close()

print(
    "I plotted the mass inventory in the sink compartments and saved it to a "
    "pdf file whose name starts with: TimeSeries_MASS_in_SINKS_"
)


#%%
print(" ")
print("All these plots can be found in the folder Module_1_plots in the folder My_output_files_Module_1__yyy-mm-dd--hh-mm.")
