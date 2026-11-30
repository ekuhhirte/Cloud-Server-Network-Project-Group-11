from itertools import filterfalse
import socket # for TCP
import threading # for threads
import json # for headers
import os # for file operations
import locks # for file locking
import mariadb # For authentication and storing analytics
import base64 # For decrypting authentication
import rsa # For decrypting authentication
from cryptography.hazmat.primitives import serialization # To load the private key from a file
import analysis #for the function in analysis.py

lock_manager = locks.LockManager() # Initalize the lock manager object as a global that all threads can access

# network_layer.py reads and checks each request and sends the reply. adapter.py gives it the
# file, folder and login methods, built on the lock manager above.
import network_layer
from adapter import Storage, make_login_check

os.makedirs("storage", exist_ok=True)
storage = Storage("storage", lock_manager, make_login_check("private_key.pem"))

authenticated = False # Set so that an unauthenticated user cannot run other commands
 
# Will hold the private key
def update_csv(report=None):
    if (report == None):
        print("I hate you")
    else:
        fieldnames = ['operation','file','size_bytes','seconds','mb_per_s','response_time_s','clients','user','client','time']
        with open('Analysis/analysis_data.csv', mode='a', newline='', encoding='utf-8') as f:
                append = csv.DictWriter(f, fieldnames=fieldnames)
                append.writerow(report)

def handle_client(client_socket, client_address):
    """Runs in one thread per client. network_layer does the reading and replying."""
    network_layer.serve_client(client_socket, client_address, storage, update_csv())


def handle_client_old(client_socket, client_address):
    # The first version of handle_client, no longer called. Kept so nothing is lost.
    """This function is the basis of each thread, and it continues serving the client. 
    It checks the header of the incoming message, and runs the corresponding commands.
    It sends back responses messages as needed where the corresponding commands won't."""
    print(f"New connection from {client_address}")
    with client_socket:
        # using with for the auto close to save manual work
        with client_socket.makefile("rb") as sock_file:
            try:
                while True:
                    header = sock_file.readline(4096) #max limit on readline, should likely not be exceeded
                    if not header:
                        raise ConnectionError # we should always be able to read the header, otherwise connection failed
                    
                    # attempt to process the header, if it has an error return back an error message and wait for a new header
                    try:
                        metadata = json.loads(header.decode("utf-8").strip()) # strip should remove the newline character
                    except json.JSONDecodeError:
                        returnHeader = json.dumps({"type": "error", "error" : "Malformed Header"}) + "\n"
                        client_socket.sendall(returnHeader.encode("utf-8"))
                        continue # skip loop iteration and wait for a new header 
                    except Exception as e:
                        returnHeader = json.dumps({"type" : "error", "error" : "Internal Server Error"}) + "\n"
                        client_socket.sendall(returnHeader.encode("utf-8"))
                        continue # skip loop iteration and wait for a new header


                    # decode should convert from utf-8 to string, strip newline and parse as json
                    # While this isn't a super optimized stream reading approach, our headers should be small enough to
                    # avoid most issues with memory consumption.
                    message_type = metadata["type"]

                    # If user is unauthenticated, allow only authentication requests to come in

                    if (authenticated == False):
                        # User is unauthenticated, only allow authentication requests to come in
                        try:
                            if (message_type == "Authentication Request"):
                                # Reverse encryption process
                                password = base64.b64decode(metadata["password"].encode("utf-8"))
                                password = rsa.decrypt(password, private_key).decode("utf-8")
                                authenticate(client_socket, metadata["username"], password)
                            else:
                                returnHeader = json.dumps({"type" : "error", "error" : "First method must be authentication"}) + "\n"
                                client_socket.sendall(returnHeader.encode("utf-8"))
                                continue # Skip look iteration and wait for a new header
                        except KeyError:
                            returnHeader = json.dumps({"type" : "error", "error" : "Malformed Header"}) + "\n"
                            client_socket.sendall(returnHeader.encode("utf-8"))
                            continue # Skip loop iteration and wait for a new header

                    try:
                        if (message_type == "Download Request"):
                            send_file_to_client(client_socket, metadata["file_path"])
                            # unsure if we want to build a handler function to check all conditionals
                        elif (message_type == "Upload Request"):
                            recieve_file_from_client(client_socket, metadata["file_name"], metadata["file_path"], metadata["file_size"])
                        else:
                            # unrecognized type, send back error message
                            returnHeader = json.dumps({"type" : "error", "error" : "Unknown Command", "command" : metadata["type"]}) + "\n"
                            client_socket.sendall(returnHeader.encode("utf-8"))
                    except KeyError:
                        # if we are unable to read any of the keys that we should expect, send back an error
                        returnHeader = json.dumps({"type" : "error", "error" : "Malformed Header"}) + "\n"
                        client_socket.sendall(returnHeader.encode("utf-8"))
            except ConnectionError as e:
                print(f"Error with connection: {e}")
                return
                # Terminate connection or thread here
            except Exception as e:
                print(f"Error Occured: {e}")
                return
                # Terminate connection or thread here

def send_file_to_client(client_socket, file_path):
    """This function reads a file from a file path and streams it back to the client"""
    try:
        file_size = os.path.getsize(file_path) # get the size of the file
        filename = os.path.basename(file_path) # get the name of the file
    except FileNotFoundError:
        returnHeader = json.dumps({"type" : "error", "error" : "File Not Found"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8")) # sends back the error header
        return
    except Exception as e:
        returnHeader = json.dumps({"type" : "error", "error" : "Internal Server Error"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8")) # sends back the error header
        return

    returnHeader = json.dumps({"type": "Download Response", "filename" : filename, "file_size" : file_size}) + "\n" 
    # pack a header that the reciving side has the metadata they need to complete the transaction, newline indicates end

    client_socket.sendall(returnHeader.encode("utf-8")) # sends the encoded header

    file_lock = lock_manager.buildOrAcquireLock(file_path) # Get the file lock from the lock manager
    try:
       file_lock.acquire_read() # Acquire a reading lock
        # Stream file over TCP connection
       with open(file_path, "rb") as f: # this will need to be replaced by the new version using the double semaphore lock
           client_socket.sendfile(f)
    except Exception:
        print("Error occured while streaming file to client")
    finally:
        file_lock.release_read() # Release the reading lock

def recieve_file_from_client(client_socket, file_name, file_path, file_size):
    # not sure if name is needed seperately from file_path, later todo
    # need to normalize file_path later
    if file_name is None or file_path is None or file_size is None:
        returnHeader = json.dumps({"type" : "error", "error" : "Malformed Header"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8")) # sends back the error header
        return
    # Otherwise we have the data we need
    # While data remains, write in 4096 chunks up to a file_size

    remaining_bytes = file_size # not sure if its cleaner to just decrement the file size as we go
    with open(file_path, "wb") as file:
        while remaining_bytes > 0:
            chunk = client_socket.recv(min(4096, remaining_bytes)) # Should this be using the makefile instead? Might be safer to use the buffer
            if not chunk:
                #returnHeader = json.dumps({"type" : "error", "error" : "Internal Server Error"}) + "\n"
                #client_socket.sendall(returnHeader.encode("utf-8")) # sends back the error header
                raise ConnectionError(f"Connection closed during file transfer")
            file.write(chunk)
            remaining_bytes -= len(chunk)

    returnHeader = json.dumps({"type" : "Upload Response"}) + "\n"
    client_socket.sendall(returnHeader.encode("utf-8")) # Sends back the success via the Upload Response header
    return

def delete_file(client_socket, file_path) -> bool:
    """ This function attempts to delete a file, but will return an error if the file is being used or doesn't exist."""
    if (os.path.isfile(file_path) == False):
        # The file does not exist
        returnHeader = json.dumps({"type": "error", "error": "File does not exist"})
        client_socket.sendall(returnHeader.encode("utf-8")) # Send back the error header
        return False
    file_lock = lock_manager.buildOrAcquireLock(file_path) # Get the filelock assocaited with the filepath 

    if file_lock.sectionLock.acquire(blocking=False):
       # Section lock was acquired (no reason to proceed further to get writing lock if section lock was occupied)
       if file_lock.writerLock.acquire(blocking=False):
           # Writing lock was acquired, no other threads are currently using the file

           # Set retired to true so that new threads don't enter the retired lock (as file is being removed)
           file_lock.counterLock.acquire() # Acquire the counting lock (blocking as no other threads should be in the file)
           file_lock.retired = True 

           try:
               os.remove(file_path) # Remove the file
           except Exception as e:
               print(f"Error removing file: {e}")
               returnHeader = json.dumps({"type": "error", "error": "Internal Server Error"})
               client_socket.sendall(returnHeader.encode("utf-8")) # Send back the error header
               return False
       else:
           returnHeader = json.dumps({"type": "error", "error": "Unable to acquire writer lock, file is occupied"})
           client_socket.sendall(returnHeader.encode("utf-8")) # Send back the error header
           return False
    else:
        returnHeader = json.dumps({"type": "error", "error": "Unable to acquire section lock, file is occupied"})
        client_socket.sendall(returnHeader.encode("utf-8")) # Send back the error header
        return False
    # File was deleted and lock was retired
    return True

def create_subfolder(client_socket, dir_path) -> bool:
    if (os.path.isdir(dir_path)):
        # Directory already exists
        returnHeader = json.dumps({"type": "error", "error": "Directory already exists"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False

    # Directory does not exist
    # Attempt creating only one directory at a time
    try:
        os.makedir(dir_path)
    except FileNotFoundError:
        returnHeader = json.dumps({"type": "error", "error": "Parent Directory does not exist"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False
    except Exception as e:
        returnHeader = json.dumps({"type": "error", "error": "Internal Server Error"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        print(f"Error while attempting to create subfolder: {e}")
        return False

    return True # All succeeded

def delete_subfolder(client_socket, dir_path) -> bool:
    if (os.path.isdir(dir_path) == False):
        # Directory does not exist
        returnHeader = json.dumps({"type": "error", "error": "Directory does not exist"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False

    try:
        os.rmdir(dir_path)
    except OSError:
        returnHeader = json.dumps({"type": "error", "error": "Directory is not empty"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False
    except Exception as e:
        returnHeader = json.dumps({"type": "error", "error": "Internal Server Error"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        print(f"Error while attempting to delete subfolder: {e}")
        return False

    return True # All succeeded

def return_items_in_directory(client_socket, dir_path) -> bool:
    if (os.path.isdir(dir_path) == False):
        # Directory does not exist
        returnHeader = json.dumps({"type": "error", "error": "Directory does not exist"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False
    
    # Else directory does exist, return the items contained in it
    # os.listdir(dir_path) returns a array of strings containing the names of everything in a folder
    returnHeader = json.dumps({"type": "Directory Response", "files": os.listdir(dir_path)})
    client_socket.sendall(returnHeader.encode("utf-8")) 
    return True

def authenticate(client_socket, username, password) -> bool:
    if (username is None):
        # Username is missing return an error
        returnHeader = json.dumps({"type": "error", "error": "Username is missing"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False

    if (password is None):
        # Password is missing
        returnHeader = json.dumps({"type": "error", "error": "Password is missing"})
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False

    # In a real world situation we would want to hash the password before putting in the database
    # However, the projet requirements do not dictate that as an requirement. Password is stored in database as plain

    try:
        with mariadb.connect(
            user="auth",
            password="authPassword",
            host="localhost",
            port=3306,
            database="main"
            ) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("select PASSWORD from USERS where USERNAME = ? limit 1", (username))
                    row = cursor.fetchone()
    except Exception as e:
        returnHeader = json.dumps({"type" : "error", "error" : "Internal Server Error"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False

    if (row is None):
        returnHeader = json.dumps({"type" : "error", "error" : "Username is not recognized"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False

    # Row does exist
    if (row[0] == password):
        # THe input password equals the stored one, send back an response message and return true
        returnHeader = json.dumps({"type" : "Authentication Response"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8"))
        global authenticated # Set the global authenticated status for this connection to true
        authenticated = True
        return True
    else:
        returnHeader = json.dumps({"type" : "error", "error" : "Password does not match"}) + "\n"
        client_socket.sendall(returnHeader.encode("utf-8"))
        return False



def initalize_listener(host="0.0.0.0", port=8080):
    #create a TCP socket for the listener
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # makes sure that if we restart the server
    # that the socket can be reacquired rather than held onto by the system (sets socket to reuse address to true)

    #bind the socket to the host and port provided in the arguments
    server_socket.bind((host, port))

    # Start listening
    server_socket.listen()
    print(f"Server is listening on {host}:{port}")

    try:
        while True:
            #constantly attempt to accept a new connection, which should block the thread
            #so that it only wakes up and uses CPU instantly upon a new connection
            #and then goes back to waiting
            client_socket, client_address = server_socket.accept()

            #create a new thread using the handle client function as a base passed
            #the tuple of information it needs.
            client_thread = threading.Thread(target=handle_client,
                                                args=(client_socket, client_address)
                                                )

            #unsure if we want to set the threads to daemon so they close automatically,
            #more likely we want the threads to assess their own existance and if it should continue
            #having connections be killed halfway through could be bad

            #USE FOR DEBUGGING ONLY, THIS BELOW LINE MUST BE COMMENTED OUT FOR FULL USE
            client_thread.daemon = True

            client_thread.start()

            print(f"Active connections: {threading.active_count()-1}")

    except KeyboardInterrupt:
        print("Stopping server")
    except Exception as e:
        print(f"Error, stopping server: {e}")
    finally:
        server_socket.close()

if __name__ == "__main__":
    initalize_listener() # start the listener up

    # Load private key
    print("Loading private key")
    with open("private_key.pem", "rb") as key_file:
        global private_key
        private_key = serialization.load_pem_private_key(
            key_file.read(), password=None)
