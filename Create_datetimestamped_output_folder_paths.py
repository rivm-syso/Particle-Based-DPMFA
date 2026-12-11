# =============================================================================
# Create sub-folders in which the generated in- and output data must be stored
# =============================================================================

import os
from datetime import datetime

import Config_set_output_base_directory
import Config_Module_1

# Fetch the base directory in which the subfolders must be created
output_storage_dir = Config_set_output_base_directory.output_base_dir
size_dep_TC        = Config_Module_1.size_dep_TCs

# =============================================================================
# Create datetime stamp
# =============================================================================
current_datetime = datetime.now()
datetime_stamp   = current_datetime.strftime('%Y-%m-%d--%H-%M')

# =============================================================================
# Create sub-folder names and construct full paths
# =============================================================================

if(size_dep_TC):
    
    save_input_to_folder           = f"My_input_files_SDTC__{datetime_stamp}"
    input_folder_path              = os.path.join(output_storage_dir, save_input_to_folder)
    os.makedirs(input_folder_path, exist_ok=True)
    
    save_SDTCs_to_folder           = f"My_size_dependent_TCs__{datetime_stamp}"
    SDTCs_folder_path              = os.path.join(output_storage_dir, save_SDTCs_to_folder)
    os.makedirs(SDTCs_folder_path, exist_ok=True)
    
    save_output_module_1_to_folder = f"My_output_files_Module_1_SDTC__{datetime_stamp}"
    output_module_1_folder_path    = os.path.join(output_storage_dir, save_output_module_1_to_folder)
    os.makedirs(output_module_1_folder_path, exist_ok=True)
    
    save_output_module_2_to_folder = f"My_output_files_Module_2_SDTC__{datetime_stamp}"
    output_module_2_folder_path    = os.path.join(output_storage_dir, save_output_module_2_to_folder)
    os.makedirs(output_module_2_folder_path, exist_ok=True)
    
    save_emission_factors_to_folder = f"My_emission_factors_SDTC__{datetime_stamp}"
    emission_factors_folder_path    = os.path.join(output_storage_dir, save_emission_factors_to_folder)
    os.makedirs(emission_factors_folder_path, exist_ok=True)
    
    save_emissions_per_capita_to_folder = f"My_emissions_per_capita_SDTC__{datetime_stamp}"
    emissions_per_capita_folder_path    = os.path.join(output_storage_dir, save_emissions_per_capita_to_folder)
    os.makedirs(emissions_per_capita_folder_path, exist_ok=True)
    
else:
    save_input_to_folder           = f"My_input_files_NSDTC__{datetime_stamp}"
    input_folder_path              = os.path.join(output_storage_dir, save_input_to_folder)
    os.makedirs(input_folder_path, exist_ok=True)
    
    save_output_module_1_to_folder = f"My_output_files_Module_1_NSDTC__{datetime_stamp}"
    output_module_1_folder_path    = os.path.join(output_storage_dir, save_output_module_1_to_folder)
    os.makedirs(output_module_1_folder_path, exist_ok=True)
    
    save_output_module_2_to_folder = f"My_output_files_Module_2_NSDTC__{datetime_stamp}"
    output_module_2_folder_path    = os.path.join(output_storage_dir, save_output_module_2_to_folder)
    os.makedirs(output_module_2_folder_path, exist_ok=True)
    
    save_emission_factors_to_folder = f"My_emission_factors_NSDTC__{datetime_stamp}"
    emission_factors_folder_path    = os.path.join(output_storage_dir, save_emission_factors_to_folder)
    os.makedirs(emission_factors_folder_path, exist_ok=True)
    
    save_emissions_per_capita_to_folder = f"My_emissions_per_capita_NSDTC__{datetime_stamp}"
    emissions_per_capita_folder_path    = os.path.join(output_storage_dir, save_emissions_per_capita_to_folder)
    os.makedirs(emissions_per_capita_folder_path, exist_ok=True)
    


