import pandas as pd
"""
Needed statistics:
Upload and download data rates (MB/s) of upload and download
File transfer times
System response times 
"""

#dictionary for storing download statistics
analysis_data_d = {
        "file": [],
        "size_bytes": [],
        "seconds": [],
        "mb_per_s": [],
        "response_time_s": [],
        "clients": [],  
        "user": [],
        "client": [],
        "time": [],
    }
#dictionary for storing upload statistics
analysis_data_u = {
        "file": [],
        "size_bytes": [],
        "seconds": [],
        "mb_per_s": [],
        "response_time_s": [],
        "clients": [],  
        "user": [],
        "client": [],
        "time": [],
    }

def recieve_report(report, u_data, d_data):
  if report["operation"] == download:
    for field in d_data:
      d_data[field].append(report[field])
  elif report["operation"] == upload:
    for field in u_data:
      u_data[field].append(report[field])

#then translate the dictionarys to a csv file maybe?
def finalize_report(u_data, d_data):
        

