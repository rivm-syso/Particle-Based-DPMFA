# Create particle size distributions

# Size dependent partitioning transfer coefficients are computed from particle
# size distrbutions. This code creates these particle size distributions from 
# availabe data from literature.

# Sources
#  1. size distrbution for particles released during paint weathering
#  2. size distrbution for particles released during paint removal
#  3. size distrbution for particles released during textile washing
#  4. size distrbution for particles released during textile drying
#  5. size distrbution for particles released from tyres

# For textile wear we did not use a size-dependent transfer coefficient, because
# the size distrbution for particles released during textile wear that we found
# in Dris et al. (2017) only applies to the airborne fibers. There is no data
# available in existing literature on the full size distribution of all fibers
# released from textiles due to wear. We do use the size distirbution of air-
# borne fibers from Dris et al. (2017) to run Module 3, which requires a size
# distribution of each source. Therefore, at the end of this code we fit a
# distribution trhough the Dris data, but with the critical remark that this is
# technically an insufficiently representable fiber length distirbution for 
# textile wear.

#%%
import pandas as pd
import numpy as np
import os
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use('Agg')  # Use a non-interactive backend
import matplotlib.pyplot as plt
import pickle
from scipy.stats import gaussian_kde

import Config_set_output_base_directory

#%%
# Fetch the path to the base directory for output storage
output_base_dir = Config_set_output_base_directory.output_base_dir

#%%
# Create an output folder for the plots that we are about to generate
figures_save_folder_name = "Figures_of_some_size_pdfs"
figures_save_folder_path = os.path.join(output_base_dir, figures_save_folder_name)

os.makedirs(figures_save_folder_path, exist_ok=True)
print(f"Created plots folder: {figures_save_folder_path}")

#%%
# Functions

# Combine two KDEs with provided weights
def weighted_kde(x, kde1, kde2, weight1, weight2):
    return weight1 * kde1(x) + weight2 * kde2(x)

# Truncate a KDE
def truncated_kde(kde_values, x_points, lower_bound, upper_bound):
    return np.where((x_points >= lower_bound) & (x_points <= upper_bound), kde_values, 0)

# Find the KDE values at a specific x
def check_kde_values_at_x(x, original_kde, truncated_kde, x_evaluate_points):
    tolerance = 1e-4  # Set a tolerance level for floating-point comparison

    # Check if original_kde is a callable (i.e., a KDE object)
    if callable(original_kde):
        kde_value_at_x = original_kde(np.array([x]))[0]  # Evaluate the original KDE at x
    else:
        # Assume original_kde is an array and use tolerance for comparison
        index = np.where(np.abs(x_evaluate_points - x) < tolerance)[0]
        kde_value_at_x = original_kde[index[0]] if index.size > 0 else 0

    # Check if truncated_kde is an array
    if isinstance(truncated_kde, np.ndarray):
        index = np.where(np.abs(x_evaluate_points - x) < tolerance)[0]
        truncated_value_at_x = truncated_kde[index[0]] if index.size > 0 else 0
    else:
        # Assume truncated_kde is a callable (for consistency)
        truncated_value_at_x = truncated_kde(np.array([x]))[0]

    # Print the results
    print(f"KDE value at {x} µm (original): {kde_value_at_x}")
    print(f"KDE value at {x} µm (truncated): {truncated_value_at_x}")

# Save a (truncated) KDE
def save_truncated_kde(truncated_kde_values, file_name, lower_bound, upper_bound, x_evaluate_points):
    with open(file_name, 'wb') as f:
        pickle.dump({
            'kde': truncated_kde_values,
            'x_lower_bound': lower_bound,
            'x_upper_bound': upper_bound,
            'x_evaluate_points': x_evaluate_points
        }, f)

# Sample from a (truncated) KDE
def sample_from_truncated_kde(kde, n_samples, lower_bound, upper_bound):
    samples = []
    while len(samples) < n_samples:
        # Sample from the KDE over the whole range
        sample = kde(np.random.uniform(lower_bound, upper_bound, n_samples))
        # Only keep values within the range
        valid_samples = sample[(sample >= lower_bound) & (sample <= upper_bound)]
        samples.extend(valid_samples)
    return np.array(samples[:n_samples])

#%%
# Information about the bandwidth in KDEs

# Bandwidth in Kernel Density Estimation (KDE)

# The bandwidth in Kernel Density Estimation (KDE) is a smoothing parameter that controls the width of the 
# "kernel" function used to estimate the density around each data point. Essentially, the bandwidth determines 
# how much neighboring data points influence the estimated density at any given point.

# Small Bandwidth: A smaller bandwidth makes the KDE very sensitive to individual data points, resulting in a 
# density estimate with many peaks and valleys, which can capture finer details in the data. However, this can 
# lead to "overfitting," where the KDE reflects noise rather than the true underlying distribution.

# Large Bandwidth: A larger bandwidth, on the other hand, smooths out the density estimate more, reducing the 
# impact of individual points and capturing only broader trends. This can help generalize the shape of the 
# distribution but might oversimplify it, hiding smaller features in the data.

# The choice of bandwidth is crucial because it affects the balance between capturing the true distribution 
# (avoiding underfitting) and ignoring random noise (avoiding overfitting).

# In practice, there are a few standard methods for selecting the bandwidth, like Scott’s Rule or Silverman’s 
# Rule of Thumb, but it often requires fine-tuning based on the data’s specifics to get a KDE that best reflects 
# the underlying distribution.

# Scott's Rule and Silverman's Rule of Thumb are both commonly used methods for automatically selecting
# the bandwidth in KDE, but they differ slightly in how they adjust the bandwidth based on the dataset.
# In general, Scott’s Rule is often more smoothing, while Silverman’s Rule of Thumb is more adaptive to data 
# distribution, particularly for non-normal data or datasets with outliers.

# In scipy.stats.gaussian_kde, if you don’t specify a bandwidth, it defaults to a bandwidth calculated using 
# Scott’s Rule. 

# Examples of how to use scipy.stats.gaussian_kde  with different bandwidth:
    # gaussian_kde(my_data, bw_method = 'scott')            # it will use Scott's rule to compute the bandwidth
    # gaussian_kde(my_data, bw_method = 'silverman')        # it will use Silverman's Rule of Thumb to compute the bandwidth
    # gaussian_kde(my_data, bw_method = 0.2)                # it will use 0.2 as bandwidth

my_bw_method = 'scott'

#%%
# LOAD INPUT FROM THE EXCEL FILE

# Specify the path to the Excel file
file_path = "./Raw_data_particle_sizes.xlsx"
    
# Put the KDE truncation limits in a DataFrame
df_truncation_limits = pd.read_excel(file_path, sheet_name = 'Truncation limits')
# The truncation limits are the minimum and the maximum particle length (in micrometer) that particles from that MP
# source can have. We set these limits so that no unrealistically small or large particles can be generated later on
# when you sample particle lenghts KDE. 

# Put the cutoff ranges in a DataFrame
Cutoff_range_table = pd.read_excel(file_path, sheet_name='Cutoff range')       # Only used for plotting in this script


#%%  
###################################################################################################################################
# 1. Size distribution for particles released during paint weathering  

print(' ')
print('-----------------------------------------------------------------------------------------------------------')
print('Generating the size distribution for particles released during paint weathering')
print('-----------------------------------------------------------------------------------------------------------')

# Raw data from:
    # Simon, M., Vianello, A., Shashoua, Y., & Vollertsen, J. (2021). Accelerated weathering affects the chemical 
    # and physical properties of marine antifouling paint microplastics and their identification by ATR-FTIR 
    # spectroscopy. Chemosphere, 274, 129749.

# Read data from the Excel file
dfs_paint_w = pd.read_excel(file_path, sheet_name=['Paint weathering'])

# Create DataFrame
df_paint_w = dfs_paint_w['Paint weathering']

# Extract bin start, bin end, and frequencies
bin_start_paint_w   = df_paint_w['Bin start (L in micrometer)'].values
bin_end_paint_w     = df_paint_w['Bin end (L in micrometer)'].values
frequencies_paint_w = df_paint_w['Number of particles'].values

# Calculate bin width
bin_widths_paint_w = bin_end_paint_w - bin_start_paint_w

# Reconstruct raw data from histogram
data_paint_w = []
for start, width, freq in zip(bin_start_paint_w, bin_widths_paint_w, frequencies_paint_w):
    data_paint_w.extend([start + width / 2] * freq)                                    # Use the midpoint of each bin

# Convert to numpy array
data_paint_w = np.array(data_paint_w)

# Create the KDE object
kde_paint_w = gaussian_kde(data_paint_w, bw_method = my_bw_method)

# Generate the x values where you want to evaluate the density values of the KDE
n_evaluate_paint_w               = 100000                                              # generate n x values on which the KDE must be evaluated
x_evaluate_lower_limit_paint_w   = 0                                                   # µm
x_evaluate_upper_limit_paint_w   = 5000                                                # µm
x_evaluate_points_paint_w        = np.linspace(x_evaluate_lower_limit_paint_w, 
                                                x_evaluate_upper_limit_paint_w, 
                                                n_evaluate_paint_w)

# Evaluate the KDE values for the range of x_evaluate_points
evaluated_kde_paint_w = kde_paint_w(x_evaluate_points_paint_w)

# Extract the row corresponding to "Paint weathering" from the source specific shape rules
size_range_paint_weathering = df_truncation_limits[df_truncation_limits['MP source category'] == 'Paint weathering']

# Extract the paramters for the truncation of the particle length
x_trunc_lower_bound_paint_w = size_range_paint_weathering.iloc[0, 1]
x_trunc_upper_bound_paint_w = size_range_paint_weathering.iloc[0, 2]

# Truncate the evaluated KDE values based on the lower and upper truncation bounds
truncated_kde_paint_w = truncated_kde(evaluated_kde_paint_w,
                                      x_evaluate_points_paint_w,
                                      x_trunc_lower_bound_paint_w,
                                      x_trunc_upper_bound_paint_w)

# Compute area under the truncated KDE curve
integral_truncated = np.trapz(truncated_kde_paint_w[(x_evaluate_points_paint_w >= x_trunc_lower_bound_paint_w) & 
                                                    (x_evaluate_points_paint_w <= x_trunc_upper_bound_paint_w)],
                              x_evaluate_points_paint_w[(x_evaluate_points_paint_w >= x_trunc_lower_bound_paint_w) & 
                                                        (x_evaluate_points_paint_w <= x_trunc_upper_bound_paint_w)])
# print(" ")
# print(f"Area under the truncated KDE curve: {integral_truncated}")

# Save the truncated KDE
save_truncated_kde(truncated_kde_paint_w, 
                    'KDE_paint_weathering.pkl', 
                    x_trunc_lower_bound_paint_w, 
                    x_trunc_upper_bound_paint_w, 
                    x_evaluate_points_paint_w)

# Extract the row corresponding to "Paint weathering" from the cutoff range table
CO_paint_weathering = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Paint weathering']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_paint_w  = CO_paint_weathering.iloc[0, 1]
CO_mode_paint_w = CO_paint_weathering.iloc[0, 2]
CO_max_paint_w  = CO_paint_weathering.iloc[0, 3]
         

##################################################################
# Plot raw data & fitted distribution & cutoff range
##################################################################

fig, ax1 = plt.subplots(figsize=(12, 8), dpi=300)

ax1.grid(True)

# Plot histogram
ax1.hist(
    data_paint_w,
    bins=100,
    alpha=0.5,
    color='blue',
    density=False,
    label='Raw data'
)

# Plot cutoff range
cutoff_range_paint_w = [CO_min_paint_w, CO_max_paint_w]
ax1.axvspan(
    cutoff_range_paint_w[0],
    cutoff_range_paint_w[1],
    color='red',
    alpha=0.3,
    label='Cutoff range'
)

# Axis labels
ax1.set_ylabel('Particle count', fontsize=14)
ax1.set_xlabel('Particle length (µm)', fontsize=14)

ax1.set_xscale('log')

# Legend for histogram and cutoff ranges
ax1.legend(loc='upper left', facecolor='white', framealpha=1, fontsize=12)

# Create a second y-axis for the KDE
ax2 = ax1.twinx()

# Plot the truncated KDE
ax2.plot(
    x_evaluate_points_paint_w,
    truncated_kde_paint_w,
    color='black',
    lw=2,
    label='KDE fit'
)

# KDE y-axis label
ax2.set_ylabel('Density', fontsize=14)

# Axis limits
ax1.set_xlim([1, 5000])
ax2.set_ylim(bottom=0)

# Tick font sizes
ax1.tick_params(axis='both', which='major', labelsize=12)
ax2.tick_params(axis='both', which='major', labelsize=12)

# Title
plt.title('Paint weathering', fontsize=16)

# Legend for KDE
ax2.legend(loc='upper right', facecolor='white', framealpha=1, fontsize=12)

# Save the figure
filename = "Particle size distribution - Paint weathering.png"
save_path = os.path.join(figures_save_folder_path, filename)
fig.savefig(save_path, format='png', dpi=300, bbox_inches='tight')
plt.close(fig)


#%%
##################################################################################################################################
# 2. Size distribution for particles released during paint removal

print(' ')
print('-----------------------------------------------------------------------------------------------------------')
print('Generating the size distribution for particles released during paint removal')
print('-----------------------------------------------------------------------------------------------------------')

# Raw data from:
    # Kim, T., Eo, S., Shim, W. J., & Kim, M. (2024). Qualitative and quantitative assessment of microplastics 
    # derived from antifouling paint in effluent from ship hull hydroblasting and their emission into the marine 
    # environment. Journal of Hazardous Materials, 477.

####################################################################################################### 
# Assume an uniform size distribution
#######################################################################################################

# Assume an uniform size distribution between 1 and 20 micrometer

# Extract the row corresponding to "Paint removal" from the source specific shape rules
size_range_paint_removal = df_truncation_limits[df_truncation_limits['MP source category'] == 'Paint removal']

# Extract the paramters for the truncation of the particle length
x_trunc_lower_bound_paint_r = size_range_paint_removal.iloc[0, 1]
x_trunc_upper_bound_paint_r = size_range_paint_removal.iloc[0, 2]

paint_removal_x_evaluate_points = np.linspace(x_trunc_lower_bound_paint_r, x_trunc_upper_bound_paint_r, 10000)
paint_removal_uniform_density   = np.full_like(paint_removal_x_evaluate_points, 
                                               1 / (x_trunc_upper_bound_paint_r - x_trunc_lower_bound_paint_r))

# Extract the row corresponding to "Paint removal" from the cutoff range table
CO_paint_removal = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Paint removal']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_paint_r  = CO_paint_removal.iloc[0, 1]
CO_mode_paint_r = CO_paint_removal.iloc[0, 2]
CO_max_paint_r  = CO_paint_removal.iloc[0, 3]


# ########################################
# # Plot uniform distribution with cutoff
# ########################################

# Define the height of the vertical lines
vertical_line_height = 1 / (x_trunc_upper_bound_paint_r - x_trunc_lower_bound_paint_r)  # range

fig = plt.figure(figsize=(12, 8), dpi=300)

plt.grid(True)

# Plot the uniform size distribution
plt.plot(
    paint_removal_x_evaluate_points,
    paint_removal_uniform_density,
    color='black',
    lw=2,
    label='Size distribution'
)

# Add light grey shading under the uniform distribution
plt.fill_between(
    paint_removal_x_evaluate_points,
    paint_removal_uniform_density,
    color='lightgrey',
    alpha=0.5
)

# Add the black curve that is 0 outside the range [1, 20]
x_full_range = np.linspace(0, 50, 10000)  # Full x-axis range
y_outside_range = np.where(
    (x_full_range < x_trunc_lower_bound_paint_r) | (x_full_range > x_trunc_upper_bound_paint_r),
    0,
    paint_removal_uniform_density[0]
)
plt.plot(x_full_range, y_outside_range, color='black', lw=2)

# Add vertical lines at x=1 and x=20 with height equal to `vertical_line_height`
plt.vlines(x_trunc_lower_bound_paint_r, 0, vertical_line_height, color='black', lw=2)
plt.vlines(x_trunc_upper_bound_paint_r, 0, vertical_line_height, color='black', lw=2)

# Plot the cutoff range
cutoff_range_paint_r = [CO_min_paint_r, CO_max_paint_r]
plt.axvspan(
    cutoff_range_paint_r[0],
    cutoff_range_paint_r[1],
    color='red',
    alpha=0.3,
    label='Cutoff range'
)

# Axis labels
plt.xlabel('Particle length (µm)', fontsize=14)
plt.ylabel('Density', fontsize=14)

# Axis limits
plt.xlim([0, 50])  # µm
plt.ylim([0, 0.1])

# Font sizes for tick labels
plt.tick_params(axis='both', which='major', labelsize=12)

# Title
plt.title('Paint removal', fontsize=16)

# Legend
plt.legend(facecolor='white', framealpha=1, fontsize=12)

# Save the figure
filename = "Particle size distribution - Paint removal.png"
save_path = os.path.join(figures_save_folder_path, filename)
fig.savefig(save_path, format='png', dpi=300, bbox_inches='tight')
plt.close(fig)

    

#%%
###################################################################################################################################
# 3. Size distribution for particles released during textile washing

print(' ')
print('-----------------------------------------------------------------------------------------------------------')
print('Generating the size distribution for particles released during textile washing')
print('-----------------------------------------------------------------------------------------------------------')

# Raw data from:
    # Yang, T., Luo, J., & Nowack, B. (2021). Characterization of nanoplastics, fibrils, and microplastics released 
    # during washing and abrasion of polyester textiles. Environmental Science & Technology, 55(23), 15873-15881.
    
    # de Falco, F., Cocca, M., Avella, M., & Thompson, R. C. (2020). Microfiber Release to Water, Via Laundering, 
    # and to Air, via Everyday Use: A Comparison between Polyester Clothing with Differing Textile Parameters. 
    # Environmental Science and Technology, 54(6), 3288–3296

# Read data from the Excel file
df_fibril_lengths = pd.read_excel(file_path, sheet_name='Textile wash - fibrils')
df_fibre_lengths  = pd.read_excel(file_path, sheet_name='Textile wash - fibres')

# Create DataFrames
fibril_lengths = df_fibril_lengths['Particle length (micrometer)']
fibre_lengths  = df_fibre_lengths['Particle length (micrometer)']

# Create the KDE objects
kde_fibril = gaussian_kde(fibril_lengths, bw_method = my_bw_method)
kde_fibre  = gaussian_kde(fibre_lengths,  bw_method = my_bw_method)

# Define the weights (particle count based)
Weight_fibrils = 0.97                                         # 97% of the counted particles were fibrils (see Yang paper)
Weight_fibres  = 0.03                                         # 3% of the counted particles were fibres (see Yang paper)

# Generate the x values where you want to evaluate the density values of the KDE
n_evaluate_textile_wash               = 100000                                              # generate n x values on which the KDE must be evaluated
x_evaluate_lower_limit_textile_wash   = 0                                                   # µm
x_evaluate_upper_limit_textile_wash   = 5000                                                # µm
x_evaluate_points_textile_wash        = np.linspace(x_evaluate_lower_limit_textile_wash, 
                                                    x_evaluate_upper_limit_textile_wash, 
                                                    n_evaluate_textile_wash)

# Compute the weighted KDE on the x values on which the KDE must be evaluated
kde_textile_wash       = weighted_kde(x_evaluate_points_textile_wash, kde_fibril, kde_fibre, Weight_fibrils, Weight_fibres)
# NOTE: kde_textile_wash is an array of evaluated KDE values on the evaluation x values, not a callable function!

# Extract the row corresponding to "Textile washing" from the source specific shape rules
size_range_textile_wash = df_truncation_limits[df_truncation_limits['MP source category'] == 'Textile washing']

# Extract the paramters for the truncation of the particle length
x_trunc_lower_bound_textile_wash = size_range_textile_wash.iloc[0, 1]
x_trunc_upper_bound_textile_wash = size_range_textile_wash.iloc[0, 2]

# Truncate the evaluated KDE values based on the lower and upper truncation bounds
truncated_kde_textile_wash = truncated_kde(kde_textile_wash, 
                                            x_evaluate_points_textile_wash, 
                                            x_trunc_lower_bound_textile_wash, 
                                            x_trunc_upper_bound_textile_wash)

# Compute area under the KDE curve (ideally area = 1.0)
integral = np.trapz(truncated_kde_textile_wash[(x_evaluate_points_textile_wash >= x_trunc_lower_bound_textile_wash) & 
                                                (x_evaluate_points_textile_wash <= x_trunc_upper_bound_textile_wash)],
                    x_evaluate_points_textile_wash[(x_evaluate_points_textile_wash >= x_trunc_lower_bound_textile_wash) & 
                                                    (x_evaluate_points_textile_wash <= x_trunc_upper_bound_textile_wash)])
#print(" ")
#print(f"Area under the KDE curve: {integral}")

# Save the truncated KDE
save_truncated_kde(truncated_kde_textile_wash, 
                    'KDE_textile_washing.pkl', 
                    x_trunc_lower_bound_textile_wash, 
                    x_trunc_upper_bound_textile_wash, 
                    x_evaluate_points_textile_wash)

# Extract the row corresponding to "Textile washing" from the cutoff range table
CO_textile_wash = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Textile washing']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_textile_wash  = CO_textile_wash.iloc[0, 1]
CO_mode_textile_wash = CO_textile_wash.iloc[0, 2]
CO_max_textile_wash  = CO_textile_wash.iloc[0, 3]


#################################
# Plot raw data histogram & KDE
#################################

fig, ax1 = plt.subplots(figsize=(12, 8), dpi=300)

ax1.grid(True)

# Plot histograms
ax1.hist(
    fibril_lengths,
    bins=100,
    alpha=0.5,
    label='Fibril length (raw data Yang)',
    color='blue',
    density=False
)
ax1.hist(
    fibre_lengths,
    bins=100,
    alpha=0.5,
    label='Fibre length (raw data Yang & Falco)',
    color='darkblue',
    density=False
)

# Plot cutoff range
cutoff_range_textile_wash = [CO_min_textile_wash, CO_max_textile_wash]
ax1.axvspan(
    cutoff_range_textile_wash[0],
    cutoff_range_textile_wash[1],
    color='red',
    alpha=0.3,
    label='Cutoff range'
)

# Axis labels
ax1.set_ylabel('Particle count', fontsize=14)
ax1.set_xlabel('Particle length (µm)', fontsize=14)

ax1.set_xscale('log')

# Legend for histograms
ax1.legend(loc='upper left', facecolor='white', framealpha=1, fontsize=12)

# Create a secondary y-axis for the KDE
ax2 = ax1.twinx()

# Plot the truncated KDE
ax2.plot(
    x_evaluate_points_textile_wash,
    truncated_kde_textile_wash,
    color='black',
    lw=2,
    label='KDE fit'
)

# Secondary y-axis label
ax2.set_ylabel('Density', fontsize=14)

# Axis limits
ax1.set_xlim([1, 5000])
ax2.set_ylim(bottom=0)

# Tick font sizes
ax1.tick_params(axis='both', which='major', labelsize=12)
ax2.tick_params(axis='both', which='major', labelsize=12)

# Title
plt.title('Textile washing', fontsize=16)

# Legend for KDE
ax2.legend(loc='upper right', facecolor='white', framealpha=1, fontsize=12)

# Save figure
filename = "Particle size distribution - Textile washing.png"
save_path = os.path.join(figures_save_folder_path, filename)
fig.savefig(save_path, format='png', dpi=300, bbox_inches='tight')
plt.close(fig)


#%%
###################################################################################################################################
# 4. Size distribution for particles released during textile drying

print(' ')
print('-----------------------------------------------------------------------------------------------------------')
print('Generating the size distribution for particles released during textile drying')
print('-----------------------------------------------------------------------------------------------------------')

# Raw data from:
    # Cummins, A. M., Malekpour, A. K., Smith, A. J., Lonsdale, S., Dean, J. R., & Lant, N. J. (2023). Impact of 
    # vented and condenser tumble dryers on waterborne and airborne microfiber pollution. PLoS ONE, 17(5), 1.
    
# Read data from the Excel file
df_fibre_lengths_textile_dry = pd.read_excel(file_path, sheet_name='Textile drying')

# Create DataFrame
fibre_lengths_textile_dry = df_fibre_lengths_textile_dry['Particle length (micrometer)']

# Create the KDE object
kde_textile_dry = gaussian_kde(fibre_lengths_textile_dry, bw_method = my_bw_method)

# Generate the x values where you want to evaluate the density values of the KDE
n_evaluate_textile_dry               = 100000                                              # generate n x values on which the KDE must be evaluated
x_evaluate_lower_limit_textile_dry   = 0                                                   # µm
x_evaluate_upper_limit_textile_dry   = 5000                                                # µm
x_evaluate_points_textile_dry        = np.linspace(x_evaluate_lower_limit_textile_dry, 
                                                    x_evaluate_upper_limit_textile_dry, 
                                                    n_evaluate_textile_dry)

# Evaluate the KDE values for the range of x_evaluate_points_textile_dry
evaluated_kde_textile_dry = kde_textile_dry(x_evaluate_points_textile_dry)

# Extract the row corresponding to "Textile drying" from the source specific shape rules
size_range_textile_dry = df_truncation_limits[df_truncation_limits['MP source category'] == 'Textile drying - vented tumble dryer']

# Extract the paramters for the truncation of the particle length
x_trunc_lower_bound_textile_dry = size_range_textile_dry.iloc[0, 1]
x_trunc_upper_bound_textile_dry = size_range_textile_dry.iloc[0, 2]

# Truncate the evaluated KDE values based on the lower and upper truncation bounds
truncated_kde_textile_dry = truncated_kde(evaluated_kde_textile_dry,
                                            x_evaluate_points_textile_dry,
                                            x_trunc_lower_bound_textile_dry,
                                            x_trunc_upper_bound_textile_dry)

# Compute area under the truncated KDE curve
integral_truncated = np.trapz(truncated_kde_textile_dry[(x_evaluate_points_textile_dry >= x_trunc_lower_bound_textile_dry) & 
                                              (x_evaluate_points_textile_dry <= x_trunc_upper_bound_textile_dry)],
                    x_evaluate_points_textile_dry[(x_evaluate_points_textile_dry >= x_trunc_lower_bound_textile_dry) & 
                                                  (x_evaluate_points_textile_dry <= x_trunc_upper_bound_textile_dry)])
#print(" ")
#print(f"Area under the truncated KDE curve: {integral_truncated}")


# Save the truncated KDE
save_truncated_kde(truncated_kde_textile_dry, 
                    'KDE_textile_drying.pkl', 
                    x_trunc_lower_bound_textile_dry, 
                    x_trunc_upper_bound_textile_dry, 
                    x_evaluate_points_textile_dry)

# Extract the row corresponding to "Textile drying - vented tumble dryer" from the cutoff range table
CO_textile_dry_VTD = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Textile drying - vented tumble dryer']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_textile_dry_VTD  = CO_textile_dry_VTD.iloc[0, 1]
CO_mode_textile_dry_VTD = CO_textile_dry_VTD.iloc[0, 2]
CO_max_textile_dry_VTD  = CO_textile_dry_VTD.iloc[0, 3]

# Extract the row corresponding to "Textile drying - condenser heat pump tumble dryer" from the cutoff range table
CO_textile_dry_CHPTD = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Textile drying - condenser heat pump tumble dryer']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_textile_dry_CHPTD  = CO_textile_dry_CHPTD.iloc[0, 1]
CO_mode_textile_dry_CHPTD = CO_textile_dry_CHPTD.iloc[0, 2]
CO_max_textile_dry_CHPTD  = CO_textile_dry_CHPTD.iloc[0, 3]

# Extract the row corresponding to "Textile drying - condenser heat element tumble dryer" from the cutoff range table
CO_textile_dry_CHETD = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Textile drying - condenser heat element tumble dryer']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_textile_dry_CHETD  = CO_textile_dry_CHETD.iloc[0, 1]
CO_mode_textile_dry_CHETD = CO_textile_dry_CHETD.iloc[0, 2]
CO_max_textile_dry_CHETD  = CO_textile_dry_CHETD.iloc[0, 3]


#################################
# Plot raw data histogram & KDE
#################################

fig, ax1 = plt.subplots(figsize=(12, 8), dpi=300)

ax1.grid(True)

# Plot histogram
ax1.hist(
    fibre_lengths_textile_dry,
    bins=100,
    alpha=0.5,
    color='blue',
    label='Raw data',
    density=False
)

# Plot cutoff ranges
# cutoff_range_textile_dry_VTD = [CO_min_textile_dry_VTD, CO_max_textile_dry_VTD]
# ax1.axvspan(
#     cutoff_range_textile_dry_VTD[0],
#     cutoff_range_textile_dry_VTD[1],
#     color='red',
#     alpha=0.3,
#     label='Cutoff range vented tumble dryers'
# )

cutoff_range_textile_dry_CHPTD = [CO_min_textile_dry_CHPTD, CO_max_textile_dry_CHPTD]
ax1.axvspan(
    cutoff_range_textile_dry_CHPTD[0],
    cutoff_range_textile_dry_CHPTD[1],
    color='green',
    alpha=0.3,
    label='Cutoff range condenser tumble dryers'
)

# Axis labels
ax1.set_ylabel('Particle count', fontsize=14)
ax1.set_xlabel('Particle length (µm)', fontsize=14)

ax1.set_xscale('log')

# Legend for histogram and cutoff ranges
ax1.legend(loc='upper left', facecolor='white', framealpha=1, fontsize=12)

# Create a second y-axis for the KDE
ax2 = ax1.twinx()

# Plot the truncated KDE
ax2.plot(
    x_evaluate_points_textile_dry,
    truncated_kde_textile_dry,
    color='black',
    lw=2,
    label='KDE fit'
)

# KDE y-axis label
ax2.set_ylabel('Density', fontsize=14)

# Axis limits
ax1.set_xlim([1, 5000])
ax2.set_ylim(bottom=0)

# === Font sizes for ticks ===
ax1.tick_params(axis='both', which='major', labelsize=12)  # histogram axis
ax2.tick_params(axis='both', which='major', labelsize=12)  # KDE axis

# Title
plt.title('Textile drying', fontsize=16)

# Legend for KDE
ax2.legend(loc='upper right', facecolor='white', framealpha=1, fontsize=12)

# Save figure
filename = "Particle size distribution - Textile drying.png"
save_path = os.path.join(figures_save_folder_path, filename)
fig.savefig(save_path, format='png', dpi=300, bbox_inches='tight')
plt.close(fig)


#%%
###################################################################################################################################
# 5. Size distribution for particles released from tires

print(' ')
print('-----------------------------------------------------------------------------------------------------------')
print('Generating the size distribution for particles released from tyres')
print('-----------------------------------------------------------------------------------------------------------')

# Raw data from:
    # Kreider, M. L., Panko, J. M., McAtee, B. L., Sweet, L. I., & Finley, B. L. (2010). Physical and chemical 
    # characterization of tire-related particles: Comparison of particles generated using different methodologies. 
    # Science of the Total Environment, 408(3), 652–659.
    # We use the size distribution of road particles (Figure 5A from Kreider)

# Read data from the Excel file
df_tyre_wear = pd.read_excel(file_path, sheet_name='Tyre wear')

# Extract particle sizes and % of particles
particle_sizes_tyre_wear    = df_tyre_wear['Particle size (um)'].to_numpy()
percent_particles_tyre_wear = df_tyre_wear['% of particles'].to_numpy()

# Extract truncation limits for "Tyre wear"
size_range_tyre_wear          = df_truncation_limits[df_truncation_limits['MP source category'] == 'Tyre wear']
x_trunc_lower_bound_tyre_wear = size_range_tyre_wear.iloc[0, 1]
x_trunc_upper_bound_tyre_wear = size_range_tyre_wear.iloc[0, 2]

# Create a mask for valid particle sizes within truncation bounds
valid_mask = (particle_sizes_tyre_wear >= x_trunc_lower_bound_tyre_wear) & (particle_sizes_tyre_wear <= x_trunc_upper_bound_tyre_wear)

# Apply truncation to particle sizes and percent particles
truncated_sizes = particle_sizes_tyre_wear[valid_mask]
truncated_percent_particles = percent_particles_tyre_wear[valid_mask]

# Normalize to get truncated PDF
pdf_tyre_wear_truncated = truncated_percent_particles / np.sum(truncated_percent_particles)

# Compute truncated CDF
cdf_tyre_wear_truncated = np.cumsum(pdf_tyre_wear_truncated)
cdf_tyre_wear_truncated /= cdf_tyre_wear_truncated[-1]            # ensure last value is 1.0

# Extend particle size and CDF to upper truncation bound
if truncated_sizes[-1] < x_trunc_upper_bound_tyre_wear:
    truncated_sizes = np.append(truncated_sizes, x_trunc_upper_bound_tyre_wear)
    cdf_tyre_wear_truncated = np.append(cdf_tyre_wear_truncated, 1.0)

# Save the truncated CDF and particle sizes
output_tw_truncated = {
    'particle_sizes': truncated_sizes,
    'cdf': cdf_tyre_wear_truncated
}

with open('CDF_tyre_wear.pkl', 'wb') as f:
    pickle.dump(output_tw_truncated, f)
    

# Extract the row corresponding to "Tyre wear" from the cutoff range table
CO_tyre_wear = Cutoff_range_table[Cutoff_range_table['MP source category'] == 'Tyre wear']

# Extract the paramters for the triangular distribution for the cutoff length
CO_min_tyre_wear  = CO_tyre_wear.iloc[0, 1]
CO_mode_tyre_wear = CO_tyre_wear.iloc[0, 2]
CO_max_tyre_wear  = CO_tyre_wear.iloc[0, 3]


#################################
# Plot CDF and cutoff range
#################################

fig, ax1 = plt.subplots(figsize=(12, 8), dpi=300)
ax1.grid(True)

# LEFT Y-AXIS: raw data (% of particles)
color_raw = 'tab:blue'
ax1.set_xlabel('Particle size (µm)', fontsize=14)
ax1.set_ylabel('% of particles', fontsize=14)
ax1.set_xscale('log')
ax1.set_xlim([1, 5000])
ax1.set_ylim(bottom=0, top=0.8)
ax1.tick_params(axis='both', which='major', labelsize=12)

ax1.scatter(
    particle_sizes_tyre_wear,
    percent_particles_tyre_wear,
    color=color_raw,
    label='Raw data',
    s=50,
    alpha=0.7
)

# RIGHT Y-AXIS: CDF
ax2 = ax1.twinx()
color_cdf = 'black'
ax2.set_ylabel('Cumulative probability', fontsize=14)
ax2.plot(truncated_sizes, cdf_tyre_wear_truncated, color=color_cdf, lw=2, label='CDF')
ax2.set_ylim(bottom=0)
ax2.tick_params(axis='both', which='major', labelsize=12)

# Plot the cutoff range
cutoff_range_tyre_wear = [CO_min_tyre_wear, CO_max_tyre_wear]
ax1.axvspan(
    cutoff_range_tyre_wear[0],
    cutoff_range_tyre_wear[1],
    color='red',
    alpha=0.3,
    label='Cutoff range'
)

# Title
fig.suptitle('Tyre wear particle size distribution and CDF', fontsize=16)

# Legends (combine both axes)
lines_1, labels_1 = ax1.get_legend_handles_labels()
lines_2, labels_2 = ax2.get_legend_handles_labels()
ax1.legend(
    lines_1 + lines_2,
    labels_1 + labels_2,
    loc='upper left',
    facecolor='white',
    framealpha=1,
    fontsize=12
)

# Save the figure
filename = "Particle size distribution - Tyre wear.png"
save_path = os.path.join(figures_save_folder_path, filename)
fig.savefig(save_path, format='png', dpi=300, bbox_inches='tight')
plt.close(fig)


#%%
###################################################################################################################################
# Size distribution for particles released during textile wear  

print(' ')
print('-----------------------------------------------------------------------------------------------------------')
print('Generating the size distribution for particles released during textile wear')
print('-----------------------------------------------------------------------------------------------------------')

# Raw data from:
    # Dris, R., Gasperi, J., Mirande, C., Mandin, C., Guerrouache, M., Langlois, V., & Tassin, B. (2017). 
    # A first overview of textile fibers, including microplastics, in indoor and outdoor environments. 
    # Environmental pollution, 221, 453-458.

# Read data from the Excel file
dfs_tex_w = pd.read_excel(file_path, sheet_name=['Textile wear'])

# Create DataFrame
df_tex_w = dfs_tex_w['Textile wear']

# Extract bin start, bin end, and frequencies
bin_start_tex_w   = df_tex_w['Bin start (L in micrometer)'].values
bin_end_tex_w     = df_tex_w['Bin end (L in micrometer)'].values
frequencies_tex_w = df_tex_w['Number of particles in indoor air'].values

# Calculate bin width and midpoints
bin_widths_tex_w    = bin_end_tex_w - bin_start_tex_w
bin_midpoints_tex_w = bin_start_tex_w + bin_widths_tex_w / 2

# Reconstruct raw data from histogram
data_tex_w = []
for midpoint, freq in zip(bin_midpoints_tex_w, frequencies_tex_w):
    data_tex_w.extend([midpoint] * freq)

# Convert to numpy array
data_tex_w = np.array(data_tex_w)

# Fit an exponential function to the histogram counts
from scipy.optimize import curve_fit
from scipy.integrate import quad    

def exp_func_fit(L, A, alpha):
    return A * np.exp(-alpha * L)

initial_guess      = [max(frequencies_tex_w), 0.001]
params, covariance = curve_fit(exp_func_fit, bin_midpoints_tex_w, frequencies_tex_w, p0=initial_guess)
A_fit, alpha_fit   = params

#print(f"Fitted A: {A_fit}")
#print(f"Fitted alpha: {alpha_fit}")

# Define the fitted exponential function
def exp_func(L):
    return A_fit * np.exp(-alpha_fit * L)

# Normalize the exponential function to a probability density function
x_trunc_lower_bound_tex_w = 25
x_trunc_upper_bound_tex_w = 5000
area, _                   = quad(exp_func, x_trunc_lower_bound_tex_w, x_trunc_upper_bound_tex_w)

# Generate x-values and normalized density
x_evaluate_points_tex_w                  = np.linspace(x_trunc_lower_bound_tex_w, 
                                                       x_trunc_upper_bound_tex_w, 
                                                       1000)
exp_distr_textile_wear = exp_func(x_evaluate_points_tex_w) / area

def save_truncated_exp_distribution(pdf,
                                   filename,
                                   x_trunc_lower_bound,
                                   x_trunc_upper_bound,
                                   x_evaluate_points):
    """
    Save a truncated exponential distribution to a pickle file.

    Parameters
    ----------
    pdf : array-like
        Probability density values evaluated at x_evaluate_points.
    filename : str
        Name of the pickle file to save.
    x_trunc_lower_bound : float
        Lower truncation limit for the exponential distribution.
    x_trunc_upper_bound : float
        Upper truncation limit for the exponential distribution.
    x_evaluate_points : array-like
        The x-values where the PDF was evaluated.
    """
    obj = {
        "pdf": pdf,
        "x_evaluate_points": x_evaluate_points,
        "x_trunc_lower_bound": x_trunc_lower_bound,
        "x_trunc_upper_bound": x_trunc_upper_bound,
    }

    with open(filename, "wb") as f:
        pickle.dump(obj, f)

    #print(f"Saved truncated exponential distribution to '{filename}'")

save_truncated_exp_distribution(pdf                 = exp_distr_textile_wear,
                                filename            = "Exp_distr_textile_wear.pkl",
                                x_trunc_lower_bound = x_trunc_lower_bound_tex_w,
                                x_trunc_upper_bound = x_trunc_upper_bound_tex_w,
                                x_evaluate_points   = x_evaluate_points_tex_w   
                                )

#####################################################
# Plot raw data histogram & exponential distribution
#####################################################

fig, ax1 = plt.subplots(figsize=(12, 8), dpi=300)

ax1.grid(True)

# Plot histogram of the reconstructed raw data
ax1.hist(
    data_tex_w,
    bins=100,
    alpha=0.5,
    color='blue',
    label='Raw data',
    density=False
)

# Axis labels
ax1.set_ylabel('Particle count', fontsize=14)
ax1.set_xlabel('Particle length (µm)', fontsize=14)

# Log-scale x-axis
#ax1.set_xscale('log')

# Legend for histogram
ax1.legend(loc='upper center', facecolor='white', framealpha=1, fontsize=12)

# Create a second y-axis for the exponential fit
ax2 = ax1.twinx()

# Plot the normalized exponential distribution
ax2.plot(
    x_evaluate_points_tex_w,
    exp_distr_textile_wear,
    color='black',
    lw=2,
    label='Exponential fit'
)

# Right-axis label
ax2.set_ylabel('Density', fontsize=14)

# Axis limits
ax1.set_xlim([x_trunc_lower_bound_tex_w, x_trunc_upper_bound_tex_w])
ax2.set_ylim(bottom=0)

# Tick font sizes
ax1.tick_params(axis='both', which='major', labelsize=12)
ax2.tick_params(axis='both', which='major', labelsize=12)

# Title
plt.title('Textile wear', fontsize=16)

# Legend for exponential fit
ax2.legend(loc='upper right', facecolor='white', framealpha=1, fontsize=12)

# Save figure
filename = "Particle size distribution - Textile wear.png"
save_path = os.path.join(figures_save_folder_path, filename)
fig.savefig(save_path, format='png', dpi=300, bbox_inches='tight')
plt.close(fig)


#%%  
