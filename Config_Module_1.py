#########################################################################################
#########################################################################################
# Set configurations for Module 1
#########################################################################################
#########################################################################################

import os
import numpy as np

####################################################################################################
# OPERATING SYSTEM SETTINGS
####################################################################################################

# Provide the operating system on which you will run the model 
OS_env = 'win' 
#OS_env = 'lin' 

####################################################################################################
# FILE STORAGE
####################################################################################################

# Define the folder where the scripts are stored
scripts_main_dir = os.getcwd()

####################################################################################################
# (DYNAMIC) PROBABILISTIC MATERIAL FLOW ANALYSIS
####################################################################################################

# Select the type of MFA you want to run
#   --> pmfa:  probabilistic material flow analysis (with instant flows, no stock compartments)
#   --> dpmfa: dynamic probabilistic material flow analysis (with delayed flows, with stock compartments)
#model_type = 'pmfa'
model_type = 'dpmfa'

# Select whether you want to run with size-dependent transfer coefficients (SDTCs)
# or non-size-dependent transfer coefficients (NSDTC)
size_dep_TCs = True    # True = SDTC, False = NSDTC

# Provide the name of the region for which you want to run the MFA model
reg = 'NL'

# Provide the name of the polymer type for which you want to run the MFA model
mat = 'plastic' 
# Simply run the (D)PMFA for one type of material - plastic. Since we know the polymer compositions 
# for all plastic sources, we can calculate the emissions per polymer type afterwards.

# Provide the first and last year of the time period that you want to model
startyear = 1950     
endyear   = 2050

# Provide the year in which the first plastic products are produced
nodatayear = 1950

# Creates and array of the years you want to model (no need to change the next line)
modelled_years = np.arange(startyear, endyear + 1, 1)

# Provide the number of Monte Carlo runs for the (D)PMFA simulation
RUNS = 10000

seed = 2250     

####################################################################################################
# THE MAIN INPUT FILE
####################################################################################################

# Name of the Excel sheet with the input data
if(size_dep_TCs):
    main_input_file = "Main_input_SDTC.xlsx"
else:
    main_input_file = "Main_input_NSDTC.xlsx"

# Name created for the (D)PMFA model object
if(size_dep_TCs):
    modelname = f"Plastic_Emissions_{reg}_From_{startyear}_to_{endyear}_{RUNS}_MCs_SDTC"
else:
    modelname = f"Plastic_Emissions_{reg}_From_{startyear}_to_{endyear}_{RUNS}_MCs_NSDTC"

####################################################################################################
# SETTING FOR COMPUTING SIZE DEPENDEND TRANSFER COEFFICIENTS
####################################################################################################

# Provide parameter values needed to compute the transfer coefficient distributions for the size
# dependent flows in the material flow analysis.

# These parameters are needed in the code "M1_4_Size_dependent_TCs.py".

# Provide the number of plastic particles to generate per MP source cateogory (recommended: 10000).
# These particles will, based on their lenght, be grouped into smaller or equal to the cutoff size.
number_of_particles_to_generate_in_size_dep_TC_code = 100000

# Provide the number of Monte Carlo runs to find the size dependent transfer coefficients 
# (recommended: 10000). Which is the number of cutoff sizes that will be drawn and used to divide 
# the particles in two groups (particles with a length smaller or equal to the cutoff size and 
# particles larger than the cuotff size). The more cutoff sizes you choose, the more transfer 
# coeffients will be computed. 
number_of_Monte_Carlos_in_size_dep_TC_code = 10000

# Through the transfer coefficient values a triangular distribution is fitted. This triangular
# distribution is used later in the MFA simulation to draw a TC value from. The parameters of
# this triangular distribution are saved in a csv file. 

# Name of the csv file in which the triangular distributions that describe the TCs for size 
# dependent flows are stored
TC_csv_filename  = "TC_triangular_params.csv"       # DO NOT CHANGE THIS NAME!
# Some scripts will search for this file, if you change the name, it will not be able to find it!

TC_csv_file_path = os.path.join(scripts_main_dir, TC_csv_filename)
