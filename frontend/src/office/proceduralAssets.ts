/** Prozedurale Pixel-Art-Texturen (keine Fremdlizenzen). */

import Phaser from 'phaser'

function px(g: Phaser.GameObjects.Graphics, color: number, x: number, y: number, w = 1, h = 1) {
  g.fillStyle(color, 1)
  g.fillRect(x, y, w, h)
}

export function generateOfficeTextures(scene: Phaser.Scene) {
  const tile = scene.make.graphics({ x: 0, y: 0 })
  px(tile, 0xb8c4cc, 0, 0, 32, 32)
  px(tile, 0xc5d0d8, 0, 0, 32, 1)
  px(tile, 0xaeb8c0, 0, 31, 32, 1)
  tile.generateTexture('tile-floor', 32, 32)
  tile.destroy()

  const wall = scene.make.graphics({ x: 0, y: 0 })
  px(wall, 0x6e7c86, 0, 0, 32, 32)
  px(wall, 0x87949c, 0, 0, 32, 4)
  wall.generateTexture('tile-wall', 32, 32)
  wall.destroy()

  const kinds: Record<string, (g: Phaser.GameObjects.Graphics) => void> = {
    desk: (g) => {
      px(g, 0x8b5a2b, 2, 10, 28, 14)
      px(g, 0x3a3a3a, 8, 4, 16, 10)
      px(g, 0x7ec8e3, 10, 6, 12, 6)
    },
    chair: (g) => {
      px(g, 0x2f4f4f, 10, 12, 12, 12)
      px(g, 0x1f3333, 12, 8, 8, 6)
    },
    plant: (g) => {
      px(g, 0x8b4513, 12, 20, 8, 8)
      px(g, 0x2e8b57, 8, 8, 16, 14)
      px(g, 0x3cb371, 10, 4, 12, 8)
    },
    sofa: (g) => {
      px(g, 0xb22222, 2, 12, 28, 14)
      px(g, 0x8b0000, 2, 8, 6, 10)
      px(g, 0x8b0000, 24, 8, 6, 10)
    },
    table: (g) => {
      px(g, 0x5c4033, 4, 8, 24, 16)
      px(g, 0x7a5a44, 6, 10, 20, 12)
    },
    server: (g) => {
      px(g, 0x2b2b2b, 8, 4, 16, 24)
      px(g, 0x3dd68c, 10, 8, 4, 2)
      px(g, 0xf2c14e, 10, 12, 4, 2)
      px(g, 0x5ec4d4, 10, 16, 4, 2)
    },
    shelf: (g) => {
      px(g, 0x6b4423, 4, 4, 24, 24)
      px(g, 0xd2b48c, 6, 8, 20, 3)
      px(g, 0xd2b48c, 6, 16, 20, 3)
      px(g, 0xd2b48c, 6, 24, 20, 2)
    },
  }

  for (const [name, draw] of Object.entries(kinds)) {
    const g = scene.make.graphics({ x: 0, y: 0 })
    draw(g)
    g.generateTexture(`furn-${name}`, 32, 32)
    g.destroy()
  }

  // Basis-Figur 16x24 in mehreren Farben
  const palettes = [
    0x0f4c5c, 0xd97706, 0x2e8b57, 0xb22222, 0x4b0082, 0x1e90ff, 0x8b4513, 0x2f4f4f,
  ]
  palettes.forEach((color, index) => {
    const g = scene.make.graphics({ x: 0, y: 0 })
    px(g, 0xffe0bd, 5, 2, 6, 6) // Kopf
    px(g, color, 4, 8, 8, 10) // Koerper
    px(g, 0x222222, 4, 18, 3, 6) // Beine
    px(g, 0x222222, 9, 18, 3, 6)
    g.generateTexture(`agent-${index}`, 16, 24)
    g.destroy()
  })

  const statusColors: Record<string, number> = {
    waiting: 0x9bb0bb,
    working: 0x3dd68c,
    writing: 0x5ec4d4,
    phone: 0xf2c14e,
    meeting: 0xd97706,
    walking: 0xffffff,
    break: 0xb57edc,
    documents: 0x87ceeb,
    error: 0xf97066,
  }
  for (const [name, color] of Object.entries(statusColors)) {
    const g = scene.make.graphics({ x: 0, y: 0 })
    px(g, color, 0, 0, 8, 8)
    g.generateTexture(`status-${name}`, 8, 8)
    g.destroy()
  }
}

export function appearancePaletteIndex(appearance: string, id: number): number {
  let hash = id * 17
  for (let i = 0; i < appearance.length; i++) hash = (hash + appearance.charCodeAt(i) * (i + 3)) % 997
  return Math.abs(hash) % 8
}