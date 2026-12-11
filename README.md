# Dynamic Probabilistic Material Flow Analysis with a particle-based approach
This repository contains the scripts and input data used to run the particle-based dynamic probabilistic material flow analysis (PB-DPMFA) model described in Modelling Environmental Plastic Emissions: A Particle-based Approach to Dynamic Probabilistic Material Flow Analysis (Mellink et al., in press). Further methodological details are available in the paper and its Supplementary Information.

<br>
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

### A short theory
Material flow analysis (MFA) quantifies how much material mass enters a defined system, moves between its compartments, and accumulates or leaves the system. 

A probabilistic MFA represents uncertain and variable inputs, such as external material inflows and transfer coefficients, using probability distributions. In a Monte Carlo simulation, the model repeatedly samples from these distributions and recalculates the mass flows.

A dynamic MFA tracks stocks and flows over time. Lifetime distributions determine when material leaves stock compartments, such as when plastic products reach the end of their useful life.

The particle-based approach that we introduced extends conventional DPMFA modelling by accounting for particle size in processes where it affects the pathway that the material follows. A process may route particles on either side of a specific size cutoff to different compartments. The model uses particle size information to estimate the fraction of mass that follows each pathway and represents these fractions as size-dependent transfer coefficients (SDTCs).


The configuration files in this repository allow the user to choose whether to run the MFA
  - deterministic or probabilistic
  - dynamic or static
  - with size-dependent or -independent transfer coefficients

~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
<br> 

### Dependencies

This project uses the `dpmfa` Python package, which is an external dependency distributed under its own license. Users are responsible for complying with the licensing terms of this dependency when using or redistributing results.


### Licensing

This repository was developed as part of a collaboration between Wageningen University & Research and RIVM and is released under Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA).

The repository includes components derived from external code originally also distributed under the Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA) license in the plastic-dpmfa repository: https://github.com/empa-tsl/plastic-dpmfa/tree/master.

<br> 

## Model description
The modelling workflow is organised into two modules:
1. **Module 1** runs the material flow analysis with the selected model settings and calculates mass flows throughout the system.
2. **Module 2** uses the Module 1 outputs to determine how much of the mass received by each selected target compartment came from each specified source compartment.


#### *Module 1* 
Module 1 uses external inflows and transfer coefficients to calculate mass flows between compartments.
  - External inflows define material mass inputs per source compartment.
  - Transfer coefficients (value between 0 - 1) define how the material mass is distributed across subsequent compartments.
  - (if in dynamic mode) Lifetime distributions govern the release of mass from stock compartments over time.

All the input data must be provided in the file "Main_input_SDTC.xlsx" (or "Main_input_NSDTC_.xlsx" if you want to run a model without size-dependent TCs), which has a sheet for the external inflows, transfer coefficients, and lifetime distributions.

The novely of the Particle-based DPMFA is the implementation of size-dependent transfer coefficients (SDTCs). Processes that divide material into two groups based on the size of the material particles are assigned a SDTC. All empty cells in the column *TC* in the sheet *Transfer coefficients* in "Main_input_SDTC.xlsx" are treated as a SDTC and computed in the script "Size_dependent_TCs.py". This script requires data on particle length, width, height, shape, and the particle cutoff size that govers the division (particles smaller or equal to the cutoff and those larger than the cutoff). The file “Raw_data_particle_sizes.xlsx” contains empirical data on plastic particle lengths collected from multiple studies. This file is processed using the script “Input_size_pdfs.py”, which converts the particle length data into continuous distributions and stores them as pickle files. Particle width, height, shape, and the cutoff size are provided in the file "Input_for_size_dependent_TCs.xlsx". The script "Size_dependent_TCs.py" then generates particles, applies cutoff-based partitioning, and computes the SDTCs. This is done in a Monte Carlo iteration and finally a triangular distribution is fitted through the computed SDTCs. This triangular distribution is fed back into the DPMFA model.

#### *Module 2* 
Module 2 acts as a post-processing step on the Module 1 results. It computes how much mass compartments (referred to as the "target" compartments) receive from preceding compartments (referred to as the "source" compartments). The user specifies the relevant source–target pairs in the file "Requested_source_target_combinations_for_module_2.xlsx". 

In this repository a default set of source-target combinations is provided in the file "Standard_source_target_combinations.xlsx". The script "First_find_routes_for_standard_source_target_combinations.py" identifies all possible routes (chains of connected compartments) between these standard source–target pairs. It uses the file "FromTo.pkl" (generated in Module 1) and stores the results in the file "Computed_routes_for_source_target_combinations.pkl". This precomputation avoids repeatedly recalculating routes and improves efficiency. Next, the script "Mass_contributions_in_target_compartments_Module_2.py" calculates the mass contributions for the user-defined source–target pairs. It uses mass flow data from Module 1, stored in the files "LoggedTotalOutflows.pkl" and "TransferCoefficients.pkl", and reuses previously computed routes where available.

<br> 

## Computational environment

An environment file (wurivm_model.yml) is provided to reproduce the computational environment used for this study. The environment can be created and activated using Conda as follows:

conda env create -f wurivm_model.yml

conda activate wurivm_model

<br> 

## Running the model (modules 1 & 2)

<br> 

### Step 1
Set configurations in:
  - **Config_Module_1.py**
  - **Config_Module_2.py**
  - **Config_set_output_base_directory.py**

<br> 

### Step 2
Execute **Run_Module_1.py**.

Running **Run_Module_1.py** requires the following files in the current working directory:
  - `Config_Module_1.py`
  - `Config_set_output_base_directory.py`
  - `Main_input_SDTC.xlsx` (for runs with size-dependent transfer coefficients)
  - `Main_input_NSDTC.xlsx` (for runs non-size-dependent transfer coefficients)
  - `Raw_data_particle_sizes.xlsx`
  - `Input_for_size_dependent_TCs.xlsx`
  - `Plastic_polymer_density_distributions.xlsx`
  - `DPMFA_simulator_with_TC_logging.py` (adapted from simulator function in dpmfa package)
  - `Truncating_Functions.py`
  - `In_Silico_Plastic_Particles_Generator.py`

Running **Run_Module_1.py** will execute the following scripts (in this order):
  - `Config_Module_1.py`
  - `Config_set_output_base_directory.py`
  - `Create_datetimestamped_output_folder_paths.py`
  - `M1_1_Excel_to_csvs.py`
  - `M1_2_Database_setup.py`
  - `M1_3_Input_size_pdfs.py`
  - `M1_4_Size_dependent_TCs.py`
  - `M1_5_Setup_model.py`

After running **Run_Module_1.py** the following folders and files are created:

Note that the folder names are a combination of the type of TC the user chose (size-dependent "SDTC" or non-size-dependent "NSDTC") and a date-time-stamp.
  
  - `My_input_files_<type>__<datetimestamp>/`
    - `Compartments.csv`
    - `Materials.csv`
    - `Lifetimes.csv`
    - `External_input.csv`
    - `TC.csv`
    - `Database_for_<region>.db`
  
  - `My_output_files_Module_1_<type>__<datetimestamp>/`
    - `Module_1_pickle_files/`
      - `AllMassFlows.pkl`
      - `AllMassInflows.pkl`
      - `AllStockedMaterial.pkl`
      - `Compartments.pkl`
      - `FlowCompartments.pkl`
      - `FromTo.pkl`
      - `FromToMeanmassflows.pkl`
      - `ImmediateFlowsFromAllStocks.pkl`
      - `LoggedFlows.pkl`
      - `LoggedOutflows.pkl`
      - `LoggedTotalInflows.pkl`
      - `LoggedTotalOutflows.pkl`
      - `MassInSinks.pkl`
      - `MassInStocks.pkl`
      - `Sinks.pkl`
      - `Stocks.pkl`
      - `TransferCoefficients.pkl`
      
  - `My_size_dependent_TCs__<datetimestamp>/` (only filled with folders and files for SDTC runs, this folder is not created when a NSDTC run is executed)
    - `TC boxplots/`
    - `TC histograms/`
    - `TC_triangular_params_<datetimestamp>.csv`
    - `TC_value_statistics_<datetimestamp>.csv`
    - `TC vs CO scatter plots/`
  
  - `Figures_of_some_size_pdfs/` (contains plots of particle size distributions that are computed from raw data)
  
  - `My_output_files_Module_2_<type>__<datetimestamp>/` (empty for now, will be filled with files after running Module 2)
  
  - `My_emission_factors_<type>__<datetimestamp>/` (empty for now, will be filled with files after running **Cumulative_since_1950_emission_factors.py**)
  
  - `My_emissions_per_capita_<type>__<datetimestamp>/` (empty for now, will be filled with files after running **Cumulative_since_1950_emissions_per_capita.py**)

- In the **Current working directory**:
  - `Metadata_Run_<timestamp>.xlsx` (the settings that were used to run Module 1)
  - `M1_1_printing_statements.txt` (contains logs)
  - `M1_2_printing_statements.txt` (contains logs)
  - `M1_3_printing_statements.txt` (contains logs)
  - `M1_4_printing_statements.txt` (contains logs)
  - `M1_5_printing_statements.txt` (contains logs)
  - `TC_triangular_params.csv` (is created during an SDTC run, unless this file already exists in the current working directory, then it is reused)*
  - Particle size distribution pickle files such as:
    - `Exp_distr_textile_wear.pkl`
    - `CDF_tyre_wear.pkl`
    - `KDE_textile_drying.pkl`
    - `KDE_textile_washing.pkl`
    - `KDE_paint_weathering.pkl`

*This repository contains the `TC_triangular_params.csv` that was used in the computations in the study presented in Mellink et al. (in press). A new `TC_triangular_params.csv` will not be created as long as you keep this file in your current working directory. If you remove it from your current working directory and then run **Run_Module_1.py**, then new size-dependent TCs will be generated and a new `TC_triangular_params.csv` will be created. 

<br> 

### Step 3
Execute **Plot_Module_1.py**. 

Running **Plot_Module_1.py** requires the following files:
  - `Config_set_output_base_directory.py` (tells the script where to find the Module 1 output folders)
  - `Metadata_Run_<datetimestamp>.xlsx` (contains the settings for the Module 1 run you want to plot)
  - `My_output_files_Module_1_<type>__<timestamp>/`
    - `Module_1_pickle_files/`
      - `LoggedTotalInflows.pkl`
      - `LoggedOutflows.pkl`
      - `Stocks.pkl`
      - `Sinks.pkl`
  
After running **Plot_Module_1.py** the following files are created:
  - `My_output_files_Module_1_<type>__<timestamp>/`
    - `Module_1_plots/`
      - `TimeSeries_TOTAL_INFLOWS_<reg>_<mat>.pdf`
      - `TimeSeries_ALL_FLOWS_<reg>_<mat>.pdf`
      - `TimeSeries_MASS_in_STOCKS_<reg>_<mat>.pdf`
      - `TimeSeries_MASS_in_SINKS_<reg>_<mat>.pdf`

<br> 

### Step 4
Execute **Run_Module_2.py**

Running **Run_Module_2.py** requires the following files:
  - `Config_Module_2.py`
  - `Config_set_output_base_directory.py` 
  - `Metadata_Run_<datetimestamp>.xlsx`
  - `Requested_source_target_combinations_for_module_2.xlsx`
  - `My_output_files_Module_1_<type>__<timestamp>/`
    - `Module_1_pickle_files/`
      - `FromTo.pkl`
      - `LoggedTotalOutflows.pkl`
      - `TransferCoefficients.pkl`
  - `Standard_source_target_combinations.xlsx`
  
Running **Run_Module_2.py** will execute the following scripts (in this order):
  - `M2_1_First_find_routes_for_standard_source_target_combinations.py`
  - `M2_2_Mass_contributions_to_targets.py`

After running **Run_Module_2.py** the following files are created:
  - `My_output_files_Module_2_<type>__<timestamp>/`
    - `Mass_Contr_M2.db `
    - `Module_2_pickle_files/`
      - `MassContributionsInTargets_Module_2.pkl`
  - `M2_1_printing_statements.txt` (contains logs)
  - `M2_2_printing_statements.txt` (contains logs)
  - `Computed_routes_for_source_target_combinations.pkl`

<br> 

### Step 5
Execute **Plot_Module_2.py**. 

Running **Plot_Module_2.py** requires the following files:
  - `Metadata_Run_<timestamp>.xlsx`
  - `Divide_sources_in_categories_for_module_2_output.xlsx` (must have five sheets: All categories, 40 categories, 10 categories, IU & EoL categories, and Micro & macro)
  - `My_output_files_Module_2_<type>__<timestamp>/`
    - `Module_2_pickle_files/`
      - `MassContributionsInTargets_Module_2.pkl`

After running **Plot_Module_2.py** the following files are created:
  - `My_output_files_Module_2_<type>__<timestamp>/`
    - `Module_2_plots/`
      - `Combined_4_panel_stacked_area_plots/`
         - `Combined_4_panel_stacked_area_plots.png`
      - `Plot_type_<n>/` (created for the individual plot types the user enabled. Most plot types save files in a further subfolder named after the source grouping, such as Product_categories_10/. Types 1–7 save PNG figures. Types 2 and 3 also save separate legend PNGs. Types 3, 5, 6, and 7 also export the plotted values to Excel workbooks.

    - `Module_2_pickle_files/`
      - `Grouped_MassContributions_pickles/`
      - `MassContr_grouped_by_Prod_Cat_all_Mod_2.pkl`
      - `MassContr_grouped_by_Prod_Cat_40_Mod_2.pkl`
      - `MassContr_grouped_by_Prod_Cat_10_Mod_2.pkl`
      - `MassContr_grouped_by_IU_EoL_Mod_2.pkl`
      - `MassContr_grouped_by_Micro_Macro_Mod_2.pkl`

<br> 

### Step 6
Execute **Cumulative_since_1950_emission_factors.py**.

Running **Cumulative_since_1950_emission_factors.py** requires the following files:
  - `Config_Module_2.py` 
  - `Config_set_output_base_directory.py`
  - `Metadata_Run_<timestamp>.xlsx`
  - `Divide_sources_in_categories_for_module_2_output.xlsx`
  - `My_output_files_Module_1_<type>__<timestamp>/`
    - `Module_1_pickle_files/`
      - `LoggedTotalInflows.pkl`
  - `My_output_files_Module_2_<type>__<timestamp>/`
    - `Module_2_pickle_files/`
      - `MassContributionsInTargets_Module_2.pkl`

After running **Cumulative_since_1950_emission_factors.py** the following files are created:
  - `My_emission_factors_<type>__<timestamp>/`
    - `Cumulative_emission_factors_since_1950.xlsx`

<br> 

### Step 7

Execute **Cumulative_since_1950_emissions_per_capita.py**.

Running **Cumulative_since_1950_emissions_per_capita.py** requires the following files:
  - `Config_Module_2.py`
  - `Config_set_output_base_directory.py`
  - `Metadata_Run_<timestamp>.xlsx`
  - `Divide_sources_in_categories_for_module_2_output.xlsx`
  - `Dutch_population_1950_2025.xlsx`
  - `My_output_files_Module_2_<type>__<timestamp>/`
    - `Module_2_pickle_files/`
      - `MassContributionsInTargets_Module_2.pkl`

After running **Cumulative_since_1950_emissions_per_capita.py**, the following file is created:
  - `My_emissions_per_capita_<type>__<timestamp>/`
    - `Cumulative_emissions_per_capita_since_1950.xlsx`

<br> 

### Step 8

Execute **Get_polymer_specific_emissions.py**.

Running **Get_polymer_specific_emissions.py** requires the following files:
  - `Particle_properties_of_the_sources.xlsx`
  - `My_output_files_Module_2_<type>__<timestamp>/`
    - `Module_2_pickle_files/`
      - `MassContributionsInTargets_Module_2.pkl`

After running **Get_polymer_specific_emissions.py**, the following file is created:
- `MassContributionsInTargets_Module_2_by_polymer.pkl`

<br> 

### Compare the outcome between a model scenario with size-dependent TCs with a scenario with non-size-dependent TCs

If you want to compare the outcome between a model scenario with size-dependent TCs with a scenario with non-size-dependent TCs. Then follow these steps:
  1. Execute Module 1 and 2 whereby you set `size_dep_TCs = True` (in Config_Module_1.py) --> your SDTC scenario
  2. Execute Module 1 and 2 whereby you set `size_dep_TCs = False` (in Config_Module_1.py) --> your NSDTC scenario
  3. Open the file Plot_SDTC_vs_NSDTC.py. At the top of this script you must provide the following:
     - the datetimestamps of the folders that were created with the output data from the SDTC and NSDTC scenario that you want to compare
     - the year for which you want to compare the model outcomes
     - the target compartments (usually the environmental compartments of your interest) for which you want to compare the model outcomes
  4. Execute Plot_SDTC_vs_NSDTC.py


