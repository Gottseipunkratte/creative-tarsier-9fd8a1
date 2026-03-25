import React, { useEffect, useRef, useState } from 'react';
import { GameState, Vehicle, Item, Particle, SalatPerson, Upgrades, EnvironmentType, GameMode, PlayerState } from '../types';
import { audioManager } from '../lib/audio';
import { 
  LANE_COUNT, LANE_WIDTH, ROAD_WIDTH, 
  PLAYER_WIDTH, PLAYER_HEIGHT, 
  INITIAL_SPEED, MAX_SPEED, SPEED_INCREMENT,
  TRAFFIC_SPAWN_CHANCE, ITEM_SPAWN_CHANCE,
  COLORS, ENVIRONMENTS 
} from '../constants';

interface GameProps {
  onGameOver: (score: number, reason?: 'crash' | 'arrest' | 'secure_exit') => void;
  onUpdate: (stats: { score: number; health: number; speed: number; boost: number }) => void;
  upgrades: Upgrades;
  gameMode: GameMode;
  activePowerups: {
    magnet: boolean;
    armor: boolean;
    multiplier: boolean;
    tire: boolean;
    radar: boolean;
    turbo: boolean;
  };
  otherPlayers?: PlayerState[];
  onPositionUpdate?: (pos: { x: number, y: number, lane: number, isFarting: boolean }) => void;
}

const Game: React.FC<GameProps> = ({ onGameOver, onUpdate, upgrades, gameMode, activePowerups, otherPlayers = [], onPositionUpdate }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const requestRef = useRef<number>(null);
  
  // Game State Refs (to avoid closure issues in loop)
  const state = useRef({
    playerX: ROAD_WIDTH / 2 - PLAYER_WIDTH / 2,
    playerY: 0, // Visual offset
    speed: upgrades.startingSpeed || INITIAL_SPEED,
    score: 0,
    health: upgrades.maxHealth || 100,
    boostTimer: 0,
    partyTimer: 0,
    distance: 0,
    stillTimer: 0,
    policeY: 800,
    isArresting: false,
    destroyedCount: 0,
    slipTimer: 0,
    hasFlatTire: false,
    combo: 0,
    comboTimer: 0,
    magnetTimer: activePowerups.magnet ? 1800 : 0, // 30s
    armorTimer: activePowerups.armor ? 1800 : 0, // 30s
    multiplierTimer: activePowerups.multiplier ? 1800 : 0, // 30s
    policeChaseActive: false,
    policeChaseTimer: 0,
    chasePoliceX: 0,
    chasePoliceY: 800,
    vehicles: [] as Vehicle[],
    items: [] as Item[],
    salatPeople: [] as SalatPerson[],
    particles: [] as Particle[],
    decorations: [] as { id: string; x: number; y: number; type: string; size: number }[],
    gasStations: [] as { id: string; y: number }[],
    oilSlicks: [] as { id: string; x: number; y: number }[],
    spikeStrips: [] as { id: string; x: number; y: number }[],
    keys: {} as Record<string, boolean>,
    roadOffset: 0,
    environment: EnvironmentType.HIGHWAY,
  });

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => state.current.keys[e.key] = true;
    const handleKeyUp = (e: KeyboardEvent) => state.current.keys[e.key] = false;
    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('keyup', handleKeyUp);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('keyup', handleKeyUp);
    };
  }, []);

  const spawnVehicle = () => {
    const s = state.current;
    
    // Roadblock (Hardcore only, based on score)
    if (gameMode === GameMode.HARDCORE && s.score > 100 && Math.random() < 0.005) {
      const gapLane = Math.floor(Math.random() * LANE_COUNT);
      for (let i = 0; i < LANE_COUNT; i++) {
        if (i === gapLane) continue;
        const vehicle: Vehicle = {
          id: Math.random().toString(36).substr(2, 9),
          pos: { x: i * LANE_WIDTH + (LANE_WIDTH - 40) / 2, y: -200 },
          width: 40,
          height: 60,
          speed: 0, // Stationary roadblock
          type: 'car',
          color: '#333', // Darker for roadblock
        };
        s.vehicles.push(vehicle);
      }
      return; // Don't spawn regular vehicle if roadblock spawned
    }

    // Overtakers (Hardcore only)
    if (gameMode === GameMode.HARDCORE && Math.random() < 0.005) {
      const lane = Math.floor(Math.random() * LANE_COUNT);
      const vehicle: Vehicle = {
        id: Math.random().toString(36).substr(2, 9),
        pos: { x: lane * LANE_WIDTH + (LANE_WIDTH - 40) / 2, y: 850 },
        width: 40,
        height: 60,
        speed: s.speed * 1.3, // Faster than player
        type: 'car',
        color: '#FFF',
        behavior: 'normal',
        targetLane: lane,
      };
      s.vehicles.push(vehicle);
    }

    if (Math.random() < TRAFFIC_SPAWN_CHANCE) {
      const lane = Math.floor(Math.random() * LANE_COUNT);
      const isTruck = Math.random() > 0.7;
      const behaviorRand = Math.random();
      let behavior: 'normal' | 'aggressive' | 'brake_check' = 'normal';
      
      if (gameMode === GameMode.HARDCORE) {
        if (behaviorRand > 0.9) behavior = 'brake_check';
        else if (behaviorRand > 0.7) behavior = 'aggressive';
      }

      const vehicle: Vehicle = {
        id: Math.random().toString(36).substr(2, 9),
        pos: { x: lane * LANE_WIDTH + (LANE_WIDTH - 40) / 2, y: -200 },
        width: 40,
        height: isTruck ? 100 : 60,
        speed: state.current.speed * (0.4 + Math.random() * 0.4),
        type: isTruck ? 'truck' : 'car',
        color: `hsl(${Math.random() * 360}, 70%, 50%)`,
        behavior,
        targetLane: lane,
        laneChangeTimer: 0,
      };
      state.current.vehicles.push(vehicle);
    }
  };

  const spawnItem = () => {
    const s = state.current;
    if (Math.random() < ITEM_SPAWN_CHANCE) {
      const lane = Math.floor(Math.random() * LANE_COUNT);
      const rand = Math.random();
      
      // Hardcore specific obstacles
      if (gameMode === GameMode.HARDCORE) {
        if (rand < 0.05) {
          s.oilSlicks.push({
            id: Math.random().toString(36).substr(2, 9),
            x: lane * LANE_WIDTH + (LANE_WIDTH - 60) / 2,
            y: -100
          });
          return;
        }
        if (rand < 0.1 && s.policeChaseActive) {
          s.spikeStrips.push({
            id: Math.random().toString(36).substr(2, 9),
            x: lane * LANE_WIDTH + (LANE_WIDTH - 80) / 2,
            y: -100
          });
          return;
        }
      }

      let type: 'beer' | 'beans' | 'disco' = 'beer';
      if (rand > 0.98) type = 'disco';
      else if (rand > 0.8) type = 'beans';

      const item: Item = {
        id: Math.random().toString(36).substr(2, 9),
        pos: { x: lane * LANE_WIDTH + (LANE_WIDTH - 30) / 2, y: -100 },
        width: 30,
        height: 30,
        speed: 0,
        type,
      };
      state.current.items.push(item);
    }
  };

  const spawnSalatPerson = () => {
    const side = Math.random() > 0.5 ? 1 : -1;
    const person: SalatPerson = {
      id: Math.random().toString(36).substr(2, 9),
      pos: { 
        x: side === 1 ? ROAD_WIDTH + 20 : -60, 
        y: -100 
      },
      width: 40,
      height: 60,
      speed: 0,
      speechTimer: 180, // 3 seconds
    };
    state.current.salatPeople.push(person);
    audioManager.playSalatSpruch();
  };

  const spawnDecoration = () => {
    if (Math.random() < 0.05) {
      const side = Math.random() > 0.5 ? 1 : -1;
      const roadX = (800 - ROAD_WIDTH) / 2;
      const x = side === 1 ? roadX + ROAD_WIDTH + 20 + Math.random() * 100 : roadX - 100 - Math.random() * 100;
      
      state.current.decorations.push({
        id: Math.random().toString(36).substr(2, 9),
        x,
        y: -200,
        type: state.current.environment,
        size: 40 + Math.random() * 60
      });
    }

    // Spawn Gas Station (Hardcore only, very rare)
    if (gameMode === GameMode.HARDCORE && Math.random() < 0.0002) { 
      if (state.current.gasStations.length === 0) {
        state.current.gasStations.push({
          id: Math.random().toString(36).substr(2, 9),
          y: -1000
        });
      }
    }
  };

  const createSalat = (x: number, y: number) => {
    for (let i = 0; i < 3; i++) {
      state.current.particles.push({
        x: x + 20,
        y: y + 20,
        vx: (Math.random() - 0.5) * 10,
        vy: (Math.random() - 0.5) * 10,
        life: 0.6,
        color: '#2ECC71', // Salad green
        size: 5 + Math.random() * 10,
      });
    }
  };

  const createFartCloud = (x: number, y: number, isBoost: boolean = false) => {
    const count = isBoost ? 12 : 5;
    const baseSize = isBoost ? 15 : 8;
    const sizeVar = isBoost ? 25 : 12;
    const color = upgrades.fartColor || COLORS.FART;

    for (let i = 0; i < count; i++) {
      state.current.particles.push({
        x: x + PLAYER_WIDTH / 2 + (Math.random() - 0.5) * 10,
        y: y + PLAYER_HEIGHT - 5,
        vx: (Math.random() - 0.5) * (isBoost ? 4 : 2),
        vy: (1 + Math.random() * 2) * (isBoost ? 3 : 1.5),
        life: isBoost ? 1.2 : 0.8,
        color: color,
        size: baseSize + Math.random() * sizeVar,
      });
    }
  };

  const createSmoke = (x: number, y: number) => {
    state.current.particles.push({
      x: x + PLAYER_WIDTH / 2 + (Math.random() - 0.5) * 20,
      y: y + PLAYER_HEIGHT - 5,
      vx: (Math.random() - 0.5) * 1,
      vy: 1 + Math.random() * 2,
      life: 0.4,
      color: '#999',
      size: 4 + Math.random() * 8,
    });
  };

  const drawPoliceCar = (ctx: CanvasRenderingContext2D, x: number, y: number) => {
    ctx.save();
    ctx.translate(x, y);
    
    // Car body
    ctx.fillStyle = '#1A1A1A'; // Black
    ctx.beginPath();
    ctx.roundRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT, 10);
    ctx.fill();
    
    // White doors
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 20, 5, 30);
    ctx.fillRect(PLAYER_WIDTH - 5, 20, 5, 30);
    
    // "POLIZEI" text
    ctx.fillStyle = '#000';
    ctx.font = 'bold 8px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('POLIZEI', PLAYER_WIDTH / 2, 40);
    
    // Sirens
    const sirenState = Math.floor(Date.now() / 100) % 2;
    ctx.fillStyle = sirenState === 0 ? '#F00' : '#00F';
    ctx.fillRect(5, 5, 12, 5);
    ctx.fillStyle = sirenState === 1 ? '#F00' : '#00F';
    ctx.fillRect(PLAYER_WIDTH - 17, 5, 12, 5);
    
    // Siren Glow
    ctx.shadowBlur = 30;
    ctx.shadowColor = sirenState === 0 ? '#F00' : '#00F';
    ctx.strokeStyle = sirenState === 0 ? '#F00' : '#00F';
    ctx.lineWidth = 2;
    ctx.strokeRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT);
    
    ctx.restore();
  };

  const update = (time: number) => {
    const s = state.current;
    
    // Movement
    if (s.slipTimer > 0) {
      s.slipTimer--;
      // Slippery steering: drift in current direction
      if (Math.random() < 0.1) {
        s.playerX += (Math.random() - 0.5) * 20;
      }
    } else {
      if (s.keys['ArrowLeft'] || s.keys['a']) s.playerX -= 5;
      if (s.keys['ArrowRight'] || s.keys['d']) s.playerX += 5;
    }
    
    // Gas Station Check
    const isInGasStation = s.gasStations.some(gs => gs.y > 200 && gs.y < 800);
    
    // Boundaries
    const maxPlayerX = isInGasStation ? ROAD_WIDTH + 60 : ROAD_WIDTH - PLAYER_WIDTH;
    s.playerX = Math.max(0, Math.min(maxPlayerX, s.playerX));
    
    // Speed logic (Manual acceleration/braking)
    const accel = s.hasFlatTire ? 0.05 : 0.2;
    const friction = 0.05;
    let maxForwardSpeed = s.boostTimer > 0 ? (activePowerups.turbo ? MAX_SPEED * 2 : MAX_SPEED * 1.5) : MAX_SPEED;
    if (s.hasFlatTire) maxForwardSpeed = 5;
    const maxReverseSpeed = -MAX_SPEED / 3;

    if (!s.isArresting) {
      if (s.keys['ArrowUp'] || s.keys['w']) {
        s.speed = Math.min(maxForwardSpeed, s.speed + accel);
      } else if (s.keys['ArrowDown'] || s.keys['s']) {
        s.speed = Math.max(maxReverseSpeed, s.speed - accel);
      } else {
        // Friction
        if (s.speed > 0) s.speed = Math.max(0, s.speed - friction);
        else if (s.speed < 0) s.speed = Math.min(0, s.speed + friction);
      }
    } else {
      // Slow down to stop during arrest
      s.speed *= 0.9;
    }

    // Still timer logic
    const isActuallyAtGasStation = s.gasStations.some(gs => gs.y <= 500 && gs.y + 400 >= 500) && s.playerX > ROAD_WIDTH - 20;
    
    if (Math.abs(s.speed) < 0.1 && !s.isArresting) {
      if (isActuallyAtGasStation) {
        // Repair flat tire if at gas station
        if (s.hasFlatTire) {
          s.hasFlatTire = false;
          s.health = Math.min(s.health + 20, 100);
        }
        
        // Secure exit!
        onGameOver(s.score, 'secure_exit' as any);
        return;
      }
      
      s.stillTimer++;
      const arrestThreshold = gameMode === GameMode.HARDCORE ? 120 : 300; // 2s vs 5s
      if (s.stillTimer > arrestThreshold) {
        s.isArresting = true;
        audioManager.playPoliceSiren();
      }
    } else if (!s.isArresting) {
      s.stillTimer = 0;
    }

    // Police movement
    if (s.isArresting) {
      const arrestSpeed = gameMode === GameMode.HARDCORE ? 6 : 4;
      s.policeY -= arrestSpeed;
      if (s.policeY <= 500 + PLAYER_HEIGHT) {
        onGameOver(s.score, 'arrest');
        return; // Stop update loop
      }
    }

    // Police Chase Logic
    const chaseThreshold = activePowerups.radar ? (gameMode === GameMode.HARDCORE ? 6 : 10) : (gameMode === GameMode.HARDCORE ? 3 : 5);
    if (s.destroyedCount >= chaseThreshold && !s.policeChaseActive) {
      s.policeChaseActive = true;
      s.policeChaseTimer = gameMode === GameMode.HARDCORE ? 1800 : 900; // 30s vs 15s
      s.chasePoliceX = s.playerX;
      s.chasePoliceY = 800; // Start from behind
      s.destroyedCount = 0; // Reset counter
      audioManager.playPoliceSiren();
    }

    if (s.policeChaseActive) {
      s.policeChaseTimer--;
      
      // Follow player lane
      const targetX = s.playerX;
      const followSpeed = gameMode === GameMode.HARDCORE ? 0.1 : 0.05;
      s.chasePoliceX += (targetX - s.chasePoliceX) * followSpeed;
      
      // Stay behind the player (pressure only)
      const chaseDistance = gameMode === GameMode.HARDCORE ? 580 : 650; // Closer in hardcore
      const moveSpeed = gameMode === GameMode.HARDCORE ? 3 : 2;
      
      if (s.policeChaseTimer > 100) {
        if (s.chasePoliceY > chaseDistance) {
          s.chasePoliceY -= moveSpeed; 
        } else if (s.chasePoliceY < chaseDistance) {
          s.chasePoliceY += moveSpeed; 
        }

        // Hardcore: Police can ram player if close
        if (gameMode === GameMode.HARDCORE && Math.abs(s.chasePoliceX - s.playerX) < 20 && s.chasePoliceY < 600) {
          if (Math.random() < 0.05) { // Random ramming attempts
            s.health -= 0.5;
            audioManager.playCrash();
          }
        }
      } else {
        s.chasePoliceY += 5; // Retreat
      }

      if (s.policeChaseTimer <= 0) {
        s.policeChaseActive = false;
        s.chasePoliceY = 800;
      }
    }

    const oldDistance = s.distance;
    s.distance += s.speed;
    s.roadOffset = (s.roadOffset + s.speed) % 100;

    // Salat Person every 1000m (approx 10000 units)
    if (Math.floor(s.distance / 10000) > Math.floor(oldDistance / 10000)) {
      spawnSalatPerson();
    }

    if (s.boostTimer > 0) {
      s.boostTimer--;
      createFartCloud(s.playerX, 500, true);
    }

    if (s.partyTimer > 0) {
      s.partyTimer--;
    }

    if (s.comboTimer > 0) {
      s.comboTimer--;
      if (s.comboTimer <= 0) s.combo = 0;
    }

    if (s.magnetTimer > 0) s.magnetTimer--;
    if (s.armorTimer > 0) s.armorTimer--;
    if (s.multiplierTimer > 0) s.multiplierTimer--;

    if (s.health < 40 && Math.random() < 0.1) {
      createSmoke(s.playerX, 500);
    }

    // Update Entities
    s.vehicles.forEach(v => {
      // Behavior logic (Hardcore only)
      if (gameMode === GameMode.HARDCORE) {
        if (v.behavior === 'aggressive') {
          v.laneChangeTimer = (v.laneChangeTimer || 0) + 1;
          if (v.laneChangeTimer > 120) { // Every 2s
            v.laneChangeTimer = 0;
            const currentLane = Math.floor(v.pos.x / LANE_WIDTH);
            const playerLane = Math.floor(s.playerX / LANE_WIDTH);
            
            // If player is close, try to block
            if (Math.abs(v.pos.y - 500) < 400) {
              if (playerLane > currentLane) v.targetLane = Math.min(LANE_COUNT - 1, currentLane + 1);
              else if (playerLane < currentLane) v.targetLane = Math.max(0, currentLane - 1);
            } else if (Math.random() < 0.3) {
              v.targetLane = Math.max(0, Math.min(LANE_COUNT - 1, currentLane + (Math.random() > 0.5 ? 1 : -1)));
            }
          }
        } else if (v.behavior === 'brake_check') {
          v.laneChangeTimer = (v.laneChangeTimer || 0) + 1;
          if (v.laneChangeTimer > 180) { // Every 3s
            v.speed = 0; // Suddenly stop on the road (brake check!)
            if (v.laneChangeTimer > 240) { // Resume after 1s
              v.laneChangeTimer = 0;
              v.speed = s.speed * 0.5;
            }
          }
        }

        // Smooth lane change
        if (v.targetLane !== undefined) {
          const targetX = v.targetLane * LANE_WIDTH + (LANE_WIDTH - v.width) / 2;
          v.pos.x += (targetX - v.pos.x) * 0.05;
        }
      }

      v.pos.y += s.speed - v.speed;
    });
    s.items.forEach(i => {
      i.pos.y += s.speed;
      
      // Magnet Logic
      if (s.magnetTimer > 0 && i.type === 'beer') {
        const dx = s.playerX + PLAYER_WIDTH / 2 - (i.pos.x + i.width / 2);
        const dy = 500 + PLAYER_HEIGHT / 2 - (i.pos.y + i.height / 2);
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 200) {
          i.pos.x += dx * 0.1;
          i.pos.y += dy * 0.1;
        }
      }
    });
    s.decorations.forEach(d => d.y += s.speed);
    s.gasStations.forEach(gs => gs.y += s.speed);
    s.oilSlicks.forEach(os => os.y += s.speed);
    s.spikeStrips.forEach(ss => ss.y += s.speed);
    s.salatPeople.forEach(p => {
      p.pos.y += s.speed;
      p.speechTimer--;
      if (Math.random() < 0.2) {
        createSalat(p.pos.x, p.pos.y);
      }
    });
    s.particles.forEach(p => {
      p.x += p.vx;
      p.y += p.vy;
      p.life -= 0.02;
      // Grow particles slightly as they age
      p.size += 0.2;
    });

    // Cleanup
    s.vehicles = s.vehicles.filter(v => v.pos.y < 1000 && v.pos.y > -500);
    s.items = s.items.filter(i => i.pos.y < 1000);
    s.decorations = s.decorations.filter(d => d.y < 1000);
    s.gasStations = s.gasStations.filter(gs => gs.y < 1000);
    s.oilSlicks = s.oilSlicks.filter(os => os.y < 1000);
    s.spikeStrips = s.spikeStrips.filter(ss => ss.y < 1000);
    s.salatPeople = s.salatPeople.filter(p => p.pos.y < 1000);
    s.particles = s.particles.filter(p => p.life > 0);

    // Spawning
    spawnVehicle();
    spawnItem();
    spawnDecoration();

    // Environment Change based on distance
    const envs = [EnvironmentType.HIGHWAY, EnvironmentType.FOREST, EnvironmentType.CITY, EnvironmentType.DESERT];
    const envIndex = Math.floor(s.distance / 20000) % envs.length;
    s.environment = envs[envIndex];

    // Collisions
    const playerRect = { x: s.playerX, y: 500, w: PLAYER_WIDTH, h: PLAYER_HEIGHT };

    // Oil Slick Collisions
    s.oilSlicks = s.oilSlicks.filter(os => {
      const hit = playerRect.x < os.x + 60 &&
                  playerRect.x + playerRect.w > os.x &&
                  playerRect.y < os.y + 40 &&
                  playerRect.y + playerRect.h > os.y;
      if (hit) {
        if (!activePowerups.tire) {
          s.slipTimer = 120; // 2 seconds
        }
        return false;
      }
      return true;
    });

    // Spike Strip Collisions
    s.spikeStrips = s.spikeStrips.filter(ss => {
      const hit = playerRect.x < ss.x + 80 &&
                  playerRect.x + playerRect.w > ss.x &&
                  playerRect.y < ss.y + 20 &&
                  playerRect.y + playerRect.h > ss.y;
      if (hit) {
        if (!s.hasFlatTire) {
          s.hasFlatTire = true;
          audioManager.playCrash();
        }
        return false;
      }
      return true;
    });

    s.items = s.items.filter(item => {
      const itemRect = { x: item.pos.x, y: item.pos.y, w: item.width, h: item.height };
      const hit = playerRect.x < itemRect.x + itemRect.w &&
                  playerRect.x + playerRect.w > itemRect.x &&
                  playerRect.y < itemRect.y + itemRect.h &&
                  playerRect.y + playerRect.h > itemRect.y;
      
      if (hit) {
        if (item.type === 'beer') {
          s.combo++;
          s.comboTimer = 120; // 2 seconds to keep combo
          const baseScore = 10 * s.combo;
          s.score += s.multiplierTimer > 0 ? baseScore * 2 : baseScore;
          audioManager.playBeer();
        } else if (item.type === 'beans') {
          s.boostTimer = upgrades.boostDuration || 180; // 3 seconds at 60fps
          audioManager.playFart();
          createFartCloud(s.playerX, 500);
        } else if (item.type === 'disco') {
          s.partyTimer = 600; // 10 seconds at 60fps
          audioManager.playParty();
        }
        return false;
      }
      return true;
    });

    s.vehicles = s.vehicles.filter(v => {
      const vRect = { x: v.pos.x, y: v.pos.y, w: v.width, h: v.height };
      const hit = playerRect.x < vRect.x + vRect.w &&
                  playerRect.x + playerRect.w > vRect.x &&
                  playerRect.y < vRect.y + vRect.h &&
                  playerRect.y + playerRect.h > vRect.y;
      
      if (hit) {
        if (s.boostTimer > 0) {
          s.score += 1; // Bonus for ramming
          s.destroyedCount += 1; // Track for police
          audioManager.playCrash();
          
          // Falling cargo from trucks (Hardcore only)
          if (v.type === 'truck' && gameMode === GameMode.HARDCORE) {
            s.oilSlicks.push({
              id: Math.random().toString(36).substr(2, 9),
              x: v.pos.x,
              y: v.pos.y
            });
          }
          
          return false; // Destroy vehicle
        } else {
          const damage = s.armorTimer > 0 ? 0.3 : 1;
          s.health -= damage;
          audioManager.playCrash();
          if (s.health <= 0) {
            onGameOver(s.score);
          }
          return true;
        }
      }

      // Near-Miss Bonus (Normal mode only)
      if (gameMode === GameMode.NORMAL && !hit) {
        const dist = Math.sqrt(Math.pow(s.playerX - v.pos.x, 2) + Math.pow(500 - v.pos.y, 2));
        if (dist < 60 && Math.abs(500 - v.pos.y) < 20) {
          s.score += 1; // Small bonus for close call
          // Create some "near miss" particles
          state.current.particles.push({
            x: s.playerX + PLAYER_WIDTH / 2,
            y: 500,
            vx: (Math.random() - 0.5) * 5,
            vy: -5,
            life: 0.5,
            color: '#F1C40F',
            size: 2
          });
        }
      }

      return true;
    });

    onUpdate({
      score: s.score,
      health: s.health,
      speed: Math.floor(s.speed * 10),
      boost: Math.max(0, s.boostTimer / 180 * 100)
    });

    draw();
    
    // Update other players
    if (gameMode === GameMode.MULTIPLAYER && onPositionUpdate) {
      onPositionUpdate({
        x: s.playerX,
        y: s.playerY,
        lane: Math.floor((s.playerX + PLAYER_WIDTH / 2) / LANE_WIDTH),
        isFarting: s.boostTimer > 0
      });
    }

    requestRef.current = requestAnimationFrame(update);
  };

  const draw = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const s = state.current;
    const env = ENVIRONMENTS[s.environment];

    // Clear
    ctx.fillStyle = env.grass;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Road
    const roadX = (canvas.width - ROAD_WIDTH) / 2;
    ctx.fillStyle = env.road;
    ctx.fillRect(roadX, 0, ROAD_WIDTH, canvas.height);

    // Side Borders
    ctx.fillStyle = env.side;
    ctx.fillRect(roadX - 10, 0, 10, canvas.height);
    ctx.fillRect(roadX + ROAD_WIDTH, 0, 10, canvas.height);

    // Lane Markers
    ctx.strokeStyle = env.marker;
    ctx.setLineDash([40, 60]);
    ctx.lineDashOffset = -s.roadOffset;
    ctx.lineWidth = 4;
    for (let i = 1; i < LANE_COUNT; i++) {
      ctx.beginPath();
      ctx.moveTo(roadX + i * LANE_WIDTH, 0);
      ctx.lineTo(roadX + i * LANE_WIDTH, canvas.height);
      ctx.stroke();
    }
    ctx.setLineDash([]);

    // Gas Station Road & Building
    s.gasStations.forEach(gs => {
      ctx.save();
      ctx.translate(roadX + ROAD_WIDTH, gs.y);
      
      // Extra Road
      ctx.fillStyle = env.road;
      ctx.fillRect(0, 0, 100, 400);
      
      // Road markers
      ctx.strokeStyle = env.marker;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(0, 0); ctx.lineTo(0, 400);
      ctx.stroke();
      
      // Building
      ctx.fillStyle = '#333';
      ctx.fillRect(20, 100, 60, 200);
      
      // Roof
      ctx.fillStyle = '#E74C3C';
      ctx.fillRect(10, 80, 80, 20);
      
      // "TANKSTELLE" text
      ctx.fillStyle = '#FFF';
      ctx.font = 'bold 10px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('TANKSTELLE', 50, 95);
      
      // Pumps
      ctx.fillStyle = '#F1C40F';
      ctx.fillRect(30, 150, 10, 20);
      ctx.fillRect(60, 150, 10, 20);
      
      // "SECURE AREA" text
      ctx.fillStyle = '#2ECC71';
      ctx.font = 'bold 8px sans-serif';
      ctx.fillText('STOP TO SAVE', 50, 320);
      
      ctx.restore();
    });

    // Oil Slicks
    s.oilSlicks.forEach(os => {
      ctx.save();
      ctx.translate(roadX + os.x, os.y);
      ctx.fillStyle = 'rgba(0, 0, 0, 0.6)';
      ctx.beginPath();
      ctx.ellipse(30, 20, 30, 20, 0, 0, Math.PI * 2);
      ctx.fill();
      // Shine
      ctx.fillStyle = 'rgba(255, 255, 255, 0.2)';
      ctx.beginPath();
      ctx.ellipse(20, 15, 10, 5, -0.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    });

    // Spike Strips
    s.spikeStrips.forEach(ss => {
      ctx.save();
      ctx.translate(roadX + ss.x, ss.y);
      ctx.fillStyle = '#555';
      ctx.fillRect(0, 5, 80, 10);
      // Spikes
      ctx.fillStyle = '#999';
      for (let i = 0; i < 8; i++) {
        ctx.beginPath();
        ctx.moveTo(i * 10 + 5, 5);
        ctx.lineTo(i * 10 + 2, 0);
        ctx.lineTo(i * 10 + 8, 0);
        ctx.fill();
      }
      ctx.restore();
    });

    // Decorations
    s.decorations.forEach(d => {
      ctx.save();
      ctx.translate(d.x, d.y);
      if (d.type === EnvironmentType.FOREST) {
        // Tree
        ctx.fillStyle = '#5D4037';
        ctx.fillRect(-5, 0, 10, d.size / 2);
        ctx.fillStyle = '#2E7D32';
        ctx.beginPath();
        ctx.moveTo(0, -d.size / 2);
        ctx.lineTo(d.size / 2, d.size / 2);
        ctx.lineTo(-d.size / 2, d.size / 2);
        ctx.fill();
      } else if (d.type === EnvironmentType.CITY) {
        // Building
        ctx.fillStyle = '#37474F';
        ctx.fillRect(-d.size / 2, -d.size, d.size, d.size * 2);
        ctx.fillStyle = '#FFEB3B';
        // Windows
        for (let i = 0; i < 3; i++) {
          for (let j = 0; j < 5; j++) {
            if (Math.random() > 0.3) {
              ctx.fillRect(-d.size / 2 + 5 + i * 10, -d.size + 5 + j * 15, 5, 8);
            }
          }
        }
      } else if (d.type === EnvironmentType.DESERT) {
        // Cactus
        ctx.fillStyle = '#2E7D32';
        ctx.fillRect(-5, 0, 10, d.size);
        ctx.fillRect(-15, 10, 15, 5);
        ctx.fillRect(-15, 0, 5, 15);
        ctx.fillRect(5, 20, 15, 5);
        ctx.fillRect(15, 10, 5, 15);
      } else {
        // Highway: Just some bushes
        ctx.fillStyle = '#1B5E20';
        ctx.beginPath();
        ctx.arc(0, 0, d.size / 3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    });

    // Items
    s.items.forEach(item => {
      ctx.save();
      ctx.translate(roadX + item.pos.x, item.pos.y);
      if (item.type === 'beer') {
        ctx.fillStyle = COLORS.BEER;
        ctx.fillRect(5, 10, 20, 20); // Bottle body
        ctx.fillStyle = '#FFF';
        ctx.fillRect(10, 0, 10, 10); // Neck
      } else if (item.type === 'beans') {
        ctx.fillStyle = COLORS.BEANS;
        ctx.beginPath();
        ctx.roundRect(0, 0, 30, 30, 5);
        ctx.fill();
        ctx.fillStyle = '#FFF';
        ctx.font = '10px Arial';
        ctx.fillText('BEANS', 2, 20);
      } else if (item.type === 'disco') {
        // Disco ball
        ctx.fillStyle = COLORS.DISCO;
        ctx.beginPath();
        ctx.arc(15, 15, 15, 0, Math.PI * 2);
        ctx.fill();
        // Sparkles
        ctx.fillStyle = '#FFF';
        for (let i = 0; i < 4; i++) {
          const angle = (Date.now() / 200) + (i * Math.PI / 2);
          ctx.fillRect(15 + Math.cos(angle) * 10, 15 + Math.sin(angle) * 10, 3, 3);
        }
      }
      ctx.restore();
    });

    // Vehicles
    s.vehicles.forEach(v => {
      ctx.save();
      ctx.translate(roadX + v.pos.x, v.pos.y);
      
      // Dancing traffic in Party Mode
      if (s.partyTimer > 0) {
        const danceWobble = Math.sin(Date.now() / 100 + v.pos.y) * 5;
        ctx.translate(danceWobble, 0);
        ctx.rotate(Math.sin(Date.now() / 200) * 0.1);
      }

      ctx.fillStyle = v.color;
      ctx.beginPath();
      ctx.roundRect(0, 0, v.width, v.height, 8);
      ctx.fill();
      
      // Brake Lights (Red)
      if (v.behavior === 'brake_check' && v.speed === 0) {
        ctx.fillStyle = '#F00';
        ctx.shadowBlur = 15;
        ctx.shadowColor = '#F00';
        ctx.fillRect(5, v.height - 5, 10, 5);
        ctx.fillRect(v.width - 15, v.height - 5, 10, 5);
        ctx.shadowBlur = 0;
      }

      // Aggressive Indicator (Small red glow or icon)
      if (v.behavior === 'aggressive') {
        ctx.strokeStyle = '#F00';
        ctx.lineWidth = 2;
        ctx.strokeRect(-2, -2, v.width + 4, v.height + 4);
      }

      // Windows
      ctx.fillStyle = 'rgba(255,255,255,0.3)';
      ctx.fillRect(5, 10, v.width - 10, 15);
      // Wheels
      ctx.fillStyle = '#000';
      ctx.fillRect(-2, 10, 4, 15);
      ctx.fillRect(v.width - 2, 10, 4, 15);
      ctx.fillRect(-2, v.height - 25, 4, 15);
      ctx.fillRect(v.width - 2, v.height - 25, 4, 15);
      ctx.restore();
    });

    // Salat People
    s.salatPeople.forEach(p => {
      ctx.save();
      ctx.translate(roadX + p.pos.x, p.pos.y);
      
      // Person body
      ctx.fillStyle = '#34495E';
      ctx.fillRect(10, 20, 20, 40);
      // Head
      ctx.fillStyle = '#FAD7A0';
      ctx.beginPath();
      ctx.arc(20, 10, 10, 0, Math.PI * 2);
      ctx.fill();
      
      // Speech Bubble
      if (p.speechTimer > 0) {
        ctx.fillStyle = '#FFF';
        ctx.beginPath();
        // Bubble
        ctx.roundRect(-40, -50, 120, 30, 10);
        ctx.fill();
        // Triangle pointer
        ctx.beginPath();
        ctx.moveTo(15, -20);
        ctx.lineTo(25, -20);
        ctx.lineTo(20, -10);
        ctx.fill();
        
        ctx.fillStyle = '#000';
        ctx.font = 'bold 12px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('jetz habt ihr den salat', 20, -30);
      }
      
      ctx.restore();
    });

    // Particles
    s.particles.forEach(p => {
      ctx.globalAlpha = p.life;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(roadX + p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1.0;

    // Player Trail
    if (s.boostTimer > 0) {
      for (let i = 1; i <= 3; i++) {
        ctx.save();
        ctx.globalAlpha = 0.4 / i;
        // Draw slightly behind the current position
        ctx.translate(roadX + s.playerX, 500 + (i * 15));
        ctx.fillStyle = COLORS.FART;
        ctx.beginPath();
        ctx.roundRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT, 10);
        ctx.fill();
        ctx.restore();
      }
    }

    // Draw other players
    if (gameMode === GameMode.MULTIPLAYER) {
      otherPlayers.forEach(p => {
        ctx.save();
        ctx.translate(roadX + p.x, 500); // Fixed Y position for players
        
        // Draw car body
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.roundRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT, 10);
        ctx.fill();
        
        // Draw name
        ctx.fillStyle = '#FFF';
        ctx.font = 'bold 10px font-display';
        ctx.textAlign = 'center';
        ctx.fillText(p.name, PLAYER_WIDTH / 2, -10);
        
        // Draw license plate
        if (p.licensePlateOwned) {
          ctx.fillStyle = '#FFF';
          ctx.fillRect(PLAYER_WIDTH / 2 - 12, PLAYER_HEIGHT - 4, 24, 6);
          ctx.fillStyle = '#000';
          ctx.font = 'bold 5px monospace';
          ctx.textAlign = 'center';
          ctx.fillText(p.licensePlate || 'PRO-247', PLAYER_WIDTH / 2, PLAYER_HEIGHT + 1);
        }
        
        // Draw fart if boosting
        if (p.isFarting) {
          ctx.fillStyle = p.fartColor;
          ctx.beginPath();
          ctx.arc(PLAYER_WIDTH / 2, PLAYER_HEIGHT + 10, 8, 0, Math.PI * 2);
          ctx.fill();
        }
        
        ctx.restore();
      });
    }

    // Player
    ctx.save();
    ctx.translate(roadX + s.playerX, 500);
    // Wobbly effect (stronger if flat tire or slipping)
    const wobbleSpeed = s.hasFlatTire ? 200 : 100;
    const wobbleAmount = s.hasFlatTire ? 5 : (s.slipTimer > 0 ? 10 : 2);
    const wobble = Math.sin(Date.now() / wobbleSpeed) * wobbleAmount;
    ctx.rotate(wobble * Math.PI / 180);
    
    const carColor = upgrades.carColor || COLORS.PLAYER;
    const type = upgrades.carType || 'classic';

    if (type === 'sport') {
      // Sportwagen: Sleeker, lower profile
      ctx.fillStyle = carColor;
      ctx.beginPath();
      ctx.roundRect(0, 5, PLAYER_WIDTH, PLAYER_HEIGHT - 5, 15);
      ctx.fill();
      // Spoiler
      ctx.fillStyle = 'rgba(0,0,0,0.3)';
      ctx.fillRect(0, PLAYER_HEIGHT - 5, PLAYER_WIDTH, 5);
      // Windshield
      ctx.fillStyle = '#AED6F1';
      ctx.fillRect(5, 15, PLAYER_WIDTH - 10, 15);
    } else if (type === 'truck') {
      // Lieferwagen: Boxy, tall
      ctx.fillStyle = carColor;
      ctx.beginPath();
      ctx.roundRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT, 5);
      ctx.fill();
      // Cargo area
      ctx.fillStyle = 'rgba(0,0,0,0.1)';
      ctx.fillRect(2, 20, PLAYER_WIDTH - 4, PLAYER_HEIGHT - 25);
      // Windshield
      ctx.fillStyle = '#AED6F1';
      ctx.fillRect(5, 5, PLAYER_WIDTH - 10, 10);
    } else if (type === 'tractor') {
      // Traktor: Big back wheels, small front
      ctx.fillStyle = carColor;
      ctx.beginPath();
      ctx.roundRect(5, 20, PLAYER_WIDTH - 10, PLAYER_HEIGHT - 20, 5);
      ctx.fill();
      // Engine block
      ctx.fillStyle = '#333';
      ctx.fillRect(10, 5, PLAYER_WIDTH - 20, 20);
      // Big wheels
      ctx.fillStyle = '#000';
      ctx.beginPath();
      ctx.arc(-2, PLAYER_HEIGHT - 15, 12, 0, Math.PI * 2);
      ctx.arc(PLAYER_WIDTH + 2, PLAYER_HEIGHT - 15, 12, 0, Math.PI * 2);
      ctx.fill();
    } else if (type === 'bus') {
      // Party-Bus: Long looking
      ctx.fillStyle = carColor;
      ctx.beginPath();
      ctx.roundRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT, 2);
      ctx.fill();
      // Many windows
      ctx.fillStyle = '#AED6F1';
      for (let i = 0; i < 4; i++) {
        ctx.fillRect(5, 10 + i * 15, PLAYER_WIDTH - 10, 10);
      }
    } else {
      // Classic
      ctx.fillStyle = carColor;
      ctx.beginPath();
      ctx.roundRect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT, 10);
      ctx.fill();
      // Roof
      ctx.fillStyle = carColor === COLORS.PLAYER ? '#C0392B' : 'rgba(0,0,0,0.2)';
      ctx.fillRect(5, 20, PLAYER_WIDTH - 10, 30);
      // Windows
      ctx.fillStyle = '#AED6F1';
      ctx.fillRect(8, 25, PLAYER_WIDTH - 16, 10);
    }
    
    // Common elements (Headlights)
    if (type !== 'tractor') {
      ctx.fillStyle = '#FFF176';
      ctx.beginPath();
      ctx.arc(8, 5, 4, 0, Math.PI * 2);
      ctx.arc(PLAYER_WIDTH - 8, 5, 4, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.fillStyle = '#FFF176';
      ctx.beginPath();
      ctx.arc(12, 5, 3, 0, Math.PI * 2);
      ctx.arc(PLAYER_WIDTH - 12, 5, 3, 0, Math.PI * 2);
      ctx.fill();
    }

    // Flat tire visual
    if (s.hasFlatTire) {
      ctx.fillStyle = '#000';
      ctx.fillRect(-5, 40, 10, 10); // Squashed tire
    }

    // License Plate
    if (upgrades.licensePlateOwned) {
      ctx.fillStyle = '#FFF';
      ctx.fillRect(PLAYER_WIDTH / 2 - 12, PLAYER_HEIGHT - 4, 24, 6);
      ctx.strokeStyle = '#000';
      ctx.lineWidth = 0.5;
      ctx.strokeRect(PLAYER_WIDTH / 2 - 12, PLAYER_HEIGHT - 4, 24, 6);
      
      ctx.fillStyle = '#000';
      ctx.font = 'bold 5px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(upgrades.licensePlate || 'PRO-247', PLAYER_WIDTH / 2, PLAYER_HEIGHT + 1);
    }

    // Damage Visuals
    if (s.health < 80) {
      ctx.strokeStyle = 'rgba(0,0,0,0.4)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(5, 10); ctx.lineTo(12, 18); ctx.lineTo(8, 25);
      ctx.stroke();
    }
    if (s.health < 60) {
      ctx.fillStyle = 'rgba(0,0,0,0.2)';
      ctx.beginPath();
      ctx.arc(PLAYER_WIDTH - 10, 45, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(PLAYER_WIDTH - 5, 15); ctx.lineTo(PLAYER_WIDTH - 15, 22);
      ctx.stroke();
    }
    if (s.health < 40) {
      ctx.strokeStyle = 'rgba(255,255,255,0.6)';
      ctx.beginPath();
      ctx.moveTo(10, 25); ctx.lineTo(25, 35);
      ctx.stroke();
      ctx.fillStyle = 'rgba(0,0,0,0.3)';
      ctx.beginPath();
      ctx.arc(15, 55, 8, 0, Math.PI * 2);
      ctx.fill();
    }
    if (s.health < 20) {
      ctx.strokeStyle = 'rgba(0,0,0,0.7)';
      ctx.beginPath();
      ctx.moveTo(0, 0); ctx.lineTo(PLAYER_WIDTH, PLAYER_HEIGHT);
      ctx.stroke();
      // Flickering headlight
      if (Math.random() > 0.7) {
        ctx.fillStyle = '#333';
        ctx.beginPath();
        ctx.arc(8, 5, 5, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Boost Glow
    if (s.boostTimer > 0) {
      ctx.shadowBlur = 20;
      ctx.shadowColor = COLORS.FART;
      ctx.strokeStyle = COLORS.FART;
      ctx.lineWidth = 4;
      ctx.strokeRect(-2, -2, PLAYER_WIDTH + 4, PLAYER_HEIGHT + 4);
    }

    ctx.restore();

    // Police Car
    if (s.isArresting) {
      drawPoliceCar(ctx, roadX + s.playerX, s.policeY);
    }

    if (s.policeChaseActive) {
      drawPoliceCar(ctx, roadX + s.chasePoliceX, s.chasePoliceY);
    }

    // Overtaker Warning
    s.vehicles.forEach(v => {
      if (v.pos.y > 800 && v.pos.y < 900) {
        ctx.fillStyle = 'rgba(255, 0, 0, 0.8)';
        ctx.beginPath();
        ctx.moveTo(roadX + v.pos.x + 20, 770);
        ctx.lineTo(roadX + v.pos.x + 10, 790);
        ctx.lineTo(roadX + v.pos.x + 30, 790);
        ctx.fill();
        
        ctx.font = 'bold 12px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('!', roadX + v.pos.x + 20, 785);
      }
    });

    // Party Lights Overlay
    if (s.partyTimer > 0) {
      const hue = (Date.now() / 5) % 360;
      ctx.fillStyle = `hsla(${hue}, 70%, 50%, 0.2)`;
      ctx.fillRect(-500, -500, canvas.width + 1000, canvas.height + 1000); // Larger to cover tilt
      
      // Spotlights
      for (let i = 0; i < 5; i++) {
        const x = (Math.sin(Date.now() / 500 + i) * 0.5 + 0.5) * canvas.width;
        const y = (Math.cos(Date.now() / 700 + i) * 0.5 + 0.5) * canvas.height;
        const grad = ctx.createRadialGradient(x, y, 0, x, y, 200);
        grad.addColorStop(0, `hsla(${(hue + i * 40) % 360}, 100%, 50%, 0.4)`);
        grad.addColorStop(1, 'transparent');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
    }

    // Combo Display
    if (s.combo > 1) {
      ctx.fillStyle = '#F1C40F';
      ctx.font = 'bold 24px sans-serif';
      ctx.textAlign = 'right';
      ctx.shadowBlur = 10;
      ctx.shadowColor = '#000';
      ctx.fillText(`COMBO x${s.combo}`, canvas.width - 20, 100);
      ctx.shadowBlur = 0;
    }
  };

  useEffect(() => {
    requestRef.current = requestAnimationFrame(update);
    return () => {
      if (requestRef.current) cancelAnimationFrame(requestRef.current);
    };
  }, []);

  return (
    <canvas 
      ref={canvasRef} 
      width={800} 
      height={800} 
      className="w-full h-full object-contain bg-zinc-900"
    />
  );
};

export default Game;
