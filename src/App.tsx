import React, { useState, useEffect, useRef, Component, ErrorInfo, ReactNode } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Trophy, Heart, Gauge, Zap, Play, RotateCcw, Volume2, VolumeX, ShoppingBag, Check, Lock, LogIn, LogOut, User as UserIcon, List, Users } from 'lucide-react';
import Game from './components/Game';
import Leaderboard from './components/Leaderboard';
import { GameState, Upgrades, GameMode, PlayerState } from './types';
import { audioManager } from './lib/audio';
import { COLORS } from './constants';
import { 
  auth, db, googleProvider, signInWithPopup, signOut, onAuthStateChanged, 
  doc, getDoc, setDoc, onSnapshot, handleFirestoreError, OperationType, User 
} from './firebase';
import { io, Socket } from 'socket.io-client';

const DEFAULT_UPGRADES: Upgrades = {
  maxHealth: 100,
  healthLevel: 1,
  boostDuration: 180,
  boostLevel: 1,
  carColor: COLORS.PLAYER,
  ownedCarColors: [COLORS.PLAYER],
  fartColor: COLORS.FART,
  ownedFartColors: [COLORS.FART],
  startingSpeed: 0,
  magnetCount: 0,
  armorCount: 0,
  multiplierCount: 0,
  tireCount: 0,
  radarCount: 0,
  turboCount: 0,
  carType: 'classic',
  ownedCarTypes: ['classic'],
  licensePlate: 'PRO-247',
  licensePlateOwned: false
};

function AppContent() {
  const [gameState, setGameState] = useState<GameState>(GameState.START);
  const gameStateRef = useRef<GameState>(GameState.START);
  const [gameMode, setGameMode] = useState<GameMode>(GameMode.NORMAL);
  const [user, setUser] = useState<User | null>(null);
  const [isAuthReady, setIsAuthReady] = useState(false);
  const [highScore, setHighScore] = useState(0);
  const [totalBottles, setTotalBottles] = useState(0);
  const [upgrades, setUpgrades] = useState<Upgrades>(DEFAULT_UPGRADES);
  const [otherPlayers, setOtherPlayers] = useState<PlayerState[]>([]);
  const [localPlayer, setLocalPlayer] = useState<PlayerState | null>(null);
  const [countdown, setCountdown] = useState<number | null>(null);
  const socketRef = useRef<Socket | null>(null);
  const [showLeaderboard, setShowLeaderboard] = useState(false);

  useEffect(() => {
    gameStateRef.current = gameState;
  }, [gameState]);

  const [stats, setStats] = useState({
    score: 0,
    health: 100,
    speed: 0,
    boost: 0
  });

  useEffect(() => {
    if (countdown !== null && countdown > 0) {
      const timer = setTimeout(() => {
        setCountdown(countdown - 1);
      }, 1000);
      return () => clearTimeout(timer);
    }
  }, [countdown]);
  useEffect(() => {
    if (gameMode === GameMode.MULTIPLAYER && (gameState === GameState.PLAYING || gameState === GameState.LOBBY)) {
      if (!socketRef.current) {
        socketRef.current = io();
        
        socketRef.current.on('connect', () => {
          socketRef.current?.emit('join', {
            name: user?.displayName || 'Gast',
            color: upgrades.carColor,
            carType: upgrades.carType,
            licensePlate: upgrades.licensePlate,
            licensePlateOwned: upgrades.licensePlateOwned,
            fartColor: upgrades.fartColor
          });
        });

        socketRef.current.on('players_update', (players: PlayerState[]) => {
          const me = players.find(p => p.id === socketRef.current?.id);
          if (me) setLocalPlayer(me);
          setOtherPlayers(players.filter(p => p.id !== socketRef.current?.id));
        });

        socketRef.current.on('player_moved', (data: Partial<PlayerState> & { id: string }) => {
          setOtherPlayers(prev => prev.map(p => p.id === data.id ? { ...p, ...data } : p));
        });

        socketRef.current.on('player_left', (id: string) => {
          setOtherPlayers(prev => prev.filter(p => p.id !== id));
        });

        socketRef.current.on('game_starting', ({ countdown }: { countdown: number }) => {
          setCountdown(countdown);
        });

        socketRef.current.on('game_start_cancelled', () => {
          setCountdown(null);
        });

        socketRef.current.on('start_game', () => {
          setCountdown(null);
          setGameState(GameState.PLAYING);
        });
      }
    } else {
      if (socketRef.current) {
        socketRef.current.disconnect();
        socketRef.current = null;
        setOtherPlayers([]);
        setLocalPlayer(null);
        setCountdown(null);
      }
    }

    return () => {
      if (socketRef.current) {
        socketRef.current.disconnect();
        socketRef.current = null;
      }
    };
  }, [gameMode, gameState, user, upgrades]);

  const handlePositionUpdate = (pos: { x: number, y: number, lane: number, isFarting: boolean }) => {
    if (gameMode === GameMode.MULTIPLAYER && socketRef.current) {
      socketRef.current.emit('update_position', pos);
    }
  };
  const [volume, setVolume] = useState(0.4);

  // Auth Listener
  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, (currentUser) => {
      setUser(currentUser);
      setIsAuthReady(true);
    });
    return () => unsubscribe();
  }, []);

  // Sync with Firestore
  useEffect(() => {
    if (!isAuthReady || !user) {
      // Load from localStorage if not logged in
      const savedHighScore = localStorage.getItem('promille_highscore');
      if (savedHighScore) setHighScore(parseInt(savedHighScore));
      
      const savedTotal = localStorage.getItem('promille_total_bottles');
      if (savedTotal) setTotalBottles(parseInt(savedTotal));
      
      const savedUpgrades = localStorage.getItem('promille_upgrades');
      if (savedUpgrades) setUpgrades(JSON.parse(savedUpgrades));
      return;
    }

    // Load from Firestore
    const userDocRef = doc(db, 'users', user.uid);
    const unsubscribe = onSnapshot(userDocRef, (snapshot) => {
      if (snapshot.exists()) {
        const data = snapshot.data();
        setHighScore(data.highScore || 0);
        setTotalBottles(data.totalBottles || 0);
        setUpgrades(data.upgrades || DEFAULT_UPGRADES);
      } else {
        // Initialize new user profile
        const initialProfile = {
          uid: user.uid,
          email: user.email,
          displayName: user.displayName,
          highScore: 0,
          totalBottles: 0,
          upgrades: DEFAULT_UPGRADES,
          lastUpdated: new Date()
        };
        setDoc(userDocRef, initialProfile).catch(err => handleFirestoreError(err, OperationType.WRITE, 'users'));
      }
    }, (error) => {
      handleFirestoreError(error, OperationType.GET, 'users');
    });

    return () => unsubscribe();
  }, [user, isAuthReady]);

  // Save to Firestore or localStorage
  const saveProgress = async (newHighScore: number, newTotalBottles: number, newUpgrades: Upgrades) => {
    if (user) {
      const userDocRef = doc(db, 'users', user.uid);
      const currentMonth = new Date().toISOString().slice(0, 7);
      const leaderboardDocRef = doc(db, 'leaderboards', 'monthly', currentMonth, user.uid);
      try {
        // Update user profile
        await setDoc(userDocRef, {
          highScore: newHighScore,
          totalBottles: newTotalBottles,
          upgrades: newUpgrades,
          lastUpdated: new Date()
        }, { merge: true });

        // Update leaderboard if high score changed or it's the first time
        if (newHighScore > 0) {
          const leaderboardData: any = {
            displayName: user.displayName || 'Anonym',
            score: newHighScore,
            updatedAt: new Date()
          };
          
          if (user.photoURL) {
            leaderboardData.photoURL = user.photoURL;
          }

          // We use setDoc with merge: true, so it works for both create and update
          // The rules will prevent updating with a lower score
          await setDoc(leaderboardDocRef, leaderboardData, { merge: true });
        }
      } catch (err) {
        handleFirestoreError(err, OperationType.WRITE, 'users');
      }
    } else {
      localStorage.setItem('promille_highscore', newHighScore.toString());
      localStorage.setItem('promille_total_bottles', newTotalBottles.toString());
      localStorage.setItem('promille_upgrades', JSON.stringify(newUpgrades));
    }
  };

  useEffect(() => {
    const savedVolume = localStorage.getItem('promille_volume');
    if (savedVolume) {
      const v = parseFloat(savedVolume);
      setVolume(v);
      audioManager.setVolume(v);
    }
  }, []);

  useEffect(() => {
    localStorage.setItem('promille_volume', volume.toString());
    audioManager.setVolume(volume);
  }, [volume]);

  useEffect(() => {
    if (gameState === GameState.START || gameState === GameState.GAMEOVER || gameState === GameState.SHOP || gameState === GameState.LOBBY) {
      audioManager.playMenuMusic();
    } else {
      audioManager.stopMenuMusic();
    }
  }, [gameState]);

  // Handle first interaction to start music (browser policy)
  useEffect(() => {
    const handleFirstInteraction = () => {
      // Synchronously resume audio context on first user interaction
      audioManager.resume();
      
      if (gameStateRef.current === GameState.START || gameStateRef.current === GameState.GAMEOVER || gameStateRef.current === GameState.SHOP || gameStateRef.current === GameState.LOBBY) {
        audioManager.playMenuMusic();
      }
      window.removeEventListener('click', handleFirstInteraction);
      window.removeEventListener('touchstart', handleFirstInteraction);
    };
    window.addEventListener('click', handleFirstInteraction);
    window.addEventListener('touchstart', handleFirstInteraction);
    return () => {
      window.removeEventListener('click', handleFirstInteraction);
      window.removeEventListener('touchstart', handleFirstInteraction);
    };
  }, []);

  const [gameOverReason, setGameOverReason] = useState<'crash' | 'arrest' | 'secure_exit'>('crash');
  const [penaltyAmount, setPenaltyAmount] = useState(0);

  const handleGameOver = (finalScore: number, reason: 'crash' | 'arrest' | 'secure_exit' = 'crash') => {
    setGameState(GameState.GAMEOVER);
    setGameOverReason(reason);
    
    let newTotal = totalBottles + finalScore;
    let penalty = 0;
    let finalUpgrades = { ...upgrades };
    
    if (reason === 'secure_exit') {
      // Success! No penalty, keep everything
      penalty = 0;
    } else if (gameMode === GameMode.HARDCORE) {
      // Hardcore: Lose everything on any loss
      penalty = newTotal;
      newTotal = 0;
      finalUpgrades = { ...DEFAULT_UPGRADES };
      setUpgrades(finalUpgrades);
    } else if (reason === 'arrest') {
      // Normal: Only lose 50% on arrest
      penalty = Math.floor(newTotal / 2);
      newTotal -= penalty;
    }
    
    setPenaltyAmount(penalty);
    setTotalBottles(newTotal);
    const newHighScore = finalScore > highScore ? finalScore : highScore;
    
    if (finalScore > highScore) {
      setHighScore(finalScore);
    }
    
    saveProgress(newHighScore, newTotal, finalUpgrades);
  };

  const startGame = () => {
    audioManager.resume();
    audioManager.stopMenuMusic();
    setStats({ score: 0, health: 100, speed: 0, boost: 0 });
    
    // Consume one-time items
    const newUpgrades = { ...upgrades };
    const activePowerups = {
      magnet: newUpgrades.magnetCount > 0,
      armor: newUpgrades.armorCount > 0,
      multiplier: newUpgrades.multiplierCount > 0,
      tire: newUpgrades.tireCount > 0,
      radar: newUpgrades.radarCount > 0,
      turbo: newUpgrades.turboCount > 0
    };

    if (activePowerups.magnet) newUpgrades.magnetCount--;
    if (activePowerups.armor) newUpgrades.armorCount--;
    if (activePowerups.multiplier) newUpgrades.multiplierCount--;
    if (activePowerups.tire) newUpgrades.tireCount--;
    if (activePowerups.radar) newUpgrades.radarCount--;
    if (activePowerups.turbo) newUpgrades.turboCount--;

    setUpgrades(newUpgrades);
    saveProgress(highScore, totalBottles, newUpgrades);
    
    if (gameMode === GameMode.MULTIPLAYER) {
      setGameState(GameState.LOBBY);
    } else {
      setGameState(GameState.PLAYING);
    }
    setGameActivePowerups(activePowerups);
  };

  const [gameActivePowerups, setGameActivePowerups] = useState({
    magnet: false,
    armor: false,
    multiplier: false,
    tire: false,
    radar: false,
    turbo: false
  });

  const handleLogin = async () => {
    try {
      await signInWithPopup(auth, googleProvider);
    } catch (error) {
      console.error("Login failed", error);
    }
  };

  const handleLogout = async () => {
    try {
      await signOut(auth);
    } catch (error) {
      console.error("Logout failed", error);
    }
  };

  return (
    <div className="relative w-full h-screen flex items-center justify-center bg-zinc-950 overflow-hidden select-none">
      {/* Game Canvas Container */}
      <div className="relative aspect-square h-full max-h-screen shadow-2xl border-x border-zinc-800">
        {gameState === GameState.PLAYING && (
          <Game 
            onGameOver={handleGameOver} 
            onUpdate={setStats} 
            upgrades={upgrades} 
            gameMode={gameMode}
            activePowerups={gameActivePowerups}
            otherPlayers={otherPlayers}
            onPositionUpdate={handlePositionUpdate}
          />
        )}

        {/* Lobby Overlay */}
        {gameState === GameState.LOBBY && (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="absolute inset-0 bg-zinc-950/90 backdrop-blur-md z-50 flex flex-col items-center justify-center p-8"
          >
            <div className="w-full max-w-md bg-black/40 p-8 rounded-3xl border border-white/10">
              <h2 className="font-display text-4xl text-white mb-6 text-center">MULTIPLAYER LOBBY</h2>
              
              <div className="space-y-4 mb-8 max-h-64 overflow-y-auto pr-2">
                {/* Local Player */}
                {localPlayer && (
                  <div className="flex items-center justify-between bg-white/5 p-4 rounded-2xl border border-white/20">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full border-2" style={{ borderColor: localPlayer.color, backgroundColor: localPlayer.color + '44' }} />
                      <span className="text-white font-bold">{localPlayer.name} (Du)</span>
                    </div>
                    {localPlayer.isReady ? (
                      <span className="text-green-400 text-xs font-bold uppercase tracking-widest flex items-center gap-1">
                        <Check className="w-4 h-4" /> BEREIT
                      </span>
                    ) : (
                      <span className="text-zinc-500 text-xs font-bold uppercase tracking-widest">WARTET...</span>
                    )}
                  </div>
                )}

                {/* Other Players */}
                {otherPlayers.map(p => (
                  <div key={p.id} className="flex items-center justify-between bg-black/20 p-4 rounded-2xl border border-white/5">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full border-2" style={{ borderColor: p.color, backgroundColor: p.color + '44' }} />
                      <span className="text-zinc-300">{p.name}</span>
                    </div>
                    {p.isReady ? (
                      <span className="text-green-400 text-xs font-bold uppercase tracking-widest flex items-center gap-1">
                        <Check className="w-4 h-4" /> BEREIT
                      </span>
                    ) : (
                      <span className="text-zinc-500 text-xs font-bold uppercase tracking-widest">WARTET...</span>
                    )}
                  </div>
                ))}

                {otherPlayers.length === 0 && (
                  <div className="text-center py-4 text-zinc-500 text-sm italic">
                    Warte auf weitere Spieler...
                  </div>
                )}
              </div>

              {countdown !== null ? (
                <div className="text-center">
                  <div className="text-zinc-400 text-xs uppercase tracking-widest mb-2">Spiel startet in</div>
                  <div className="font-display text-7xl text-blue-500 animate-pulse">{countdown}</div>
                </div>
              ) : (
                <button 
                  onClick={() => socketRef.current?.emit('toggle_ready')}
                  className={`w-full py-4 rounded-full font-display text-2xl transition-all ${
                    localPlayer?.isReady 
                    ? 'bg-zinc-800 text-zinc-400 border border-white/10' 
                    : 'bg-blue-600 text-white shadow-[0_0_20px_rgba(37,99,235,0.4)] hover:bg-blue-500'
                  }`}
                >
                  {localPlayer?.isReady ? 'BEREIT!' : 'BEREIT MACHEN'}
                </button>
              )}

              <button 
                onClick={() => setGameState(GameState.START)}
                className="w-full mt-4 py-2 text-zinc-500 hover:text-white transition-colors text-xs uppercase tracking-widest"
              >
                Verlassen
              </button>
            </div>
          </motion.div>
        )}
        {/* HUD Overlay */}
        {gameState === GameState.PLAYING && (
          <div className="absolute top-0 left-0 w-full p-6 flex justify-between items-start pointer-events-none">
            <div className="flex flex-col gap-2">
              <div className="flex items-center gap-3 bg-black/50 backdrop-blur-md px-4 py-2 rounded-full border border-white/10">
                <Trophy className="w-5 h-5 text-yellow-400" />
                <span className="font-display text-xl">{stats.score}</span>
              </div>
              <div className="flex items-center gap-3 bg-black/50 backdrop-blur-md px-4 py-2 rounded-full border border-white/10">
                <Gauge className="w-5 h-5 text-blue-400" />
                <span className="font-display text-xl">{stats.speed} km/h</span>
              </div>
            </div>

            <div className="flex flex-col items-end gap-4">
              <div className="w-48 h-4 bg-black/50 rounded-full overflow-hidden border border-white/10">
                <motion.div 
                  className="h-full bg-red-500"
                  initial={{ width: '100%' }}
                  animate={{ width: `${(stats.health / upgrades.maxHealth) * 100}%` }}
                />
              </div>
              {stats.boost > 0 && (
                <div className="flex items-center gap-2">
                  <Zap className="w-6 h-6 text-green-400 animate-pulse" />
                  <div className="w-32 h-2 bg-black/50 rounded-full overflow-hidden border border-white/10">
                    <motion.div 
                      className="h-full bg-green-400"
                      animate={{ width: `${stats.boost}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Active Powerups HUD */}
              <div className="flex flex-wrap justify-end gap-2 mt-2 max-w-[200px]">
                {gameActivePowerups.magnet && (
                  <div className="bg-black/40 backdrop-blur-md p-2 rounded-lg border border-white/10 flex items-center gap-2">
                    <span className="text-lg">🧲</span>
                  </div>
                )}
                {gameActivePowerups.armor && (
                  <div className="bg-black/40 backdrop-blur-md p-2 rounded-lg border border-white/10 flex items-center gap-2">
                    <span className="text-lg">🛡️</span>
                  </div>
                )}
                {gameActivePowerups.multiplier && (
                  <div className="bg-black/40 backdrop-blur-md p-2 rounded-lg border border-white/10 flex items-center gap-2">
                    <span className="text-lg">💰</span>
                  </div>
                )}
                {gameActivePowerups.tire && (
                  <div className="bg-black/40 backdrop-blur-md p-2 rounded-lg border border-white/10 flex items-center gap-2">
                    <span className="text-lg">🛞</span>
                  </div>
                )}
                {gameActivePowerups.radar && (
                  <div className="bg-black/40 backdrop-blur-md p-2 rounded-lg border border-white/10 flex items-center gap-2">
                    <span className="text-lg">🚨</span>
                  </div>
                )}
                {gameActivePowerups.turbo && (
                  <div className="bg-black/40 backdrop-blur-md p-2 rounded-lg border border-white/10 flex items-center gap-2">
                    <span className="text-lg">🚀</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Start Screen */}
        <AnimatePresence>
          {gameState === GameState.START && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 flex flex-col items-center justify-center p-8 text-center overflow-hidden"
            >
              {/* Background Image */}
              <div className="absolute inset-0 z-0">
                <img 
                  src="/menu-bg.jpg" 
                  alt="Highway Background"
                  className="w-full h-full object-cover"
                  onError={(e) => {
                    // Fallback if user hasn't uploaded their image yet
                    (e.target as HTMLImageElement).src = "https://images.unsplash.com/photo-1519608487953-e999c86e7455?q=80&w=2070&auto=format&fit=crop";
                  }}
                  referrerPolicy="no-referrer"
                />
                <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/40 to-black/80 backdrop-blur-[2px]" />
              </div>

              {/* User Profile / Login */}
              <div className="absolute top-6 right-6 z-20">
                {user ? (
                  <div className="flex items-center gap-3 bg-black/40 backdrop-blur-md p-2 pl-4 rounded-full border border-white/10">
                    <div className="flex flex-col items-end">
                      <span className="text-white text-xs font-medium">{user.displayName}</span>
                      <button onClick={handleLogout} className="text-zinc-400 text-[10px] hover:text-white transition-colors uppercase tracking-widest">Abmelden</button>
                    </div>
                    {user.photoURL ? (
                      <img src={user.photoURL} alt="Profile" className="w-10 h-10 rounded-full border border-white/20" referrerPolicy="no-referrer" />
                    ) : (
                      <div className="w-10 h-10 rounded-full bg-zinc-800 flex items-center justify-center border border-white/20">
                        <UserIcon className="w-5 h-5 text-zinc-400" />
                      </div>
                    )}
                  </div>
                ) : (
                  <button 
                    onClick={handleLogin}
                    className="flex items-center gap-2 bg-white/10 hover:bg-white/20 backdrop-blur-md px-4 py-2 rounded-full border border-white/10 text-white text-sm transition-all"
                  >
                    <LogIn className="w-4 h-4" />
                    Login für Cloud-Save
                  </button>
                )}
              </div>

              <div className="relative z-10 flex flex-col items-center">
                <motion.h1 
                  initial={{ y: -50 }}
                  animate={{ y: 0 }}
                  className="font-display text-7xl md:text-8xl mb-2 text-white drop-shadow-[0_5px_15px_rgba(0,0,0,0.5)]"
                >
                  GAS & GASE
                </motion.h1>
                <p className="font-display text-xl mb-8 text-zinc-300 italic">Der Promille-Highway</p>
                
                <div className="grid grid-cols-2 gap-8 mb-12">
                  <div className="flex flex-col items-center gap-2">
                    <div className="w-12 h-12 bg-yellow-400/20 rounded-xl flex items-center justify-center border border-yellow-400/50 backdrop-blur-md">
                      <Trophy className="text-yellow-400" />
                    </div>
                    <span className="text-xs uppercase tracking-widest text-zinc-300">Bier sammeln</span>
                  </div>
                  <div className="flex flex-col items-center gap-2">
                    <div className="w-12 h-12 bg-green-400/20 rounded-xl flex items-center justify-center border border-green-400/50 backdrop-blur-md">
                      <Zap className="text-green-400" />
                    </div>
                    <span className="text-xs uppercase tracking-widest text-zinc-300">Bohnen Turbo</span>
                  </div>
                </div>

                <div className="flex flex-col gap-4 w-full max-w-xs">
                  {/* Mode Selection */}
                  <div className="flex gap-2 p-1 bg-black/40 backdrop-blur-md rounded-2xl border border-white/10 mb-2">
                    <button 
                      onClick={() => setGameMode(GameMode.NORMAL)}
                      className={`flex-1 py-2 rounded-xl text-xs font-display transition-all ${gameMode === GameMode.NORMAL ? 'bg-white text-black' : 'text-zinc-500 hover:text-zinc-300'}`}
                    >
                      NORMAL
                    </button>
                    <button 
                      onClick={() => setGameMode(GameMode.HARDCORE)}
                      className={`flex-1 py-2 rounded-xl text-xs font-display transition-all ${gameMode === GameMode.HARDCORE ? 'bg-red-600 text-white shadow-[0_0_15px_rgba(220,38,38,0.5)]' : 'text-zinc-500 hover:text-zinc-300'}`}
                    >
                      HARDCORE
                    </button>
                    <button 
                      onClick={() => setGameMode(GameMode.MULTIPLAYER)}
                      className={`flex-1 py-2 rounded-xl text-xs font-display transition-all flex items-center justify-center gap-1 ${gameMode === GameMode.MULTIPLAYER ? 'bg-blue-600 text-white shadow-[0_0_15px_rgba(37,99,235,0.5)]' : 'text-zinc-500 hover:text-zinc-300'}`}
                    >
                      <Users className="w-3 h-3" />
                      MULTI
                    </button>
                  </div>

                  <button 
                    onClick={startGame}
                    className="group relative px-16 py-5 bg-white text-red-950 hover:bg-zinc-200 transition-all rounded-full font-display text-3xl flex items-center gap-3 shadow-2xl"
                  >
                    <Play className="fill-current w-8 h-8" />
                    STARTEN
                    <div className="absolute -inset-1 bg-white rounded-full blur opacity-20 group-hover:opacity-40 transition-opacity" />
                  </button>

                  <button 
                    onClick={() => setGameState(GameState.SHOP)}
                    className="group relative px-16 py-4 bg-zinc-800 text-white hover:bg-zinc-700 transition-all rounded-full font-display text-xl flex items-center justify-center gap-3 border border-white/10"
                  >
                    <ShoppingBag className="w-6 h-6" />
                    SHOP
                  </button>

                  <button 
                    onClick={() => setShowLeaderboard(true)}
                    className="group relative px-16 py-4 bg-zinc-900/50 text-white hover:bg-zinc-800 transition-all rounded-full font-display text-xl flex items-center justify-center gap-3 border border-white/10 backdrop-blur-md"
                  >
                    <List className="w-6 h-6 text-yellow-400" />
                    BESTENLISTE
                  </button>
                </div>

                {/* Volume Slider */}
                <div className="mt-8 flex items-center gap-4 bg-black/40 backdrop-blur-md px-6 py-3 rounded-2xl border border-white/10">
                  {volume === 0 ? <VolumeX className="text-zinc-500" /> : <Volume2 className="text-zinc-400" />}
                  <input 
                    type="range" 
                    min="0" 
                    max="1" 
                    step="0.01" 
                    value={volume}
                    onChange={(e) => setVolume(parseFloat(e.target.value))}
                    className="w-32 h-1.5 bg-zinc-700 rounded-lg appearance-none cursor-pointer accent-white"
                  />
                  <span className="text-xs font-mono text-zinc-400 w-8">{Math.round(volume * 100)}%</span>
                </div>

                {/* Stats */}
                <div className="mt-12 flex gap-8 items-center">
                  {highScore > 0 && (
                    <div className="flex flex-col items-center">
                      <div className="text-zinc-500 text-[10px] uppercase tracking-widest mb-1">Rekord</div>
                      <div className="font-display text-3xl text-yellow-400">{highScore}</div>
                    </div>
                  )}
                  <div className="flex flex-col items-center">
                    <div className="text-zinc-500 text-[10px] uppercase tracking-widest mb-1">Gesamt 🍻</div>
                    <div className="font-display text-3xl text-white">{totalBottles}</div>
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Shop Screen */}
        <AnimatePresence>
          {gameState === GameState.SHOP && (
            <motion.div 
              initial={{ opacity: 0, x: 100 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -100 }}
              className="absolute inset-0 bg-zinc-950 flex flex-col p-8 overflow-y-auto"
            >
              <div className="flex justify-between items-center mb-8">
                <h2 className="font-display text-4xl text-white">TUNING SHOP</h2>
                <div className="flex items-center gap-2 bg-yellow-400/10 px-4 py-2 rounded-full border border-yellow-400/20">
                  <Trophy className="w-5 h-5 text-yellow-400" />
                  <span className="font-display text-xl text-yellow-400">{totalBottles}</span>
                </div>
              </div>

              <div className="flex flex-col gap-6 mb-12">
                {/* Health Upgrade */}
                <div className="bg-white/5 p-6 rounded-3xl border border-white/10 flex justify-between items-center">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="text-white font-display text-xl uppercase">STABILERE KARRE</h3>
                      <span className="text-[10px] bg-red-500/20 text-red-400 px-2 py-0.5 rounded-full border border-red-500/30 font-mono">
                        LVL {upgrades.healthLevel || 1}
                      </span>
                    </div>
                    <p className="text-zinc-500 text-sm">Mehr Gesundheit (Max: {upgrades.maxHealth})</p>
                  </div>
                  <button 
                    disabled={totalBottles < (500 * (upgrades.healthLevel || 1)) || (upgrades.healthLevel || 1) >= 10}
                    onClick={() => {
                      const currentLevel = upgrades.healthLevel || 1;
                      const price = 500 * currentLevel;
                      const newTotal = totalBottles - price;
                      const newUpgrades = { 
                        ...upgrades, 
                        maxHealth: upgrades.maxHealth + 20,
                        healthLevel: currentLevel + 1
                      };
                      setTotalBottles(newTotal);
                      setUpgrades(newUpgrades);
                      saveProgress(highScore, newTotal, newUpgrades);
                      audioManager.playBeer(); // Use beer sound as feedback
                    }}
                    className="px-6 py-3 bg-yellow-400 text-black rounded-full font-bold disabled:opacity-30 disabled:grayscale transition-all"
                  >
                    {(upgrades.healthLevel || 1) >= 10 ? 'MAX' : `${500 * (upgrades.healthLevel || 1)} 🍻`}
                  </button>
                </div>

                {/* Boost Upgrade */}
                <div className="bg-white/5 p-6 rounded-3xl border border-white/10 flex justify-between items-center">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="text-white font-display text-xl uppercase">BOHNEN-POWER</h3>
                      <span className="text-[10px] bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full border border-green-500/30 font-mono">
                        LVL {upgrades.boostLevel || 1}
                      </span>
                    </div>
                    <p className="text-zinc-500 text-sm">Längerer Turbo-Boost</p>
                  </div>
                  <button 
                    disabled={totalBottles < (300 * (upgrades.boostLevel || 1)) || (upgrades.boostLevel || 1) >= 10}
                    onClick={() => {
                      const currentLevel = upgrades.boostLevel || 1;
                      const price = 300 * currentLevel;
                      const newTotal = totalBottles - price;
                      const newUpgrades = { 
                        ...upgrades, 
                        boostDuration: upgrades.boostDuration + 60,
                        boostLevel: currentLevel + 1
                      };
                      setTotalBottles(newTotal);
                      setUpgrades(newUpgrades);
                      saveProgress(highScore, newTotal, newUpgrades);
                      audioManager.playFart(); // Use fart sound as feedback
                    }}
                    className="px-6 py-3 bg-yellow-400 text-black rounded-full font-bold disabled:opacity-30 disabled:grayscale transition-all"
                  >
                    {(upgrades.boostLevel || 1) >= 10 ? 'MAX' : `${300 * (upgrades.boostLevel || 1)} 🍻`}
                  </button>
                </div>

                {/* Colors */}
                <div className="bg-white/5 p-6 rounded-3xl border border-white/10">
                  <h3 className="text-white font-display text-xl mb-4 uppercase">LACKIERUNG (200 🍻)</h3>
                  <div className="flex flex-wrap gap-4">
                    {['#E74C3C', '#3498DB', '#F1C40F', '#9B59B6', '#2ECC71'].map(color => {
                      const isOwned = upgrades.ownedCarColors?.includes(color);
                      const isSelected = upgrades.carColor === color;
                      
                      return (
                        <button
                          key={color}
                          disabled={!isOwned && totalBottles < 200}
                          onClick={() => {
                            if (isOwned) {
                              const newUpgrades = { ...upgrades, carColor: color };
                              setUpgrades(newUpgrades);
                              saveProgress(highScore, totalBottles, newUpgrades);
                            } else {
                              const newTotal = totalBottles - 200;
                              const newUpgrades = { 
                                ...upgrades, 
                                carColor: color,
                                ownedCarColors: [...(upgrades.ownedCarColors || []), color]
                              };
                              setTotalBottles(newTotal);
                              setUpgrades(newUpgrades);
                              saveProgress(highScore, newTotal, newUpgrades);
                              audioManager.playBeer();
                            }
                          }}
                          className={`relative w-12 h-12 rounded-full border-4 transition-all flex items-center justify-center ${isSelected ? 'border-white scale-110' : 'border-transparent opacity-80 hover:opacity-100 hover:scale-105'}`}
                          style={{ backgroundColor: color }}
                        >
                          {!isOwned && <Lock className="w-4 h-4 text-black/50" />}
                          {isSelected && <Check className="w-5 h-5 text-white drop-shadow-md" />}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Fart Colors */}
                <div className="bg-white/5 p-6 rounded-3xl border border-white/10">
                  <h3 className="text-white font-display text-xl mb-4 uppercase">BUNTE BOHNEN-WOLKEN (150 🍻)</h3>
                  <div className="flex flex-wrap gap-4">
                    {['#2ECC71', '#3498DB', '#F1C40F', '#E74C3C', '#9B59B6', '#FFFFFF'].map(color => {
                      const isOwned = upgrades.ownedFartColors?.includes(color);
                      const isSelected = upgrades.fartColor === color;

                      return (
                        <button
                          key={color}
                          disabled={!isOwned && totalBottles < 150}
                          onClick={() => {
                            if (isOwned) {
                              const newUpgrades = { ...upgrades, fartColor: color };
                              setUpgrades(newUpgrades);
                              saveProgress(highScore, totalBottles, newUpgrades);
                            } else {
                              const newTotal = totalBottles - 150;
                              const newUpgrades = { 
                                ...upgrades, 
                                fartColor: color,
                                ownedFartColors: [...(upgrades.ownedFartColors || []), color]
                              };
                              setTotalBottles(newTotal);
                              setUpgrades(newUpgrades);
                              saveProgress(highScore, newTotal, newUpgrades);
                              audioManager.playFart();
                            }
                          }}
                          className={`relative w-12 h-12 rounded-full border-4 transition-all flex items-center justify-center ${isSelected ? 'border-white scale-110' : 'border-transparent opacity-80 hover:opacity-100 hover:scale-105'}`}
                          style={{ backgroundColor: color }}
                        >
                          {!isOwned && <Lock className="w-4 h-4 text-black/50" />}
                          {isSelected && <Check className="w-5 h-5 text-white drop-shadow-md" />}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Car Types Section */}
                <div className="mt-8">
                  <h2 className="font-display text-3xl text-white mb-6">FAHRZEUG-TYPEN</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {[
                      { id: 'classic', name: 'Klassiker 🚗', desc: 'Die Standard-Karre', price: 0 },
                      { id: 'sport', name: 'Sportwagen 🏎️', desc: 'Flach & Windschnittig', price: 1000 },
                      { id: 'truck', name: 'Lieferwagen 🚐', desc: 'Viel Platz für Bier', price: 1500 },
                      { id: 'tractor', name: 'Traktor 🚜', desc: 'Ackergift auf dem Highway', price: 2000 },
                      { id: 'bus', name: 'Party-Bus 🚌', desc: 'Für die ganze Gang', price: 3000 },
                    ].map(item => {
                      const isOwned = (upgrades.ownedCarTypes || []).includes(item.id);
                      const isSelected = upgrades.carType === item.id;
                      
                      return (
                        <div key={item.id} className={`bg-white/5 p-4 rounded-2xl border transition-all flex justify-between items-center ${isSelected ? 'border-yellow-400' : 'border-white/10'}`}>
                          <div>
                            <div className="flex items-center gap-2">
                              <h4 className="text-white font-display text-lg">{item.name}</h4>
                              {isSelected && <span className="text-[10px] bg-yellow-400 text-black px-2 py-0.5 rounded-full font-bold">AKTIV</span>}
                            </div>
                            <p className="text-zinc-500 text-xs">{item.desc}</p>
                          </div>
                          <button 
                            disabled={!isOwned && totalBottles < item.price}
                            onClick={() => {
                              if (isOwned) {
                                const newUpgrades = { ...upgrades, carType: item.id };
                                setUpgrades(newUpgrades);
                                saveProgress(highScore, totalBottles, newUpgrades);
                              } else {
                                const newTotal = totalBottles - item.price;
                                const newUpgrades = { 
                                  ...upgrades, 
                                  carType: item.id,
                                  ownedCarTypes: [...(upgrades.ownedCarTypes || []), item.id]
                                };
                                setTotalBottles(newTotal);
                                setUpgrades(newUpgrades);
                                saveProgress(highScore, newTotal, newUpgrades);
                                audioManager.playBeer();
                              }
                            }}
                            className={`px-4 py-2 rounded-xl text-sm font-bold transition-all ${isOwned ? (isSelected ? 'bg-zinc-700 text-zinc-400 cursor-default' : 'bg-white text-black hover:bg-zinc-200') : 'bg-yellow-400 text-black hover:bg-yellow-300'}`}
                          >
                            {isOwned ? (isSelected ? 'AUSGEWÄHLT' : 'WÄHLEN') : `${item.price} 🍻`}
                          </button>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* License Plate Section */}
                <div className="mt-8 bg-white/5 p-6 rounded-3xl border border-white/10">
                  <h2 className="font-display text-3xl text-white mb-4">NUMMERNSCHILD</h2>
                  {!upgrades.licensePlateOwned ? (
                    <div className="flex flex-col items-center gap-4 py-4">
                      <div className="bg-white px-4 py-1 rounded flex items-center justify-center border-2 border-black min-w-[100px] opacity-50">
                        <span className="text-black font-bold font-mono text-lg tracking-widest">PRO-247</span>
                      </div>
                      <p className="text-zinc-400 text-center">Schalte das Nummernschild frei, um deinen eigenen Text zu setzen!</p>
                      <button 
                        disabled={totalBottles < 50}
                        onClick={() => {
                          const newTotal = totalBottles - 50;
                          const newUpgrades = { ...upgrades, licensePlateOwned: true };
                          setTotalBottles(newTotal);
                          setUpgrades(newUpgrades);
                          saveProgress(highScore, newTotal, newUpgrades);
                          audioManager.playBeer();
                        }}
                        className={`px-8 py-3 rounded-2xl font-bold text-lg transition-all ${totalBottles >= 50 ? 'bg-yellow-400 text-black hover:bg-yellow-300' : 'bg-zinc-800 text-zinc-500 cursor-not-allowed'}`}
                      >
                        FREISCHALTEN (50 🍻)
                      </button>
                    </div>
                  ) : (
                    <div className="flex flex-col gap-4">
                      <div className="flex gap-4">
                        <input 
                          type="text" 
                          maxLength={8}
                          value={upgrades.licensePlate || ''}
                          onChange={(e) => {
                            const newPlate = e.target.value.toUpperCase();
                            const newUpgrades = { ...upgrades, licensePlate: newPlate };
                            setUpgrades(newUpgrades);
                            saveProgress(highScore, totalBottles, newUpgrades);
                          }}
                          placeholder="DEIN TEXT"
                          className="flex-1 bg-black/40 border border-white/20 rounded-xl px-4 py-3 text-white font-display text-xl focus:outline-none focus:border-yellow-400 transition-colors"
                        />
                        <div className="bg-white px-4 py-1 rounded flex items-center justify-center border-2 border-black min-w-[100px]">
                          <span className="text-black font-bold font-mono text-lg tracking-widest">{upgrades.licensePlate || 'PRO-247'}</span>
                        </div>
                      </div>
                      <p className="text-zinc-500 text-xs italic">Max. 8 Zeichen. Wird hinten am Fahrzeug angezeigt.</p>
                    </div>
                  )}
                </div>

                {/* Consumables Section */}
                <div className="mt-8">
                  <h2 className="font-display text-3xl text-white mb-6">EINWEG-POWERUPS (30s / 1 RUN)</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {[
                      { id: 'magnetCount', name: 'Bier-Magnet 🧲', desc: 'Zieht Bier an (30s)', price: 550 },
                      { id: 'armorCount', name: 'Panzerung 🛡️', desc: 'Weniger Schaden (30s)', price: 600 },
                      { id: 'multiplierCount', name: 'Punkte-Multi 💰', desc: 'Doppelte Punkte (30s)', price: 750 },
                      { id: 'tireCount', name: 'Anti-Rutsch 🛞', desc: 'Kein Rutschen (Ganze Fahrt)', price: 120 },
                      { id: 'radarCount', name: 'Polizei-Radar 🚨', desc: 'Frühe Warnung (Ganze Fahrt)', price: 180 },
                      { id: 'turboCount', name: 'Turbo-Einspritzung 🚀', desc: 'Mehr Boost-Speed (Ganze Fahrt)', price: 250 },
                    ].map(item => (
                      <div key={item.id} className="bg-white/5 p-4 rounded-2xl border border-white/10 flex justify-between items-center">
                        <div>
                          <div className="flex items-center gap-2">
                            <h4 className="text-white font-display text-lg">{item.name}</h4>
                            <span className="text-[10px] bg-white/10 text-white px-2 py-0.5 rounded-full">
                              Vorrat: {upgrades[item.id as keyof Upgrades] || 0}
                            </span>
                          </div>
                          <p className="text-zinc-500 text-xs">{item.desc}</p>
                        </div>
                        <button 
                          disabled={totalBottles < item.price}
                          onClick={() => {
                            const newTotal = totalBottles - item.price;
                            const newUpgrades = { 
                              ...upgrades, 
                              [item.id]: (upgrades[item.id as keyof Upgrades] as number || 0) + 1 
                            };
                            setTotalBottles(newTotal);
                            setUpgrades(newUpgrades);
                            saveProgress(highScore, newTotal, newUpgrades);
                            audioManager.playBeer();
                          }}
                          className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 text-white rounded-xl text-sm font-bold disabled:opacity-30 transition-all"
                        >
                          {item.price} 🍻
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <button 
                onClick={() => setGameState(GameState.START)}
                className="mt-auto w-full py-4 bg-white text-black rounded-full font-display text-xl"
              >
                ZURÜCK
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Game Over Screen */}
        <AnimatePresence>
          {gameState === GameState.GAMEOVER && (
            <motion.div 
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className={`absolute inset-0 ${
                gameOverReason === 'arrest' ? 'bg-blue-950/90' : 
                gameOverReason === 'secure_exit' ? 'bg-green-950/90' : 'bg-red-950/90'
              } backdrop-blur-md flex flex-col items-center justify-center p-8 text-center`}
            >
              <h2 className="font-display text-7xl mb-4 text-white">
                {gameOverReason === 'arrest' ? 'VERHAFTET!' : 
                 gameOverReason === 'secure_exit' ? 'GESCHAFFT!' : 'SCHROTT!'}
              </h2>
              <div className="bg-black/40 p-8 rounded-3xl border border-white/10 mb-8 w-full max-w-sm">
                <div className="text-zinc-400 uppercase tracking-tighter text-sm mb-1">Deine Punkte</div>
                <div className="font-display text-5xl text-yellow-400 mb-2">{stats.score}</div>
                
                {gameOverReason === 'secure_exit' && (
                  <div className="flex flex-col gap-1 mt-4 pt-4 border-t border-green-500/30">
                    <div className="text-green-500 font-display text-lg uppercase">ERFOLGREICH GESICHERT!</div>
                    <div className="text-zinc-400 text-xs italic">Du hast deine Beute in Sicherheit gebracht.</div>
                  </div>
                )}

                {gameMode === GameMode.HARDCORE && gameOverReason !== 'secure_exit' && (
                  <div className="flex flex-col gap-1 mt-4 pt-4 border-t border-red-500/30">
                    <div className="text-red-500 font-display text-lg uppercase animate-pulse">Haha Loser du hast alles verloren</div>
                    <div className="text-zinc-400 text-xs italic">Upgrades & Flaschen sind weg.</div>
                  </div>
                )}

                {gameMode === GameMode.NORMAL && gameOverReason === 'arrest' && (
                  <div className="flex flex-col gap-1 mt-4 pt-4 border-t border-white/10">
                    <div className="flex justify-between text-sm">
                      <span className="text-zinc-400 italic">Gesamtvermögen halbiert!</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-zinc-400">Strafe:</span>
                      <span className="text-red-400">-{penaltyAmount} 🍻</span>
                    </div>
                    <div className="flex justify-between text-lg font-display">
                      <span className="text-white">Kontostand:</span>
                      <span className="text-green-400">{totalBottles} 🍻</span>
                    </div>
                  </div>
                )}

                {stats.score >= highScore && stats.score > 0 && (
                  <div className="text-green-400 font-display animate-bounce mt-4">NEUER REKORD!</div>
                )}
              </div>

              <div className="flex flex-col gap-3 w-full max-w-xs">
                <button 
                  onClick={startGame}
                  className="w-full px-12 py-4 bg-white text-red-950 hover:bg-zinc-200 transition-colors rounded-full font-display text-2xl flex items-center justify-center gap-3"
                >
                  <RotateCcw />
                  NOCHMAL
                </button>
                
                <button 
                  onClick={() => setGameState(GameState.START)}
                  className="w-full px-12 py-3 bg-white/10 text-white hover:bg-white/20 transition-colors rounded-full font-display text-xl flex items-center justify-center gap-3 border border-white/10"
                >
                  ZUM MENÜ
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
        
        {/* Leaderboard Overlay */}
        <AnimatePresence>
          {showLeaderboard && (
            <Leaderboard onClose={() => setShowLeaderboard(false)} />
          )}
        </AnimatePresence>
      </div>

      {/* Controls Help (Desktop) */}
      <div className="hidden lg:flex absolute bottom-8 left-8 flex-col gap-2 text-zinc-500 text-xs uppercase tracking-widest">
        <div className="flex items-center gap-2">
          <kbd className="px-2 py-1 bg-zinc-800 rounded border border-zinc-700">W / S</kbd>
          <span>Gas / Bremse</span>
        </div>
        <div className="flex items-center gap-2">
          <kbd className="px-2 py-1 bg-zinc-800 rounded border border-zinc-700">A / D</kbd>
          <span>Lenken</span>
        </div>
        <div className="flex items-center gap-2">
          <kbd className="px-2 py-1 bg-zinc-800 rounded border border-zinc-700">Pfeiltasten</kbd>
          <span>Steuern</span>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  return <AppContent />;
}
