const WebSocket = require('ws');
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = 8080;

// Store all connected clients
const clients = new Map();
let clientId = 1;

// Create HTTP server to serve files
const server = http.createServer((req, res) => {
    if (req.url === '/' || req.url === '/index.html') {
        fs.readFile(path.join(__dirname, 'index.html'), (err, data) => {
            res.writeHead(200, { 'Content-Type': 'text/html' });
            res.end(data);
        });
    } else if (req.url === '/style.css') {
        fs.readFile(path.join(__dirname, 'style.css'), (err, data) => {
            res.writeHead(200, { 'Content-Type': 'text/css' });
            res.end(data);
        });
    } else {
        res.writeHead(404);
        res.end('Not found');
    }
});

// Create WebSocket server
const wss = new WebSocket.Server({ server });

// Function to broadcast to all clients
function broadcast(message, excludeClient = null) {
    clients.forEach((clientData, ws) => {
        if (ws !== excludeClient && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify(message));
        }
    });
}

// Function to get list of online users
function getUserList() {
    return Array.from(clients.values())
        .filter(client => client.nickname)
        .map(client => client.nickname);
}

wss.on('connection', (ws) => {
    const id = clientId++;
    clients.set(ws, { id, nickname: null });
    
    console.log(`✅ User ${id} connected! Total users: ${clients.size}`);
    
    // Send welcome message to this user only
    ws.send(JSON.stringify({
        type: 'system',
        data: 'Welcome to the chat! Set your nickname with /nick NAME'
    }));

    // Send current user list
    ws.send(JSON.stringify({
        type: 'users',
        data: getUserList()
    }));

    // Notify everyone that a new user joined
    broadcast({
        type: 'system',
        data: `A new user joined! Total users: ${clients.size}`
    }, ws);

    // Handle messages from client
    ws.on('message', (data) => {
        try {
            const message = JSON.parse(data);
            const clientData = clients.get(ws);
            
            if (message.text.startsWith('/nick ')) {
                // Handle nickname change
                const newNickname = message.text.substring(6).trim();
                const oldNickname = clientData.nickname;
                clientData.nickname = newNickname;
                
                // Notify this user
                ws.send(JSON.stringify({
                    type: 'system',
                    data: `Nickname set to: ${newNickname}`
                }));
                
                // Notify everyone about nickname change
                if (oldNickname) {
                    broadcast({
                        type: 'system',
                        data: `${oldNickname} changed nickname to ${newNickname}`
                    });
                } else {
                    broadcast({
                        type: 'system', 
                        data: `${newNickname} joined the chat!`
                    });
                }
                
                // Update user list for everyone
                broadcast({
                    type: 'users',
                    data: getUserList()
                });
                
            } else if (message.text.startsWith('/')) {
                // Handle other commands
                ws.send(JSON.stringify({
                    type: 'system',
                    data: 'Unknown command. Use /nick NAME to set your nickname'
                }));
            } else {
                // Handle regular messages
                const nickname = clientData.nickname || `User${clientData.id}`;
                console.log(`💬 ${nickname}: ${message.text}`);
                
                // Broadcast message to all users
                broadcast({
                    type: 'message',
                    data: `${nickname}: ${message.text}`
                });
            }
            
        } catch (error) {
            console.log('Error parsing message:', error);
        }
    });

    ws.on('close', () => {
        const clientData = clients.get(ws);
        console.log(`🔌 User ${clientData.id} disconnected`);
        
        // Notify everyone that user left
        if (clientData.nickname) {
            broadcast({
                type: 'system',
                data: `${clientData.nickname} left the chat`
            });
        }
        
        clients.delete(ws);
        
        // Update user list for remaining users
        broadcast({
            type: 'users',
            data: getUserList()
        });
    });

    ws.on('error', (error) => {
        console.log('WebSocket error:', error);
    });
});

server.listen(PORT, '0.0.0.0', () => {
    console.log(`🚀 Server running on http://localhost:${PORT}`);
    console.log(`🌐 Other computers can connect to your IP address on port ${PORT}`);
    console.log(`📡 Waiting for connections...`);
});