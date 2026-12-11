###############################################################################
###############################################################################
# IN SILICO PLASTIC PARTICLE GENERATOR FUNCTION
###############################################################################
###############################################################################

import math
import os
import pickle
import sqlite3

import numpy as np
import pandas as pd
from scipy.stats import triang


###############################################################################
# Input processing
###############################################################################

def is_filled(value):
    """
    Check whether an input value is filled.

    A value is considered filled when it is not NaN and not an empty string.
    """

    return pd.notna(value) and str(value).strip() != ""


def prepare_ppp_per_polymer(df_ppp_original):
    """
    Convert the PPP input table from one row per source to one row per
    source-polymer combination.

    Polymer-specific rows are created using the polymer mass-fraction columns.
    Only polymers with a positive mass fraction are retained.
    """

    df_ppp_original         = df_ppp_original.copy()
    df_ppp_original.columns = df_ppp_original.columns.str.strip()

    list_mass_fraction_columns = [
        column
        for column in df_ppp_original.columns
        if column.startswith("Mass fraction ")
    ]

    list_polymers = [
        column.replace("Mass fraction ", "")
        for column in list_mass_fraction_columns
    ]

    list_ppp_per_polymer_rows = []

    for _, row in df_ppp_original.iterrows():

        for polymer in list_polymers:

            polymer_mass_fraction = row[f"Mass fraction {polymer}"]

            if pd.notna(polymer_mass_fraction) and polymer_mass_fraction > 0:

                row_per_polymer = row.copy()

                row_per_polymer["Plastic polymer type"] = polymer
                row_per_polymer["Polymer mass fraction within plastic"] = (
                    polymer_mass_fraction
                )

                list_ppp_per_polymer_rows.append(row_per_polymer)

    df_ppp_per_polymer = pd.DataFrame(list_ppp_per_polymer_rows)
    df_ppp_per_polymer.reset_index(drop=True, inplace=True)

    list_columns = list(df_ppp_per_polymer.columns)

    list_columns.remove("Polymer mass fraction within plastic")
    list_columns.remove("Plastic polymer type")

    list_columns.insert(5, "Polymer mass fraction within plastic")
    list_columns.insert(6, "Plastic polymer type")

    df_ppp_per_polymer = df_ppp_per_polymer[list_columns]

    df_ppp_per_polymer = df_ppp_per_polymer.drop(
        columns=list_mass_fraction_columns
    )

    return df_ppp_per_polymer


def prepare_polymer_density_table(df_polymer_densities):
    """
    Prepare the polymer density input table for density sampling.

    Column names and polymer names are stripped of accidental whitespace.
    The polymer name is then used as the dataframe index.
    """

    df_polymer_densities = df_polymer_densities.copy()

    df_polymer_densities.columns    = df_polymer_densities.columns.str.strip()
    df_polymer_densities["Polymer"] = df_polymer_densities["Polymer"].str.strip()

    df_polymer_densities = df_polymer_densities.set_index("Polymer")

    return df_polymer_densities


def validate_ppp_input(dict_ppp):
    """
    Validate the PPP settings for one source-polymer combination.

    The function checks whether exactly one valid method is selected for length,
    width, height, and wall-thickness sampling.
    """

    length_method = str(dict_ppp["Sample absolute length"]).strip().lower()

    if length_method not in ["uniform", "triangular", "power law", "kde", "cdf"]:
        raise ValueError(
            "Sample absolute length must be one of: "
            "'Uniform', 'Triangular', 'Power law', 'KDE', or 'CDF'."
        )

    absolute_width_method = str(dict_ppp["Sample absolute width"]).strip().lower()
    width_length_method   = str(dict_ppp["Sample width/length ratio"]).strip().lower()

    has_absolute_width = absolute_width_method in [
        "uniform",
        "triangular",
        "triangular fibers/fibrils",
        "triangular fibres/fibrils",
    ]

    has_width_length_ratio = width_length_method == "triangular"

    if absolute_width_method not in [
        "no",
        "uniform",
        "triangular",
        "triangular fibers/fibrils",
        "triangular fibres/fibrils",
    ]:
        raise ValueError(
            "Sample absolute width must be one of: "
            "'No', 'Uniform', 'Triangular', or 'Triangular fibers/fibrils'."
        )

    if width_length_method not in ["no", "triangular"]:
        raise ValueError(
            "Sample width/length ratio must be either 'No' or 'Triangular'."
        )

    if sum([has_absolute_width, has_width_length_ratio]) != 1:
        raise ValueError(
            "Specify exactly one width method: absolute width OR width/length ratio."
        )

    absolute_height_method = str(dict_ppp["Sample absolute height"]).strip().lower()
    height_length_method   = str(dict_ppp["Sample height/length ratio"]).strip().lower()
    height_width_method    = str(dict_ppp["Sample height/width ratio"]).strip().lower()

    has_absolute_height     = absolute_height_method == "triangular"
    has_height_length_ratio = height_length_method == "triangular"
    has_height_width_ratio  = height_width_method == "constant"

    if absolute_height_method not in ["no", "triangular"]:
        raise ValueError(
            "Sample absolute height must be either 'No' or 'Triangular'."
        )

    if height_length_method not in ["no", "triangular"]:
        raise ValueError(
            "Sample height/length ratio must be either 'No' or 'Triangular'."
        )

    if height_width_method not in ["no", "constant"]:
        raise ValueError(
            "Sample height/width ratio must be either 'No' or 'Constant'."
        )

    if sum([has_absolute_height, has_height_length_ratio, has_height_width_ratio]) != 1:
        raise ValueError(
            "Specify exactly one height method: absolute height, "
            "height/length ratio, OR height/width ratio."
        )

    wall_method = str(dict_ppp["Sample absolute wall thickness"]).strip().lower()

    if wall_method not in ["no", "triangular"]:
        raise ValueError(
            "Sample absolute wall thickness must be either 'No' or 'Triangular'."
        )


def validate_all_ppp_inputs(df_ppp_per_polymer):
    """
    Validate all source-polymer PPP rows before particle generation starts.
    """

    for dict_ppp in df_ppp_per_polymer.to_dict(orient="records"):
        validate_ppp_input(dict_ppp)


###############################################################################
# Length sampling
###############################################################################

def sample_length_truncated_uniform(dict_ppp):
    """
    Sample particle length from a uniform distribution.

    The distribution is truncated to the lower and upper length limits specified
    in the PPP input file.
    """

    minimum = dict_ppp["Absolute length: uniform distribution minimum (µm)"]
    maximum = dict_ppp["Absolute length: uniform distribution maximum (µm)"]

    lower_limit = dict_ppp["Absolute length lower limit (µm)"]
    upper_limit = dict_ppp["Absolute length upper limit (µm)"]

    truncated_minimum = max(minimum, lower_limit)
    truncated_maximum = min(maximum, upper_limit)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated uniform length distribution has no valid sampling range."
        )

    return np.random.uniform(truncated_minimum, truncated_maximum)


def sample_length_truncated_triangular(dict_ppp):
    """
    Sample particle length from a triangular distribution.

    The distribution is truncated to the lower and upper length limits specified
    in the PPP input file.
    """

    minimum = dict_ppp["Absolute length: triangular distribution minimum (µm)"]
    peak    = dict_ppp["Absolute length: triangular distribution peak (µm)"]
    maximum = dict_ppp["Absolute length: triangular distribution maximum (µm)"]

    lower_limit = dict_ppp["Absolute length lower limit (µm)"]
    upper_limit = dict_ppp["Absolute length upper limit (µm)"]

    truncated_minimum = max(minimum, lower_limit)
    truncated_maximum = min(maximum, upper_limit)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated triangular length distribution has no valid sampling range."
        )

    c = (peak - minimum) / (maximum - minimum)

    distribution = triang(
        c     = c,
        loc   = minimum,
        scale = maximum - minimum,
    )

    F_min = distribution.cdf(truncated_minimum)
    F_max = distribution.cdf(truncated_maximum)

    u = np.random.uniform(F_min, F_max)

    return distribution.ppf(u)


def sample_length_power_law(dict_ppp):
    """
    Sample particle length from a power-law PDF stored in a pickle file.

    The PDF is truncated to the lower and upper length limits specified in the
    PPP input file before inverse-CDF sampling is applied.
    """

    filename = dict_ppp["Absolute length: name power law pickle file (µm)"] + ".pkl"

    with open(filename, "rb") as file:
        loaded_power_law = pickle.load(file)

    x_vals   = loaded_power_law["x_evaluate_points"]
    pdf_vals = loaded_power_law["pdf"]

    lower_limit = dict_ppp["Absolute length lower limit (µm)"]
    upper_limit = dict_ppp["Absolute length upper limit (µm)"]

    valid_mask = (x_vals >= lower_limit) & (x_vals <= upper_limit)

    x_truncated   = x_vals[valid_mask]
    pdf_truncated = pdf_vals[valid_mask]

    if len(x_truncated) < 2:
        raise ValueError(
            "Truncated power-law length distribution has too few points."
        )

    area = np.trapz(pdf_truncated, x_truncated)

    if area <= 0:
        raise ValueError(
            "Truncated power-law length distribution has zero probability mass."
        )

    pdf_truncated = pdf_truncated / area

    dx = np.diff(x_truncated)

    cdf = np.cumsum(
        np.append(
            0,
            (pdf_truncated[:-1] + pdf_truncated[1:]) / 2 * dx,
        )
    )

    cdf = cdf / cdf[-1]

    u = np.random.uniform()

    return np.interp(u, cdf, x_truncated)


def sample_length_kde(dict_ppp):
    """
    Sample particle length from a KDE stored in a pickle file.

    The KDE is truncated to the lower and upper length limits specified in the
    PPP input file before inverse-CDF sampling is applied.
    """

    filename = dict_ppp["Absolute length: name KDE pickle file (µm)"] + ".pkl"

    with open(filename, "rb") as file:
        loaded_kde = pickle.load(file)

    x_vals      = loaded_kde["x_evaluate_points"]
    kde_density = loaded_kde["kde"]

    lower_limit = dict_ppp["Absolute length lower limit (µm)"]
    upper_limit = dict_ppp["Absolute length upper limit (µm)"]

    valid_mask = (x_vals >= lower_limit) & (x_vals <= upper_limit)

    x_truncated   = x_vals[valid_mask]
    kde_truncated = kde_density[valid_mask]

    if len(x_truncated) < 2:
        raise ValueError(
            "Truncated KDE length distribution has too few points."
        )

    area = np.trapz(kde_truncated, x_truncated)

    if area <= 0:
        raise ValueError(
            "Truncated KDE length distribution has zero probability mass."
        )

    kde_truncated = kde_truncated / area

    dx = np.diff(x_truncated)

    cdf = np.cumsum(
        np.append(
            0,
            (kde_truncated[:-1] + kde_truncated[1:]) / 2 * dx,
        )
    )

    cdf = cdf / cdf[-1]

    u = np.random.uniform()

    return np.interp(u, cdf, x_truncated)


def sample_length_cdf(dict_ppp):
    """
    Sample particle length from a CDF stored in a pickle file.

    Sampling is restricted to the lower and upper length limits specified in
    the PPP input file.
    """

    filename = dict_ppp["Absolute length: name CDF pickle file (µm)"] + ".pkl"

    with open(filename, "rb") as file:
        loaded_cdf = pickle.load(file)

    particle_sizes = loaded_cdf["particle_sizes"]
    cdf            = loaded_cdf["cdf"]

    lower_limit = dict_ppp["Absolute length lower limit (µm)"]
    upper_limit = dict_ppp["Absolute length upper limit (µm)"]

    F_min = np.interp(lower_limit, particle_sizes, cdf)
    F_max = np.interp(upper_limit, particle_sizes, cdf)

    if F_min >= F_max:
        raise ValueError(
            "Truncated CDF length distribution has no probability mass."
        )

    u = np.random.uniform(F_min, F_max)

    return np.interp(u, cdf, particle_sizes)


def sample_length(dict_ppp):
    """
    Sample particle length using the method specified in the PPP input file.
    """

    method = str(dict_ppp["Sample absolute length"]).strip().lower()

    if method == "uniform":
        return sample_length_truncated_uniform(dict_ppp)

    if method == "triangular":
        return sample_length_truncated_triangular(dict_ppp)

    if method == "power law":
        return sample_length_power_law(dict_ppp)

    if method == "kde":
        return sample_length_kde(dict_ppp)

    if method == "cdf":
        return sample_length_cdf(dict_ppp)

    raise ValueError(f"Unknown length sampling method: {method}")


###############################################################################
# Width sampling
###############################################################################

def sample_width_truncated_uniform(dict_ppp, length):
    """
    Sample particle width from a uniform distribution.

    The distribution is truncated at the sampled particle length so that
    width is not larger than length.
    """

    minimum = dict_ppp["Absolute width: uniform distribution minimum (µm)"]
    maximum = dict_ppp["Absolute width: uniform distribution maximum (µm)"]

    truncated_minimum = minimum
    truncated_maximum = min(maximum, length)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated uniform width distribution has no valid sampling range."
        )

    return np.random.uniform(truncated_minimum, truncated_maximum)


def sample_width_truncated_triangular(dict_ppp, length):
    """
    Sample particle width from a triangular distribution.

    The distribution is truncated at the sampled particle length so that
    width is not larger than length.
    """

    minimum = dict_ppp["Absolute width: triangular distribution minimum (µm)"]
    peak    = dict_ppp["Absolute width: triangular distribution peak (µm)"]
    maximum = dict_ppp["Absolute width: triangular distribution maximum (µm)"]

    truncated_minimum = minimum
    truncated_maximum = min(maximum, length)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated triangular width distribution has no valid sampling range."
        )

    c = (peak - minimum) / (maximum - minimum)

    distribution = triang(
        c     = c,
        loc   = minimum,
        scale = maximum - minimum,
    )

    F_min = distribution.cdf(truncated_minimum)
    F_max = distribution.cdf(truncated_maximum)

    if F_min >= F_max:
        raise ValueError(
            "Truncated triangular width distribution has no probability mass."
        )

    u = np.random.uniform(F_min, F_max)

    return distribution.ppf(u)


def sample_width_truncated_triangular_fiber_fibril(dict_ppp, length):
    """
    Sample particle width from fiber-specific or fibril-specific triangular
    distributions.

    Fibril-width parameters are used when length <= 100 µm. Fiber-width
    parameters are used when length > 100 µm. The selected distribution is
    truncated at the sampled particle length.
    """

    if length <= 100:
        minimum = dict_ppp[
            "Absolute width: triangular distribution for fibrils minimum (µm)"
        ]
        peak = dict_ppp[
            "Absolute width: triangular distribution for fibrils peak (µm)"
        ]
        maximum = dict_ppp[
            "Absolute width: triangular distribution for fibrils maximum (µm)"
        ]

    else:
        minimum = dict_ppp[
            "Absolute width: triangular distribution for fibers minimum (µm)"
        ]
        peak = dict_ppp[
            "Absolute width: triangular distribution for fibers peak (µm)"
        ]
        maximum = dict_ppp[
            "Absolute width: triangular distribution for fibers maximum (µm)"
        ]

    truncated_minimum = minimum
    truncated_maximum = min(maximum, length)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated triangular fiber/fibril width distribution has no valid "
            "sampling range."
        )

    c = (peak - minimum) / (maximum - minimum)

    distribution = triang(
        c     = c,
        loc   = minimum,
        scale = maximum - minimum,
    )

    F_min = distribution.cdf(truncated_minimum)
    F_max = distribution.cdf(truncated_maximum)

    if F_min >= F_max:
        raise ValueError(
            "Truncated triangular fiber/fibril width distribution has no "
            "probability mass."
        )

    u = np.random.uniform(F_min, F_max)

    return distribution.ppf(u)


def sample_width_length_ratio_triangular(dict_ppp):
    """
    Sample a width/length ratio from a triangular distribution.
    """

    minimum = dict_ppp["Width/length ratio: triangular distribution minimum (-)"]
    peak    = dict_ppp["Width/length ratio: triangular distribution peak (-)"]
    maximum = dict_ppp["Width/length ratio: triangular distribution maximum (-)"]

    return np.random.triangular(
        left  = minimum,
        mode  = peak,
        right = maximum,
    )


def sample_width(dict_ppp, length):
    """
    Sample or calculate particle width using the method specified in the PPP
    input file.

    Absolute-width distributions are truncated at the sampled length. If a
    width/length ratio is used, width is calculated from the sampled ratio and
    sampled length.
    """

    absolute_width_method = str(
        dict_ppp["Sample absolute width"]
    ).strip().lower()

    width_length_method = str(
        dict_ppp["Sample width/length ratio"]
    ).strip().lower()

    if absolute_width_method == "uniform":
        return sample_width_truncated_uniform(dict_ppp, length)

    if absolute_width_method == "triangular":
        return sample_width_truncated_triangular(dict_ppp, length)

    if absolute_width_method in [
        "triangular fibers/fibrils",
        "triangular fibres/fibrils",
    ]:
        return sample_width_truncated_triangular_fiber_fibril(dict_ppp, length)

    if width_length_method == "triangular":
        width_length_ratio = sample_width_length_ratio_triangular(dict_ppp)
        return width_length_ratio * length

    raise ValueError(
        "No valid width sampling method specified. Use absolute width sampling "
        "or a triangular width/length ratio."
    )


###############################################################################
# Height sampling
###############################################################################

def sample_height_truncated_triangular(dict_ppp, width):
    """
    Sample particle height from a triangular distribution.

    The distribution is truncated at the sampled particle width so that height
    is not larger than width.
    """

    minimum = dict_ppp["Absolute height: triangular distribution minimum (µm)"]
    peak    = dict_ppp["Absolute height: triangular distribution peak (µm)"]
    maximum = dict_ppp["Absolute height: triangular distribution maximum (µm)"]

    truncated_minimum = minimum
    truncated_maximum = min(maximum, width)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated triangular height distribution has no valid sampling range."
        )

    c = (peak - minimum) / (maximum - minimum)

    distribution = triang(
        c     = c,
        loc   = minimum,
        scale = maximum - minimum,
    )

    F_min = distribution.cdf(truncated_minimum)
    F_max = distribution.cdf(truncated_maximum)

    if F_min >= F_max:
        raise ValueError(
            "Truncated triangular height distribution has no probability mass."
        )

    u = np.random.uniform(F_min, F_max)

    return distribution.ppf(u)


def sample_height_length_ratio_truncated_triangular(dict_ppp, upper_limit):
    """
    Sample a height/length ratio from a triangular distribution truncated at
    an upper limit.

    This ensures that height <= width when upper_limit = width / length.
    """

    minimum = dict_ppp["Height/length ratio: triangular distribution minimum (-)"]
    peak = dict_ppp["Height/length ratio: triangular distribution peak (-)"]
    maximum = dict_ppp["Height/length ratio: triangular distribution maximum (-)"]

    truncated_minimum = minimum
    truncated_maximum = min(maximum, upper_limit)

    if truncated_minimum > truncated_maximum:
        raise ValueError(
            "Truncated height/length ratio distribution has no valid "
            "sampling range."
        )

    c = (peak - minimum) / (maximum - minimum)

    distribution = triang(
        c=c,
        loc=minimum,
        scale=maximum - minimum,
    )

    F_min = distribution.cdf(truncated_minimum)
    F_max = distribution.cdf(truncated_maximum)

    if F_min >= F_max:
        raise ValueError(
            "Truncated height/length ratio distribution has no probability mass."
        )

    u = np.random.uniform(F_min, F_max)

    return distribution.ppf(u)


def sample_height(dict_ppp, length, width):
    """
    Sample or calculate particle height using the method specified in the PPP
    input file.

    Height can be sampled as an absolute value, calculated from a truncated
    height/length ratio, or calculated from a constant height/width ratio.
    """

    absolute_height_method = str(
        dict_ppp["Sample absolute height"]
    ).strip().lower()

    height_length_method = str(
        dict_ppp["Sample height/length ratio"]
    ).strip().lower()

    height_width_method = str(
        dict_ppp["Sample height/width ratio"]
    ).strip().lower()

    if absolute_height_method == "triangular":

        height = sample_height_truncated_triangular(
            dict_ppp=dict_ppp,
            width=width,
        )

    elif height_length_method == "triangular":

        upper_limit = width / length

        height_length_ratio = sample_height_length_ratio_truncated_triangular(
            dict_ppp=dict_ppp,
            upper_limit=upper_limit,
        )

        height = height_length_ratio * length

    elif height_width_method == "constant":

        height_width_ratio = dict_ppp["Height/width ratio: constant"]

        height = height_width_ratio * width

    else:

        raise ValueError(
            "No valid height sampling method specified."
        )

    return height


###############################################################################
# Wall-thickness sampling
###############################################################################

def sample_wall_thickness_triangular(dict_ppp):
    """
    Sample wall thickness from a triangular distribution.
    """

    minimum = dict_ppp[
        "Absolute wall thickness: triangular distribution minimum (µm)"
    ]
    peak = dict_ppp[
        "Absolute wall thickness: triangular distribution peak (µm)"
    ]
    maximum = dict_ppp[
        "Absolute wall thickness: triangular distribution maximum (µm)"
    ]

    return np.random.triangular(
        left  = minimum,
        mode  = peak,
        right = maximum,
    )


def sample_wall_thickness(dict_ppp):
    """
    Sample wall thickness using the method specified in the PPP input file.

    Returns None when wall-thickness sampling is not required.
    """

    thickness_method = str(
        dict_ppp["Sample absolute wall thickness"]
    ).strip().lower()

    if thickness_method == "no":
        return None

    if thickness_method == "triangular":
        return sample_wall_thickness_triangular(dict_ppp)

    raise ValueError(
        f"Unknown wall-thickness sampling method: {thickness_method}"
    )


###############################################################################
# Volume calculation
###############################################################################

def volume_solid_rectangle(length, width, height):
    """
    Calculate the volume of a solid rectangular particle in µm³.
    """

    return length * width * height


def volume_solid_cylinder(length, diameter):
    """
    Calculate the volume of a solid cylindrical particle in µm³.
    """

    radius = diameter / 2

    return math.pi * radius**2 * length


def volume_solid_ellipsoid(length, width, height):
    """
    Calculate the volume of a solid ellipsoidal particle in µm³.
    """

    a = length / 2
    b = width / 2
    c = height / 2

    return (4 / 3) * math.pi * a * b * c


def volume_hollow_rectangle(length, width, height, wall_thickness):
    """
    Calculate the volume of a hollow rectangular particle in µm³.
    """

    length_inner = length - 2 * wall_thickness
    width_inner  = width - 2 * wall_thickness
    height_inner = height - 2 * wall_thickness

    outer_volume = length * width * height
    inner_volume = length_inner * width_inner * height_inner

    return outer_volume - inner_volume


def volume_hollow_cylinder(length, diameter, wall_thickness):
    """
    Calculate the volume of a hollow cylindrical particle in µm³.
    """

    radius       = diameter / 2
    radius_inner = radius - wall_thickness

    return math.pi * length * (radius**2 - radius_inner**2)


def volume_hollow_bead(length, width, height, wall_thickness):
    """
    Calculate the volume of a hollow bead particle in µm³.
    """

    a_outer = length / 2
    b_outer = width / 2
    c_outer = height / 2

    a_inner = a_outer - wall_thickness
    b_inner = b_outer - wall_thickness
    c_inner = c_outer - wall_thickness

    outer_volume = (4 / 3) * math.pi * a_outer * b_outer * c_outer
    inner_volume = (4 / 3) * math.pi * a_inner * b_inner * c_inner

    return outer_volume - inner_volume


def calculate_particle_volume(
    particle_shape,
    length,
    width,
    height,
    wall_thickness,
):
    """
    Calculate particle volume from shape and dimensions.

    Input dimensions are assumed to be in µm. The returned volume is in cm³.
    """

    if particle_shape == "Solid rectangle":
        volume_um3 = volume_solid_rectangle(length, width, height)

    elif particle_shape == "Double rectangle":
        volume_um3 = 2 * volume_solid_rectangle(length, width, height)

    elif particle_shape == "Solid cylinder":
        volume_um3 = volume_solid_cylinder(length, width)

    elif particle_shape == "Solid ellipsoid":
        volume_um3 = volume_solid_ellipsoid(length, width, height)

    elif particle_shape == "Solid bead":
        volume_um3 = volume_solid_ellipsoid(length, width, height)

    elif particle_shape == "Hollow rectangle":
        volume_um3 = volume_hollow_rectangle(
            length,
            width,
            height,
            wall_thickness,
        )

    elif particle_shape == "Hollow cylinder":
        volume_um3 = volume_hollow_cylinder(
            length,
            width,
            wall_thickness,
        )

    elif particle_shape == "Hollow bead":
        volume_um3 = volume_hollow_bead(
            length,
            width,
            height,
            wall_thickness,
        )

    else:
        raise ValueError(f"Unknown particle shape: {particle_shape}")

    volume_cm3 = volume_um3 * 1e-12

    return volume_cm3


###############################################################################
# Density and mass calculation
###############################################################################

def sample_polymer_density(df_polymer_densities, polymer):
    """
    Sample polymer density from its triangular density distribution.

    The returned density is in g/cm³.
    """

    return np.random.triangular(
        left  = df_polymer_densities.loc[polymer, "Density minimum (grams/cm3)"],
        mode  = df_polymer_densities.loc[polymer, "Density peak (grams/cm3)"],
        right = df_polymer_densities.loc[polymer, "Density maximum (grams/cm3)"],
    )


###############################################################################
# Particle allocation and generation
###############################################################################

def allocate_particles_to_polymers(df_ppp_source, n_particles_total):
    """
    Allocate particles across polymer-specific PPP rows for one source.

    The allocation is based on polymer mass fractions and corrected so that
    the final total equals n_particles_total exactly.
    """

    fractions      = df_ppp_source["Polymer mass fraction within plastic"].astype(float)

    raw_counts     = fractions * n_particles_total
    integer_counts = np.floor(raw_counts).astype(int)

    n_missing      = n_particles_total - integer_counts.sum()

    remainders     = raw_counts - integer_counts
    indices_to_add = remainders.sort_values(ascending=False).index[:n_missing]

    integer_counts.loc[indices_to_add] += 1

    return integer_counts


def generate_single_particle(dict_ppp, df_polymer_densities):
    """
    Generate one in silico plastic particle.

    The function samples dimensions, wall thickness where relevant, volume,
    polymer density, and mass for one source-polymer PPP row.
    """

    particle_shape = dict_ppp["Particle shape"]
    polymer_type   = dict_ppp["Plastic polymer type"]

    length         = sample_length(dict_ppp)
    width          = sample_width(dict_ppp, length)
    height         = sample_height(dict_ppp, length, width)
    wall_thickness = sample_wall_thickness(dict_ppp)

    volume_cm3 = calculate_particle_volume(
        particle_shape = particle_shape,
        length         = length,
        width          = width,
        height         = height,
        wall_thickness = wall_thickness,
    )

    density_g_cm3 = sample_polymer_density(
        df_polymer_densities = df_polymer_densities,
        polymer              = polymer_type,
    )

    mass_g = volume_cm3 * density_g_cm3

    dict_particle = {
        "Compartment full name": dict_ppp["Compartment full name"],
        "Compartment code name": dict_ppp["Compartment code name"],
        "Particle shape":        particle_shape,
        "Plastic polymer type":  polymer_type,
        "Length_µm":             length,
        "Width_µm":              width,
        "Height_µm":             height,
        "Wall_thickness_µm":     wall_thickness,
        "Volume_cm3":            volume_cm3,
        "Density_g_cm3":         density_g_cm3,
        "Mass_g":                mass_g,
    }

    return dict_particle


def generate_particles_for_source(
    df_ppp_per_polymer,
    df_polymer_densities,
    source_code_name,
    n_particles_total,
):
    """
    Generate in silico particles for one source.

    The requested number of particles is distributed across polymer-specific
    rows according to the polymer mass fractions for that source.
    """

    df_ppp_source = df_ppp_per_polymer[
        df_ppp_per_polymer["Compartment code name"] == source_code_name
    ].copy()

    if df_ppp_source.empty:
        raise ValueError(f"No PPP rows found for source: {source_code_name}")

    particle_counts = allocate_particles_to_polymers(
        df_ppp_source     = df_ppp_source,
        n_particles_total = n_particles_total,
    )

    list_generated_particles = []

    for row_index, dict_ppp in df_ppp_source.to_dict(orient="index").items():

        n_particles_polymer = particle_counts.loc[row_index]

        for _ in range(n_particles_polymer):

            dict_particle = generate_single_particle(
                dict_ppp             = dict_ppp,
                df_polymer_densities = df_polymer_densities,
            )

            list_generated_particles.append(dict_particle)

    df_generated_particles = pd.DataFrame(list_generated_particles)

    return df_generated_particles


###############################################################################
# SQLite output
###############################################################################

def save_particles_to_sqlite(
    df_generated_particles,
    path_particles_sqlite,
    table_name_particles,
    if_exists,
):
    """
    Save generated particles to an SQLite table.

    The if_exists argument controls whether the table is replaced or appended.
    """

    with sqlite3.connect(path_particles_sqlite) as connection:

        df_generated_particles.to_sql(
            name      = table_name_particles,
            con       = connection,
            if_exists = if_exists,
            index     = False,
        )


###############################################################################
# Wrapper function
###############################################################################

def create_in_silico_particle_database(
    path_ppp_excel               = "Particle_properties_of_the_sources.xlsx",
    path_polymer_densities_excel = "Plastic_polymer_density_distributions.xlsx",
    path_particles_sqlite        = "In_silico_plastic_particles_all_sources.sqlite",
    table_name_particles         = "In_silico_plastic_particles_all_sources",
    n_particles_per_source       = 10,
):
    """
    Run the complete in silico particle-generation workflow.

    The function reads the PPP and polymer-density input files, validates the
    PPP settings, generates particles for all sources, and writes the complete
    particle library to SQLite. Any existing SQLite database at the same path is
    removed before generation so the output is fully overwritten.
    """

    if os.path.exists(path_particles_sqlite):
        os.remove(path_particles_sqlite)

    df_ppp_original      = pd.read_excel(path_ppp_excel)
    df_polymer_densities = pd.read_excel(path_polymer_densities_excel)

    df_ppp_original.columns = df_ppp_original.columns.str.strip()

    df_ppp_per_polymer = prepare_ppp_per_polymer(
        df_ppp_original=df_ppp_original,
    )

    df_polymer_densities = prepare_polymer_density_table(
        df_polymer_densities=df_polymer_densities,
    )

    validate_all_ppp_inputs(
        df_ppp_per_polymer=df_ppp_per_polymer,
    )

    list_source_code_names = df_ppp_original["Compartment code name"].unique()

    for i, source_code_name in enumerate(list_source_code_names):

        print(f"Generating particles for source: {source_code_name}")

        df_generated_particles_source = generate_particles_for_source(
            df_ppp_per_polymer   = df_ppp_per_polymer,
            df_polymer_densities = df_polymer_densities,
            source_code_name     = source_code_name,
            n_particles_total    = n_particles_per_source,
        )

        if_exists = "replace" if i == 0 else "append"

        save_particles_to_sqlite(
            df_generated_particles = df_generated_particles_source,
            path_particles_sqlite  = path_particles_sqlite,
            table_name_particles   = table_name_particles,
            if_exists              = if_exists,
        )

        print(
            f"Saved {len(df_generated_particles_source)} particles "
            f"for source: {source_code_name}"
        )

    print(" ")
    print("**************************************************************")
    print("Finished generating and saving all in silico particles.")

    return path_particles_sqlite

