#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Original source:
# setup_model_new.py from the plastic-dpmfa repository
# https://github.com/empa-tsl/plastic-dpmfa/blob/master/setup_model_new.py
#
# Original authors:
# Delphine Kawecki and contributors
#
# Original license:
# Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA)
#
# This file is a modified version of the original setup_model_new.py from the plastic-dpmfa repository.
# It has been extended to include:
# - size-dependent transfer coefficients (TCs)
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#########################################################################################
# Setup the (D)PMFA model
#########################################################################################

# This code contains the function 'def setupModel', which imports an SQL database and prepares 
# everything that is needed to run a (D)PMFA model.

### PACKAGE IMPORT AND VARIABLE DEFINITION ########################################################################

import sqlite3
import numpy as np
import math
import pandas as pd
from pathlib import Path

from dpmfa import components as cp
from dpmfa import model as mod

import Truncating_Functions as tr
import Create_datetimestamped_output_folder_paths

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
        "Create the metadata file before importing Setup_model.py."
    )

df_metadata = pd.read_excel(
    metadata_file,
    sheet_name="Module 1 settings",
)

required_metadata_columns = {"Setting", "Value", "Data type"}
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
    "TC_csv_file_path",
    "model_type",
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

TC_csv_file_path = Path(
    str(metadata_settings["TC_csv_file_path"])
)
model_type = str(metadata_settings["model_type"])

print(
    "Original Module 1 settings loaded from:\n"
    f"{metadata_file}\n"
)


def normalized_compartment_name(name):
    """
    Return a comparison-only version of a compartment name.

    Capitalization, underscores, spaces, and hyphens are ignored. Stored
    database and CSV names remain unchanged.
    """

    return (
        str(name)
        .strip()
        .casefold()
        .replace("_", "")
        .replace(" ", "")
        .replace("-", "")
    )

###################################################################################################################

# In the code "M1_4_Size_dependent_TCs.py" transfer coefficients are computed based on a size distribution 
# and a cutoff size. For each flow with a size dependent TC a distribution of transfer coefficients is computed.
# Those distributions are triangular distributions and the minimum, mode, and maximum values of these 
# triangular distributions are stored in the file "TC_triangular_params.csv".

# Read the csv file with the size dependent partitioning TCs and write it to a DataFrame
TC_triangular_params = pd.read_csv(TC_csv_file_path, sep = ",", decimal = ".")

required_tc_columns = {
    "From",
    "To",
    "Triangle_min",
    "Triangle_mode",
    "Triangle_max",
}
missing_tc_columns = (
    required_tc_columns
    - set(TC_triangular_params.columns)
)

if missing_tc_columns:
    raise ValueError(
        "The size-dependent TC file is missing these required columns: "
        f"{sorted(missing_tc_columns)}"
    )

TC_triangular_params["_From_normalized"] = (
    TC_triangular_params["From"]
    .map(normalized_compartment_name)
)
TC_triangular_params["_To_normalized"] = (
    TC_triangular_params["To"]
    .map(normalized_compartment_name)
)


#%%

def setupModel(pathtoDB, modelname, RUNS, mat, startYear, endYear):
    """
    Imports an SQL database and implements a model using the dpmfa package
    """
    
    ### OPEN THE DATABASE ########################################################################################
    
    # Establish a connection to the SQLite database file specified by the pathtoDB variable. 
    # The .connect function returns a connection object ('connection') that represents the 
    # connection to the database.
    connection = sqlite3.connect(pathtoDB)
    
    # Create a cursor object ('cursor') associated with the database connection.
    # The cursor is used to execute SQL queries (requests for data) and fetch results from the database.
    cursor = connection.cursor()
    
    # print("Print statements from setup_model_WURIVM.py:")
    # print("--------------------------------------------")
    # print(" ")
    
    
    ### MODEL ############################################################################################################
    
    # Create an instance called 'model' from the class 'Model', which is defined in the module called 
    # 'model' from the dpmfa package (referred to as mod here).
    model = mod.Model(modelname)
    # After this line of code, you can use "model." to access the methods and attributes 
    # of the Model class for this particular instance you've created. For example: model.some_method()
    
    
    ### DEFINITION OF THE TIME DIMENSION #################################################################################
    
    print("*************************************************************************************************")
    print("DEFINITION OF THE TIME DIMENSION")
    print(" ")
    
    # Extract years from input
    # Execute an SQL query to select distinct values in the "year" column from the "input" table in 
    # the database.
    cursor.execute("SELECT DISTINCT year FROM input")
    # Fetch all the results of the query. The result is a list of tuples, where each tuple represents 
    # a row returned by the query.
    years_input = cursor.fetchall()
    # Flatten the list of tuples into a single list. We use a list comprehension* to iterate through 
    # the tuples and items (years) within the tuples, creating a flat list of distinct years.
    # *A list comprehension is a concise way to create a new list by applying an expression to each 
    # item in an existing iterable, optionally filtering items with a condition.
    years_input = [item for sublist in years_input for item in sublist]
    
    # Extract years from tc values
    cursor.execute("SELECT DISTINCT year FROM transfercoefficients")
    years_tc = cursor.fetchall()
    years_tc = [item for sublist in years_tc for item in sublist]
    
    # print("years_input:")
    # print(years_input)
    # print(" ")
    # print("year_tc:")
    # print(years_tc)
    # print(" ")
    # print("Temporal range of input:             " + str(min(years_input)) + " - " + str(max(years_input)))
    # print("Temporal range of TCs:               " + str(min(years_tc))    + " - " + str(max(years_tc)))
    # print("Currently considering time period:   " + str(startYear)        + " - " + str(endYear))
    # print(" ")
    
    # Define the period range (extracted from number of years in inflow)
    periodRange = np.arange(0, endYear - startYear + 1)
    
    # print("periodRange:                        ", periodRange)
    
    
    # print("model type =", model_type)
    
    
    ### DEFINITION OF THE COMPARTMENTS ###################################################################################
    
    print("*************************************************************************************************")
    print("DEFINITION OF THE COMPARTMENTS")
    print(" ")
    
    # Extract the compartment names from the database (* means all columns)
    cursor.execute("SELECT DISTINCT * FROM compartments")
    complist = cursor.fetchall()
    
    # print(" ")
    # print("complist [('Name of compartment', 'Fullname of compartment', 'Type of compartment')]:")
    # print(complist)
    # print(" ")
    
    # Extract the list of compartments (in the column named 'comp') from the 'lifetimes' table
    cursor.execute("SELECT DISTINCT comp FROM lifetimes")
    stocklist = cursor.fetchall()
    # Flatten the list
    stocklist = [item for sublist in stocklist for item in sublist]
    
    if model_type == 'pmfa':  
        stocklist.clear()    # Clears the stocklist


    # print("stocklist ['Name of stock compartment']:")
    # print(stocklist)
    # print(" ")
    
    # Extract the list of compartments in the column named 'comp1' from the 
    # 'transfercoefficients' table with outflows
    cursor.execute("SELECT DISTINCT comp1 FROM transfercoefficients")
    outflowlist = cursor.fetchall()
    # Flatten the list
    outflowlist = [item for sublist in outflowlist for item in sublist]
    
    # print("outflowlist: ['Name of compartment that has outflow(s)']:")
    # print(outflowlist)
    # print(" ")
    
    #print("-------------------------------------------------------------------------------------------------------------")
    
    # Create a dictionary* of compartments that will be inserted into the model
    # *In a dictionary you can store and retrieve key-value pairs. So you provide
    # the dictionary with a 'key' and it will return the 'value' that belongs to
    # that key.
    CompartmentDict = {}
    
    # print("Type of compartments:")
    # print("---------------------")
    
    # Loop through the compartments
    for i in np.arange(len(complist)):
        
        # Put the compartment name in 'compname'
        compname = complist[i][0]
        
        #print(" ")
        #print("i =", i, "   --> compname =", compname)
        #print(" ")
        
        # Check if the compname has a lifetime. If yes, insert as a stock compartment
        if compname in stocklist:
            # Add an entry to the dictionary. The key is 'compname' and the value is 
            # an instance of the cp.Stock class, which is being instantiated with
            # the following parameters: compname, logInflows=True, logOutflows=True, logImmediateFlows=True.
            CompartmentDict[compname] = cp.Stock(compname, logInflows=True, logOutflows=True, logImmediateFlows=True)
            # The previous line of code instantiated an object from the class 'Stock', which is a class
            # from the module 'components' (cp). The name to refer to this object (i.e., self) is 
            # CompartmentDict[compname]. From now on you can execute methods defined in the Stock class by typing
            # CompartmentDict[compname].method().
            print('Inserting "',compname, '" as a Stock compartment.')
            # Double check that in complist the third value is 'Stock'. If not, print a warning. 
            if(complist[i][2] != "Stock"):
                print('Warning: The classification as "Stock" does not correspond to the compartments table in the database.')
        
        # Check if compname has outflow(s). If yes, insert as a flow compartment
        elif compname in outflowlist:
            #print("I found compartment", compname, "in the outflowlist.")
            # Add an entry to the dictionary. The key is 'compname' and the value is 
            # an instance of the cp.FlowCompartment class, which is being instantiated with
            # the following parameters: compname, logInflows=True, logOutflows=True.
            CompartmentDict[compname] = cp.FlowCompartment(compname, logInflows=True, logOutflows=True)
            # The previous line of code instantiated an object from the class 'FlowCompartment', which is a class
            # from the module 'components' (cp). The name to refer to this object (i.e., self) is 
            # CompartmentDict[compname]. From now on you can execute methods defined in the FlowCompartment class 
            # by typing CompartmentDict[compname].method().
            print('Inserting "',compname, '" as a Flow compartment.')
            # Double check that in complist the third value is 'Flow'. If not, print a warning.
            if(complist[i][2] != "Flow"):
                print('Warning: The classification as "Flow" does not correspond to the compartments table in the database.')
            
        # Otherwise, compname must be a sink compartment
        else:
            # Add an entry to the dictionary. The key is 'compname' and the value is 
            # an instance of the cp.Sink class, which is being instantiated with
            # the following parameters: compname, logInflows=True.
            CompartmentDict[compname] = cp.Sink(compname, logInflows=True)
            # The previous line of code instantiated an object from the class 'Sink', which is a class
            # from the module 'components' (cp). The name to refer to this object (i.e., self) is 
            # CompartmentDict[compname]. From now on you can execute methods defined in the Sink class 
            # by typing CompartmentDict[compname].method().
            print('Inserting "',compname, '" as a Sink compartment.')
            # Double check that in complist the third value is 'Sink'. If not, print a warning.
            if(complist[i][2] != "Sink"):
                print('Warning: The classification as "Sink" does not correspond to the compartments table in the database.')
    
    #print("-------------------------------------------------------------------------------------------------------------")
    print(" ")


    ### DEFINITION OF THE FLOWS ##########################################################################################
    
    print("*************************************************************************************************")
    print("DEFINITION OF THE FLOWS")
    print(" ")
    
    # Loop through the compartments that have outflow(s)
    for comp in outflowlist:
        
        print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
        print("comp     =", comp)
        
        # Extract the destination compartment(s) (comp2) of the flow(s) from 'comp' and write the name(s) to deslist
        cursor.execute("SELECT DISTINCT comp2 FROM transfercoefficients WHERE (comp1='"+comp+"' AND mat = '"+mat+"')")
        destlist = cursor.fetchall()
        # Flatten the list
        destlist = [item for sublist in destlist for item in sublist]
        
        print("destlist of", comp, ":", destlist)
        
        # Find the row index in complist of the compartment (comp) that has the outflow(s)
        for i in range(len(complist)):
            if complist[i][0] == comp:
                ind = i
                print("Row index of the", comp, "compartment in complist: ind =", ind)
        
        compname = complist[ind][0]
        
        print("compname =", compname)
        print(" ")
        
        # We are going to assign values to the 'transfers' attribute of the instance that is stored at CompartmenDict[compname].
        CompartmentDict[compname].transfers = []
        # The transfers attribute is a list that stores for each outflow of the compartment a Transfer object, which defines
        # how material is transferred from one compartment (compname) to another compartment (dest).
        print("Initial CompartmentDict[",compname,"].transfers:")
        print(CompartmentDict[compname].transfers)
        print(" ")
        
        # Loop through all the destination compartments of the flow from comp
        for dest in destlist:
            
            print("____________________________________________________")
            print("Flow from "+comp+" to "+dest+"")
            
            # Find the row index of the destination compartment
            for i in range(len(complist)):
                if complist[i][0] == dest:
                    ind = i
                    print("Row index of the", dest, "compartment in complist: ind =", ind)
            
            destname = complist[ind][0]
            
            print("destname =", destname)
            print(" ")
            
            # Import all the rows from the 'transfercoefficients' table from the database
            # that have "comp" in the column named 'comp1', "dest" in the column named 'comp2',
            # and "mat" in the column named 'mat'.
            cursor.execute("SELECT * FROM transfercoefficients WHERE (comp1 = '"+comp+"' AND comp2 = '"+dest+"' AND mat = '"+mat+"')")
            # Store all those rows in 'df'
            df = cursor.fetchall()
            
            print("df:")
            print(df)
            
            # Prepare empty dataframes
            dfvalue         = []
            #dfsource        = []
            dfyears         = []
            dfpriority      = []
            dfprobabilistic = []
            
            for i in np.arange(len(df)):
                # Put all the values in the column named 'value' in df in the dataframe called 'dfvalue'
                # The value is the transfer coefficient of the flow from "comp" to "dest".
                dfvalue.append(df[i][5])
                
                # Put all the values in the column named 'source' in df in the dataframe called 'dfsource'
                #dfsource.append(df[i][12])
                
                # Put all the values in the column named 'year' in df in the dataframe called 'dfyears'
                dfyears.append(df[i][3])
                
                # Put all the values in the column named 'priority' in df in the dataframe called 'dfpriority'
                dfpriority.append(df[i][6])
                
                # Put all the values in the column named 'probabilistic' in df in the dataframe called 'dfprobabilistic'
                dfprobabilistic.append(df[i][12])
            
            print(" ")
            print("dfvalue (TC):")
            print(dfvalue)
            print(" ")
            # print("dfsource:")
            # print(dfsource)
            # print(" ")
            print("dfyears:")
            print(dfyears)
            print(" ")
            print("dfpriority:")
            print(dfpriority)
            print(" ")
            print("dfprobabilistic:")
            print(dfprobabilistic)
            print (" ")
            
            # Check if there is only one priority value. If not, print a warning
            if(len(set(dfpriority)) != 1):
                raise Exception('Warning: The priorities are not equal for all years for the transfer coefficient from \
                                "{a}" to "{b}".'.format(a = comp, b = dest))
            
            ###################################################################################################################            
            # If the TC value is not provided in the input file(s), then this TC is a size-dependent TC. The size-dependent 
            # TC value must be sampled from a triangular distribution. The parameters (min, mode, and max) of this triangular distribution are computed
            # in the code 'M1_4_Size_dependent_TCs.py' and saved to a file named "TC_triangular_params.csv".
            
            
            if all(x is None for x in dfvalue):
                
                print('The flow from', comp, 'to', dest, 'will get a size-dependent partioning TC.')
                print('For each year, the TC will be sampled from a triangular distribution of which the parameters are stored in the DataFrame "TC_triangular_params".')
                
                # Filter rows in TC_triangular_params where the 'comp' is in the first column and the 
                # 'dest' the second column
                filtered_TC_triangular_params = TC_triangular_params[
                    (
                        TC_triangular_params["_From_normalized"]
                        == normalized_compartment_name(comp)
                    )
                    & (
                        TC_triangular_params["_To_normalized"]
                        == normalized_compartment_name(dest)
                    )
                ]

                if filtered_TC_triangular_params.empty:
                    raise KeyError(
                        "No size-dependent TC parameters were found for "
                        f"the database flow from {comp!r} to {dest!r}, "
                        "even after ignoring capitalization, underscores, "
                        "spaces, and hyphens."
                    )

                if len(filtered_TC_triangular_params) > 1:
                    raise ValueError(
                        "Multiple size-dependent TC parameter rows match "
                        f"the database flow from {comp!r} to {dest!r}."
                    )
                
                print('============================================================')
                print(filtered_TC_triangular_params)
                print('============================================================')
                
                # Get the parameters that define the triangular distribution
                triangle_min   = filtered_TC_triangular_params['Triangle_min']
                triangle_mode  = filtered_TC_triangular_params['Triangle_mode']
                triangle_max   = filtered_TC_triangular_params['Triangle_max']
                
                # For each modelled year we will draw a TC value from the triangular distribution with parameters triangle_min, triangle_mode, and
                # triangle_max. 
                
                # We are going to append an instance of the class 'TimeDependentDistributionTransfer' to the transfers list of CompartmentDict[compname]
                # That instance needs a so called 'transfer_distribution_list' as input. Below we are creating this 'transfer_distribution_list',
                # which is called the 'distlist' here. The 'distlist' contains an element for each modelled year. Each element is an instance of the class 
                # 'TransferDistribution'. The class 'TransferDistribution' has as input the TrianTrunc2 function, which can be found in the script 
                # TruncatingFunctions_WURIVM.py
                
                # Create the distlist for storing the triangular probability distributions for all years
                distlist = []
                
                print("Initial distlist:")
                print(distlist)
                print(" ")
                
                # Loop through the years
                for i in sorted(set(dfyears)):
                    
                    print("_____________")
                    print("year:", i)
                                        
                    # Append an instance of the class 'TransferDistribution' to the distlist with the parameters 
                    # - tr.TriangTrunc2 
                    # - [triangle_min, triangle_mode, triangle_max, 1, 0, 1])
                    # The elements of the distlist are instances of the TransferDistribution class.   
                    distlist.append(cp.TransferDistribution(tr.TriangTrunc2, [triangle_min, triangle_mode, triangle_max, 1, 0, 1]))
                    print("distlist for all years up to and including ", i, ":")
                    print(distlist)
                                                
                # Once the distlist is finished, append an instance of the class 'TimeDependentDistributionTransfer' to the transfers list of
                # CompartmentDict[compname]. The TimeDependentDistributionTransfer takes the 'distlist' as input parameter.
                CompartmentDict[compname].transfers.append(cp.TimeDependentDistributionTransfer(distlist,
                                                                                                CompartmentDict[destname],
                                                                                                priority = dfpriority[0]))
                
                # print("***Final CompartmentDict[",compname,"].transfers:")
                # print(CompartmentDict[compname].transfers)
                # print(" ")
            
            
            # Implement transfers (transfer coefficients)
            elif(all(x == 0 for x in dfvalue)):
                
                # print('The flow from', comp, 'to', dest, 'has a TC value of 0. So all years will have TC = 0.')
                
                # If all TCs are 0, then append an instance of the class 'ConstTransfer' to the transfers list of CompartmentDict[compname].
                # The ConstTransfer takes TC = 0 as input parameter.
                CompartmentDict[compname].transfers.append(cp.ConstTransfer(0, CompartmentDict[destname], priority = dfpriority[0]))
                # Explanation of the previous line of code:
                # CompartmentDict[compname]:    
                #    This accesses the value stored in the CompartmentDict dictionary with the key compname. Assuming CompartmentDict is 
                #    a dictionary where compname is a string representing the key, this retrieves an instance of the Flow/Stock/Sink class 
                #    associated with that key.
                # CompartmentDict[compname].transfers:                 
                #    This accesses the transfers attribute of the Flow/Stock/Sink instance that is obtained from CompartmentDict[compname]. 
                #    Transfers is a list attribute in which Transfer objects are stored. Transfer objects are defined in the module components.
                # .append(cp.ConstTransfer(0, CompartmentDict[destname], priority = dfpriority[0])):                 
                #   --> cp.ConstTransfer(0, CompartmentDict[destname], priority = dfpriority[0]): 
                #          This creates a new instance of the ConstTransfer class from the components module. The arguments passed to ConstTransfer are:
                #             0                        : Value for the 'value' parameter of the ConstTransfer class, the TC value in this case.
                #             CompartmentDict[destname]: This retrieves the instance that is stored in CompartmentDict under the key "destname" (the destination 
                #                                        compartment for the transfer.
                #             priority = dfpriority[0] : This sets the priority attribute of the ConstTransfer instance to the value of dfpriority[0].
                #   --> .append(...):
                #          This method appends the newly created ConstTransfer instance to the transfers list of the instance stored at CompartmentDict[compname].
                #
                # In summary:
                # An instance of the ConstTransfer class is being created with specific parameters (0, CompartmentDict[destname], and dfpriority[0]). 
                # This instance is appended to the transfers list of the compartment specified by the key "compname" in the CompartmentDict dictionary.
                #
                # Note to self: creating an instance of a class does not automatically execute the method(s) in that class!
                
                # print("***Final CompartmentDict[",compname,"].transfers:")
                # print(CompartmentDict[compname].transfers)
                # print(" ")
            
            elif(all(x == 1 for x in dfvalue)):
                
                print('The flow from', comp, 'to', dest, 'has a TC value of 1. So all years will have TC = 1.')
                
                # If all TCs are 1, then append an instance of the class 'ConstTransfer' to the transfers list of CompartmentDict[compname].
                # The ConstTransfer takes TC = 1 as input parameter.
                CompartmentDict[compname].transfers.append(cp.ConstTransfer(1, CompartmentDict[destname], priority = dfpriority[0]))
                # print("***Final CompartmentDict[",compname,"].transfers:")
                # print(CompartmentDict[compname].transfers)
                # print(" ")
                
            elif(all((x == "rest" or x == "Rest") for x in dfvalue)):
                
                print('The flow from', comp, 'to', dest, 'has a TC value "rest". So for all years the TC will be computed based on the other TC value(s).')
                
                # If all TCs are "rest", then append an instance of the class 'ConstTransfer' to the transfers list of CompartmentDict[compname].
                # The ConstTransfer takes TC = 1 as input parameter.
                CompartmentDict[compname].transfers.append(cp.ConstTransfer(1, CompartmentDict[destname], priority = 1))
                # print("***Final CompartmentDict[",compname,"].transfers:")
                # print(CompartmentDict[compname].transfers)
                # print(" ")
            
            
            # If the TCs must not be computed probabilistic, i.e., just use the TC value that is provided and don't draw it from a distribution,
            # then it says "no" for 'dfprobabilistic'
            elif all((x == "No" or x == "no") for x in dfprobabilistic):
                
                print('The flow from', comp, 'to', dest, 'has a TC value of x. This TC value will be used for all years.')
                
                # If the TCs must not be computed probabilistic, then append and instance of the class 'TimeDependentListTransfer' to the transfers
                # list of CompartmentDict[compname]. The TimeDependentListTransfer takes the TC values that are stored in 'dfvalue' as
                # input parameter.
                CompartmentDict[compname].transfers.append(cp.TimeDependentListTransfer(dfvalue,
                                                                                        CompartmentDict[destname], 
                                                                                        priority = 2))
                # print("***Final CompartmentDict[",compname,"].transfers:")
                # print(CompartmentDict[compname].transfers)
                # print(" ")
            
            
            else:
                
                print('The flow from', comp, 'to', dest, 'has a TC value that will be drawn from a symmetrical triangular distirbution.')
                print('Or from a trapezoidal distribution. These distributions are based on the provided data quality scores.')
                print('Each year will have a different TC.')
                
                # For these flows the TC value differs per year! For each year the TC value is drawn from a trapezoidal or triangular distribution!.
                
                # We are going to append an instance of the class 'TimeDependentDistributionTransfer' to the transfers list of CompartmentDict[compname]
                # That instance needs a so called transfer_distribution_list as input. Below we are creating the this transfer_distribution_list, it is
                # called the 'distlist' here. The distlist contains an element for each modelled year. Each element is an instance of the class 
                # 'TransferDistribution'. The class 'TransferDistribution' has as input either the trapezium or the triangle function (both defined 
                # in TruncatingFunctions_WURIVM)
                
                # Create a list for storing the probability distributions for all years
                distlist = []
                
                # print("Initial distlist:")
                # print(distlist)
                # print(" ")
                
                # Loop through the years
                for i in sorted(set(dfyears)):
                    
                    # print("_____________")
                    # print("year:", i)
                    
                    # Create a boolean list named 'logind'. Go through all the rows of df and check 
                    # whether the year i is mentioned. If year i is mentioned in a row, then write
                    # "True" in the 'logind' list. If year i is not mentioned write 'False'.
                    logind = [x[3] == i for x in df]
                    # print("logind:", logind)
                    # Create a list called ind, which contains the indices of all the "True" values 
                    # in the boolean list 'logind'
                    ind    = [i for i, x in enumerate(logind) if x]
                    # print("ind:", ind)
                                        
                    # If two TC values are provided for the same year, then the 'logind' list will
                    # contain two "True" values. Consequenlty, the 'ind' list will contain two values
                    # and thus have a lenght of 2. If two TC values are provided per year, then a
                    # trapezoidal distribution must be created.
                    
                    # If one TC value is provided per year, then the 'logind' list will contain only
                    # one "True" value. Consequenlty, the 'ind' list will also contain one value and 
                    # thus have a lenght of 1. If one TC value is provided per year, then a
                    # triangular distribution must be created.
                    
                    # If there are two TCs provided for year i, then create a trapezoidal distribution
                    if len(ind) == 2:
                        # Extract the TCs value from df. The required row indices are provided in the 
                        # 'ind' list and the column index is 5.
                        value1 = df[ind[0]] [5]
                        value2 = df[ind[1]] [5]
                        
                        # Write the data quality indicator scores of the first TC value to the list 'dqis'
                        dqis = df[ind[0]] [7:12]
                        # Calculate the CV for the first TC value
                        CV1 = 1.5*math.sqrt(math.exp(2.21*(dqis[0]-1)) +
                                            math.exp(2.21*(dqis[1]-1)) +
                                            math.exp(2.21*(dqis[2]-1)) +
                                            math.exp(2.21*(dqis[3]-1)) +
                                            math.exp(2.21* dqis[4]   ) )/100*2.45
                        
                        # Write the data quality indicator scores of the second TC value to the list 'dqis'
                        dqis = df[ind[1]] [7:12]
                        # Calculate the CV for the second TC value
                        CV2 = 1.5*math.sqrt(math.exp(2.21*(dqis[0]-1)) +
                                            math.exp(2.21*(dqis[1]-1)) +
                                            math.exp(2.21*(dqis[2]-1)) +
                                            math.exp(2.21*(dqis[3]-1)) +
                                            math.exp(2.21* dqis[4]   ) )/100*2.45
                        
                       # Append an instance of the class 'TransferDistribution' to the distlist with the parameters
                       # tr.TrapezTrunc, value1, value2, CV1, CV2, 1, 0, 1. So the elements of the distlist are 
                       # instances of the TransferDistribution class. 
                        distlist.append(cp.TransferDistribution(tr.TrapezTrunc, [value1, value2, CV1, CV2, 1, 0, 1]))
                        # print("distlist for all years up to and including ", i, ":")
                        # print(distlist)
                    
                    
                    # If there is only one TC provided for year i, then create a triangular distribution
                    elif len(ind) == 1:
                        # Extract the TC value from df. The required row index is provided in the ind 
                        # list and the column index is 5.                     
                        value = df[ind[0]] [5]
                        
                        # Calculate the CV for the TC value
                        if value == 0:
                            CV = 0
                        else:
                            # Write the data quality indicator scores to the list 'dqis'
                            dqis = df[ind[0]] [7:12]
                            
                            # Calculate the CV for the TC value
                            CV = 1.5*math.sqrt(math.exp(2.21*(dqis[0]-1)) +
                                               math.exp(2.21*(dqis[1]-1)) +
                                               math.exp(2.21*(dqis[2]-1)) +
                                               math.exp(2.21*(dqis[3]-1)) +
                                               math.exp(2.21* dqis[4]   ) )/100*2.45
                        
                        # Append an instance of the class 'TransferDistribution' to the distlist with the parameters
                        # tr.TriangTrunc, value, CV, 1, 0, 1. So the elements of the distlist are instances of the 
                        # TransferDistribution class.   
                        distlist.append(cp.TransferDistribution(tr.TriangTrunc, [value, CV, 1, 0, 1]))
                        # print("distlist for all years up to and including ", i, ":")
                        # print(distlist)
                                                
                    else:
                        raise Exception("Warning! You provided more than two TC values for a specific flow for a single year.\
                                        There should be exactly one or two TC values for a specific flow for a single year.\
                                            This warning applies to comp =", comp, "and dest=", dest)
                
                # The 'distlist' has for each year an instance of the 'TransferDistribution' class.
                
                # Append an instance of the class 'TimeDependentDistributionTransfer' to the transfers list of
                # CompartmentDict[compname]. The TimeDependentDistributionTransfer takes the 'distlist' as input parameter.
                CompartmentDict[compname].transfers.append(cp.TimeDependentDistributionTransfer(distlist,
                                                                                                CompartmentDict[destname],
                                                                                                priority = dfpriority[0]))
                
                # print("_____________")
    
        print(' ')
        print("***Final CompartmentDict[", compname, "].transfers = ")
        print(CompartmentDict[compname].transfers)
        print(" ")
 
    
    ### DEFINITION OF THE INPUT ##########################################################################################
    
    print("*************************************************************************************************")
    print("DEFINITION OF THE INPUT")
    print(" ")
    
    # Extract list of compartments with input
    cursor.execute("SELECT DISTINCT comp FROM input")
    inputlist = cursor.fetchall()
    inputlist = [item for sublist in inputlist for item in sublist]
    
    # print("inputlist:")
    # print(inputlist)
    # print(" ")
    
    # Loop through all the compartments
    for j in np.arange(len(complist)):
        
        # Get compartment names for checking
        compname = complist[j][0]

        # print("compname:")
        # print(compname)
        
        # # Check if the compartment is still in the model (since the cleaning out phase), if not, continue
        # if not complog[compname]:
        #     print("--> "+compname+ " skipped")
        #     continue
        
        # If there is no external input for that compartment, continue
        if not compname in inputlist:
            # print("No external input to", compname)
            continue
        
        # Define comp, which is the value stored in CompartmentDict[compname], which is an instance
        # of either the class cp.FlowCompartment, cp.Stock, or cp.Sink
        comp = CompartmentDict[compname]
        
        cursor.execute("SELECT value FROM input WHERE comp='"+compname+"' AND mat='"+mat+"'")        
        data = cursor.fetchall()
        data = [item for sublist in data for item in sublist]
        
        # Check if any input data is negative
        if any(x < 0 for x in data):
            raise Exception("There is a negative input for compartment "+compname)
        
        # All chosen input values will be written to the list 'inflow_dist'.        
        # This list consists of several arrays: one array per year and 
        # each array contains RUNS number of input values
        inflow_dist = []
        
        for i in periodRange:
            
            # print("i (year):",i)
            
            # Import data from database for the compartment compname and year i+startYear and material mat
            cursor.execute("SELECT * FROM input WHERE comp='"+compname+"' AND year="+str(i+startYear)+" AND mat='"+mat+"'")        
            data = cursor.fetchall()
            
            # print("data:")
            # print(data)
            # print(" ")
            
            # If only one input value for this year is provided
            if len(data) == 1:
                
                # Assign the input value for this year to inflow
                inflow = data[0][4]
                
                # print("inflow =", inflow)
                # print(" ")
                
                # If the input value is 0, then only zero's are written to inflow_dist list
                # (the input value will not be selected from a distribution).
                if inflow == 0:
                    inflow_dist.append(np.asarray([0]*RUNS))
                    # print("inflow_dist:")
                    # print(inflow_dist)
                    # print(" ")
                
                # If the input is not zero, then the input values will be selected from a triangular distribution
                # and written to inflow_dist list.
                else:    
                    
                    #print("Hi, Im making a distribution from which I will later draw the input value.")
                    
                    # Load DQIS
                    dqis = data[0][5:10]
                    
                    # Calculate CV
                    CV = 1.5*math.sqrt( math.exp(2.21*(dqis[0]-1)) +
                                        math.exp(2.21*(dqis[1]-1)) +
                                        math.exp(2.21*(dqis[2]-1)) +
                                        math.exp(2.21*(dqis[3]-1)) +
                                        math.exp(2.21* dqis[4]   ) )/100*2.45
                                   
                    # Create a triangular distribution
                    inflow_dist.append(tr.TriangTrunc(inflow,
                                                      CV,
                                                      RUNS, 0, float('inf')))
                    # print("inflow_dist:")
                    # print(inflow_dist)
                    # print(" ")
            
            # If two input values for this year are provided
            elif len(data) == 2:
                
                # Load inflow
                inflow = [data[0][4],data[1][4]]
                
                # If both input values are 0, then put only zero's in the inflow_dist
                if inflow[0] == 0 and inflow[1] == 0:
                    inflow_dist.append(np.asarray([0]*RUNS))
                    
                    # print("inflow_dist:")
                    # print(inflow_dist)
                    # print(" ")
                
                # Otherwise create a trapezoidal distribution
                else:    
                       
                    # Calculate CV
                    CV = []
                    
                    dqis = data[0][5:10]
                    CV.append(1.5*math.sqrt( math.exp(2.21*(dqis[0]-1)) +
                              math.exp(2.21*(dqis[1]-1)) +
                              math.exp(2.21*(dqis[2]-1)) +
                              math.exp(2.21*(dqis[3]-1)) +
                              math.exp(2.21* dqis[4]   ) )/100*2.45)
                      
                    dqis = data[1][5:10]
                    CV.append(1.5*math.sqrt( math.exp(2.21*(dqis[0]-1)) +
                              math.exp(2.21*(dqis[1]-1)) +
                              math.exp(2.21*(dqis[2]-1)) +
                              math.exp(2.21*(dqis[3]-1)) +
                              math.exp(2.21* dqis[4]   ) )/100*2.45)
                    
                    # Create a trapezoidal distribution
                    inflow_dist.append(tr.TrapezTrunc(inflow[0],
                                                      inflow[1],
                                                      CV[0], 
                                                      CV[1],
                                                      RUNS, 0, float('inf')))
                
                    # print("inflow_dist:")
                    # print(inflow_dist)
                    # print(" ")
                    
                
            else:
                raise Exception('There is an error in the database for compartment "{a}", year "{b}" \
                                and material "{c}".'.format(a = compname, b = str(i+startYear), c = mat))
            
        # print("Final inflow_dist for", compname,":")
        # print(inflow_dist)
        # print(" ")
        
        # Include inflows in model
        model.addInflow(cp.ExternalListInflow(comp, [cp.RandomChoiceInflow(inflow_dist[x]) for x in periodRange]))  
        
        # The previous line of code sets up the structure for external inflows in the model by creating instances 
        # of relevant classes. The execution of methods and the actual addition of values to the model would 
        # typically occur during the simulation process, which might involve iterating over time steps and interacting 
        # with the defined classes.
            # Note regarding the method 'addInflow' from the class Model:
            # The model.addInflows method is responsible for setting up the structure of external inflows in the model 
            # by appending instances of cp.ExternalInflow (or its subclasses) to the self.inflows list. However, the actual 
            # values associated with these external inflows, or any calculations involved, may be determined and executed during the simulation process.
    
  
    ### DEFINITION OF THE LIFETIMES ######################################################################################
    
    print("*************************************************************************************************")
    print("DEFINITION OF THE LIFETIMES")
    print(" ")
    
    # Extract list of compartments with input
    cursor.execute("SELECT * FROM lifetimes")
    df = cursor.fetchall()
    
    # Loop over stocks
    for comp in stocklist:
        
        if not comp in CompartmentDict:
            continue
    
        # Create lifetime vectors
        lifetimedist = []
        
        for i in np.arange(len(df)):
            if(df[i][1] == comp):
                lifetimedist.append(df[i][3])
        
        # print(" ")
        # print("Lifetime distribution of", comp, ":")
        # print(lifetimedist)
        # print(" ")
        
        # Create an attribute called 'localRelease' to the dictionary CompartmentDict[comp]
        # and insert lifetime distribution into compartment object.
        CompartmentDict[comp].localRelease = cp.ListRelease(lifetimedist)


    ### IMPLEMENT COMPARTMENTS INTO MODEL ################################################################################
    
    print("*************************************************************************************************")
    print("IMPLEMENT COMPARTMENTS INTO MODEL")
    print(" ")
    
    # Transform into list for implementing into model
    CompartmentList = list(CompartmentDict.values())
    
    # print("Length CompartmentList =")
    # print(len(CompartmentList))
    
    # Insert compartments into model                 
    model.setCompartments(CompartmentList)
    
    # Close connection
    connection.close()
    
    
    ### RETURN ###########################################################################################################
    
    return model
