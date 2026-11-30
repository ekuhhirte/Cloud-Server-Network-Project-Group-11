# This file holds all the client work

import os # For checking if files exist (pathlib would also work)
import clientBackend # Functions from other python script
import socket # For TCP communication
import getpass #For hiding password on command line (TC)
import rsa 
import base64

HOST = "127.0.0.1" # Replace with GCP static IP address
PORT = 8080

#user inputs for host and port (TC)
HOST = input("Please enter an IP address:") 
PORT = input("Please enter a port number:")
PORT = int(PORT)


with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.connect((HOST, PORT))
    with sock.makefile("rb") as sock_makefile: # Makes a read buffer 
        while True:    
            try:
                #menu for entering commands - subfolders leads to a submenu to keep the main menu shorter (TC)
                command = input("Choose one of the following commands using one letter:\nDownload(D) Upload(U) Authenticate(A) Directory(L) Subfolders(S) Delete File(F)\n(Authenticate must be chosen first)\n")
                command = command.strip().upper() # Set to lowercase and strip any newline or spaces
                if (command == "A"):
                    print("Please enter your login information.")
                    #Prompt for login information and send to the server to validate(TC)
                    clientBackend.authenticate(sock, sock_makefile, input("Username: "), (getpass.getpass("Password: ")))
                elif (command == "U"):
                    print("Upload command was chosen")
                    origin_filepath = input("Please input source file path: ")
                    destination_filepath = input("Please input the destination file path: ")
                    clientBackend.send_file_to_server(sock, sock_makefile, origin_filepath, destination_filepath)
                    # Collect other information and run the respective function call
                elif (command == "D"):
                    print("Download command was chosen")
                    server_filepath = input("Please enter the filepath on the server to the requested file: ")
                    clientBackend.recieve_file_from_server(sock, sock_makefile, server_filepath)
                elif (command == "L"):
                    print("Directory command was chosen")
                    dir_filepath = input("Please enter the filepath for the directory you would like to view: ")
                    clientBackend.directory(sock, sock_makefile, dir_filepath)
                elif (command == "S"):
                    s_command = input("Choose one of the following commands using one letter: Create subfolder (C) Delete subfolder (D)")
                    s_command = s_command.strip().upper() # Set to lowercase and strip any newline or spaces
                    if (s_command == "C"):
                        print("Create subfolder command was chosen.")
                        sub_filepath = input("Please enter the filepath where you would like to create the subfolder: ")
                        clientBackend.subfolderCreate(sock, sock_makefile, sub_filepath)
                    elif (s_command == "D"):
                        print("Delete subfolder command was chosen.")
                        dels_filepath = input("Please enter the filepath with the subfolder you would like to delete: ")
                        clientBackend.subfolderDelete(sock, sock_makefile, dels_filepath)
                    else:
                        #notifies the user that the entered command was not in the submenu and that they will be returned to the first menu
                        print("Unknown command. Returning to main menu.")
                elif (command == "F"):
                    print("Delete file command was chosen.")
                    delf_filepath = input("Please enter the filepath of the file you would like to delete: ")
                    clientBackend.deletef(sock, sock_makefile, delf_filepath)
                else:
                    #notifies user that the command entered was not in the main menu
                    print("Unknown command. Returning to menu.")
                
                    
            except Exception as e:
                    print(f"Error Occurred: {e}")
    # If an error occurs, while loop will attempt reconnection, might be better as a try except


    
