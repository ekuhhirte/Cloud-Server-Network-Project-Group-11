import csv
"""
Needed statistics:
Upload and download data rates (MB/s) of upload and download
File transfer times
System response times 
"""
#old idea for data collection commented out
# #dictionary for storing download statistics
# analysis_data_d = {
#         "file": [],
#         "size_bytes": [],
#         "seconds": [],
#         "mb_per_s": [],
#         "response_time_s": [],
#         "clients": [],  
#         "user": [],
#         "client": [],
#         "time": [],
#     }
# #dictionary for storing upload statistics
# analysis_data_u = {
#         "file": [],
#         "size_bytes": [],
#         "seconds": [],
#         "mb_per_s": [],
#         "response_time_s": [],
#         "clients": [],  
#         "user": [],
#         "client": [],
#         "time": [],
#     }

# def recieve_report(report, u_data, d_data):
#   if report["operation"] == download:
#     for field in d_data:
#       d_data[field].append(report[field])
#   elif report["operation"] == upload:
#     for field in u_data:
#       u_data[field].append(report[field])

#function for updating the csv file with the collected statistics dictionary
def update_csv(report=None):
    if (report == None):
        pass
    else:
        fieldnames = ['operation','file','size_bytes','seconds','mb_per_s','response_time_s','clients','user','client','time']
        with open('Analysis/analysis_data.csv', mode='a', newline='', encoding='utf-8') as f:
                append = csv.DictWriter(f, fieldnames=fieldnames)
                append.writerow(report)
        

