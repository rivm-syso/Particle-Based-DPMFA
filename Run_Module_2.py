print(" ")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("*** WURIVM MODULE 2  MASS CONTRIBUTIONS IN COMPARTMENTS *******************************************************************")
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
import sys

import Config_Module_2

print("Successfully imported all necessary libraries and packages.")
print(" ")

#%%
print("####################################################################################################################")
print("### C O M P U T E  S T A N D A R D  R O U T E S ####################################################################")
print("####################################################################################################################")
print(" ")

# Define the path to the file that contains the routes for commonly used source-target combinations
standard_routes_file_path = 'Computed_routes_for_source_target_combinations.pkl'

# Note!
# If you have changed flows, added or removed compartments (anything that changes the MFA framework),
# then your existing 'Computed_routes_for_source_target_combinations.pkl' is not correct anymore. The
# routes have changed. In that case, you have to remove the file Computed_routes_for_source_target_combinations.pkl
# in order to recalculate the new routes with 'First_find_routes_for_standard_source_target_combinations_WURIVM.py'.

# Check if the file exists
if not os.path.exists(standard_routes_file_path):
    print(f"{standard_routes_file_path} not found. Therefore, running M2_1_First_find_routes_for_standard_source_target_combinations.py...")
    
    find_routes_output_filename = 'M2_1_printing_statements.txt'
    print(' ')
    print(f"Redirecting printing statements of the code 'M2_1_First_find_routes_for_standard_source_target_combinations.py' to the file: {find_routes_output_filename}")

    # Store the original stdout
    prev_stdout = sys.stdout

    with open(find_routes_output_filename, 'w') as f:
        sys.stdout = f

        # the 'First_find_routes_for_standard_source_target_combinations_WURIVM.py' scripts needs as input
        #  1. 'FromTo.pkl' (stored in the folder ./My_output_files_Module_1__yyy-mm-dd--hh-mm/Pickle files)
        #  2. 'Standard_source_target_combinations.xlsx' (stored in ./)
        
        import M2_1_First_find_routes_for_standard_source_target_combinations    # creates 'Computed_routes_for_source_target_combinations.pkl'

    # Restore original stdout
    sys.stdout = prev_stdout

    print(" ")
    print("I successfully executed the code 'M2_1_First_find_routes_for_standard_source_target_combinations.py'.")
    print("This code created a pickle file named 'Computed_routes_for_source_target_combinations.pkl' which stores")
    print("the dictionary 'dict_Routes'. This pickle file is stored in the current working directory.")
    print(" ")

else:
    print(f"{standard_routes_file_path} already exists. I am not going to run")
    print("M2_1_First_find_routes_for_standard_source_target_combinations.py")

print(" ")

#%%
print("####################################################################################################################")
print("### C O M P U T E  M A S S  C O N T R I B U T I O N S ##############################################################")
print("####################################################################################################################")
print(" ")

mass_contributions_txt_output_filename_module_2 = 'M2_2_printing_statements.txt'
print(f"Redirecting printing statements of the code 'M2_2_Mass_contributions_to_targets.py' to the file: {mass_contributions_txt_output_filename_module_2}")

# Store the original stdout
prev_stdout = sys.stdout

with open(mass_contributions_txt_output_filename_module_2, 'w') as f:
    sys.stdout = f
    
    import M2_2_Mass_contributions_to_targets           # creates 'dict_Mass_contributions_in_targets.pkl'

# Restore original stdout
sys.stdout = prev_stdout



#%%
print(" ")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("*** WURIVM MODULE 2  -->  SUCCESSFULLY EXECUTED ***************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")
print("***************************************************************************************************************************")