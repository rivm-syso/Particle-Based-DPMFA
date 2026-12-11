#####################################################
# Routes between standard source-target compartments
#####################################################

# READ ME
# This script computes all possible routes between a source and a
# target compartment. It does so for a list of standard source-
# target combinations.

# INPUT
# This script requires 2 types of input:
#    1. From_To data
#    2. Source-target combinations
#
# The From_To data must provide all flows that are defined between
# compartments in the following format:
#
# |-------|-------|
# | From  | To    |
# |-------|-------|
# | ...   | ...   |
# | ...   | ...   |
# | ...   | ...   |
# | ...   | ...   |
# |       |       |
# 
# The standard source-target combinations must be a list with the 
# source-target combinations for which the routes must be computed.
# Provide this list in the following format:
#
# |--------------------|--------------------|
# | Source compartment | Target compartment |
# |--------------------|--------------------|
# | ...                | ...                |
# | ...                | ...                |
# | ...                | ...                |
# | ...                | ...                |
# |                    |                    |

# OUTPUT
# This script creates a dictionary called 'dict_Routes'
# The keys of the dictionary are (source,target) combinations. The
# value associated with each key is a list of routes. Each route
# itself is a list of compartments forming a path from the source
# to the target compartment.
#
# The 'dict_Routes' dictionary (example):
#
# |-------------------------|----------------------------------------|
# | Key                     | Value                                  |
# |-------------------------|----------------------------------------|
# | (source1,target1)       | [source1, comp1, comp2, ..., target1], |
# |                         | [source1, comp2, comp5, ..., target1]  |
# |                         |                                        |
# | (source2,target2)       | [source2, comp3, comp6, ..., target2], |
# |                         | [source2, comp1, comp2, ..., target2], |
# |                         | [source2, comp1, comp7, ..., target2]  |
# |                         |                                        |
#
# In this example there are two possible routes from source1 to target1
# and three possible routes from source2 to target2.
#
# The dictionary is saved to a pickle file.

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

import pandas as pd
import pickle
from datetime import datetime
import os
from pathlib import Path

import Config_set_output_base_directory
import Config_Module_2

######################################################################################################
# INPUT

#%%
# Fetch the path to the base directory for output storage
output_base_dir = Config_set_output_base_directory.output_base_dir

# Optional timestamp of the Module 1 output used by Module 2.
# None means: use the most recent suitable Module 1 output folder.
user_defined_datetime = Config_Module_2.user_defined_datetime

if user_defined_datetime is not None:
    user_defined_datetime = str(
        user_defined_datetime
    ).strip()

    if not user_defined_datetime:
        user_defined_datetime = None

#%%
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

    return (
        metadata_dataframe
        .set_index("Setting")["Value"]
        .to_dict()
    )


def normalized_compartment_name(name):
    """Return a comparison-only version of a compartment name."""

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )


def create_canonical_compartment_map(compartment_names):
    """Map normalized names to unique exact MFA-network names."""

    canonical_map = {}

    for compartment_name in compartment_names:

        normalized_name = normalized_compartment_name(compartment_name)

        if (
            normalized_name in canonical_map
            and canonical_map[normalized_name] != compartment_name
        ):
            raise ValueError(
                "The MFA network contains ambiguous compartment names: "
                f"{canonical_map[normalized_name]!r} and "
                f"{compartment_name!r} normalize to the same value."
            )

        canonical_map[normalized_name] = compartment_name

    return canonical_map


def resolve_compartment_name(requested_name, canonical_compartment_map):
    """Return the exact MFA-network name matching requested_name."""

    normalized_requested_name = normalized_compartment_name(requested_name)

    if normalized_requested_name not in canonical_compartment_map:
        raise KeyError(
            f"Compartment {requested_name!r} was not found in the MFA "
            "network, even after ignoring capitalization, underscores, "
            "spaces, and hyphens."
        )

    return canonical_compartment_map[normalized_requested_name]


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
            # Ignore files that match the wildcard but do not contain a
            # valid YYYY-MM-DD--HH-MM timestamp.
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
        "Config_Module_2.user_defined_datetime is None.\n"
        "Using the most recent Module 1 metadata file:\n"
        f"{metadata_path}"
    )

    return metadata_path, selected_datetime


# First select and load the metadata. It determines whether the associated
# Module 1 output folder is an SDTC or NSDTC folder.
project_folder = Path.cwd()

(
    metadata_file,
    selected_module_1_datetime,
) = select_module_1_metadata_file(
    project_folder=project_folder,
    selected_datetime=user_defined_datetime,
)

original_module_1_settings = load_original_module_1_settings(
    metadata_file
)

required_module_1_settings = {
    "size_dep_TCs",
    "scripts_main_dir",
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

size_dep_value = original_module_1_settings["size_dep_TCs"]

if isinstance(size_dep_value, bool):
    sdtc = size_dep_value
else:
    normalized_bool = str(size_dep_value).strip().lower()

    if normalized_bool not in {"true", "false"}:
        raise ValueError(
            "Metadata setting 'size_dep_TCs' must be True or False, "
            f"but contains {size_dep_value!r}."
        )

    sdtc = normalized_bool == "true"

scripts_main_dir = Path(
    str(original_module_1_settings["scripts_main_dir"])
)

# Use size_dep_TCs from the metadata to construct the one correct folder.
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

print(
    "Original Module 1 settings loaded from:\n"
    f"{metadata_file}\n"
)

print(
    "Using corresponding Module 1 output folder:\n"
    f"{selected_output_subfolder}\n"
)

#%%
# In the selected output folder there must be a folder called "Module_1_pickle_files"
pickle_dir_path         = os.path.join(selected_output_subfolder, "Module_1_pickle_files")

# Provide the name of the pickle file to load
pickle_to_load = "FromTo.pkl"

# Create full path to the pickle file that must be loaded
fromto_file_path = os.path.join(pickle_dir_path, pickle_to_load) 

# =============================================================================
def load_pickle_file(pickle_path):
    """
    Loads and returns a Python object from a pickle file.

    Parameters
    ----------
    pickle_path : str or Path
        Full path to the pickle file to load.

    Returns
    -------
    object
        The unpickled Python object.
    """
    if not pickle_path:
        raise ValueError("A valid pickle file path must be provided.")
    if not os.path.isfile(pickle_path):
        raise FileNotFoundError(f"Pickle file not found at: {pickle_path}")

    with open(pickle_path, "rb") as f:
        obj = pickle.load(f)

    print(f"Successfully loaded pickle file: {os.path.basename(pickle_path)}")
    return obj
# =============================================================================

df_from_to  = load_pickle_file(fromto_file_path)



#%%
# Read the Excel file with the standard source-target combinations
df_source_target_combos = pd.read_excel('Standard_source_target_combinations.xlsx', sheet_name = 'Mass contributions per source')

# Resolve requested names to the exact names stored in the MFA network before
# calculating routes.
network_compartment_names = set(
    df_from_to["From"].dropna()
).union(
    set(df_from_to["To"].dropna())
)

canonical_compartment_map = create_canonical_compartment_map(
    network_compartment_names
)

for column_name in [
    "Source compartment",
    "Target compartment",
]:

    if column_name not in df_source_target_combos.columns:
        raise KeyError(
            "The standard source-target workbook is missing column "
            f"{column_name!r}."
        )

    original_names = df_source_target_combos[column_name].copy()

    df_source_target_combos[column_name] = original_names.apply(
        lambda name: resolve_compartment_name(
            requested_name=name,
            canonical_compartment_map=canonical_compartment_map,
        )
    )

    name_changes = sorted(set(zip(
        original_names,
        df_source_target_combos[column_name],
    )))

    for original_name, resolved_name in name_changes:

        if original_name != resolved_name:
            print(
                f"Matched requested {column_name.lower()} "
                f"{original_name!r} to MFA-network name "
                f"{resolved_name!r}."
            )

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
def find_routes(df_from_to, source, target, visited=None):
    
    """
    Recursively finds all unique routes from source compartment to target compartment.
    """
    
    if visited is None:
        visited = set()

    # Base case: if source is the target, return the route
    if source == target:

        return [[target]]

    visited.add(source)
    
    routes = []

    # Find all outflows from the current source
    outflows = df_from_to[df_from_to['From'] == source]

    for _, row in outflows.iterrows():
        
        next_compartment = row['To']

        if next_compartment not in visited:
            
            sub_routes = find_routes(df_from_to, next_compartment, target, visited.copy())
            
            for sub_route in sub_routes:
                routes.append([source] + sub_route)
                
    return routes
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# COMPUTATION

print("*************************************************************************************************")
print("Computing all the unique routes between source and target compartments")
print(" ")

# Initialize the dictionary in which the routes will be stored
dict_Routes = {}

# Compute all routes for all source-target combinations
for _, row in df_source_target_combos.iterrows():
    
    source = row['Source compartment']
    target = row['Target compartment']
    key    = (source, target)
    
    print("Source compartment:", source)
    print("Target compartment:", target)
    #print("key:               ", key)

    print(" ")

    #print(f"   Finding all unique routes from {source} to {target}.")
    #print("   This could take a while, please be patient...")

    routes = find_routes(df_from_to, source, target)
    
    #print("   Found all routes!")
    
    dict_Routes[key] = routes
    
    #print("   Saved all routes to the dictionary.")

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# OUTPUT

# Define filename
routes_file_name = "Computed_routes_for_source_target_combinations.pkl"

# Get full path (store this file in the current directory)
pickle_file_path = os.path.join(scripts_main_dir, routes_file_name)

# Save the pickle
with open(pickle_file_path, "wb") as f:
    pickle.dump(dict_Routes, f)

print(f"Routes saved to: {pickle_file_path}")

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
