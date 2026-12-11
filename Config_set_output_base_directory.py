# =============================================================================
# Where should all created data be stored?
# =============================================================================

import os

# Option 1: store in the current working directory (where the scripts are)
store_all_created_data_files_in = "current"

# Option 2: store in a specific folder (e.g., local disk or external drive)
# Uncomment and update the following line as needed:
#store_all_created_data_files_in = r"C:\Users\username\Documents\xxx"


# Construct the output storage base directory path
if store_all_created_data_files_in == "current":
    output_base_dir = os.getcwd()
else:
    output_base_dir = store_all_created_data_files_in

# Create the directory if it doesn’t exist
os.makedirs(output_base_dir, exist_ok=True)
