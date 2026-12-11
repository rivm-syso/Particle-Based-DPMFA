#########################################################################################
# Set up the SQLite database
#########################################################################################

import os
import pandas as pd
import sqlite3
from pathlib import Path

import Create_datetimestamped_output_folder_paths

print("   Messages from Database_setup_WURIVM.py:")

#%%
# Load the original Module 1 settings from the metadata file created for this
# exact run.

run_datetimestamp = (
    Create_datetimestamped_output_folder_paths.datetime_stamp
)

project_folder = Path.cwd()
metadata_file = (
    project_folder
    / f"Metadata_Run_{run_datetimestamp}.xlsx"
)

if not metadata_file.is_file():
    raise FileNotFoundError(
        "Could not find the metadata file for the current Module 1 run:\n"
        f"{metadata_file}\n"
        "Create the metadata file before running Database_setup.py."
    )

df_metadata = pd.read_excel(
    metadata_file,
    sheet_name="Module 1 settings",
)

required_metadata_columns = {
    "Setting",
    "Value",
    "Data type",
}
missing_metadata_columns = (
    required_metadata_columns
    - set(df_metadata.columns)
)

if missing_metadata_columns:
    raise ValueError(
        "The metadata file is missing these required columns: "
        f"{sorted(missing_metadata_columns)}"
    )

metadata_settings = (
    df_metadata
    .set_index("Setting")["Value"]
    .to_dict()
)

required_module_1_settings = {
    "OS_env",
    "reg",
    "startyear",
    "endyear",
    "RUNS",
    "mat",
}
missing_module_1_settings = (
    required_module_1_settings
    - set(metadata_settings)
)

if missing_module_1_settings:
    raise KeyError(
        "The metadata file is missing these original Module 1 settings: "
        f"{sorted(missing_module_1_settings)}"
    )

OS_env = str(metadata_settings["OS_env"])
reg = str(metadata_settings["reg"])
startyear = int(metadata_settings["startyear"])
endyear = int(metadata_settings["endyear"])
RUNS = int(metadata_settings["RUNS"])
mat = str(metadata_settings["mat"])

print(
    "     Original Module 1 settings loaded from:\n"
    f"     {metadata_file}"
)

#%%
# Fetch the full path to where the database file that we are about to make should be saved
input_folder_path     = Create_datetimestamped_output_folder_paths.input_folder_path

# Check if it exists
if not os.path.exists(input_folder_path):
    raise FileNotFoundError(f"The input folder does not exist: {input_folder_path}")

#%%
# Set a name for the SQLite database:
db_name = "Database_for_" + reg + ".db"

# Path to store the database file
path_to_database = os.path.join(input_folder_path, db_name)

#%%
# Close the connection if it's open
try:
    conn.close()
except NameError:
    pass  # No connection to close

#%%
# Check if a database with the given name already exist, if so, remove it
if os.path.isfile(path_to_database):
    print(f"\n     I removed the old existing database named: {path_to_database}\n")
    os.remove(path_to_database)

#%%
# Create a connection with the SQLite database
connection = sqlite3.connect(path_to_database)
cursor     = connection.cursor()

#%%
##########################################################################################
# In the next blocks the data from the input csv files is written to the SQLite database
##########################################################################################

# Compartments

# Create the table 'compartments' in the SQLite database
cursor.execute("""
               CREATE TABLE IF NOT EXISTS compartments (
               name TEXT,
               fulllabel TEXT,
               type TEXT,
               PRIMARY KEY(fulllabel)
               );""")

# Provide the file path of the compartments csv file
filename               = "Compartments.csv"
file_path_compartments = os.path.join(input_folder_path, filename)

# Read the data from the csv file
df = pd.read_csv(file_path_compartments, sep = ";", decimal = ",")

# Check for duplicates in the 'fulllabel' column
duplicates = df[df.duplicated(subset='fulllabel', keep=False)]
if not duplicates.empty:
    print("Duplicate fulllabel values found:")
    print(duplicates)

# Append the data to the compartments table in the SQLite database 
df.to_sql('compartments', connection, if_exists='append', index = False)

print("     - Table 'compartments'           now in the SQLite database!")

#%%
# Materials

# Create the table 'materials' in the SQLite database
cursor.execute("""
               CREATE TABLE IF NOT EXISTS materials (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               name TEXT
               );""")

# Provide the file path of the materials csv file
filename            = "Materials.csv"
file_path_materials = os.path.join(input_folder_path, filename)

# Read the data from the csv file
df = pd.read_csv(file_path_materials, sep = ";", decimal = ",")

# Append the data to the materials table in the SQLite database   
df.to_sql('materials', connection, if_exists='append', index = False)

print("     - Table 'materials'              now in the SQLite database!")

#%%
# Transfer coefficients

# Create the table 'transfercoefficients' in the SQLite database
cursor.execute("""
               CREATE TABLE IF NOT EXISTS transfercoefficients (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               comp1 INTEGER NOT NULL,
               comp2 INTEGER NOT NULL,
               year INTEGER,
               mat INTEGER NOT NULL,
               value DOUBLE,
               priority INTEGER NOT NULL,
               dqisgeo INTEGER,
               dqistemp INTEGER,
               dqismat INTEGER,
               dqistech INTEGER,
               dqisrel INTEGER,
               probabilistic TEXT,
               time_dependent_tc TEXT,
               FOREIGN KEY(comp1) REFERENCES compartments(name),
               FOREIGN KEY(comp2) REFERENCES compartments(name),
               FOREIGN KEY(mat) REFERENCES materials(name)
               );""")

# Provide the file path of the tc csv file
filename            = "TC.csv"
file_path_tc        = os.path.join(input_folder_path, filename)

# Read the data from the csv file
df = pd.read_csv(file_path_tc, sep = ";", decimal = ",")

# Append the data to the materials table in the SQLite database   
df.to_sql('transfercoefficients', connection, if_exists='append', index = False)

print("     - Table 'transfercoefficients'   now in the SQLite database!")

#%%
# Input values

# Create the table 'input' in the SQLite database
cursor.execute("""
               CREATE TABLE IF NOT EXISTS input (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               comp TEXT,
               year INTEGER,
               mat TEXT,
               value DOUBLE,
               dqisgeo INTEGER NOT NULL,
               dqistemp INTEGER NOT NULL,
               dqismat INTEGER NOT NULL,
               dqistech INTEGER NOT NULL,
               dqisrel INTEGER NOT NULL,
               probabilistic TEXT,
               FOREIGN KEY(comp) REFERENCES compartments(name),
               FOREIGN KEY(mat) REFERENCES materials(id)
               );""")

# Provide the file path of the external input csv file
filename            = "External_input.csv"
file_path_input     = os.path.join(input_folder_path, filename)

# Read the data from the csv file
df = pd.read_csv(file_path_input, sep = ";", decimal = ",")

# Append the data to the input table in the SQLite database   
df.to_sql('input', connection, if_exists='append', index = False)

print("     - Table 'input'                  now in the SQLite database!")

#%%
# Lifetimes

# Create the table 'lifetimes' in the SQLite database
cursor.execute("""
               CREATE TABLE IF NOT EXISTS lifetimes (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               comp TEXT,
               year INTEGER,
               value DOUBLE,
               FOREIGN KEY(comp) REFERENCES compartments(name)
               );""")

# Provide the file path of the external input csv file
filename            = "Lifetimes.csv"
file_path_lifetimes = os.path.join(input_folder_path, filename)

# Read the data from the csv file
df = pd.read_csv(file_path_lifetimes, sep = ";", decimal = ",")

# Append the data to the lifetimes table in the SQLite database  
df.to_sql('lifetimes', connection, if_exists='append', index = False)

print("     - Table 'lifetimes'              now in the SQLite database!")

#%%
# commit changes
connection.commit()

# close connection
connection.close()

print(" ")
print("     I created a new database named:", db_name)
print(" ")
