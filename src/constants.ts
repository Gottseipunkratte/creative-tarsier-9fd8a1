export const LANE_COUNT = 4;
export const LANE_WIDTH = 80;
export const ROAD_WIDTH = LANE_COUNT * LANE_WIDTH;
export const PLAYER_WIDTH = 40;
export const PLAYER_HEIGHT = 70;

export const INITIAL_SPEED = 5;
export const MAX_SPEED = 15;
export const SPEED_INCREMENT = 0.0001;

export const TRAFFIC_SPAWN_CHANCE = 0.02;
export const ITEM_SPAWN_CHANCE = 0.01;

export const COLORS = {
  ROAD: '#333333',
  LANE_MARKER: '#FFFFFF',
  GRASS: '#2D5A27',
  PLAYER: '#E74C3C',
  BEER: '#F1C40F',
  BEANS: '#27AE60',
  FART: '#2ECC71',
  DISCO: '#9B59B6',
};

export const ENVIRONMENTS = {
  highway: {
    road: '#333333',
    grass: '#2D5A27',
    marker: '#FFFFFF',
    side: '#1E3A1A'
  },
  forest: {
    road: '#2C3E50',
    grass: '#1B4D3E',
    marker: '#BDC3C7',
    side: '#0D2B21'
  },
  city: {
    road: '#1A1A1A',
    grass: '#2C3E50',
    marker: '#3498DB',
    side: '#141E30'
  },
  desert: {
    road: '#7F8C8D',
    grass: '#D4AC0D',
    marker: '#ECF0F1',
    side: '#9A7D0A'
  }
};
