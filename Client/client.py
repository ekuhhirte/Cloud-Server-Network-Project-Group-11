# This file holds all the client work

import os # For checking if files exist (pathlib would also work)
import clientBackend # Functions from other python script
import socket # For TCP communication
import getpass #For hiding password on command line (TC)
import rsa 
import base64

HOST = "127.0.0.1" # Replace with GCP static IP address
PORT = 8080

#Ask for login information (TC)


username = input("Username:")
password = base64.b64encode(rsa.encrypt((getpass.getpass("Password:")).encode(), publicKey)).decode('utf-8')
#encrypts password using rsa key and translates the bytes into a standard ASCII string so that it can be sent using json
#needs public key
credentials = json.dumps({"Username": username, "Password": password}) #passable json string for the authentication module
#assuming that's how the module works

#if authetication function returns true:
#authenticated = True # make this what the loop runs on? or should authentication be done in the loop?


# Main loop for input
while True:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((HOST, PORT))
        with sock.makefile("rb") as sock_makefile: # Makes a read buffer 
            try:
                command = input("Choose one of the following commands using one letter: Download(D) Upload(U)")

                command = command.strip().upper() # Set to lowercase nad strip any newline or spaces
                if (command == "U"):
                    print("Upload command was choosen")
                    origin_filepath = input("Please input source file path: ")
                    destination_filepath = input("Please input the destination file path: ")
                    clientBackend.send_file_to_server(sock, sock_makefile, origin_filepath, destination_filepath)
                    # Collect other information and run the respective function call
                elif (command == "D"):
                    print("Download command was choosen")
                    server_filepath = input("Please enter the filepath on the server to the requested file")
                    clientBackend.recieve_file_from_server(sock, sock_makefile, server_filepath)
                # elif (command == "X"):
                #     print("Exiting program") 
    
            except Exception as e:
                print(f"Error Occurred: {e}")
    # If an error occurs, while loop will attempt reconnection, might be better as a try except


    
