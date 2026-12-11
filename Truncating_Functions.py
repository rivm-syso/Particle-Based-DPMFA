#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Original source:
# TruncatingFunctions.py from the plastic-dpmfa repository
# https://github.com/empa-tsl/plastic-dpmfa/blob/master/TruncatingFunctions.py
#
# Original author:
# Delphine Kawecki and contributors
#
# Original license:
# Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA)
#
# This file is a modified version of the original TruncatingFunctions.py from the plastic-dpmfa repository.
# It has been extended to include:
# - a function for truncating asymmetrical triangular distributions
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

from scipy.stats import trapz
import numpy.random as nr
import numpy as np


#============= FUNCTION FOR TRUNCATING TRAPEZOIDAL DISTRIBUTIONS ==========================

def TrapezTrunc(TC1, TC2, spread1, spread2, N, linf=float('-inf'), lsup=float('inf')): 
    if TC1 + TC2 == 0:
        return np.asarray([0]*N)
    
    # Define variables for the trapezoidal distribution
    if TC1 < TC2:
        A = TC1 * (1 - spread1)
        B = TC2 * (1 + spread2)
        c = (TC1 - A) / (B - A)
        d = (TC2 - A) / (B - A)
    else:
        A = TC2 * (1 - spread2)
        B = TC1 * (1 + spread1)
        c = (TC2 - A) / (B - A)
        d = (TC1 - A) / (B - A)
    
    loc   = A
    scale = B - A
    
    # Generate samples from the trapazoidal distribution
    dist = trapz.rvs(c, d, loc, scale, N)
    
    # Remove all that's not in the proper range
    truncdist = [i for i in dist if i >= linf]
    truncdist = [i for i in truncdist if i <= lsup]
    
    # Create the "same" trapezoidal distribution with the missing number of samples, 
    # and remove all that's not in the range. "while" -> do that until you have N samples.
    while len(truncdist) < N:
         adddist      = trapz.rvs(c, d, loc, scale, N-len(truncdist))
         truncadddist = [i for i in adddist if i >= linf]
         truncadddist = [i for i in truncadddist if i <= lsup]
         
         # Concatenate both triangular distributions
         truncdist = truncdist + truncadddist
    
    return np.asarray(truncdist)


#============= FUNCTION FOR TRUNCATING SYMMETRICAL TRIANGULAR DISTRIBUTIONS ================
    
def TriangTrunc(TC1, spread1, N, linf=float('-inf'), lsup=float('inf')):
    if TC1 == 0:
        return np.asarray([0]*N)
    
    if TC1 == 1 and lsup == 1:
        return np.asarray([1]*N)
    
    # Define variables for the symmetrical triangular distribution
    A = TC1 * (1 - spread1)
    B = TC1 * (1 + spread1)
    
    # Generate samples from the symmetrical triangular distribution
    dist = nr.triangular(A, TC1, B, N)
    
    # Remove all that's not in the proper range
    truncdist = [i for i in dist if i >= linf]
    truncdist = [i for i in truncdist if i <= lsup]
    
    # Create the "same" symmetrical triangular distribution with the missing number of samples, 
    # and remove all that's not in the range. "while" -> do that until you have N samples. 
    while len(truncdist) < N:
         adddist      = nr.triangular(A, TC1, B, N-len(truncdist))
         truncadddist = [i for i in adddist if i >= linf]
         truncadddist = [i for i in truncadddist if i <= lsup]
         
          # Concatenate both triangular distributions
         truncdist = truncdist + truncadddist
    
    return np.asarray(truncdist)


#============= FUNCTION FOR TRUNCATING ASYMMETRICAL TRIANGULAR DISTRIBUTIONS ===============

def TriangTrunc2(triangle_min, triangle_mean, triangle_max, N, linf=float('-inf'), lsup=float('inf')):
    # if triangle_mean == 0:
    #     return np.asarray([0] * N)
    
    # if triangle_mean == 1 and lsup == 1:
    #     return np.asarray([1] * N)
    
    # Generate samples from the triangular distribution
    dist = np.random.triangular(triangle_min, triangle_mean, triangle_max, N)
    
    # Remove all that's not in the proper range
    truncdist = [i for i in dist if i >= linf and i <= lsup]
    
    # Create the "same" triangular distribution with the missing number of samples, 
    # and remove all that's not in the range. "while" -> do that until you have N samples.
    while len(truncdist) < N:
        adddist      = nr.triangular(triangle_min, triangle_mean, triangle_max, N - len(truncdist))
        truncadddist = [i for i in adddist if i >= linf and i <= lsup]
        
        # Concatenate both triangular distributions
        truncdist = truncdist + truncadddist
    
    return np.asarray(truncdist)
