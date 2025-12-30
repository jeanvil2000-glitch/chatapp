#sudo apt update
#sudo apt install python3-tk

import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, simpledialog
from datetime import datetime

class MessengerClient:
    def __init__(self, host='localhost', port=5555):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.host = host
        self.port = port
        self.nickname = None
        
    def connect(self):
        try:
            self.client.connect((self.host, self.port))
            print("Connected to server")
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def receive(self, message_callback):
        """Listen for incoming messages"""
        while True:
            try:
                message = self.client.recv(1024).decode('utf-8')
                if message:
                    message_callback(message)
            except:
                print("Error receiving message")
                self.client.close()
                break
    
    def send_message(self, message):
        """Send a message to the server"""
        try:
            self.client.send(message.encode('utf-8'))
        except:
            print("Error sending message")
    
    def set_nickname(self, nickname):
        """Set user nickname"""
        self.nickname = nickname
        self.send_message(f"NICK:{nickname}")

class MessengerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AIM Messenger")
        self.client = MessengerClient()
        
        self.setup_gui()
        
    def setup_gui(self):
        # Chat display area
        self.chat_area = scrolledtext.ScrolledText(self.root, width=50, height=20)
        self.chat_area.pack(padx=20, pady=5)
        self.chat_area.config(state='disabled')
        
        # Message input
        self.msg_entry = tk.Entry(self.root, width=40)
        self.msg_entry.pack(padx=20, pady=5)
        self.msg_entry.bind("<Return>", self.send_message)
        
        # Send button
        send_btn = tk.Button(self.root, text="Send", command=self.send_message)
        send_btn.pack(pady=5)
        
        # Connect to server
        if self.client.connect():
            self.get_nickname()
            # Start receiving thread
            receive_thread = threading.Thread(target=self.client.receive, args=(self.display_message,))
            receive_thread.daemon = True
            receive_thread.start()
    
    def get_nickname(self):
        nickname = simpledialog.askstring("Nickname", "Choose a nickname:", parent=self.root)
        if nickname:
            self.client.set_nickname(nickname)
    
    def send_message(self, event=None):
        message = self.msg_entry.get()
        if message:
            full_message = f"{self.client.nickname}: {message}"
            self.client.send_message(full_message)
            self.msg_entry.delete(0, tk.END)
    
    def display_message(self, message):
        self.chat_area.config(state='normal')
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.chat_area.insert(tk.END, f"[{timestamp}] {message}\n")
        self.chat_area.config(state='disabled')
        self.chat_area.see(tk.END)
    
    def run(self):
        self.root.mainloop()

# Simple server implementation
class MessengerServer:
    def __init__(self, host='localhost', port=5555):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind((host, port))
        self.server.listen()
        self.clients = []
        self.nicknames = []
    
    def broadcast(self, message):
        for client in self.clients:
            try:
                client.send(message.encode('utf-8'))
            except:
                self.remove_client(client)
    
    def remove_client(self, client):
        index = self.clients.index(client)
        self.clients.remove(client)
        client.close()
        nickname = self.nicknames[index]
        self.nicknames.remove(nickname)
        self.broadcast(f"{nickname} left the chat!")
    
    def handle_client(self, client):
        while True:
            try:
                message = client.recv(1024).decode('utf-8')
                if message.startswith("NICK:"):
                    nickname = message[5:]
                    self.nicknames.append(nickname)
                    self.clients.append(client)
                    self.broadcast(f"{nickname} joined the chat!")
                else:
                    self.broadcast(message)
            except:
                self.remove_client(client)
                break
    
    def run(self):
        print("Server started...")
        while True:
            client, address = self.server.accept()
            print(f"Connected with {str(address)}")
            
            thread = threading.Thread(target=self.handle_client, args=(client,))
            thread.start()

if __name__ == "__main__":
    # To run server: python script.py server
    # To run client: python script.py
    
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "server":
        server = MessengerServer()
        server.run()
    else:
        app = MessengerGUI()
        app.run()
