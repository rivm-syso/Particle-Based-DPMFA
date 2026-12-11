"""
PAWN sensitivity analysis, structural filtering, ranking, and plotting for the
probabilistic plastic MFA.

The script uses SALib's standard PAWN implementation.

Workflow
--------
1. Read the MFA network, TC metadata, and Monte Carlo input/output matrices.
2. Build the effective MFA graph after removing fixed-zero TC edges.
3. Classify every sampled TC for every environmental output as having:
   - an own direct or indirect pathway;
   - a Rest-mediated direct or indirect pathway; or
   - no structural pathway.
4. Calculate PAWN indices with SALib for all sampled TCs and external inputs.
5. Exclude TCs without a structural pathway, retain all external inputs, and
   rank the remaining inputs by the median PAWN index per output.
6. Save complete indices/rankings and top-N CSV, PNG, and PDF files.

Required input files in the same folder
---------------------------------------
- FromTo.pkl
- Transfer_Coefficient_lookup.xlsx
- TC_flows_types_descriptions.xlsx
- Input_SA_External_mass_input_and_TCs_used_for_year_2025_and_all_MCs.csv
- Output_SA_Total_mass_emissions_for_year_2025_and_all_MCs.csv

Required Python packages
------------------------
pandas, numpy, openpyxl, matplotlib, SALib
"""

from collections import defaultdict, deque
from importlib.metadata import version as package_version
from pathlib import Path
import pickle
import re
import ast

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
from SALib.analyze import pawn

#%%
# =============================================================================
# In- and output file and folder settings
# =============================================================================

# Folder containing this script:
# Global_sensitivity_analysis/2_GSA_results
results_folder = Path(__file__).resolve().parent

# Folder containing 1_GSA_prepare_input and 2_GSA_results
GSA_folder = results_folder.parent

# Folder containing the sensitivity-analysis input files
input_folder = GSA_folder / "1_GSA_prepare_input"

# Main project folder
project_folder = GSA_folder.parent

print(f"GSA folder:\n{GSA_folder}\n")
print(f"Input folder:\n{input_folder}\n")
print(f"Results folder:\n{results_folder}\n")
print(f"Project folder:\n{project_folder}\n")

def load_config_metadata(metadata_file):
    """Load the original model settings from a metadata Excel file."""

    metadata_file = Path(metadata_file)

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Could not find the metadata file for the selected run:\n"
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
            f"The metadata file is missing these required columns: "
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
                        f"Setting '{setting_name}' has invalid Boolean "
                        f"value {setting_value!r}."
                    )
                converted_value = normalized_value == "true"

        elif data_type in {
            "int", "int8", "int16", "int32", "int64",
            "uint8", "uint16", "uint32", "uint64",
        }:
            converted_value = int(setting_value)

        elif data_type in {"float", "float16", "float32", "float64"}:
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
            converted_value = [
                ast.literal_eval(value)
                for value in text_values
            ]

            if data_type == "tuple":
                converted_value = tuple(converted_value)
            elif data_type == "set":
                converted_value = set(converted_value)

        else:
            converted_value = setting_value

        run_settings[setting_name] = converted_value

    return run_settings

# =============================================================================
# Input file settings
# =============================================================================

# Timestamp of the Module 1 run used to prepare the sensitivity-analysis data
user_defined_datetime = "2026-10-30--10-20"

# =============================================================================
# Locate the Module 1 output folder
# =============================================================================

metadata_file = (
    project_folder
    / f"Metadata_Run_{user_defined_datetime}.xlsx"
)

run_config = load_config_metadata(metadata_file)

# Determine whether the selected run used SDTCs or NSDTCs
sdtc = run_config["size_dep_TCs"]
tc_type = "SDTC" if sdtc else "NSDTC"

module_1_output_folder = (
    project_folder
    / f"My_output_files_Module_1_{tc_type}__{user_defined_datetime}"
)

if not module_1_output_folder.is_dir():
    raise FileNotFoundError(
        "Could not find the Module 1 output folder:\n"
        f"{module_1_output_folder}"
    )

# Folder containing the Module 1 pickle files
module_1_pickle_folder = (
    module_1_output_folder
    / "Module_1_pickle_files"
)

# FromTo.pkl is stored beside TransferCoefficients.pkl
fromto_file = module_1_pickle_folder / "FromTo.pkl"






tc_lookup_file = (
    input_folder
    / "Transfer_Coefficient_lookup.xlsx"
)

input_mc_file = (
    input_folder
    / "Input_SA_External_mass_input_and_TCs_used_for_year_1952_and_all_MCs.csv"
)

output_mc_file = (
    input_folder
    / "Output_SA_Total_mass_emissions_for_year_1952_and_all_MCs.csv"
)


# Folder in which the PAWN indices, rankings, diagnostic tables, and plots
# are saved
output_folder = results_folder / "PAWN_rankings_TCs_and_external_inputs"

# Create the output folder if it does not exist
output_folder.mkdir(parents=True, exist_ok=True)


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Number of conditioning slices used in the PAWN analysis
pawn_n_slices = 10
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

pd.DataFrame(
    {
        "Setting": [
            "SALib_version",
            "PAWN_conditioning_slices",
            "PAWN_ranking_statistic",
        ],
        "Value": [
            package_version("SALib"),
            pawn_n_slices,
            "median",
        ],
    }
).to_csv(output_folder / "PAWN_analysis_metadata.csv", index=False)


#%%
# =============================================================================
# Validate and load inputs
# =============================================================================

# List all input files required to perform the analysis.
required_files = [
    fromto_file,
    tc_lookup_file,
    input_mc_file,
    output_mc_file,
]

# Identify any required input files that cannot be found.
missing_files = [path for path in required_files if not path.exists()]

# Stop the analysis and report the missing files if any are unavailable.
if missing_files:
    raise FileNotFoundError(
        "\nMissing required input file(s):\n"
        + "\n".join(f"  - {path}" for path in missing_files)
    )

# Load the TC lookup table and assign concise, consistent column names.
tc_lookup = pd.read_excel(tc_lookup_file).rename(
    columns={
        "Transfer coefficient code": "TC_code",
        "From_compartment":          "TC_From",
        "To_compartment":            "TC_To",
        "TC type":                   "TC_type",
        "Description":               "TC_description",
    }
)

# Retain only the TC metadata required for the analysis.
tc_lookup = tc_lookup[
    ["TC_code", "TC_From", "TC_To", "TC_type", "TC_description"]
].copy()

# Store all TC codes as text to ensure consistent matching between files.
tc_lookup["TC_code"] = tc_lookup["TC_code"].astype(str)

# Load the originating and receiving compartments of all flows in the MFA diagram.
with open(fromto_file, "rb") as file:
    from_to = pickle.load(file)

# Load the Monte Carlo input and output matrices.
mc_inputs  = pd.read_csv(input_mc_file)
mc_outputs = pd.read_csv(output_mc_file)

# Confirm that both Monte Carlo matrices contain the run identifier used for matching.
if "Monte Carlo run" not in mc_inputs or "Monte Carlo run" not in mc_outputs:
    raise KeyError("Both MC files must contain a 'Monte Carlo run' column.")

# Match the input and output values belonging to the same Monte Carlo run.
mc_data = mc_inputs.merge(
    mc_outputs,
    on       = "Monte Carlo run",
    how      = "inner",
    validate = "one_to_one",
)

# Identify all model-output columns while excluding the Monte Carlo run identifier.
output_names = [
    column
    for column in mc_outputs.columns
    if column != "Monte Carlo run"
]

# Stop the analysis if the output matrix does not contain any model outputs.
if not output_names:
    raise ValueError("The MC output matrix contains no model-output columns.")

#%%
# =============================================================================
# Functions
# =============================================================================

def shortest_path(adj, start, target):
    """Return the shortest directed path [start, ..., target], or None."""
    if start == target:
        return [start]

    queue = deque([[start]])
    seen = {start}

    while queue:
        current_path = queue.popleft()
        current_node = current_path[-1]

        for next_node in adj.get(current_node, []):
            if next_node in seen:
                continue

            new_path = current_path + [next_node]
            if next_node == target:
                return new_path

            seen.add(next_node)
            queue.append(new_path)

    return None


def output_to_key(output_name):
    """Extract the compartment from an output-column name."""
    match = re.search(r"Total mass emitted to (.+?) \(kt\)", str(output_name))
    return match.group(1) if match else str(output_name)


def safe_filename(text):
    """Convert arbitrary text to a safe filename."""
    return re.sub(r"[^A-Za-z0-9_]+", "_", str(text)).strip("_")


# An input code can be either a TC code (e.g. "TC324") or an external-input
# code (e.g. "EI23"), depending on the MC input column being examined.
def input_code(column):
    """Extract a leading TC or EI code from a column name in input_mc_file."""
    match = re.match(r"^((?:TC|EI)\d+)\b", str(column))
    return match.group(1) if match else None


def external_input_description(column):
    """Create a readable label from an EI column name."""
    label = re.sub(r"^EI\d+\s*", "", str(column)).strip()
    label = re.sub(r"\s*\([^)]*\)\s*$", "", label).strip()
    return label or str(column)


#%%
# =============================================================================
# Identify sampled TCs and external inputs in the Monte Carlo input matrix
# =============================================================================

# Create a lookup that links each TC code and EI code to its full column name
# in the mc_input_file. 
# For instance, "TC1" --> "TC1 (-)" and "EI1" --> "EI1 (kt)"
code_to_column = {}

# Examine every column in the Monte Carlo input matrix.
for column in mc_inputs.columns:

    # Extract the TC or EI code from the beginning of the column name.
    code = input_code(column)

    # Ignore columns that do not represent a TC or external input.
    if code is None:
        continue

    # Stop if multiple MC input columns contain the same TC or EI code.
    if code in code_to_column:
        raise ValueError(f"Multiple MC input columns map to {code}.")

    # Store the complete MC column name belonging to the code.
    code_to_column[code] = column

# Identify and numerically sort all TC codes found in the MC input matrix.
mc_tc_codes = sorted(
    (code for code in code_to_column if code.startswith("TC")),
    key=lambda code: int(code[2:]),
)

# Identify and numerically sort all external-input codes found in the MC input matrix.
ei_codes = sorted(
    (code for code in code_to_column if code.startswith("EI")),
    key=lambda code: int(code[2:]),
)

# Stop if the MC input matrix does not contain any TC columns.
if not mc_tc_codes:
    raise ValueError("No TC columns matching 'TC<number> ...' were found.")

# Stop if the MC input matrix does not contain any external-input columns.
if not ei_codes:
    raise ValueError(
        "No external-input columns matching 'EI<number> ...' were found."
    )

# Identify TC codes that occur in the MC matrix but not in the TC lookup table.
missing_lookup_codes = sorted(
    set(mc_tc_codes) - set(tc_lookup["TC_code"])
)

# Stop if metadata are unavailable for one or more TCs in the MC matrix.
if missing_lookup_codes:
    raise KeyError(
        "MC input TCs missing from Transfer_Coefficient_lookup.xlsx:\n"
        + ", ".join(missing_lookup_codes)
    )

# Create a lookup linking each TC code to its TC type.
tc_type_lookup = (
    tc_lookup
    .drop_duplicates(subset="TC_code")
    .set_index("TC_code")["TC_type"]
    .astype(str)
    .str.strip()
)

# While all External Input (EI) values are retained, not all transfer
# coefficients (TC) values are retained

# Retain only independently sampled TCs for the PAWN analysis.
tc_codes = [
    code
    for code in mc_tc_codes
    if tc_type_lookup.loc[code].lower() == "sampled"
]

# List the "Rest", "Zero", and "One" TCs that were excluded.
excluded_tc_codes = [
    code
    for code in mc_tc_codes
    if code not in tc_codes
]

# Stop if none of the TCs in the MC matrix are independently sampled.
if not tc_codes:
    raise ValueError(
        "No MC input TCs have TC type 'Sampled' in "
        "Transfer_Coefficient_lookup.xlsx."
    )

# Create an empty list for information about excluded TCs.
excluded_tc_records = []

# Record the code, MC column, TC type, and exclusion reason for each excluded TC.
for code in excluded_tc_codes:
    excluded_tc_records.append(
        {
            "TC_code":          code,
            "MC_input_column":  code_to_column[code],
            "TC_type":          tc_type_lookup.loc[code],
            "Exclusion_reason": "TC type is not Sampled",
        }
    )

# Save an overview of all non-Sampled TCs excluded from the PAWN analysis.
pd.DataFrame(
    excluded_tc_records,
    columns=["TC_code", "MC_input_column", "TC_type", "Exclusion_reason"],
).to_csv(
    output_folder / "PAWN_excluded_non_sampled_TCs.csv",
    index=False,
)

#%%
# =============================================================================
# Prepare the MFA pathway information
# =============================================================================

# Here we determine whether each sampled TC can affect the mass reaching each
# environmental compartment. A route consists of a directed chain of compartments
# and flows. A sampled TC may have:
# - no route to the environmental compartment;
# - a direct route to the environmental compartment (i.e., no intermediate compartments);
# - an indirect route through one or more intermediate compartments; or
# - a route via the complementary Rest flow from the same compartment.

# No route exists if:
# - no directed chain of flows leads to the environmental compartment; or
# - at least one required flow has a fixed TC of zero and therefore cannot
#   transmit mass.

# Identify all flows with a fixed TC of zero.
zero_rows = tc_lookup[
    tc_lookup["TC_type"].astype(str).str.strip().str.lower() == "zero"
]

# Store the originating and receiving compartments of fixed-zero flows.
zero_edges = set(
    zip(
        zero_rows["TC_From"].astype(str),
        zero_rows["TC_To"].astype(str),
    )
)

# Record all possible directed flows between compartments, excluding fixed-zero flows.
adj = defaultdict(list)
for from_node, to_node in from_to[["From", "To"]].itertuples(index=False):
    edge = (str(from_node), str(to_node))
    if edge not in zero_edges:
        adj[edge[0]].append(edge[1])

# Match environmental output names to their corresponding compartment names in the MFA diagram.
target_map = {
    "Outdoor_air":       "Outdoor_air",
    "Indoor_air":        "Indoor_air",
    "Surface_water":     "Surface_water",
    "Industrial_soil":   "Industrial_soil",
    "Agricultural_soil": "Agricultural_soil",
    "Seawater":          "Seawater",
    "Residential_soil":  "Residential_soil",
    "Roadside_soil":     "Roadside_soil",
    "Sub_surface_soil":  "Subsurface_soil",
    "Natural_soil":      "Natural_soil",
}

# Group the complementary Rest TCs by their originating compartment.
rests_by_from = defaultdict(list)
for row in tc_lookup.itertuples(index=False):
    if str(row.TC_type).strip().lower() == "rest":
        rests_by_from[str(row.TC_From)].append(
            (str(row.TC_code), str(row.TC_To))
        )

#%%
# =============================================================================
# Classify the structural pathway of every sampled TC to every environmental output
# =============================================================================

# Create a lookup table containing the metadata for the sampled TCs.
sampled_tc_lookup = (
    tc_lookup[tc_lookup["TC_code"].isin(tc_codes)]
    .drop_duplicates(subset="TC_code")
    .set_index("TC_code")
)

# Create an empty list in which the pathway classification results will be stored.
tc_records = []

# Perform the pathway analysis separately for each environmental output.
for output_name in output_names:

    # Extract the environmental-compartment name from the output name.
    output_key = output_to_key(output_name)

    # Stop if the output cannot be linked to a compartment in the MFA diagram.
    if output_key not in target_map:
        raise ValueError(
            f"No pathway target mapping defined for output: {output_name}"
        )

    # Select the environmental compartment that the pathways must lead to.
    target = target_map[output_key]

    # Examine every sampled TC for the selected environmental compartment.
    for tc_code in tc_codes:

        # Retrieve the originating and receiving compartments of the sampled TC.
        row     = sampled_tc_lookup.loc[tc_code]
        tc_from = str(row.TC_From)
        tc_to   = str(row.TC_To)

        # Find the shortest pathway from the receiving compartment of the TC to the target.
        own_tail = shortest_path(adj, tc_to, target)

        # Add the originating compartment to obtain the complete pathway of the TC.
        own_path = [tc_from] + own_tail if own_tail is not None else None

        # Create an empty list for pathways through complementary Rest flows.
        rest_hits = []

        # Examine every Rest flow leaving the originating compartment of the sampled TC.
        for rest_code, rest_to in rests_by_from[tc_from]:

            # Skip the TC itself if it is unexpectedly also listed as a Rest TC.
            if rest_code == tc_code:
                continue

            # Find the shortest pathway from the receiving compartment of the Rest flow to the target.
            rest_tail = shortest_path(adj, rest_to, target)

            # Store the Rest-flow pathway if it can reach the target.
            if rest_tail is not None:
                rest_hits.append(
                    {
                        "code": rest_code,
                        "path": [tc_from] + rest_tail,
                        "direct": rest_to == target,
                    }
                )

        # Classify a TC with its own pathway as directly or indirectly connected.
        if own_path is not None:
            topology_class = (
                "Own direct pathway"
                if tc_to == target
                else "Own indirect pathway"
            )

        # Otherwise, classify a pathway through a complementary Rest flow.
        elif rest_hits:
            topology_class = (
                "Rest-mediated direct pathway"
                if any(hit["direct"] for hit in rest_hits)
                else "Rest-mediated indirect pathway"
            )

        # Classify the TC as structurally disconnected if neither pathway exists.
        else:
            topology_class = "No structural pathway"

        # Store the classification, TC metadata, and identified pathways.
        tc_records.append(
            {
                "Output_name":         output_name,
                "Environmental_compartment": target,
                "TC_code":          tc_code,
                "Input_type":          "Transfer coefficient",
                "Display_description": row.TC_description,
                "TC_From":             row.TC_From,
                "TC_To":               row.TC_To,
                "TC_type":             row.TC_type,
                "Topology_class":      topology_class,
                "Own_path": " -> ".join(own_path) if own_path else "",
                "Dependent_Rest_TC_codes_with_path": "; ".join(
                    hit["code"] for hit in rest_hits
                ),
                "Rest_mediated_paths": " || ".join(
                    f'{hit["code"]}: ' + " -> ".join(hit["path"])
                    for hit in rest_hits
                ),
            }
        )

# Convert all stored pathway classifications into a table.
tc_diagnostic = pd.DataFrame(tc_records)

#%%
# =============================================================================
# Calculate standard PAWN indices with SALib
# =============================================================================

# Calculate PAWN indices for:
# (1) every TC of the type "Sampled", because these are independent inputs; and
# (2) every external plastic-product consumption input;
# against the plastic emission to each environmental compartment.

# As a safeguard, identify any retained input that unexpectedly has the same
# value in every MC run. TCs defined as Zero, One, or Rest were already excluded,
# but a sampled TC or external input could still be constant because of an issue
# in the input data or sampling procedure.

# Combine the sampled TC codes and external-input codes into one input list.
all_codes = tc_codes + ei_codes

# Retrieve the complete input_mc_file column name belonging to each input code.
all_input_columns = [
    code_to_column[code]
    for code in all_codes
]

# Create a numerical matrix containing the MC values of all selected inputs.
x_matrix = (
    mc_data[all_input_columns]
    .apply(pd.to_numeric, errors="coerce")
    .to_numpy()
)

# Create an empty list in which all PAWN results will be stored.
pawn_records = []

# Calculate the PAWN indices separately for each environmental output.
for output_name in output_names:

    # Retrieve the MC output values for the selected environmental compartment.
    y = pd.to_numeric(
        mc_data[output_name],
        errors="coerce",
    ).to_numpy()

    # Retain only MC runs with finite values for the output and every input.
    valid_rows = (
        np.isfinite(y)
        & np.all(np.isfinite(x_matrix), axis=1)
    )

    # Stop if fewer than two complete MC runs are available.
    if valid_rows.sum() < 2:
        raise ValueError(
            f"Too few complete finite MC rows for {output_name}."
        )

    # Select the complete input and output values used in the PAWN calculation.
    x_valid = x_matrix[valid_rows]
    y_valid = y[valid_rows]

    # Count the number of unique MC values available for each input.
    unique_counts = np.array(
        [
            np.unique(x_valid[:, index]).size
            for index in range(x_valid.shape[1])
        ]
    )

    # Identify inputs that vary across the retained MC runs.
    varying_indices = np.flatnonzero(
        unique_counts >= 2
    )

    # Stop if none of the inputs vary for the selected output.
    if len(varying_indices) == 0:
        raise ValueError(
            f"All sampled inputs are constant for {output_name}."
        )

    # Retrieve the TC and EI codes of the varying inputs.
    varying_codes = [
        all_codes[index]
        for index in varying_indices
    ]

    # Define the varying inputs in the format required by SALib.
    problem = {
        "num_vars": len(varying_codes),
        "names":    varying_codes,

        # PAWN uses the supplied MC values directly; these bounds complete the
        # SALib problem definition but do not transform the input values.
        "bounds": [
            [0.0, 1.0]
            for _ in varying_codes
        ],
    }

    # Calculate the PAWN indices for all varying inputs using the selected output.
    result = pawn.analyze(
        problem          = problem,
        X                = x_valid[:, varying_indices],
        Y                = y_valid,
        S                = pawn_n_slices,
        print_to_console = False,
    )

    # Process the PAWN result of every sampled TC and external input.
    for index, code in enumerate(all_codes):

        # Record unavailable PAWN values for inputs that are constant.
        if unique_counts[index] < 2:

            # PAWN cannot be estimated because a constant input cannot be divided
            # into conditioning intervals.
            values = {
                "minimum": np.nan,
                "mean":    np.nan,
                "median":  np.nan,
                "maximum": np.nan,
                "CV":      np.nan,
            }

            # Record why the input was not included in the PAWN calculation.
            calculation_status = (
                "Constant input; PAWN not estimable; excluded"
            )

        # Retrieve the PAWN results calculated by SALib for a varying input.
        else:
            result_index = varying_codes.index(code)

            # Store the PAWN summary statistics returned by SALib.
            values = {
                key: result[key][result_index]
                for key in [
                    "minimum",
                    "mean",
                    "median",
                    "maximum",
                    "CV",
                ]
            }

            # Record that the PAWN values were successfully calculated.
            calculation_status = "Calculated by SALib"

        # Store the PAWN results and calculation metadata for the input–output pair.
        pawn_records.append(
            {
                "Output_name":                   output_name,
                "Input_code":                    code,
                "PAWN_minimum":                  values["minimum"],
                "PAWN_mean":                     values["mean"],
                "PAWN_median":                   values["median"],
                "PAWN_maximum":                  values["maximum"],
                "PAWN_CV":                       values["CV"],
                "PAWN_n_slices_requested":       pawn_n_slices,
                "Number_of_unique_input_values": unique_counts[index],
                "PAWN_calculation_status":       calculation_status,
            }
        )

# Convert all PAWN results into one table.
pawn_indices = pd.DataFrame(
    pawn_records
)

# Select the TC results and rename Input_code to TC_code so that the code-column
# name matches the TC-specific structural pathway table.
tc_pawn_indices = (
    pawn_indices[
        pawn_indices["Input_code"].str.startswith("TC")
    ]
    .rename(
        columns={
            "Input_code": "TC_code"
        }
    )
)

# Add the PAWN indices for sampled TCs to their structural pathway information.
tc_diagnostic = tc_diagnostic.merge(
    tc_pawn_indices,
    on       = ["Output_name", "TC_code"],
    how      = "left",
    validate = "one_to_one",
)

# Add the general Input_code name needed when TCs and external inputs are later
# combined into a single PAWN ranking.
tc_diagnostic["Input_code"] = tc_diagnostic["TC_code"]

# Create an empty list for the metadata of the external inputs.
external_records = []

# Create one metadata record for every external-input–output combination.
for output_name in output_names:
    for code in ei_codes:

        # Retrieve the complete column name of the external input in input_mc_file.
        column = code_to_column[code]

        # Store the external-input metadata required for the combined PAWN results.
        external_records.append(
            {
                "Output_name":                        output_name,
                "Input_code":                         code,
                "Input_type":                         "External mass input",
                "Display_description":                external_input_description(
                    column
                ),
                "Topology_class":                     "External mass input",
                "Own_path":                           "",
                "Dependent_Rest_TC_codes_with_path": "",
                "Rest_mediated_paths":                "",
            }
        )

# Combine the external-input metadata with their calculated PAWN indices.
external_pawn = pd.DataFrame(
    external_records
).merge(
    pawn_indices[
        pawn_indices["Input_code"].str.startswith("EI")
    ],
    on       = ["Output_name", "Input_code"],
    how      = "left",
    validate = "one_to_one",
)


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

# Save the PAWN indices for all sampled TCs and external inputs.
pawn_indices.to_csv(
    output_folder / "PAWN_indices_all_sampled_inputs.csv",
    index=False,
)

# Save the TC-specific PAWN results and structural pathway information.
tc_diagnostic.to_csv(
    output_folder / "PAWN_pathway_diagnostic_all_TCs.csv",
    index=False,
)

# Save the PAWN indices for the external plastic-product consumption inputs.
external_pawn.to_csv(
    output_folder / "PAWN_indices_external_mass_inputs.csv",
    index=False,
)

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# The three output files that are saved: 

# (1) PAWN_indices_all_sampled_inputs.csv
#     Contains the PAWN results for every analysed input–output combination:
#       - All independently sampled TCs
#       - All external plastic-product consumption inputs
#       - Every environmental output
#     This is the complete, unfiltered overview of the PAWN calculations. 
#     It contains the input code and PAWN statistics but not the TC 
#     descriptions or structural-pathway classifications.

# (2) PAWN_pathway_diagnostic_all_TCs.csv
#     Contains only the sampled TCs. Their PAWN results are combined with 
#     the structural information determined earlier, including:
#       - TC description
#       - Originating and receiving compartments
#       - Environmental compartment
#       - Own or Rest-mediated pathway
#       - Direct or indirect pathway
#       - "No structural pathway" classification
#     This table allows you to check whether sampled TCs without a possible 
#     pathway nevertheless receive small non-zero PAWN values. These 
#     structurally disconnected TC–output combinations are retained here for
#     diagnostic purposes but later excluded from the final rankings.

# (3) PAWN_indices_external_mass_inputs.csv
#     Contains only the external plastic-product consumption inputs and 
#     their PAWN results for every environmental output. Structural pathway
#     classifications are not calculated for these inputs, so they are 
#     labelled as "External mass input" and retained for the final rankings.
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#%%
# =============================================================================
# Combine eligible TCs and external inputs, then rank by median PAWN
# =============================================================================

# Combine structurally connected TCs of the type "Smpled" and external inputs
# into one table for each environmental output. Inputs for which PAWN could 
# not be estimated are excluded, and the remaining inputs are ranked from 
# the highest to the lowest median PAWN index.

# List the PAWN result columns that must be retained in the combined table.
pawn_columns = [
    "PAWN_minimum",
    "PAWN_mean",
    "PAWN_median",
    "PAWN_maximum",
    "PAWN_CV",
    "PAWN_n_slices_requested",
    "Number_of_unique_input_values",
    "PAWN_calculation_status",
]

# Define the columns shared by the TC and external-input result tables.
common_columns = [
    "Output_name",
    "Input_code",
    "Input_type",
    "Display_description",
    *pawn_columns,
    "Topology_class",
    "Own_path",
    "Dependent_Rest_TC_codes_with_path",
    "Rest_mediated_paths",
]

# Retain only sampled TCs with a structural pathway to the environmental output.
connected_tcs = tc_diagnostic[
    tc_diagnostic["Topology_class"] != "No structural pathway"
][common_columns]

# Combine the eligible sampled TCs and all external inputs into one table.
combined = pd.concat(
    [
        connected_tcs,
        external_pawn[common_columns],
    ],
    ignore_index=True,
)

# Exclude inputs for which the median PAWN index could not be estimated.
combined = combined[
    combined["PAWN_median"].notna()
].copy()

# Rank the inputs separately for each environmental output using median PAWN.
combined["PAWN_rank"] = (
    combined
    .groupby("Output_name")["PAWN_median"]
    .rank(
        method="first",
        ascending=False,
    )
    .astype(int)
)

# Order the rows by environmental output and PAWN rank.
combined = combined.sort_values(
    [
        "Output_name",
        "PAWN_rank",
    ]
)

# Save the complete PAWN ranking of eligible sampled TCs and external inputs.
combined.to_csv(
    output_folder
    / "PAWN_ranking_all_structurally_connected_TCs_and_external_inputs.csv",
    index=False,
)

#%%
# =============================================================================
# Console summary
# =============================================================================

print("\n============================================================")
print("SALib PAWN ANALYSIS COMPLETE")
print("============================================================")
print(f"PAWN conditioning slices:                        {pawn_n_slices}")
print(f"Sampled TCs included in PAWN:                    {len(tc_codes)}")
print(f"Rest/Zero/One or other non-Sampled TCs excluded: {len(excluded_tc_codes)}")

