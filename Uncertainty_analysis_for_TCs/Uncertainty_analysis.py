#!/usr/bin/env python3
"""
Characterize uncertainty in transfer coefficients (TCs) and compare an NSDTC
model run with an SDTC model run.

For every transfer flow and model run, the script calculates the 5th, 50th,
and 95th percentiles of the TC values used across Monte Carlo simulations. The
primary uncertainty measure is the width of the central 90% interval:

    P95 minus P5

The script creates supporting CSV files and paginated, two-column heatmaps.
Both heatmap columns use the same fixed colour scale from 0 to 1 because every
TC is bounded between 0 and 1.

Expected project structure
--------------------------

    project_folder/
    |--> TC_flows_types_descriptions.xlsx
    |--> Global_sensitivity_analysis/
    |--> Uncertainty_analysis_for_TCs/
    |   --> Uncertainty_analysis.py
    |--> My_output_files_Module_1_NSDTC__{timestamp}/
    |--> My_output_files_Module_1_SDTC__{timestamp}/

The results are saved inside Uncertainty_analysis_for_TCs.
"""

from pathlib import Path
import ast
import pickle
import copy

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from matplotlib.colors import Normalize
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd


#%%
# =============================================================================
# USER SETTINGS
# =============================================================================

# Year for which TC uncertainty is evaluated.
uncertainty_year = 2025

# REQUIRED: provide the timestamp belonging to the traditional-TC (NSDTC) run.
# Example: nsdtc_user_defined_datetime = "2026-08-19--15-15"
nsdtc_user_defined_datetime = "2026-10-05--10-10"

# REQUIRED: provide the timestamp belonging to the size-dependent-TC (SDTC) run.
# Example: sdtc_user_defined_datetime = "2026-09-10--09-30"
sdtc_user_defined_datetime = "2026-10-04--13-17"

# Monte Carlo runs to use independently within each model run.
# Options:
#   "all"      -> use all available Monte Carlo runs
#   (1, 500)   -> use runs 1 up to and including 500
uncertainty_MCs = "all"

# Maximum number of TC rows shown in each heatmap panel. The number of panels
# is determined automatically for both heatmap families.
heatmap_rows_per_panel = 52

# Figure settings.
heatmap_color_map = "viridis"
# A wide figure keeps the TC descriptions on one line.
heatmap_figure_width_cm = 45.0
heatmap_row_height_cm = 0.55
heatmap_minimum_height_cm = 8.0
save_png = True
save_pdf = False


#%%
# =============================================================================
# PATHS
# =============================================================================

# Folder containing this script: project_folder/Uncertainty_analysis_for_TCs
uncertainty_analysis_folder = Path(__file__).resolve().parent

# Parent folder containing the uncertainty-analysis folder, the global
# sensitivity-analysis folder, the shared TC lookup, and the Module 1 outputs.
project_folder = uncertainty_analysis_folder.parent

# This lookup is shared by the global sensitivity and uncertainty analyses.
flow_information_file = project_folder / "TC_flows_types_descriptions.xlsx"

# Keep all files created by this script together with the script.
output_folder = uncertainty_analysis_folder / "UA_Results"
comparison_png_folder = output_folder / "heatmap_comparison_TCs" / "pngs"
comparison_pdf_folder = output_folder / "heatmap_comparison_TCs" / "pdfs"
other_png_folder = output_folder / "heatmap_other_TCs" / "pngs"
other_pdf_folder = output_folder / "heatmap_other_TCs" / "pdfs"

output_folder.mkdir(parents=True, exist_ok=True)
if save_png:
    comparison_png_folder.mkdir(parents=True, exist_ok=True)
    other_png_folder.mkdir(parents=True, exist_ok=True)
if save_pdf:
    comparison_pdf_folder.mkdir(parents=True, exist_ok=True)
    other_pdf_folder.mkdir(parents=True, exist_ok=True)


#%%
# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def load_config_metadata(metadata_file):
    """Load model settings stored in Metadata_Run_{timestamp}.xlsx."""

    metadata = pd.read_excel(metadata_file, sheet_name="Module 1 settings")
    required = {"Setting", "Value", "Data type"}
    missing = required - set(metadata.columns)
    if missing:
        raise KeyError(
            f"{metadata_file.name} is missing columns: {sorted(missing)}"
        )

    settings = {}
    for _, row in metadata.iterrows():
        name = str(row["Setting"])
        value = row["Value"]
        data_type = str(row["Data type"])

        if pd.isna(value):
            converted = None
        elif data_type in {"bool", "bool_"}:
            if isinstance(value, (bool, np.bool_)):
                converted = bool(value)
            else:
                normalized = str(value).strip().lower()
                if normalized not in {"true", "false"}:
                    raise ValueError(
                        f"Invalid Boolean value for setting {name!r}: {value!r}"
                    )
                converted = normalized == "true"
        elif data_type in {
            "int", "int8", "int16", "int32", "int64",
            "uint8", "uint16", "uint32", "uint64",
        }:
            converted = int(value)
        elif data_type in {"float", "float16", "float32", "float64"}:
            converted = float(value)
        elif data_type == "ndarray":
            converted = np.array([
                ast.literal_eval(item.strip())
                for item in str(value).split(",")
                if item.strip()
            ])
        elif data_type in {"list", "tuple", "set"}:
            converted = [
                ast.literal_eval(item.strip())
                for item in str(value).split(",")
                if item.strip()
            ]
            if data_type == "tuple":
                converted = tuple(converted)
            elif data_type == "set":
                converted = set(converted)
        else:
            converted = value

        settings[name] = converted

    return settings


def validate_required_settings():
    """Force the user to provide two explicit and different timestamps."""

    missing = []
    if not str(nsdtc_user_defined_datetime).strip():
        missing.append("nsdtc_user_defined_datetime")
    if not str(sdtc_user_defined_datetime).strip():
        missing.append("sdtc_user_defined_datetime")

    if missing:
        raise ValueError(
            "Provide both required timestamps in the USER SETTINGS section:\n"
            + "\n".join(f"  - {name}" for name in missing)
        )

    if nsdtc_user_defined_datetime == sdtc_user_defined_datetime:
        raise ValueError(
            "The NSDTC and SDTC timestamps must identify two different runs."
        )


def load_tc_run(timestamp, expected_size_dependency):
    """Load and validate one Module 1 TransferCoefficients.pkl file."""

    run_label = "SDTC" if expected_size_dependency else "NSDTC"
    metadata_file = project_folder / f"Metadata_Run_{timestamp}.xlsx"
    output_run_folder = (
        project_folder / f"My_output_files_Module_1_{run_label}__{timestamp}"
    )
    tc_file = output_run_folder / "Module_1_pickle_files" / "TransferCoefficients.pkl"

    missing = [path for path in [metadata_file, output_run_folder, tc_file] if not path.exists()]
    if missing:
        raise FileNotFoundError(
            f"Required {run_label} run input(s) not found:\n"
            + "\n".join(f"  - {path}" for path in missing)
        )

    run_config = load_config_metadata(metadata_file)
    if "size_dep_TCs" not in run_config:
        raise KeyError(f"{metadata_file.name} has no 'size_dep_TCs' setting.")
    if bool(run_config["size_dep_TCs"]) != expected_size_dependency:
        raise ValueError(
            f"The {run_label} timestamp points to a run with "
            f"size_dep_TCs={run_config['size_dep_TCs']!r}."
        )

    with open(tc_file, "rb") as file:
        tc_dictionary = pickle.load(file)

    if not isinstance(tc_dictionary, dict) or not tc_dictionary:
        raise TypeError(f"{tc_file} must contain a non-empty dictionary.")

    return tc_dictionary, metadata_file, tc_file


def selected_row_labels(tc_dataframe):
    """Return Monte Carlo row labels selected by uncertainty_MCs."""

    available_runs = len(tc_dataframe.index)
    if uncertainty_MCs == "all":
        first_run, last_run = 1, available_runs
    elif (
        isinstance(uncertainty_MCs, tuple)
        and len(uncertainty_MCs) == 2
        and all(isinstance(value, int) for value in uncertainty_MCs)
    ):
        first_run, last_run = uncertainty_MCs
        if first_run < 1 or last_run > available_runs or first_run > last_run:
            raise ValueError(
                f"Invalid uncertainty_MCs={uncertainty_MCs!r} for a run "
                f"containing {available_runs} Monte Carlo simulations."
            )
    else:
        raise ValueError(
            "uncertainty_MCs must be 'all' or an inclusive tuple such as (1, 500)."
        )

    return [
        f"TC (for Monte Carlo run {run_number})"
        for run_number in range(first_run, last_run + 1)
    ]


def extract_tc_values(tc_dataframe, flow, run_label):
    """Extract and validate one year's sampled values for a TC flow."""

    if not isinstance(tc_dataframe, pd.DataFrame) or tc_dataframe.empty:
        raise TypeError(f"TC data for {flow} in the {run_label} run must be a DataFrame.")

    if uncertainty_year in tc_dataframe.columns:
        year_column = uncertainty_year
    elif str(uncertainty_year) in tc_dataframe.columns:
        year_column = str(uncertainty_year)
    else:
        raise KeyError(
            f"Year {uncertainty_year} was not found for {flow} in the {run_label} run."
        )

    row_labels = selected_row_labels(tc_dataframe)
    missing_rows = [label for label in row_labels if label not in tc_dataframe.index]
    if missing_rows:
        raise KeyError(
            f"TC data for {flow} in the {run_label} run is missing "
            f"{len(missing_rows)} requested rows."
        )

    values = pd.to_numeric(
        tc_dataframe.loc[row_labels, year_column], errors="coerce"
    ).to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError(f"Non-finite TC values found for {flow} in the {run_label} run.")
    if np.any(values < -1e-12) or np.any(values > 1 + 1e-12):
        raise ValueError(f"TC values outside [0, 1] found for {flow} in the {run_label} run.")

    return np.clip(values, 0.0, 1.0)


def summarize_values(values):
    """Calculate descriptive statistics and the central-90% interval width."""

    p5, median, p95 = np.percentile(values, [5, 50, 95])
    minimum = float(np.min(values))
    maximum = float(np.max(values))
    is_fixed = bool(np.allclose(values, values[0], rtol=0.0, atol=1e-12))

    return {
        "Number_of_MC_runs": len(values),
        "Minimum": minimum,
        "P5": float(p5),
        "Median": float(median),
        "P95": float(p95),
        "Maximum": maximum,
        "P95_minus_P5": float(p95 - p5),
        "Is_fixed": is_fixed,
        "Fixed_value": float(values[0]) if is_fixed else np.nan,
    }


def normalize_text(value):
    """Normalize spreadsheet text while retaining meaningful wording."""
    if pd.isna(value):
        return ""
    return " ".join(str(value).split())


def tc_class(is_fixed, fixed_value):
    """Classify a TC using only its values across Monte Carlo simulations."""

    if is_fixed and np.isclose(fixed_value, 0.0):
        return "Fixed zero"
    if is_fixed and np.isclose(fixed_value, 1.0):
        return "Fixed one"
    if is_fixed:
        return "Other fixed"
    return "Variable"


def safe_file_text(value):
    return "".join(character if character.isalnum() else "_" for character in str(value)).strip("_")


#%%
# =============================================================================
# LOAD AND MATCH THE TWO MODEL RUNS
# =============================================================================

validate_required_settings()

if not flow_information_file.exists():
    raise FileNotFoundError(f"Flow-information file not found:\n{flow_information_file}")

flow_information = pd.read_excel(flow_information_file)
required_lookup_columns = {
    "From_compartment", "To_compartment", "From compartment",
    "To compartment", "TC type", "Description",
}
missing_lookup_columns = required_lookup_columns - set(flow_information.columns)
if missing_lookup_columns:
    raise KeyError(
        f"{flow_information_file.name} is missing columns: "
        f"{sorted(missing_lookup_columns)}"
    )

flow_information = flow_information.dropna(
    subset=["From_compartment", "To_compartment"]
).copy()
for column in required_lookup_columns:
    flow_information[column] = flow_information[column].map(normalize_text)

duplicate_lookup = flow_information.duplicated(
    subset=["From_compartment", "To_compartment"], keep=False
)
if duplicate_lookup.any():
    raise ValueError(
        f"{flow_information_file.name} contains duplicate from/to flow rows."
    )

flow_lookup = flow_information.set_index(["From_compartment", "To_compartment"])

nsdtc_dictionary, nsdtc_metadata_file, nsdtc_tc_file = load_tc_run(
    nsdtc_user_defined_datetime, expected_size_dependency=False
)
sdtc_dictionary, sdtc_metadata_file, sdtc_tc_file = load_tc_run(
    sdtc_user_defined_datetime, expected_size_dependency=True
)

all_flows = list(dict.fromkeys([*nsdtc_dictionary.keys(), *sdtc_dictionary.keys()]))
invalid_flows = [flow for flow in all_flows if not isinstance(flow, tuple) or len(flow) != 2]
if invalid_flows:
    raise TypeError("TransferCoefficients.pkl contains keys that are not two-item flow tuples.")


#%%
# =============================================================================
# CALCULATE TC UNCERTAINTY
# =============================================================================

records = []
missing_lookup_flows = []

for flow_number, flow in enumerate(all_flows, start=1):
    from_compartment, to_compartment = map(str, flow)
    clean_flow = (from_compartment.strip(), to_compartment.strip())

    if clean_flow not in flow_lookup.index:
        missing_lookup_flows.append(clean_flow)
        continue

    lookup_row = flow_lookup.loc[clean_flow]
    common_fields = {
        "Flow_order": flow_number,
        "From_compartment": clean_flow[0],
        "To_compartment": clean_flow[1],
        "From_compartment_display": lookup_row["From compartment"],
        "To_compartment_display": lookup_row["To compartment"],
        "TC_type": lookup_row["TC type"],
        "TC_description": lookup_row["Description"],
    }

    for run_name, run_dictionary in [
        ("Traditional TC", nsdtc_dictionary),
        ("Size-dependent TC", sdtc_dictionary),
    ]:
        if flow not in run_dictionary:
            records.append({
                **common_fields,
                "Model_approach": run_name,
                "Status": "Not available",
            })
            continue

        values = extract_tc_values(run_dictionary[flow], flow, run_name)
        summary = summarize_values(values)
        classification = tc_class(
            summary["Is_fixed"], summary["Fixed_value"]
        )

        records.append({
            **common_fields,
            "Model_approach": run_name,
            "TC_class": classification,
            **summary,
            "Status": "Available",
        })

if missing_lookup_flows:
    formatted = "\n".join(f"  - {a} -> {b}" for a, b in missing_lookup_flows)
    raise KeyError(
        "The following TC flows were not found in "
        f"{flow_information_file.name}:\n{formatted}"
    )

results = pd.DataFrame(records)

# Use the description as requested. Only append from/to text when duplicate
# descriptions would otherwise make heatmap rows ambiguous.
description_counts = results[
    ["From_compartment", "To_compartment", "TC_description"]
].drop_duplicates()["TC_description"].value_counts()

results["Heatmap_row_label"] = results["TC_description"]
duplicate_descriptions = results["TC_description"].map(description_counts).gt(1)
results.loc[duplicate_descriptions, "Heatmap_row_label"] = (
    results.loc[duplicate_descriptions, "TC_description"]
    + " ["
    + results.loc[duplicate_descriptions, "From_compartment_display"]
    + " → "
    + results.loc[duplicate_descriptions, "To_compartment_display"]
    + "]"
)

results.to_csv(output_folder / "TC_uncertainty_statistics_long_format.csv", index=False)

column_order = ["Traditional TC", "Size-dependent TC"]
uncertainty_matrix = results.pivot(
    index="Heatmap_row_label",
    columns="Model_approach",
    values="P95_minus_P5",
).reindex(columns=column_order)

# Separate the TCs that have both a traditional and a size-dependent version
# from all TCs that use the same distribution in both model simulations.
row_order_information = results[
    ["Heatmap_row_label", "Flow_order", "TC_type"]
].drop_duplicates(subset="Heatmap_row_label")

normalized_tc_types = (
    row_order_information["TC_type"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.lower()
)

comparison_mask = normalized_tc_types.eq(
    "traditional or size-dependent sampled"
)

comparison_row_order = (
    row_order_information.loc[comparison_mask]
    .sort_values("Flow_order")["Heatmap_row_label"]
)

other_row_order = (
    row_order_information.loc[~comparison_mask]
    .assign(
        TC_type_sort_order=np.where(
            normalized_tc_types.loc[~comparison_mask].eq("sampled"),
            0,
            1,
        )
    )
    .sort_values(["TC_type_sort_order", "Flow_order"])
    ["Heatmap_row_label"]
)

comparison_uncertainty_matrix = uncertainty_matrix.reindex(
    comparison_row_order
)

# These TCs use the same input distribution in both simulations
# We use the SDTC
other_uncertainty_values = (
    uncertainty_matrix["Size-dependent TC"]
    .combine_first(uncertainty_matrix["Traditional TC"])
    .rename("TC uncertainty")
)
other_uncertainty_matrix = other_uncertainty_values.to_frame().reindex(
    other_row_order
)

uncertainty_matrix.to_csv(output_folder / "TC_uncertainty_P95_minus_P5_matrix.csv")
comparison_uncertainty_matrix.to_csv(
    output_folder / "TC_uncertainty_comparison_matrix.csv"
)
other_uncertainty_matrix.to_csv(
    output_folder / "TC_uncertainty_other_TCs_matrix.csv"
)


#%%
# =============================================================================
# CREATE THE TWO HEATMAP FAMILIES
# =============================================================================

colour_normalization = Normalize(vmin=0.0, vmax=0.5)
panel_index = []

def split_into_panels(matrix):
    """Split a matrix into consecutive panels of at most 20 TC rows."""

    if heatmap_rows_per_panel < 1:
        raise ValueError("heatmap_rows_per_panel must be at least 1.")

    return [
        matrix.iloc[start:start + heatmap_rows_per_panel]
        for start in range(0, len(matrix), heatmap_rows_per_panel)
    ]


comparison_panels = split_into_panels(comparison_uncertainty_matrix)
other_panels = split_into_panels(other_uncertainty_matrix)

# Use one fixed canvas size for every panel in both heatmap families.
maximum_rows_in_any_panel = max(
    len(panel) for panel in [*comparison_panels, *other_panels]
)
heatmap_figure_height_cm = max(
    heatmap_minimum_height_cm,
    4.0 + heatmap_row_height_cm * maximum_rows_in_any_panel,
)


def create_heatmap_family(panels, family_name, png_folder, pdf_folder):
    """Create one consistently sized set of uncertainty heatmaps."""

    for panel_number, panel in enumerate(panels, start=1):
        fig, ax = plt.subplots(
            figsize=(
                heatmap_figure_width_cm / 2.54,
                heatmap_figure_height_cm / 2.54,
            )
        )

        masked_values = np.ma.masked_invalid(panel.to_numpy(dtype=float))
        color_map = copy.copy(plt.get_cmap(heatmap_color_map))
        color_map.set_bad(color="#D9D9D9")

        image = ax.imshow(
            masked_values,
            cmap=color_map,
            norm=colour_normalization,
            aspect="auto",
        )

        panel_columns = list(panel.columns)
        ax.set_xticks(range(len(panel_columns)))
        ax.set_xticklabels(panel_columns)
        ax.set_yticks(range(len(panel.index)))
        ax.set_yticklabels(panel.index)
        ax.tick_params(
            axis="x", labelsize=11, top=True, labeltop=True,
            bottom=False, labelbottom=False,
        )
        ax.tick_params(axis="y", labelsize=9)

        ax.set_xticks(np.arange(-0.5, len(panel_columns), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, len(panel), 1), minor=True)
        ax.grid(which="minor", color="white", linestyle="-", linewidth=0.8)
        ax.tick_params(which="minor", bottom=False, left=False)

        for row_index, row_label in enumerate(panel.index):
            for column_index, column_name in enumerate(panel_columns):
                value = panel.loc[row_label, column_name]

                if pd.isna(value):
                    annotation = "N/A"
                    text_color = "black"
                else:
                    matching = results[
                        results["Heatmap_row_label"] == row_label
                    ]

                    # In comparison heatmaps, determine fixed/variable status
                    # from the values belonging to the current model approach.
                    if column_name in {"Traditional TC", "Size-dependent TC"}:
                        matching = matching[
                            matching["Model_approach"] == column_name
                        ]

                    # The one-column matrix prefers the traditional-run value
                    # and falls back to the SDTC run only when necessary.
                    else:
                        size_dependent_matching = matching[
                            (matching["Model_approach"] == "Size-dependent TC")
                            & matching["P95_minus_P5"].notna()
                        ]
                        
                        if not size_dependent_matching.empty:
                            matching = size_dependent_matching
                        else:
                            matching = matching[
                                (matching["Model_approach"] == "Traditional TC")
                                & matching["P95_minus_P5"].notna()
                            ]

                    fixed_rows = matching[matching["Is_fixed"] == True]
                    if not fixed_rows.empty:
                        annotation = f"Fixed: {fixed_rows.iloc[0]['Fixed_value']:.2g}"
                        text_color = "black"
                        ax.add_patch(Rectangle(
                            (column_index - 0.5, row_index - 0.5),
                            1.0,
                            1.0,
                            facecolor="#D9D9D9",
                            edgecolor="white",
                            linewidth=0.8,
                            zorder=2,
                        ))
                    elif value == 0.0:
                        annotation = "0"
                        text_color = "white"
                    else:
                        # Scientific notation prevents small, nonzero
                        # uncertainty values from being displayed as 0.000.
                        annotation = f"{value:.1e}"
                        text_color = "white"

                ax.text(
                    column_index,
                    row_index,
                    annotation,
                    ha="center",
                    va="center",
                    fontsize=8.5,
                    color=text_color,
                    zorder=3,
                )

        ax.set_title(
            f"Transfer-coefficient uncertainty in {uncertainty_year}\n"
            r"Colour = width of central 90% interval ($P_{95}-P_{5}$)",
            fontsize=12,
            pad=38,
        )

        color_bar = fig.colorbar(image, ax=ax, fraction=0.035, pad=0.03)
        color_bar.set_label(r"TC uncertainty ($P_{95}-P_{5}$)", fontsize=10)

        fig.subplots_adjust(left=0.66, right=0.93, top=0.82, bottom=0.05)

        base_name = f"TC_uncertainty_{family_name}_panel_{panel_number:02d}"
        png_file = png_folder / f"{base_name}.png"
        pdf_file = pdf_folder / f"{base_name}.pdf"

        # Do not use bbox_inches='tight': it would make exported widths vary
        # according to the length of the labels in each individual panel.
        if save_png:
            fig.savefig(png_file, dpi=300)
        if save_pdf:
            fig.savefig(pdf_file)
        plt.close(fig)

        panel_index.append({
            "Heatmap_family": family_name,
            "Panel": panel_number,
            "Number_of_rows": len(panel),
            "Number_of_columns": len(panel_columns),
            "PNG_file": str(png_file.relative_to(output_folder)) if save_png else "",
            "PDF_file": str(pdf_file.relative_to(output_folder)) if save_pdf else "",
        })


create_heatmap_family(
    comparison_panels,
    "comparison_TCs",
    comparison_png_folder,
    comparison_pdf_folder,
)
create_heatmap_family(
    other_panels,
    "other_TCs",
    other_png_folder,
    other_pdf_folder,
)

pd.DataFrame(panel_index).to_csv(
    output_folder / "TC_uncertainty_heatmap_panel_index.csv", index=False
)


#%%
# =============================================================================
# SAVE ANALYSIS METADATA AND PRINT SUMMARY
# =============================================================================

pd.DataFrame({
    "Setting": [
        "uncertainty_year",
        "uncertainty_MCs",
        "NSDTC_timestamp",
        "SDTC_timestamp",
        "uncertainty_measure",
        "heatmap_colour_minimum",
        "heatmap_colour_maximum",
    ],
    "Value": [
        uncertainty_year,
        repr(uncertainty_MCs),
        nsdtc_user_defined_datetime,
        sdtc_user_defined_datetime,
        "P95 minus P5",
        0.0,
        1.0,
    ],
}).to_csv(output_folder / "TC_uncertainty_analysis_metadata.csv", index=False)

print("Transfer-coefficient uncertainty analysis completed.")
print(f"Traditional-TC input:\n  - {nsdtc_tc_file}")
print(f"Size-dependent-TC input:\n  - {sdtc_tc_file}")
print(f"Output folder:\n  - {output_folder}")
print(f"Number of unique TC flows: {len(uncertainty_matrix)}")
print(f"Number of comparison heatmap panels: {len(comparison_panels)}")
print(f"Number of other-TC heatmap panels: {len(other_panels)}")
