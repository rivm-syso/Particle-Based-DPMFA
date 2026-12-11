#########################################################################################
# Excel file to .csv files
#########################################################################################

import pandas as pd
import numpy as np
import os
import re
from pathlib import Path

import Create_datetimestamped_output_folder_paths

#%%
# Use the timestamp that was created for the current Module 1 run.
run_datetimestamp = (
    Create_datetimestamped_output_folder_paths.datetime_stamp
)


def load_module_1_metadata(datetimestamp):
    """
    Load the Module 1 settings saved at the start of this model run.
    """

    project_folder = Path.cwd()

    # The first filename is the current convention. The second one supports
    # metadata files created with the earlier filename convention.
    possible_metadata_files = (
        project_folder
        / f"Metadata_Module_1_Run_{datetimestamp}.xlsx",
        project_folder
        / f"Metadata_Run_{datetimestamp}.xlsx",
    )

    metadata_file = next(
        (
            file_path
            for file_path in possible_metadata_files
            if file_path.is_file()
        ),
        None,
    )

    if metadata_file is None:
        searched_files = "\n".join(
            str(file_path)
            for file_path in possible_metadata_files
        )
        raise FileNotFoundError(
            "Could not find the metadata file for the current Module 1 "
            f"run. Searched:\n{searched_files}"
        )

    metadata_df = pd.read_excel(
        metadata_file,
        sheet_name="Module 1 settings",
    )

    required_columns = {"Setting", "Value"}
    missing_columns = required_columns.difference(
        metadata_df.columns
    )

    if missing_columns:
        raise ValueError(
            f"The metadata file {metadata_file} is missing columns: "
            f"{sorted(missing_columns)}"
        )

    settings = (
        metadata_df
        .set_index("Setting")["Value"]
        .to_dict()
    )

    return settings, metadata_file


def get_required_setting(settings, setting_name):
    """
    Return a required metadata setting and report clearly if it is absent.
    """

    if (
        setting_name not in settings
        or pd.isna(settings[setting_name])
    ):
        raise KeyError(
            f"Required setting '{setting_name}' is missing from the "
            "Module 1 metadata file."
        )

    return settings[setting_name]


module_1_settings, metadata_file = load_module_1_metadata(
    run_datetimestamp
)

main_input_file = Path(
    str(
        get_required_setting(
            module_1_settings,
            "main_input_file",
        )
    )
)

if not main_input_file.is_absolute():
    main_input_file = Path.cwd() / main_input_file

model_type = str(
    get_required_setting(
        module_1_settings,
        "model_type",
    )
)
startyear = int(
    get_required_setting(
        module_1_settings,
        "startyear",
    )
)
endyear = int(
    get_required_setting(
        module_1_settings,
        "endyear",
    )
)
nodatayear = int(
    get_required_setting(
        module_1_settings,
        "nodatayear",
    )
)

if not main_input_file.is_file():
    raise FileNotFoundError(
        "The main input file recorded in the metadata does not exist:\n"
        f"{main_input_file}"
    )

print(
    "     - Module 1 settings loaded from:\n"
    f"       {metadata_file}"
)


def normalize_compartment_name(name):
    """
    Normalize a compartment name only for comparison.

    Differences in case, spaces, underscores and hyphens are ignored.
    """

    if pd.isna(name):
        return None

    return re.sub(
        r"[^a-z0-9]+",
        "",
        str(name).strip().lower(),
    )


def build_compartment_name_lookup(canonical_names):
    """
    Link normalized names to the exact names used by the MFA network.
    """

    name_lookup = {}

    for canonical_name in canonical_names:
        normalized_name = normalize_compartment_name(
            canonical_name
        )

        if normalized_name is None:
            continue

        if (
            normalized_name in name_lookup
            and name_lookup[normalized_name] != canonical_name
        ):
            raise ValueError(
                "Compartment names are ambiguous after normalization: "
                f"{name_lookup[normalized_name]!r} and "
                f"{canonical_name!r}."
            )

        name_lookup[normalized_name] = canonical_name

    return name_lookup


def match_compartment_names(
    values,
    name_lookup,
    data_description,
):
    """
    Match spelling variants to exact MFA-network compartment names.

    Names without a match are retained so that the existing missing-input
    check later in the script can still identify them.
    """

    replacements = {}

    def resolve_name(value):
        if pd.isna(value):
            return value

        canonical_name = name_lookup.get(
            normalize_compartment_name(value)
        )

        if canonical_name is None:
            return value

        if str(value) != str(canonical_name):
            replacements[str(value)] = str(canonical_name)

        return canonical_name

    matched_values = values.map(resolve_name)

    for original_name, canonical_name in sorted(
        replacements.items()
    ):
        print(
            f"     - Matched {data_description} compartment "
            f"{original_name!r} to {canonical_name!r}."
        )

    return matched_values


#%%
# Fetch the full path to where the csv files that we are about to make should be saved
input_folder_path = (
    Create_datetimestamped_output_folder_paths.input_folder_path
)

# Check that it exists
if not os.path.exists(input_folder_path):
    raise FileNotFoundError(f"The input folder does not exist: {input_folder_path}")

#%%
#########################################
# Create Compartments.csv
#########################################

# Read the data from the specified Excel sheet and columns
from_compartments = pd.read_excel(main_input_file, sheet_name='Transfer coefficients', usecols=['From', 
                                                                                     'Name from compartment',
                                                                                     'Type from compartment'])

# Column names for in in the DataFrame
from_compartments.columns = ['fulllabel', 'name', 'type']

# Reorder columns in the DataFrame
from_compartments = from_compartments[['name', 'fulllabel', 'type']]

# Read the data from the specified sheet and columns
to_compartments   = pd.read_excel(main_input_file, sheet_name='Transfer coefficients', usecols=['To', 
                                                                                     'Name to compartment',
                                                                                     'Type to compartment'])

# Column names in the DataFrame
to_compartments.columns   = ['fulllabel', 'name', 'type']

# Reorder columns in the DataFrame
to_compartments = to_compartments[['name', 'fulllabel', 'type']]


# Combine the 'From' and 'To' compartments
combined_compartments = pd.concat([from_compartments, to_compartments], ignore_index=True)

# Remove duplicates
compartments = combined_compartments.drop_duplicates()

# Use the compartment names from the transfer-coefficient network as the
# canonical names when matching names from the other Excel sheets.
compartment_name_lookup = build_compartment_name_lookup(
    compartments["name"].dropna().unique()
)

# Replace the compartment type 'Stock' with 'Flow' when the model type is pmfa
if model_type == 'pmfa':
   # Replace "Stock" with "Flow" in the 'type' column
    compartments.loc[:, 'type'] = compartments['type'].replace("Stock", "Flow")

# Write the compartments dataframe to a csv file
output_filename = 'Compartments.csv'
output_path     = os.path.join(input_folder_path, output_filename)
compartments.to_csv(output_path, sep = ';', index = False)

print("     - Compartments to csv done!")

#%%
#########################################
# Create Materials.csv
#########################################

# Read the materials (plastic polymers)
mats = pd.read_excel(main_input_file, sheet_name = 'Materials', usecols = ['Name'])

mats.columns = ['name']

# Write the mats dataframe to a csv file
output_filename = 'Materials.csv'
output_path     = os.path.join(input_folder_path, output_filename)
mats.to_csv(output_path, sep = ';', index = False)

print("     - Materials to csv done!")

#%%
#########################################
# Create Lifetimes.csv
#########################################

# Read the lifetimes data from the Excel file
lifetimes = pd.read_excel(main_input_file, sheet_name='Lifetimes')

# Match lifetime-column spelling variants to the MFA-network names.
lifetime_compartment_columns = pd.Series(
    lifetimes.columns[1:],
    dtype="object",
)
matched_lifetime_columns = match_compartment_names(
    lifetime_compartment_columns,
    compartment_name_lookup,
    "Lifetimes",
)
lifetimes.columns = [
    lifetimes.columns[0],
    *matched_lifetime_columns.tolist(),
]

# Initialize a list to store the extended rows (in the final DataFrame the
# lifetimes of all categories will be under each other in an extremely long
# list. the final DataFrame will only have three columns: 'comp', 'year' and 
# 'value'. And many rows that are a repetition of years from 0 to 200 and 
# Therefore we here 'extend' the number of rows.)
extended_rows = []

# Number of years
num_years = len(lifetimes)

# Get the names of the columns (excluding the 'Year' column)
comp_names = lifetimes.columns[1:]

# Iterate over each column
for comp in comp_names:
    
    for index, row in lifetimes.iterrows():
        year  = row['Year']
        value = row[comp]
        extended_rows.append([comp, year, value])

# Create the new DataFrame from the extended rows
new_lifetimes = pd.DataFrame(extended_rows, columns=['comp', 'year', 'value'])

# Write the lifetimes dataframe to a csv file
output_filename = 'Lifetimes.csv'
output_path     = os.path.join(input_folder_path, output_filename)
new_lifetimes.to_csv(output_path, sep = ';', index = False)

print("     - Lifetimes to csv done!")

#%%
#########################################
# Create External_input.csv
#########################################

# Read the OECD-EU plastics-use curve used for extrapolation.
# The input workbook must contain one value for every model year (1950-2050).
# The values for 1950-1989 are the OECD-EU series back-extrapolated using the
# global plastics-production trend; 1990-2019 are OECD historical estimates;
# and 2020-2050 are OECD baseline projections.
oecd_eu_use = pd.read_excel(
    main_input_file,
    sheet_name = "Plastic production & use",
    usecols    = ["Year", "OECD-EU plastic use (million tonnes)"],
)

oecd_eu_use = oecd_eu_use.rename(
    columns={
        "Year":                                 "year",
        "OECD-EU plastic use (million tonnes)": "OECD_EU_plastic_use",
    }
)

oecd_eu_use["year"] = pd.to_numeric(oecd_eu_use["year"], errors="raise").astype(int)
oecd_eu_use["OECD_EU_plastic_use"] = pd.to_numeric(
    oecd_eu_use["OECD_EU_plastic_use"],
    errors="raise",
)

if oecd_eu_use["year"].duplicated().any():
    duplicate_years = sorted(
        oecd_eu_use.loc[oecd_eu_use["year"].duplicated(keep=False), "year"].unique()
    )
    raise ValueError(
        "The OECD-EU plastics-use curve contains duplicate years: "
        f"{duplicate_years}"
    )

required_proxy_years = set(range(nodatayear, endyear + 1))
available_proxy_years = set(oecd_eu_use["year"])
missing_proxy_years = sorted(required_proxy_years - available_proxy_years)

if missing_proxy_years:
    raise ValueError(
        "The OECD-EU plastics-use curve is missing model years: "
        f"{missing_proxy_years}"
    )

# Read external input values from the Excel file
input_ = pd.read_excel(main_input_file, sheet_name = "External input")

# Rename columns to match the format:
col = {'Compartment'                                    : 'comp',
       'Year'                                           : 'year',
       'Material'                                       : 'mat',
       'Data (kt)'                                      : 'value',
       'Geo'                                            : 'dqisgeo',
       'Temp'                                           : 'dqistemp',
       'Mat'                                            : 'dqismat',
       'Tech'                                           : 'dqistech',
       'Rel'                                            : 'dqisrel',
       'Spread'                                         : 'spread',
       'Probabilistic'                                  : 'probabilistic',
       'Source'                                         : 'source',
       'Comments (you must fill in something here)'     : 'comments'      
       } 

input_.rename(columns = col, inplace = True)
input_.columns        = input_.columns.str.lower()
input_                = input_[[ 'comp', 'year', 'mat', 'value', 'dqisgeo', 'dqistemp','dqismat', 'dqistech', 'dqisrel', 'probabilistic', 'comments']]

# Match external-input spelling variants to the MFA-network names.
input_["comp"] = match_compartment_names(
    input_["comp"],
    compartment_name_lookup,
    "External input",
)


# In the columns defined in the line below, replace '' with NaN, and convert 
# the column to type float.
for col in ['value', 'dqisgeo', 'dqistemp', 'dqismat', 'dqistech', 'dqisrel']:
    input_[col] = input_[col].replace(' ', np.nan)
    input_[col] = input_[col].astype(float)
    
# Define the main columns to group the data by
maincols = ['comp','year','mat']

# Create a dictionary of tuples by grouping the input_dataframe by the columns 
# comp, mat, and comments
# NOTE:
   # If you provide more than one input value for the same year, then
   # write something else in each comment. For example 'low' and 'high'.
   # They will be treated seperately, because we group by unique combinations
   # of 'comp', 'mat', and 'comment'
dfs = dict(tuple(input_.groupby(['comp','mat', 'comments'])))

# Create the same dictionary, but the tuples become dataframes
dfs_l = []
for i, df in dfs.items(): 
    dfs_l.append(df)

# Create a DataFrame that contains a list of years from nodatayear to endyear
# 'nodatayear' and 'endyear' were loaded from the run metadata above.
allyears = pd.DataFrame({'year': range(nodatayear, endyear + 1)})
 

dfs_l2 = []

for df in dfs_l:
    
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # CALCULATE INPUT VALUES FOR YEARS WITH MISSING DATA
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    df          = df.drop_duplicates()
    df_original = df.copy().set_index('year')

    first_year  = df_original.index.min()
    last_year   = df_original.index.max()
    
    # Years in the full simulation
    allyears_full = pd.DataFrame({'year': range(allyears['year'].min(),
                                                allyears['year'].max() + 1)})

    # Keep only year and value
    df = df[['year', 'value']].drop_duplicates()


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Interpolation between the first & last year
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    allyears_between = pd.DataFrame({'year': range(first_year, last_year + 1)})

    df = df.set_index('year').reindex(allyears_between['year'])
    df = df.interpolate(limit_area="inside")
    df = df.reset_index().rename(columns={'index': 'year'})
   
    df['comp'] = df_original['comp'].iloc[0]
    df['mat']  = df_original['mat'].iloc[0]


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Extrapolation before first year
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    if first_year > allyears['year'].iloc[0]:
                
        first_valid_value = df.loc[df['year'] == first_year, 'value'].iloc[0]
        reference_use = oecd_eu_use.loc[
            oecd_eu_use['year'] == first_year,
            'OECD_EU_plastic_use',
        ].iloc[0]

        years_before = allyears.loc[
            allyears['year'] < first_year,
            'year',
        ].to_frame()
        years_before = years_before.merge(
            oecd_eu_use[['year', 'OECD_EU_plastic_use']],
            on='year',
            how='left',
            validate='one_to_one',
        )
        years_before['value'] = first_valid_value * (
            years_before['OECD_EU_plastic_use'] / reference_use
        )

        # Fill comp and mat
        years_before['comp']  = df_original['comp'].iloc[0]
        years_before['mat']   = df_original['mat'].iloc[0]

        df = pd.concat([years_before[['year','value','comp','mat']], df], ignore_index=True)
        

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Extrapolation after last year
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    if last_year < allyears['year'].iloc[-1]:
                
        last_valid_value = df.loc[df['year'] == last_year, 'value'].iloc[0]
        reference_use = oecd_eu_use.loc[
            oecd_eu_use['year'] == last_year,
            'OECD_EU_plastic_use',
        ].iloc[0]

        years_after = allyears.loc[
            allyears['year'] > last_year,
            'year',
        ].to_frame()
        years_after = years_after.merge(
            oecd_eu_use[['year', 'OECD_EU_plastic_use']],
            on='year',
            how='left',
            validate='one_to_one',
        )
        years_after['value'] = last_valid_value * (
            years_after['OECD_EU_plastic_use'] / reference_use
        )

        # Fill comp and mat
        years_after['comp']  = df_original['comp'].iloc[0]
        years_after['mat']   = df_original['mat'].iloc[0]

        df = pd.concat([df, years_after[['year','value','comp','mat']]], ignore_index=True)


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # Merge
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    df = pd.merge(
        df,
        input_[['comp','year','mat','dqisgeo','dqistemp','dqismat','dqistech','dqisrel','probabilistic']],
        how='left',
        on=['comp','year','mat']
    )
    
    # Ensure unique years (no accidental duplicates)
    df = df.drop_duplicates(subset=['comp','mat','year'])
    
    
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    # SET DATA QUALITY INDICATOR SCORES FOR THE CALCULATED INPUT VALUES
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    
    # For the nodatayear (typically 1950) set dqistemp = NaN
    df.loc[df['year'] == nodatayear, 'dqistemp'] = np.nan
    
    # Find the years that already have a dqistemp score (years with original data)
    anchor_years = df.loc[pd.notna(df['dqistemp']), 'year'].unique()
    
    sel_dfs = {}
    
    # Loop through anchor years to assign dqistemp scores to interpolated/extrapolated years
    for ref_year in anchor_years:
    
        # Create a copy
        selected_df = df.copy()
    
        # Set dqistemp to NaN everywhere except at the reference year
        selected_df.loc[selected_df['year'] != ref_year, 'dqistemp'] = np.nan
    
        # Assign dqistemp scores based on distance from reference year
        for i in range(len(selected_df)):
            if pd.isnull(selected_df.iloc[i]['dqistemp']):
                year_diff = abs(selected_df.iloc[i]['year'] - ref_year)
                if year_diff <= 3:
                    selected_df.iloc[i, selected_df.columns.get_loc('dqistemp')] = 2
                elif year_diff <= 10:
                    selected_df.iloc[i, selected_df.columns.get_loc('dqistemp')] = 3
                else:
                    selected_df.iloc[i, selected_df.columns.get_loc('dqistemp')] = 4
    
        # Store each DataFrame
        sel_dfs[f"df_{ref_year}"] = selected_df
    
    # Combine the dfs into one, merging only dqistemp to avoid overwriting other columns
    comb_df = pd.DataFrame()
    for df_name, df_sel in sel_dfs.items():
        if comb_df.empty:
            comb_df = df_sel.copy()
        else:
            comb_df = pd.merge(
                comb_df, 
                df_sel[['year','value','comp','mat','dqistemp']],  # Only dqistemp is merged
                how='outer',
                on=['year','value','comp','mat']
            )
            # Take minimum dqistemp for overlapping rows
            comb_df['dqistemp'] = comb_df[['dqistemp_x','dqistemp_y']].min(axis=1)
            comb_df.drop(['dqistemp_x','dqistemp_y'], axis=1, inplace=True)
    
    # Fill the other values with present values
    df_complete = comb_df.ffill().bfill()
    
    # Append dataframe to list of dataframes
    dfs_l2.append(df_complete)  


# Concatenate the dataframes in the list to one large dataframe
input_ = pd.concat(dfs_l2).reset_index(drop = True)

# Fill in a 4 for every missing dqis value
input_.fillna(4, inplace = True)

# If more than 2 input values are given for a year, select min and max value:
# Group by the main columns and count the number of unique values
unique_counts = input_.groupby(maincols)['value'].transform('nunique')

# Filter rows where unique value counts are greater than 2
over_two_unique = input_[unique_counts > 2]

# Now add the min and max rows to the df again
# For each group with more than 2 unique values, get indices of rows with min and max values
idx_min = over_two_unique.groupby(maincols)['value'].idxmin()
idx_max = over_two_unique.groupby(maincols)['value'].idxmax()

# Concatenate indices of min and max rows
min_max_idx = pd.concat([idx_min, idx_max])

# Extract the rows with minimum and maximum values for these groups
min_max_rows = input_.loc[min_max_idx]

# Remove all rows present in over_two_unique from the input_ df
input_ = input_.drop(over_two_unique.index)

# Drop duplicate rows
input_ = input_.drop_duplicates(subset=['year', 'value', 'comp', 'mat']) 

# Concatenate min_max_rows and input_ to get the final DataFrame
input_ = pd.concat([input_, min_max_rows], ignore_index=True)

# Add id column
input_['id'] = input_.index+1

# Reorder columns
col_order = ['id', 'comp', 'year', 'mat', 'value', 'dqisgeo', 'dqistemp', 'dqismat', 'dqistech', 'dqisrel', 'probabilistic']
input_    = input_[col_order]


# Select only the years from startyear to endyear
input_ = input_[(input_['year'] >= startyear) & (input_['year'] <= endyear)]


# Write the input_ dataframe to a csv file
output_filename = 'External_input.csv'
output_path     = os.path.join(input_folder_path, output_filename)
input_.to_csv(output_path, sep = ';', index = False)

print("     - External input to csv done!")


#%%
#########################################
# Create TC.csv
#########################################

# From the Excel file, read the 'Transfer coeficients' sheet
tc = pd.read_excel(main_input_file, sheet_name = 'Transfer coefficients')

# Keep only relevant columns
tc = tc[['Name from compartment', 'Name to compartment', 'Material', 'TC', 'Priority', 
         'Geo', 'Temp', 'Mat', 'Tech', 'Rel', 
         'Probabilistic', 'Time dependent TC']]

# Rename columns to match format
col = {'Name from compartment'     : 'comp1',
       'Name to compartment'       : 'comp2',   
       'Material'                  : 'mat',
       'TC'                        : 'value',
       'Priority'                  : 'priority',
       'Geo'                       : 'dqisgeo',
       'Temp'                      : 'dqistemp',
       'Mat'                       : 'dqismat',
       'Tech'                      : 'dqistech',
       'Rel'                       : 'dqisrel',
       'Probabilistic'             : 'probabilistic',
       'Time dependent TC'         : 'time_dependent_tc'
       } 

tc.rename(columns = col, inplace = True)
tc.columns = tc.columns.str.lower()

# Match both transfer-coefficient endpoints to the canonical names.
tc["comp1"] = match_compartment_names(
    tc["comp1"],
    compartment_name_lookup,
    "Transfer coefficients (from)",
)
tc["comp2"] = match_compartment_names(
    tc["comp2"],
    compartment_name_lookup,
    "Transfer coefficients (to)",
)

# The External input compartments only have an outflow and not an inflow
# Check if there are too many or not enough compartments

# Find all compartments with an (external) inflow
list1              = list(input_['comp'].unique())

# Find all compartments with an outflow
list2              = list(tc['comp1'].unique())

# Find all compartments with an inflow
list3              = list(tc['comp2'].unique())

# Find all compartments that have an outflow (in list2) but no inflow (not in list3)
list_TCinputs      = list(set(list2).difference(list3))

# Find all compartments that are (1) present in the transfer coefficients as outflow compartments (list_TCinputs),
# but missing from the input data (list1).
list_missinginputs = list(set(list_TCinputs).difference(list1))

# Print warning if necessary
if len(list_missinginputs) != 0:
    print("Warning!!! (External) input compartments are missing in the input_ DataFrame. Open 'list_missinginputs' to see which ones.")
    
# Remove all rows from the tc DataFrame where the comp1 value is present in list_missinginputs
tc                 = tc[tc['comp1'].isin(list_missinginputs) == False]

# If the material is set to "any", then all plastic polymers listed in the mat
# DataFrame will be entered. New rows will be created, one for each plastic
# polymer. 
materials                          = ','.join(list(mats['name']))
tc.loc[tc['mat'] == 'any', 'mat']  = materials
tc['mat']                          = tc['mat'].str.split(',')
tc                                 = tc.explode('mat')

# The TC values in the main input file all have five data quality scores. Except the TC values that are equal to 0,
# 1, or 'rest'. We first need to set the data quality scores of those processes to 0:

# For TC = 0: 
tc0                  = tc[tc['value'] == 0]                                             # Extract the rows from tc that have TC value = 0
tc                   = tc[tc['value'] != 0].drop_duplicates()                           # Remove these rows from the tc dataframe (no worries we add them again later on)
tc0.iloc[:, 5:10]    = 0                                                                # Set the data quality scores to 0

# For TC = 1: 
tc1                  = tc[tc['value'] == 1]                                             # Extract the rows from tc that have TC value = 1
tc                   = tc[tc['value'] != 1].drop_duplicates()                           # Remove these rows from the tc dataframe (no worries we add them again later on)
tc1.iloc[:, 5:10]    = 0                                                                # Set the data quality scores to 0

# For TC = "rest": 
tcrest               = tc[tc['value'] == 'rest']                                        # Extract the rows from tc that have TC value = 'rest'
tc                   = tc[tc['value'] != 'rest'].drop_duplicates()                      # Remove these rows from the tc dataframe (no worries we add them again later on)
tcrest.iloc[:, 5:10] = 0                                                                # Set the data quality scores to 0

tc['value']          = tc['value'].astype('float')

# Some TC values represent a (natural) process (such as the weathering of paint). We assume
# that natural processes do not change over time (e.g., if in 2020 3% of paint weathers then
# in 1980 also 3% of paint would have weathered). Therefore, if we go back (or fourth) in
# time the data quality scores of the TC of natural processes don't have to change. 
# In the column 'time_dependent_tc' it will say 'no' for such natural processes. 
# All the rows in the Excel file that have  time_dependent_tc = no, will have the same
# data qualtiy scores for all modelled years.

# For TC values that represent a time independent (natural) process
tc_not_time_dependent = tc[tc['time_dependent_tc'] == 'No']

tc = tc[tc['time_dependent_tc'] != 'No'].drop_duplicates()
# After executing the previous line the tc DataFrame only contains rows in which
    # - TC is not 0
    # - TC is not 1
    # - TC is not 'rest'
    # - time_dependent_tc = Yes 

# Merge all DataFrames that have a TC = 0, TC = 1, TC = 'rest' and not time dependent natural process into one new df
tc0tc1tcresttcnottime = pd.concat([tc0, tc1, tcrest, tc_not_time_dependent], ignore_index=True)

# Repeat every row in tc0tc1tcresttcnottime for every year in allyears
tc0tc1tcresttcnottime = tc0tc1tcresttcnottime.assign(dummy=1).merge(allyears.explode('year').assign(dummy=1), on='dummy').drop(columns='dummy')

# If there are more than 2 TCs provided for the same flow, only keep the min and max TC
maincols                 = ['comp1', 'comp2', 'mat']
unique_counts            = tc.groupby(maincols)['value'].transform('nunique')           # Group by the main columns and count the number of unique values
over_two_unique          = tc[unique_counts > 2]                                        # Filter rows where unique value counts are greater than 2
over_two_unique          = over_two_unique.copy()
over_two_unique['value'] = pd.to_numeric(over_two_unique['value'], errors='coerce')
idx_min                  = over_two_unique.groupby(maincols)['value'].idxmin()          # For each group with more than 2 unique values, get the row index of the minimum TC value
idx_max                  = over_two_unique.groupby(maincols)['value'].idxmax()          # For each group with more than 2 unique values, get the row index of the maximum TC value
min_max_idx              = pd.concat([idx_min, idx_max])                                # Store the indices of the rows with the minimum and maximum TC values
min_max_rows             = tc.loc[min_max_idx]                                          # Extract the rows with minimum and maximum values for these groups
tc                       = tc.drop(over_two_unique.index)                               # Remove the rows that do not contain the minimum and maximum TC values
tc                       = pd.concat([tc, min_max_rows], ignore_index=True)             # Keep the rows that contain the minimum and maximum TC values and concatenate tc and min_max_rows

#### Check if TC values from each compartment do not exceed 1
tc           = tc.reset_index(drop=True).drop_duplicates()                                             # Remove duplicate rows
tc_summed    = tc[['comp1', 'mat', 'value']].groupby(['comp1', 'mat']).sum(['value']).reset_index()    # Calculate the sum of TCs from each compartment

# For the TC values that represent human behaviour we assume that the TC value that we 
# found for year t has a high certainty for year t, but using that same TC value for an-
# other year (t2) might be less certain. Therefore, we let the score for 'Temp' (dqistemp)
# vary accross the modelled years. The further away from the year for which the TC is 
# provided, the higher the score for dqistemp. this will lead to a wider probability 
# distribution (i.e., a higher uncertainty).

# The dqistemp value that is assiged to the provided TC tells us something about the
# temporal representiveness of the TC value. The dqistemp can be 1, 2, 3, or 4. 
# If the provided dqistemp = 1, then the provided TC value is assumed to represent the TC in the year 2020 (reference year)
# If the provided dqistemp = 2, then the provided TC value is assumed to represent the TC in the year 2015 (reference year) 
# If the provided dqistemp = 3, then the provided TC value is assumed to represent the TC in the year 2010 (reference year)
# If the provided dqistemp = 4, then the provided TC value is assumed to represent the TC in the year 2005 (reference year).

# To determine the dqistemp scores for years other than the refernce year. We created a "buffer" around the reference year:
    # For years that are 1, 2, or 3 years away from the reference year                --> dqistemp = 2
    # For years that are 4, 5, 6, 7, 8, 9, or 10 years away from the reference year   --> dqistemp = 3 
    # For years that are >10 years away from the reference year                       --> dqistemp = 4
    
# Create a DataFrame that contains the dqistemp scores for a large range of years
# for each of the four possible originally assinged dqistemp scores following the 
# above mentioned rules for buffering.

# Define a large range of years
years_list = list(range(1950, 2501))

# Initialize columns, one for each possible provided dqistemp score (so 4 columns)
# And initially set the dqistemp score for all years to 4
dqistemp_columns = {
    'Provided DQIS_temp score = 1.0': [4] * len(years_list),
    'Provided DQIS_temp score = 2.0': [4] * len(years_list),
    'Provided DQIS_temp score = 3.0': [4] * len(years_list),
    'Provided DQIS_temp score = 4.0': [4] * len(years_list),
}

# Define the update ranges and values ("buffer rules")
adjustments = {
    'Provided DQIS_temp score = 1.0': (2010, 2030, [3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3]),
    'Provided DQIS_temp score = 2.0': (2005, 2025, [3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3]),
    'Provided DQIS_temp score = 3.0': (2000, 2020, [3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3]),
    'Provided DQIS_temp score = 4.0': (1995, 2015, [3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3]),
}

# Apply adjustments
for column, (start_year, end_year, values) in adjustments.items():
    for i, year in enumerate(range(start_year, end_year + 1)):
        dqistemp_columns[column][years_list.index(year)] = values[i]

# Create the DataFrame
dqis_temp_df = pd.DataFrame({'Year': years_list, **dqistemp_columns})

# Add a column 'year' to the tc DataFrame
tc['year'] = np.nan

# Expand the tc DataFrame to all the years you want to model and set the dqistemp score based on the provided value
expanded_tc = []

for i, row in tc.iterrows():
    
    #print(f"Flow from {row['comp1']} to {row['comp2']}")
    
    # Get the initially provided dqistemp value for the current flow
    provided_dqistemp_value = row['dqistemp']
    
    #print("    provided_dqis_temp_value = ", provided_dqistemp_value)
    
    # Select the appropriate column in dqis_temp_df based on the dqistemp value
    dqistemp_column = f'Provided DQIS_temp score = {provided_dqistemp_value}'
    
    #print("    dqistemp_column          = ", dqistemp_column)
    
    # Create rows for all the years you want to model, copying the other data and assigning the corresponding dqistemp values
    for i, year in enumerate(allyears.iloc[:, 0]):           # This accesses the first column of the DataFrame allyears
        expanded_row               = row.copy()                                                  # Create a copy of the row
        expanded_row['year']       = year                                                        # Assign the current year to the 'year' column
        expanded_row['dqistemp']   = dqis_temp_df[dqistemp_column].iloc[years_list.index(year)]  # Get dqistemp score from the dqis_temp_df
        expanded_tc.append(expanded_row)                                                         # Append the modified row to expanded_tc

# Create the final expanded tc DataFrame
expanded_tc_df = pd.DataFrame(expanded_tc)

# Concatenate the expanded tc and tc0tc1tcresttcnottime DataFrames 
TC = pd.concat([expanded_tc_df, tc0tc1tcresttcnottime], ignore_index=True)

# Create a column containing row ids
TC['id'] = TC.index + 1

# Reorder columns
col_order = ['id', 'comp1', 'comp2', 'year', 'mat', 'value', 'priority', 'dqisgeo', 'dqistemp', 'dqismat', 'dqistech', 'dqisrel', 'probabilistic', 'time_dependent_tc']
TC        = TC[col_order]

# Write the tc dataframe to a csv file
output_filename = 'TC.csv'
output_path     = os.path.join(input_folder_path, output_filename)
TC.to_csv(output_path, sep = ';', index = False)

print("     - Transfer coefficients to csv done!")
