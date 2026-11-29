import socket # for TCP
import threading # for threads
import os # for file operations
import locks # for file locking
import network_layer # reads requests, checks them and sends replies
from adapter import Storage, make_login_check # the file and login methods network_layer calls

lock_manager = locks.LockManager() # Initalize the lock manager object as a global that all threads can access

os.makedirs("storage", exist_ok=True)
# make_login_check loads the private key now, before any client connects
storage = Storage("storage", lock_manager, make_login_check("private_key.pem"))


def handle_client(client_socket, client_address):
    """Runs in one thread per client. network_layer does all the reading and replying."""
    network_layer.serve_client(client_socket, client_address, storage)


def initalize_listener(host="0.0.0.0", port=8080):  # 0.0.0.0 so clients on other machines (GCP) can connect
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