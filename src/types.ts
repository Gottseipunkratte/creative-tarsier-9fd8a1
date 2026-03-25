export interface GasStation {
  id: string;
  y: number;
  width: number;
  height: number;
}

export enum GameState {
  START,
  LOBBY,
  PLAYING,
  GAMEOVER,
  SHOP
}

export interface Position {
  x: number;
  y: number;
}

export interface Entity {
  id: string;
  pos: Position;
  width: number;
  height: number;
  speed: number;
}

export interface Vehicle extends Entity {
  type: 'car' | 'truck';
  color: string;
  behavior?: 'normal' | 'aggressive' | 'brake_check';
  targetLane?: number;
  laneChangeTimer?: number;
}

export interface Item extends Entity {
  type: 'beer' | 'beans' | 'disco';
}

export interface SalatPerson extends Entity {
  speechTimer: number;
}

export interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  life: number;
  color: string;
  size: number;
}

export enum GameMode {
  NORMAL = 'normal',
  HARDCORE = 'hardcore',
  MULTIPLAYER = 'multiplayer'
}

export interface PlayerState {
  id: string;
  x: number;
  y: number;
  lane: number;
  color: string;
  carType: string;
  licensePlate: string;
  licensePlateOwned: boolean;
  isFarting: boolean;
  fartColor: string;
  name: string;
  isReady: boolean;
}

export enum EnvironmentType {
  HIGHWAY = 'highway',
  FOREST = 'forest',
  CITY = 'city',
  DESERT = 'desert'
}

export interface Upgrades {
  maxHealth: number;
  healthLevel: number;
  boostDuration: number;
  boostLevel: number;
  carColor: string;
  ownedCarColors: string[];
  fartColor: string;
  ownedFartColors: string[];
  startingSpeed: number;
  // Consumables
  magnetCount: number;
  armorCount: number;
  multiplierCount: number;
  tireCount: number;
  radarCount: number;
  turboCount: number;
  carType: string;
  ownedCarTypes: string[];
  licensePlate: string;
  licensePlateOwned: boolean;
}
