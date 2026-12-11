print("####################################################################################################################")
print("####################################################################################################################")
print("### P L O T  S D T C  V E R S U S  N S D T C  ######################################################################")
print("####################################################################################################################")
print("####################################################################################################################")
print(" ")

#%%
###############################################################################
# IMPORT
###############################################################################

import pickle
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

import Config_set_output_base_directory


#%%
print("Hello user, with this script you can plot the different modelled "
      "emissions to environments calculated with size-dependent or non-"
      "size-dependent transfer coefficients. Before running this script "
      "you must have executed Module 1 (Run_Module_1.py) and Module 2 "
      "(Run_Module_2.py) two times, once with the setting size_dep_TCs = True "
      "and once with size_dep_Tcs = False in the Config_Module_1.py file.")

#%%
###############################################################################
# RUN SELECTION SETTINGS
###############################################################################

# Timestamp of the completed SDTC Modules 1 & 2 to compare.
#
# None means: use the most recent folder named
# My_output_files_Module_2_SDTC__yyyy-mm-dd--hh-mm.
user_defined_datetime_SDTC = None

# Timestamp of the completed NSDTC Modules 1 & 2 to compare.
#
# None means: use the most recent folder named
# My_output_files_Module_2_NSDTC__yyyy-mm-dd--hh-mm.
user_defined_datetime_NSDTC = None


#%%
###############################################################################
# PLOT SETTINGS
###############################################################################

year_to_plot = 1953

# Central tendency across the Monte Carlo runs: "mean" or "median".
statistic_to_plot = "mean"

selected_targets = [
    "Agricultural_soil",
    "Residential_soil",
    "Roadside_soil",
    "Subsurface_soil",
    "Surface_water",
    "Indoor_air",
    "Outdoor_air",
]

figure_width = 10
figure_height = 10
figure_dpi = 1000


#%%
###############################################################################
# INPUT AND OUTPUT SETTINGS
###############################################################################

output_base_dir = Path(
    Config_set_output_base_directory.output_base_dir
)

project_folder = Path.cwd()

mass_contributions_pickle_name = (
    "MassContributionsInTargets_Module_2.pkl"
)

source_categories_excel_file = Path(
    "Divide_sources_in_categories_for_module_2_output.xlsx"
)

source_categories_sheet = "10 categories"


#%%
###############################################################################
# HELPER FUNCTIONS: TIMESTAMPED MODULE 2 FOLDERS
###############################################################################

def extract_folder_datetime(folder_path, prefix):
    """Extract and validate the timestamp in a Module 2 output folder name."""

    datetime_text = folder_path.name[
        len(prefix):
    ]

    try:
        parsed_datetime = datetime.strptime(
            datetime_text,
            "%Y-%m-%d--%H-%M",
        )
    except ValueError as error:
        raise ValueError(
            "Could not extract a valid timestamp from output folder:\n"
            f"{folder_path}"
        ) from error

    return parsed_datetime, datetime_text


def select_module_2_output_folder(
    base_dir,
    run_type,
    selected_datetime=None,
):
    """
    Select one completed SDTC or NSDTC Module 2 output folder.

    If selected_datetime is None, select the most recent valid folder of the
    requested type.
    """

    base_dir = Path(base_dir)
    run_type = str(run_type).strip().upper()

    if run_type not in {"SDTC", "NSDTC"}:
        raise ValueError(
            "run_type must be 'SDTC' or 'NSDTC'."
        )

    if not base_dir.is_dir():
        raise FileNotFoundError(
            f"Output base directory does not exist:\n{base_dir}"
        )

    prefix = f"My_output_files_Module_2_{run_type}__"

    if selected_datetime is not None:
        selected_datetime = str(selected_datetime).strip()

        if not selected_datetime:
            selected_datetime = None

    if selected_datetime is not None:
        folder_path = (
            base_dir
            / f"{prefix}{selected_datetime}"
        )

        if not folder_path.is_dir():
            raise FileNotFoundError(
                f"Could not find the selected {run_type} Module 2 "
                f"output folder:\n{folder_path}"
            )

        # Validate the supplied timestamp format as well.
        _, datetime_text = extract_folder_datetime(
            folder_path=folder_path,
            prefix=prefix,
        )

        print(
            f"Using the selected {run_type} Module 2 output folder:\n"
            f"{folder_path}\n"
        )

        return folder_path, datetime_text

    valid_folders = []

    for folder_path in base_dir.iterdir():

        if not (
            folder_path.is_dir()
            and folder_path.name.startswith(prefix)
        ):
            continue

        try:
            parsed_datetime, datetime_text = extract_folder_datetime(
                folder_path=folder_path,
                prefix=prefix,
            )
        except ValueError:
            # Ignore folders without the required timestamp format.
            continue

        valid_folders.append(
            (
                parsed_datetime,
                datetime_text,
                folder_path,
            )
        )

    if not valid_folders:
        raise FileNotFoundError(
            f"No valid {run_type} Module 2 output folders were found in:\n"
            f"{base_dir}"
        )

    (
        _,
        datetime_text,
        folder_path,
    ) = max(
        valid_folders,
        key=lambda item: item[0],
    )

    print(
        f"No {run_type} timestamp was provided.\n"
        f"Using the most recent {run_type} Module 2 output folder:\n"
        f"{folder_path}\n"
    )

    return folder_path, datetime_text


#%%
###############################################################################
# HELPER FUNCTIONS: LOADING AND NAME MATCHING
###############################################################################

def load_pickle(path):
    """Load one required pickle file."""

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Pickle file not found:\n{path}"
        )

    with open(path, "rb") as file:
        return pickle.load(file)


def normalized_name(name):
    """
    Return a comparison-only version of a compartment or source name.

    Capitalization, underscores, spaces, and hyphens are ignored.
    """

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )


def create_normalized_name_map(names, object_description):
    """Map normalized names to unique actual stored names."""

    normalized_map = {}

    for actual_name in names:
        normalized_key = normalized_name(actual_name)

        if (
            normalized_key in normalized_map
            and normalized_map[normalized_key] != actual_name
        ):
            raise ValueError(
                f"Ambiguous names in {object_description}: "
                f"{normalized_map[normalized_key]!r} and "
                f"{actual_name!r} normalize to the same value."
            )

        normalized_map[normalized_key] = actual_name

    return normalized_map


def resolve_matching_name(
    requested_name,
    normalized_map,
    object_description,
):
    """Return the actual stored name matching requested_name."""

    normalized_requested_name = normalized_name(requested_name)

    if normalized_requested_name not in normalized_map:
        raise KeyError(
            f"{requested_name!r} was not found in {object_description}."
        )

    return normalized_map[normalized_requested_name]


#%%
###############################################################################
# SELECT MODULE 2 OUTPUTS AND LOAD ALL-SOURCE RESULTS
###############################################################################

(
    module_2_output_folder_SDTC,
    selected_datetime_SDTC,
) = select_module_2_output_folder(
    base_dir=output_base_dir,
    run_type="SDTC",
    selected_datetime=user_defined_datetime_SDTC,
)

(
    module_2_output_folder_NSDTC,
    selected_datetime_NSDTC,
) = select_module_2_output_folder(
    base_dir=output_base_dir,
    run_type="NSDTC",
    selected_datetime=user_defined_datetime_NSDTC,
)

mass_contributions_path_SDTC = (
    module_2_output_folder_SDTC
    / "Module_2_pickle_files"
    / mass_contributions_pickle_name
)

mass_contributions_path_NSDTC = (
    module_2_output_folder_NSDTC
    / "Module_2_pickle_files"
    / mass_contributions_pickle_name
)

dict_mass_contributions_SDTC = load_pickle(
    mass_contributions_path_SDTC
)

dict_mass_contributions_NSDTC = load_pickle(
    mass_contributions_path_NSDTC
)

print(
    "Loaded SDTC all-source mass contributions from:\n"
    f"{mass_contributions_path_SDTC}\n"
)

print(
    "Loaded NSDTC all-source mass contributions from:\n"
    f"{mass_contributions_path_NSDTC}\n"
)


#%%
###############################################################################
# COMPARISON OUTPUT FOLDER
###############################################################################

comparison_output_folder = (
    output_base_dir
    / "SDTC_vs_NSDTC_plots"
    / (
        f"SDTC_{selected_datetime_SDTC}"
        f"__NSDTC_{selected_datetime_NSDTC}"
    )
)

comparison_output_folder.mkdir(
    parents=True,
    exist_ok=True,
)


#%%
###############################################################################
# COMBINE THE SDTC AND NSDTC METADATA
###############################################################################

def combine_metadata_sheets(metadata_path):
    """
    Combine all sheets from one metadata workbook into one DataFrame.
    """

    metadata_path = Path(metadata_path)

    if not metadata_path.is_file():
        raise FileNotFoundError(
            f"Metadata file not found:\n{metadata_path}"
        )

    metadata_sheets = pd.read_excel(
        metadata_path,
        sheet_name=None,
    )

    combined_sheets = []

    for metadata_dataframe in metadata_sheets.values():
        combined_sheets.append(
            metadata_dataframe.copy()
        )

    if not combined_sheets:
        raise ValueError(
            f"The metadata workbook contains no sheets:\n{metadata_path}"
        )

    return pd.concat(
        combined_sheets,
        ignore_index=True,
        sort=False,
    )


metadata_path_SDTC = (
    project_folder
    / f"Metadata_Run_{selected_datetime_SDTC}.xlsx"
)

metadata_path_NSDTC = (
    project_folder
    / f"Metadata_Run_{selected_datetime_NSDTC}.xlsx"
)

combined_metadata_SDTC = combine_metadata_sheets(
    metadata_path_SDTC
)

combined_metadata_NSDTC = combine_metadata_sheets(
    metadata_path_NSDTC
)

combined_metadata_output_path = (
    comparison_output_folder
    / "Metadata_SDTC_vs_NSDTC.xlsx"
)

with pd.ExcelWriter(
    combined_metadata_output_path,
) as writer:
    combined_metadata_SDTC.to_excel(
        writer,
        sheet_name="SDTC metadata",
        index=False,
    )

    combined_metadata_NSDTC.to_excel(
        writer,
        sheet_name="NSDTC metadata",
        index=False,
    )

print(
    "Saved the combined SDTC and NSDTC metadata to:\n"
    f"{combined_metadata_output_path}\n"
)


#%%
###############################################################################
# GROUP ALL SOURCES INTO THE 10 PRODUCT CATEGORIES
###############################################################################

if not source_categories_excel_file.is_file():
    raise FileNotFoundError(
        "Could not find the source-categorization workbook:\n"
        f"{source_categories_excel_file.resolve()}"
    )

df_source_categories = pd.read_excel(
    source_categories_excel_file,
    sheet_name=source_categories_sheet,
)

required_category_columns = {
    "Source compartment",
    "Source category",
}
missing_category_columns = (
    required_category_columns
    - set(df_source_categories.columns)
)

if missing_category_columns:
    raise ValueError(
        "The source-categorization sheet is missing these columns: "
        f"{sorted(missing_category_columns)}"
    )

source_category_name_map = create_normalized_name_map(
    names=df_source_categories["Source compartment"],
    object_description=(
        f"sheet {source_categories_sheet!r} in "
        f"{source_categories_excel_file}"
    ),
)

source_to_category = dict(zip(
    df_source_categories["Source compartment"],
    df_source_categories["Source category"],
))

all_categories = list(dict.fromkeys(
    df_source_categories["Source category"]
))


def group_mass_contributions_by_category(
    dict_mass_contributions,
    dataset_label,
):
    """Group all individual sources into the configured source categories."""

    grouped_dict = {}

    for target, sources_dict in dict_mass_contributions.items():
        grouped_dict[target] = {}

        for source, mass_dataframe in sources_dict.items():

            category_source_name = resolve_matching_name(
                requested_name=source,
                normalized_map=source_category_name_map,
                object_description=(
                    f"the source-categorization workbook for "
                    f"the {dataset_label} data"
                ),
            )

            category = source_to_category[
                category_source_name
            ]

            if category not in grouped_dict[target]:
                grouped_dict[target][category] = (
                    mass_dataframe.copy()
                )
            else:
                grouped_dict[target][category] += (
                    mass_dataframe
                )

    return grouped_dict


grouped_dict_mass_contributions_SDTC = (
    group_mass_contributions_by_category(
        dict_mass_contributions=dict_mass_contributions_SDTC,
        dataset_label="SDTC",
    )
)

grouped_dict_mass_contributions_NSDTC = (
    group_mass_contributions_by_category(
        dict_mass_contributions=dict_mass_contributions_NSDTC,
        dataset_label="NSDTC",
    )
)


#%%
###############################################################################
# VALIDATE TARGETS AND YEAR
###############################################################################

normalized_SDTC_targets = create_normalized_name_map(
    names=grouped_dict_mass_contributions_SDTC.keys(),
    object_description="the SDTC mass-contribution dictionary",
)

normalized_NSDTC_targets = create_normalized_name_map(
    names=grouped_dict_mass_contributions_NSDTC.keys(),
    object_description="the NSDTC mass-contribution dictionary",
)

resolved_targets = []

for requested_target in selected_targets:

    SDTC_target = resolve_matching_name(
        requested_name=requested_target,
        normalized_map=normalized_SDTC_targets,
        object_description=(
            "the SDTC mass-contribution dictionary"
        ),
    )

    NSDTC_target = resolve_matching_name(
        requested_name=requested_target,
        normalized_map=normalized_NSDTC_targets,
        object_description=(
            "the NSDTC mass-contribution dictionary"
        ),
    )

    resolved_targets.append({
        "display_name": requested_target,
        "SDTC_name": SDTC_target,
        "NSDTC_name": NSDTC_target,
    })

    if (
        requested_target != SDTC_target
        or requested_target != NSDTC_target
    ):
        print(
            f"Matched requested target {requested_target!r} to "
            f"SDTC key {SDTC_target!r} and "
            f"NSDTC key {NSDTC_target!r}."
        )


def validate_year_for_dataset(
    grouped_dict,
    target_name,
    dataset_label,
):
    """Check that year_to_plot exists in every category DataFrame used."""

    for category, dataframe in grouped_dict[target_name].items():

        if year_to_plot not in dataframe.columns:
            raise ValueError(
                f"Cannot create the comparison plot for year "
                f"{year_to_plot}.\n\n"
                f"This year is not available for target "
                f"{target_name!r}, category {category!r}, in the "
                f"{dataset_label} Module 2 output.\n\n"
                f"Available years:\n{list(dataframe.columns)}"
            )


for target_info in resolved_targets:
    validate_year_for_dataset(
        grouped_dict=grouped_dict_mass_contributions_SDTC,
        target_name=target_info["SDTC_name"],
        dataset_label="SDTC",
    )

    validate_year_for_dataset(
        grouped_dict=grouped_dict_mass_contributions_NSDTC,
        target_name=target_info["NSDTC_name"],
        dataset_label="NSDTC",
    )


#%%
###############################################################################
# PLOT #5: COMBINED ABSOLUTE MASS CONTRIBUTIONS
###############################################################################

def central_value(dataframe, year, statistic):
    """Return the selected central value across Monte Carlo runs."""

    if statistic == "mean":
        return dataframe[year].mean()

    if statistic == "median":
        return dataframe[year].median()

    raise ValueError(
        "statistic_to_plot must be 'mean' or 'median'."
    )


def category_value(
    grouped_dict,
    target,
    category,
    year,
    statistic,
):
    """Return a category value, or zero if the category is absent."""

    if category not in grouped_dict[target]:
        return 0.0

    return central_value(
        dataframe=grouped_dict[target][category],
        year=year,
        statistic=statistic,
    )


def plot_combined_absolute_mass_newlayout(
    grouped_dict_SDTC,
    grouped_dict_NSDTC,
    targets,
    categories,
    year,
    output_path,
    statistic="mean",
    fig_width=12,
    fig_height=8,
    dpi=1000,
):
    """
    Create plot #5: paired SDTC and NSDTC absolute stacked bars.

    One panel is created for each selected environmental compartment. Each bar
    is stacked by the 10 configured source categories.
    """

    if statistic not in {"mean", "median"}:
        raise ValueError(
            "statistic must be 'mean' or 'median'."
        )

    category_to_index = {
        category: index
        for index, category in enumerate(categories)
    }

    color_map = plt.get_cmap("tab10")
    colors = np.array([
        color_map(index / len(categories))
        for index in range(len(categories))
    ])

    number_of_rows = 2
    number_of_columns = 4
    bar_width = 0.01
    gap = 0.5 * bar_width

    figure, axes = plt.subplots(
        number_of_rows,
        number_of_columns,
        figsize=(fig_width, fig_height),
    )
    axes = axes.flatten()

    for axis_index, target_info in enumerate(targets):
        axis = axes[axis_index]
        axis.set_axisbelow(True)

        SDTC_x = -bar_width / 2 - gap / 2
        NSDTC_x = bar_width / 2 + gap / 2

        SDTC_bottom = 0.0

        for category in categories:
            value = category_value(
                grouped_dict=grouped_dict_SDTC,
                target=target_info["SDTC_name"],
                category=category,
                year=year,
                statistic=statistic,
            )

            axis.bar(
                SDTC_x,
                value,
                width=bar_width,
                bottom=SDTC_bottom,
                color=colors[
                    category_to_index[category]
                ],
                edgecolor="black",
                linewidth=0.4,
            )

            SDTC_bottom += value

        SDTC_total = SDTC_bottom

        axis.text(
            SDTC_x,
            SDTC_total + SDTC_total * 0.02,
            f"{SDTC_total:.3f}",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

        NSDTC_bottom = 0.0

        for category in categories:
            value = category_value(
                grouped_dict=grouped_dict_NSDTC,
                target=target_info["NSDTC_name"],
                category=category,
                year=year,
                statistic=statistic,
            )

            axis.bar(
                NSDTC_x,
                value,
                width=bar_width,
                bottom=NSDTC_bottom,
                color=colors[
                    category_to_index[category]
                ],
                edgecolor="black",
                linewidth=0.4,
            )

            NSDTC_bottom += value

        NSDTC_total = NSDTC_bottom

        axis.text(
            NSDTC_x,
            NSDTC_total + NSDTC_total * 0.02,
            f"{NSDTC_total:.3f}",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

        axis.set_xticks([SDTC_x, NSDTC_x])
        axis.set_xticklabels(
            [
                "Size-dependent\nTCs",
                "Traditional\nTCs",
            ],
            fontsize=12,
            rotation=45,
            ha="center",
        )
        axis.tick_params(axis="x", length=0)

        axis.set_title(
            target_info["display_name"].replace("_", " "),
            fontsize=13,
            fontweight="bold",
            pad=10,
        )

        axis.set_ylabel("Mass (kt)", fontsize=12)
        axis.yaxis.set_major_formatter(
            FuncFormatter(
                lambda value, _: f"{value:.2f}"
            )
        )
        axis.yaxis.grid(
            True,
            linestyle="-",
            color="grey",
            alpha=0.6,
        )

        maximum_total = max(
            SDTC_total,
            NSDTC_total,
        )

        if maximum_total > 0:
            axis.set_ylim(
                0,
                maximum_total * 1.15,
            )
        else:
            axis.set_ylim(0, 1)

    # Use the remaining eighth panel for the legend.
    legend_axis = axes[-1]
    legend_axis.axis("off")

    handles = [
        Rectangle(
            (0, 0),
            1,
            1,
            facecolor=colors[
                category_to_index[category]
            ],
            edgecolor="black",
            linewidth=0.8,
        )
        for category in categories
    ]

    legend_axis.legend(
        handles,
        categories,
        loc="center",
        fontsize=12,
        frameon=False,
    )

    plt.subplots_adjust(
        left=0.10,
        right=0.98,
        wspace=0.70,
        hspace=0.5,
    )
    figure.align_ylabels()

    figure.savefig(
        output_path,
        dpi=dpi,
        bbox_inches="tight",
    )
    plt.close(figure)


output_figure_path = (
    comparison_output_folder
    / (
        f"Absolute_mass_contributions_"
        f"{len(resolved_targets)}_targets_"
        f"{statistic_to_plot}_"
        f"{year_to_plot}.png"
    )
)

plot_combined_absolute_mass_newlayout(
    grouped_dict_SDTC=(
        grouped_dict_mass_contributions_SDTC
    ),
    grouped_dict_NSDTC=(
        grouped_dict_mass_contributions_NSDTC
    ),
    targets=resolved_targets,
    categories=all_categories,
    year=year_to_plot,
    output_path=output_figure_path,
    statistic=statistic_to_plot,
    fig_width=figure_width,
    fig_height=figure_height,
    dpi=figure_dpi,
)

print(
    "Saved SDTC-versus-NSDTC comparison plot to:\n"
    f"{output_figure_path}\n"
)


#%%
###############################################################################
# EXPORT THE VALUES USED IN PLOT #5
###############################################################################

def export_stacked_bar_values_to_excel(
    grouped_dict_SDTC,
    grouped_dict_NSDTC,
    targets,
    categories,
    year,
    output_excel_path,
    statistic="mean",
):
    """Export the values used in plot #5 to one Excel file."""

    if statistic not in {"mean", "median"}:
        raise ValueError(
            "statistic must be 'mean' or 'median'."
        )

    rows = []

    for target_info in targets:
        for category in categories:

            SDTC_value = category_value(
                grouped_dict=grouped_dict_SDTC,
                target=target_info["SDTC_name"],
                category=category,
                year=year,
                statistic=statistic,
            )

            NSDTC_value = category_value(
                grouped_dict=grouped_dict_NSDTC,
                target=target_info["NSDTC_name"],
                category=category,
                year=year,
                statistic=statistic,
            )

            rows.append({
                "Target compartment": (
                    target_info["display_name"]
                ),
                "Category": category,
                "SDTC mass (kt)": SDTC_value,
                "NSDTC mass (kt)": NSDTC_value,
            })

    output_dataframe = pd.DataFrame(rows)

    output_dataframe.to_excel(
        output_excel_path,
        index=False,
    )

    print(
        "Saved the values used in plot #5 to:\n"
        f"{output_excel_path}\n"
    )


output_excel_path = (
    comparison_output_folder
    / (
        f"Absolute_mass_contributions_"
        f"{len(resolved_targets)}_targets_"
        f"{statistic_to_plot}_"
        f"{year_to_plot}.xlsx"
    )
)

export_stacked_bar_values_to_excel(
    grouped_dict_SDTC=(
        grouped_dict_mass_contributions_SDTC
    ),
    grouped_dict_NSDTC=(
        grouped_dict_mass_contributions_NSDTC
    ),
    targets=resolved_targets,
    categories=all_categories,
    year=year_to_plot,
    output_excel_path=output_excel_path,
    statistic=statistic_to_plot,
)


#%%
print("***************************************************************************************************************************")
print("*** SDTC VERSUS NSDTC PLOT #5 SUCCESSFULLY CREATED ************************************************************************")
print("***************************************************************************************************************************")
