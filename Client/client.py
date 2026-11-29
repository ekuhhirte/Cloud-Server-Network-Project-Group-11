# This file holds all the client work

import os # For checking if files exist (pathlib would also work)
import clientBackend # Functions from other python script
import socket # For TCP communication
import getpass #For hiding password on command line (TC)
import rsa 
import base64

HOST = "127.0.0.1" # Replace with GCP static IP address
PORT = 8080

HOST = input("Please enter an IP address:")
PORT = input("Please enter a port number:")


with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.connect((HOST, PORT))
    with sock.makefile("rb") as sock_makefile: # Makes a read buffer 
        #Prompt for login information and send to the server to validate(TC)
        clientBackend.authenticate(sock, sock_makefile, input("Username:"), (getpass.getpass("Password:")))
        while True:    
            try:
                
                command = input("Choose one of the following commands using one letter:\nDownload(D) Upload(U) Authenticate(A) (Authenticate must be chosen first)\n")

                command = command.strip().upper() # Set to lowercase nad strip any newline or spaces
                if (command == "A"):
                    print("Please enter your login information.")
                    #Prompt for login information and send to the server to validate(TC)
                    clientBackend.authenticate(sock, sock_makefile, input("Username:"), (getpass.getpass("Password:")))
                elif (command == "U"):
                    print("Upload command was choosen")
                    origin_filepath = input("Please input source file path: ")
                    destination_filepath = input("Please input the destination file path: ")
                    clientBackend.send_file_to_server(sock, sock_makefile, origin_filepath, destination_filepath)
                    # Collect other information and run the respective function call
                elif (command == "D"):
                    print("Download command was choosen")
                    server_filepath = input("Please enter the filepath on the server to the requested file")
                    clientBackend.recieve_file_from_server(sock, sock_makefile, server_filepath)
    
                except Exception as e:
                    print(f"Error Occurred: {e}")
    # If an error occurs, while loop will attempt reconnection, might be better as a try except


    
