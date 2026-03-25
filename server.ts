import express from 'express';
import { createServer } from 'http';
import { Server } from 'socket.io';
import path from 'path';
import { fileURLToPath } from 'url';
import { createServer as createViteServer } from 'vite';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function startServer() {
  const app = express();
  const httpServer = createServer(app);
  const io = new Server(httpServer, {
    cors: {
      origin: "*",
      methods: ["GET", "POST"]
    }
  });

  const PORT = 3000;

  // Store player states
  const players = new Map();
  let startTimeout: NodeJS.Timeout | null = null;

  io.on('connection', (socket) => {
    console.log('Player connected:', socket.id);

    socket.on('join', (playerData) => {
      players.set(socket.id, { ...playerData, id: socket.id, isReady: false });
      io.emit('players_update', Array.from(players.values()));
      
      // If someone joins, cancel any pending start
      if (startTimeout) {
        clearTimeout(startTimeout);
        startTimeout = null;
        io.emit('game_start_cancelled');
      }
    });

    socket.on('toggle_ready', () => {
      const player = players.get(socket.id);
      if (player) {
        player.isReady = !player.isReady;
        io.emit('players_update', Array.from(players.values()));

        // Check if all players are ready
        const allReady = Array.from(players.values()).every(p => p.isReady);
        if (allReady && players.size > 0) {
          if (!startTimeout) {
            io.emit('game_starting', { countdown: 3 });
            startTimeout = setTimeout(() => {
              io.emit('start_game');
              startTimeout = null;
            }, 3000);
          }
        } else {
          // If not all ready, cancel any pending start
          if (startTimeout) {
            clearTimeout(startTimeout);
            startTimeout = null;
            io.emit('game_start_cancelled');
          }
        }
      }
    });

    socket.on('update_position', (positionData) => {
      const player = players.get(socket.id);
      if (player) {
        players.set(socket.id, { ...player, ...positionData });
        socket.broadcast.emit('player_moved', { id: socket.id, ...positionData });
      }
    });

    socket.on('disconnect', () => {
      console.log('Player disconnected:', socket.id);
      players.delete(socket.id);
      io.emit('player_left', socket.id);

      // If someone leaves, check if we should cancel the start
      if (startTimeout) {
        const allReady = Array.from(players.values()).every(p => p.isReady);
        if (!allReady || players.size === 0) {
          clearTimeout(startTimeout);
          startTimeout = null;
          io.emit('game_start_cancelled');
        }
      }
    });
  });

  // Vite middleware for development
  if (process.env.NODE_ENV !== 'production') {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), 'dist');
    app.use(express.static(distPath));
    app.get('*', (req, res) => {
      res.sendFile(path.join(distPath, 'index.html'));
    });
  }

  httpServer.listen(PORT, '0.0.0.0', () => {
    console.log(`Server running on http://localhost:${PORT}`);
  });
}

startServer();
