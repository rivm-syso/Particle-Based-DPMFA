#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# This script uses the DPMFA Python package (external dependency). See original 
# repository for licensing and usage conditions.
#
# This script implements a model setup and simulation workflow based on Kawecki’s
# Case_study_runner.py (https://github.com/empa-tsl/plastic-dpmfa/blob/master/CaseStudy_Runner.py), 
# which has been adapted and extended for this work.
#
# This script calls other scripts with different original authorships and
# licenses:
#
# Name script             Original author            Later adapted by                                  
# ------------------------------------------------------------------------------------------------------------
# Excel_to_csvs.py        Michelle Steenmeijer       Anne Hids, Yvette Mellink                         
# Database_setup.py       Michelle Steenmeijer       Anne Hids, Yvette Mellink                         
# Input_size_pdfs.py      Yvette Mellink             -                                                 
# Size_dependent_TCs.py   Yvette Mellink             -                                                 
# TruncatingFunctions.py  Delphine Kawecki           Yvette Mellink                                    
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

print(" ")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("*** MODULE 1  THE(D)PMFA MODEL ********************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print(" ")

#%%
print("####################################################################################################################")
print("### I M P O R T ####################################################################################################")
print("####################################################################################################################")
print(" ")

import os
import importlib
import pandas as pd
import numpy as np
import pickle
from contextlib import redirect_stdout
from pathlib import Path
from dpmfa import components as cp
from DPMFA_simulator_with_TC_logging import SimulatorWithTCLogging

print("Successfully imported all necessary libraries and packages.")
print(" ")


def import_module_with_print_log(
    module_name,
    log_filename,
):
    """
    Import and execute a module while writing its print statements to a
    separate UTF-8 text file.

    Standard output is restored automatically, including when the imported
    module raises an exception.
    """

    with open(
        log_filename,
        "w",
        encoding="utf-8",
    ) as log_file:

        with redirect_stdout(log_file):
            imported_module = importlib.import_module(
                module_name
            )

    return imported_module


#%%
print("####################################################################################################################")
print("### F I L E  S T O R A G E #########################################################################################")
print("####################################################################################################################")
print(" ")

import Config_set_output_base_directory
import Create_datetimestamped_output_folder_paths
import Config_Module_1


print("All data files that we are about to generate will be stored at:")
print(Config_set_output_base_directory.output_base_dir)
print("In that location you can find subfolders with a timestamp.")
print(" ")

#%%
print("####################################################################################################################")
print("### M O D E L  I N P U T ###########################################################################################")
print("####################################################################################################################")
print(" ")

# Fetch parameters from Config_Module_1:
scripts_main_dir  = Config_Module_1.scripts_main_dir
main_input_file   = Config_Module_1.main_input_file
OS_env            = Config_Module_1.OS_env
modelname         = Config_Module_1.modelname
model_type        = Config_Module_1.model_type
reg               = Config_Module_1.reg
startYear         = Config_Module_1.startyear
endYear           = Config_Module_1.endyear
modelledYears     = Config_Module_1.modelled_years
RUNS              = Config_Module_1.RUNS
mat               = Config_Module_1.mat
seed              = Config_Module_1.seed
sdtc              = Config_Module_1.size_dep_TCs

def save_config_metadata(
    config_module,
    output_folder,
    datetimestamp,
):
    """
    Save all settings from a configuration module to an Excel file.
    """

    metadata_rows = []

    for setting_name, setting_value in vars(config_module).items():

        # Skip internal Python variables
        if setting_name.startswith("_"):
            continue

        # Skip imported modules, functions, and classes
        if isinstance(setting_value, type(os)) or callable(setting_value):
            continue

        # Convert arrays and other collections into readable text
        if isinstance(setting_value, np.ndarray):
            excel_value = ", ".join(
                str(value)
                for value in setting_value.tolist()
            )

        elif isinstance(setting_value, (list, tuple, set)):
            excel_value = ", ".join(
                str(value)
                for value in setting_value
            )

        elif isinstance(setting_value, Path):
            excel_value = str(setting_value)

        elif isinstance(setting_value, np.generic):
            excel_value = setting_value.item()

        else:
            excel_value = setting_value

        metadata_rows.append({
            "Setting": setting_name,
            "Value": excel_value,
            "Data type": type(setting_value).__name__,
        })

    df_metadata = pd.DataFrame(metadata_rows)

    metadata_file = (
        Path(output_folder)
        / f"Metadata_Run_{datetimestamp}.xlsx"
    )

    with pd.ExcelWriter(
        metadata_file,
        engine="openpyxl",
    ) as writer:

        df_metadata.to_excel(
            writer,
            sheet_name="Module 1 settings",
            index=False,
        )

        worksheet = writer.sheets["Module 1 settings"]

        # Make the columns easier to read
        worksheet.column_dimensions["A"].width = 55
        worksheet.column_dimensions["B"].width = 100
        worksheet.column_dimensions["C"].width = 20

        # Keep the header visible while scrolling
        worksheet.freeze_panes = "A2"

        # Enable filters
        worksheet.auto_filter.ref = worksheet.dimensions

    return metadata_file

# Use the timestamp that was created for all output folders
run_datetimestamp = (
    Create_datetimestamped_output_folder_paths.datetime_stamp
)

# Save the configuration used for this run in the current working directory
metadata_file = save_config_metadata(
    config_module=Config_Module_1,
    output_folder=Path.cwd(),
    datetimestamp=run_datetimestamp,
)

print(
    "Metadata file successfully created:\n"
    f"{metadata_file}"
)

M1_1_output_filename = "M1_1_printing_statements.txt"

print(
    "\nRedirecting printing statements of M1_1_Excel_to_csvs to:\n"
    f"{M1_1_output_filename}"
)

M1_1_Excel_to_csvs = import_module_with_print_log(
    module_name="M1_1_Excel_to_csvs",
    log_filename=M1_1_output_filename,
)

print("M1_1_Excel_to_csvs successfully executed!")

M1_2_output_filename = "M1_2_printing_statements.txt"

print(
    "\nRedirecting printing statements of M1_2_Database_setup to:\n"
    f"{M1_2_output_filename}"
)

M1_2_Database_setup = import_module_with_print_log(
    module_name="M1_2_Database_setup",
    log_filename=M1_2_output_filename,
)

db_name          = M1_2_Database_setup.db_name
path_to_database = M1_2_Database_setup.path_to_database

print('M1_2_Database_setup successfully executed!')

# The code 'Input_size_pdfs.py' generates the size distributions of
# particles emitted by some of our sources based on data from literature.

# For these sources the particle size distribution is computed in the code
# 'Input_size_pdfs.py':
#  1. size distrbution for particles released during paint weathering
#  2. size distrbution for particles released during paint removal
#  3. size distrbution for particles released during textile washing
#  4. size distrbution for particles released during textile drying
#  5. size distrbution for particles released during textile wear
#  6. size distrbution for particles released from tires


# List of required files
required_files = ["KDE_paint_weathering.pkl",
                  "KDE_textile_washing.pkl",
                  "KDE_textile_drying.pkl",
                  "Exp_distr_textile_wear.pkl",
                  "CDF_tyre_wear.pkl"]

# Check if all required files are present in the current working directory
if not all(os.path.isfile(file) for file in required_files):

    M1_3_output_filename = "M1_3_printing_statements.txt"

    print(
        "\nRedirecting printing statements of M1_3_Input_size_pdfs to:\n"
        f"{M1_3_output_filename}"
    )

    M1_3_Input_size_pdfs = import_module_with_print_log(
        module_name="M1_3_Input_size_pdfs",
        log_filename=M1_3_output_filename,
    )

    print('M1_3_Input_size_pdfs successfully executed!')
    print(" ")

else:
    print(" ")
    print("The pickle files that contain the plastic particle size distributions are already present.")
    print("Therefore, I did not need to run the code 'M1_3_Input_size_pdfs.py'.")

if sdtc:
        
    print(" ")
    
    # Name of the file that contains the parameters of triangular distributions that define size dependent transfer coefficients
    TC_csv_filename = 'TC_triangular_params.csv'
    
    # Construct the full path to the csv file
    TC_csv_file_path = os.path.join(scripts_main_dir, TC_csv_filename)
    
    # Check if the csv file already exists
    if not os.path.isfile(TC_csv_file_path):
        print("The TC_triangular_params.csv file is not found. Therefore, I'm going to execute the code 'M1_4_Size_dependent_TCs.py'.")
        
        size_dep_TC_output_filename = 'M1_4_printing_statements.txt'
        print(f"Redirecting printing statements of the code 'M1_4_Size_dependent_TCs' to file: {size_dep_TC_output_filename}")
        print(" ")
        print("I'm running the code 'M1_4_Size_dependent_TCs.py' now ... Please be patient :)")
        print(" ")
        
        M1_4_Size_dependent_TCs = import_module_with_print_log(
            module_name="M1_4_Size_dependent_TCs",
            log_filename=size_dep_TC_output_filename,
        )
        
        print("M1_4_Size_dependent_TCs successfully executed!")
        print(" ")
        
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("README")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("The TC_triangular_params.csv file is now generated and stored in two locations:")
        print(" 1. in the folder My_size_dependent_TCs__YYYY-MM-DD--HH-MM, in the format: TC_triangular_params_YYYY-MM-DD--HH-MM.csv.")
        print(" 2. in the current working directory under the name 'TC_triangular_params.csv'.")
        print(" ")
        print("So once you run the code 'M1_4_Size_dependent_TCs.py', you create the file 'TC_triangular_params.csv'.")
        print("Next time you run the 'Run_Module_1.py' script, it will find the file 'TC_triangular_params.csv' in the")
        print("current working directory and therefore will not run the code in 'M1_4_Size_dependent_TCs.py' again.")
        print("This saves you computation time --> you're welcome!")
        print(" ")
        
    else:
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("README")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("I found the 'TC_triangular_params.csv' file in the working directory. Therefore, the")
        print("'M1_4_Size_dependent_TCs.py' code was not executed. This is ok if you wish you continue the")
        print("computations with the size dependent TC distributions that have been computed previously. However, if you changed")
        print("anything in the input file 'Input_for_size_dependent_TCs.xlsx', then you have to manually remove the")
        print("'TC_triangular_params.csv' from the current working directory. Then run the Run_Module_1.py code again")
        print("and this time it will not find the 'TC_triangular_params.csv' in the current working directory and thus the")
        print("'M1_4_Size_dependent_TCs.py' code will be exectued to find the new size dependent TC distributions.")
        print(" ")

else:
    print(" ")
    print("This run is with non-size-dependent transfer coefficients. Therefore, the code 'M1_4_Size_dependent_TCs.py' is not executed.")

print(" ")

#%%
print("####################################################################################################################")
print("### M O D E L  S E T - U P #########################################################################################")
print("####################################################################################################################")
print(" ")

import M1_5_Setup_model as su

print('M1_5_Setup_model is imported as su! The function defined in M1_5_Setup_model.py can from now on be executed by calling "su".')

# Note:
# When you import setup_model, the code in setup_model.py is not executed yet. You can execute its def function
# by calling it with 'su'.

Tperiods = endYear - startYear + 1

print(" ")
print(
    "The model will run from",
    startYear,
    "to",
    endYear,
)

print('So a period of', Tperiods,  'years.')
print(" ")
print("The modelname is:", modelname)

setup_model_output_filename = 'M1_5_printing_statements.txt'

print(" ")
print(f"Redirecting printing statements of su.setupModel to file: {setup_model_output_filename}")

with open(
    setup_model_output_filename,
    "w",
    encoding="utf-8",
) as log_file:

    with redirect_stdout(log_file):
        WURIVM = su.setupModel(
            path_to_database,
            modelname,
            RUNS,
            mat,
            startYear,
            endYear,
        )

print("I am creating an object of the simulator class now. Please be patient...")
simulatorrr = SimulatorWithTCLogging(
    RUNS,
    Tperiods,
    seed,
    True,
    True,
)
print(" ")
print(
    "An object of the SimulatorWithTCLogging class is created, "
    "named 'simulatorrr'."
)

simulatorrr.setModel(WURIVM)
print(" ")
print("The WURIVM model is now passed to the simulatorrr.")
print(" ")

#%%
print("####################################################################################################################")
print("### R U N  M O D E L ###############################################################################################")
print("####################################################################################################################")
print(" ")

print("Simulation in progress... Please be patient :)")
print(" ")

simulatorrr.runSimulation()

print("Simulation successfully excecuted!")
print(" ")

#%%
print("####################################################################################################################")
print("### M O D E L  O U T P U T   A N A L Y S I N G   &  S A V I N G ####################################################")
print("####################################################################################################################")
print(" ")

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getCompartments                                                              # If model_type = 'pmfa':  list of flow and sink compartment objects from DPMFA components module 
Compartments = simulatorrr.getCompartments()                                   # If model_type = 'dpmfa': list of flow, stock, and sink compartment objects from DPMFA components module

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getFlowCompartments                                                          # List of only flow compartment objects from DPMFA components module
FlowCompartments = simulatorrr.getFlowCompartments()

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getStocks                                                                    # If model_type = 'pmfa':  empty list
Stocks = simulatorrr.getStocks()                                               # If model_type = 'dpmfa': list of stock compartment objects from DPMFA components module --> empty list if model_type = 'pmfa'

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getSinks                                                                     
Sinks_and_Stocks = simulatorrr.getSinks()                                      # This is supposed to only return Sinks, however, it returns Sinks and Stocks... So in next line get only the Sinks
Sinks = [s for s in Sinks_and_Stocks                                           # List of only sink compartment objects from DPMFA components module
         if isinstance(s, cp.Sink) 
         and not isinstance(s, cp.Stock)]   

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getAllStockedMaterial                                                        # If model_type = 'pmfa':  dictionary with a key for each sink compartment and coupled to that key an array with the total mass for all modelled years (columns) and Monte Carlo runs (rows) 
AllStockedMaterial = simulatorrr.getAllStockedMaterial()                       # If model_type = 'dpmfa': dictionary with a key for each sink and stock compartment and coupled to that key an array with the total mass for all modelled years (columns) and Monte Carlo runs (rows)

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getLoggedInflows                                                             # Dictionary with a key for each compartment and coupled to that key an array with the total mass inflow for all modelled years (columns) and Monte Carlo runs (rows)
LoggedTotalInflows = simulatorrr.getLoggedInflows()

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getloggedOutflows                                                            # List of flow compartment objects from DPMFA components module
LoggedOutflows = simulatorrr.getLoggedOutflows()                               # Click on an object in the list (this is now your 'selected flow compartment')
                                                                                   # Click on 'outflowRecord', which is a dictionary with a key for each destination compartment of the selected flow compartment and coupled to that key you find
                                                                                   # an array with the mass flow from the selected flow compartment to that desitanation compartment for all modelled years (columns) and Monte Carlo runs (rows)

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getLoggedTotalOutflows                                                       # Dictionary with a key for each compartment and coupled to that key an array with the total mass outflow for all modelled years (columns) and Monte Carlo runs (rows)
LoggedTotalOutflows = simulatorrr.getLoggedTotalOutflows()

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getLoggedFlows                                                               # Dictionary with a key for each compartment that has an outflow and coupled to that key another dictionary. The second dictionary has as keys the destination compartments 
LoggedFlows = simulatorrr.getLoggedFlows()                                     # of the 'selected flow compartment' and coupled to a key an array with the mass flow from the selected to the destination compartment for all modelled years (columns) and Monte Carlo runs (rows)

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getImmediateFlowsFromAllStocks                                               # If model_type = 'pmfa':  empty dictionary
ImmediateFlowsFromAllStocks = simulatorrr.getImmediateFlowsFromAllStocks()     # If model_type = 'dpmfa': dictionary with a key for each stock compartment and coupled to that key .........

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# getLoggedUsedTC
dict_Transfer_Coefficients = simulatorrr.getTransferCoefficients(modelledYears) # Dictionary with a key for each flow "(From_compartment, To_compartment)" and coupled to that key a DataFrame with the TC for all modelled years (columns) and Monte Carlo runs (rows)

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Get flow definitions (From ... To ...)
dict_get_from_to = [(key[0], key[1]) for key in dict_Transfer_Coefficients.keys()]
df_From_To       = pd.DataFrame(dict_get_from_to, columns=['From', 'To'])

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Get mean mass flows

# Calculate the mean mass flows (in kilotons) across all Monte Carlo runs for each modelled year.

# Format of the output csv file:
#
# | Year | From      | To        | Mean* mass flow (kt) |
# |------|-----------|-----------|----------------------|
# | ...  | comp1     | comp2     | ...                  |
# | ...  | ...       | ...       | ...                  |
# |      |           |           |                      |
#
# * average across all Monte Carlo runs

# Initialize a list to store rows for the DataFrame
data_rows = []

# Loop over years
for period_index, year in enumerate(modelledYears):  # Iterate using both index and year
    
    # Loop over the list of compartments with logged outflows
    for Comp in LoggedOutflows:
        
        # For each compartment, write the mean outflows to the CSV
        for Target_name, mass_flows_2 in Comp.outflowRecord.items():
            
            # Transpose
            mass_flows_2 = mass_flows_2.T
            
            # Calculate the mean mass flow across all Monte Carlo runs (rows) for each year (column)
            mean_mass_flow_for_each_year_across_all_MC_runs = np.mean(mass_flows_2[period_index, :])
            
            # Append the row to the data_rows list
            data_rows.append([year, Comp.name, Target_name, mean_mass_flow_for_each_year_across_all_MC_runs])

# Create the DataFrame from the collected rows
df_From_To_Mean_mass_flows = pd.DataFrame(data_rows, columns=['Year', 'From', 'To', 'Mean mass flow (kt)'])

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Get total mass inflows

# Create a dictionary to store all mass inflows
dict_all_mass_inflows = {}

for Comp in LoggedTotalInflows:
    # Get total inflows (already shaped as runs × years)
    total_inflows = np.asarray(LoggedTotalInflows[Comp])  # shape: (RUNS, years)

    # Create DataFrame with runs as rows, years as columns
    df = pd.DataFrame(total_inflows,
                      index=[f"Run {i+1}" for i in range(RUNS)],
                      columns=modelledYears)

    simplified_key = f"Inflows_to_{Comp}"
    dict_all_mass_inflows[simplified_key] = df

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Get all mass flows

# Create a dictionary to store all mass flows
dict_all_mass_flows = {}

# Loop through compartments with logged outflows
for Comp in LoggedOutflows:
    
    # Loop through all targets for the current compartment
    for Target_name, flows_array in Comp.outflowRecord.items():
        
        # Retrieve the flow data (already shaped as runs × years)
        flows = np.asarray(flows_array)   # shape: (RUNS, years)

        # Create DataFrame with runs as rows, years as columns
        df = pd.DataFrame(flows,
                          index=[f"Run {i+1}" for i in range(RUNS)],
                          columns=modelledYears)

        # Build key in same format as before: "SourceComp, TargetComp"
        simplified_key = f"{Comp.name}, {Target_name}"

        # Store in dictionary
        dict_all_mass_flows[simplified_key] = df

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Get mass inventory in stock compartments

# Create a dictionary to store mass inventories in stocks
dict_mass_in_stocks = {}

# Loop through the stock compartments
for stock in Stocks:
    
    # Retrieve the mass inventory data (already shaped as runs × years)
    stock_inventory = np.asarray(stock.inventory)

    # Create DataFrame with runs as rows, years as columns
    df = pd.DataFrame(stock_inventory,
                      index=[f"Run {i+1}" for i in range(RUNS)],
                      columns=modelledYears)

    # Build key in same format as before
    simplified_key = f"Mass_in_stock_{stock.name}"

    # Store in dictionary
    dict_mass_in_stocks[simplified_key] = df

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
           
# Get mass inventory in sink compartments

# Create a dictionary to store mass inventories in sinks
dict_mass_in_sinks = {}

# Loop through the sink compartments
for sink in Sinks:
    
    # Retrieve the mass inventory data (already shaped as runs × years)
    sink_inventory = np.asarray(sink.inventory)

    # Create DataFrame with runs as rows, years as columns
    df = pd.DataFrame(sink_inventory,
                      index=[f"Run {i+1}" for i in range(RUNS)],
                      columns=modelledYears)

    # Build key in same format as before
    simplified_key = f"Mass_in_sink_{sink.name}"

    # Store in dictionary
    dict_mass_in_sinks[simplified_key] = df

#%%
#############################################################################################################################
# Saving lists, dataframes, and dictionaries as PICKLE FILES 
#############################################################################################################################

# Fetch the full path to where the output pickle files should be saved
outputfolder_module_1 = Create_datetimestamped_output_folder_paths.output_module_1_folder_path

# Create a folder name
pickle_files_folder_name = "Module_1_pickle_files"

# Create the full folder path
pickle_files_folder_path = os.path.join(outputfolder_module_1, pickle_files_folder_name)

# Create the folder if it doesn't exist
os.makedirs(pickle_files_folder_path, exist_ok=True)

# Dictionary of all model output objects to save
data_to_save = {
    "Compartments":                             Compartments,
    "FlowCompartments":                         FlowCompartments,
    "Stocks":                                   Stocks,
    "Sinks":                                    Sinks,
    "AllStockedMaterial":                       AllStockedMaterial,
    "LoggedTotalInflows":                       LoggedTotalInflows,
    "LoggedOutflows":                           LoggedOutflows,
    "LoggedTotalOutflows":                      LoggedTotalOutflows,
    "LoggedFlows":                              LoggedFlows,
    "ImmediateFlowsFromAllStocks":              ImmediateFlowsFromAllStocks,
    "TransferCoefficients":                     dict_Transfer_Coefficients,
    "FromTo":                                   df_From_To,
    "FromToMeanmassflows":                      df_From_To_Mean_mass_flows,
    "AllMassInflows":                           dict_all_mass_inflows,
    "AllMassFlows":                             dict_all_mass_flows,
    "MassInStocks":                             dict_mass_in_stocks,
    "MassInSinks":                              dict_mass_in_sinks
}

# Loop through 'data_to_save' and save each object as a pickle file
for name, data in data_to_save.items():
    file_path = os.path.join(pickle_files_folder_path, f"{name}.pkl")
    
    with open(file_path, "wb") as f:
        pickle.dump(data, f)

print("Pickle output files from Module 1 are saved to:")
print(pickle_files_folder_path)


#%%
print(" ")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("*** WURIVM MODULE 1  -->  SUCCESSFULLY EXECUTED ***************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
