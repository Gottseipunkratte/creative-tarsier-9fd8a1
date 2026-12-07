import Phaser from 'phaser'
import { appearancePaletteIndex, generateOfficeTextures } from './proceduralAssets'
import { astar, type Point } from './pathfinding'
import { ACTIVITY_LABELS } from './statusMapping'

export type OfficeEmployee = {
  id: number
  first_name: string
  last_name: string
  appearance: string
  gender: string
  position: string
  personality: string
  skills: string[]
  specializations: string[]
  memory: unknown[]
  work_status: string
  department_id?: number | null
  presence: {
    room_id?: number | null
    tile_x: number
    tile_y: number
    visual_activity: string
  }
}

export type OfficeLayout = {
  map: { width: number; height: number; tile_size: number }
  rooms: {
    id: number
    key: string
    name: string
    room_type: string
    x: number
    y: number
    width: number
    height: number
    color: string
  }[]
  furniture: {
    id: number
    kind: string
    label: string
    tile_x: number
    tile_y: number
    blocking: boolean
  }[]
  employees: OfficeEmployee[]
  walkability: boolean[][]
}

export type OfficeCallbacks = {
  onSelectEmployee: (employee: OfficeEmployee, screen: { x: number; y: number }) => void
  onContextEmployee: (employee: OfficeEmployee, screen: { x: number; y: number }) => void
  onEmptyClick?: () => void
}

type AgentSprite = {
  root: Phaser.GameObjects.Container
  body: Phaser.GameObjects.Image
  status: Phaser.GameObjects.Image
  label: Phaser.GameObjects.Text
  progress: Phaser.GameObjects.Graphics
  employee: OfficeEmployee
  path: Point[]
  moving: boolean
}

export class OfficeScene extends Phaser.Scene {
  private layout!: OfficeLayout
  private callbacks!: OfficeCallbacks
  private agents = new Map<number, AgentSprite>()
  private tileSize = 32
  private walkability: boolean[][] = []

  constructor() {
    super('OfficeScene')
  }

  init(data: { layout: OfficeLayout; callbacks: OfficeCallbacks }) {
    this.layout = data.layout
    this.callbacks = data.callbacks
    this.tileSize = data.layout.map.tile_size || 32
    this.walkability = data.layout.walkability
  }

  create() {
    generateOfficeTextures(this)
    this.cameras.main.setBackgroundColor('#0b1620')
    this.drawMap()
    this.drawFurniture()
    this.spawnEmployees()
    this.input.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
      if (!pointer.rightButtonDown()) this.callbacks.onEmptyClick?.()
    })
    this.cameras.main.setBounds(
      0,
      0,
      this.layout.map.width * this.tileSize,
      this.layout.map.height * this.tileSize,
    )
    this.cameras.main.centerOn(400, 300)
    this.input.on('wheel', (_p: unknown, _g: unknown, _dx: number, dy: number) => {
      const zoom = Phaser.Math.Clamp(this.cameras.main.zoom - dy * 0.001, 0.55, 1.6)
      this.cameras.main.setZoom(zoom)
    })
    let dragging = false
    let lastX = 0
    let lastY = 0
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => {
      if (p.middleButtonDown() || p.rightButtonDown()) {
        dragging = true
        lastX = p.x
        lastY = p.y
      }
    })
    this.input.on('pointerup', () => {
      dragging = false
    })
    this.input.on('pointermove', (p: Phaser.Input.Pointer) => {
      if (!dragging) return
      this.cameras.main.scrollX -= (p.x - lastX) / this.cameras.main.zoom
      this.cameras.main.scrollY -= (p.y - lastY) / this.cameras.main.zoom
      lastX = p.x
      lastY = p.y
    })
  }

  private drawMap() {
    const { width, height } = this.layout.map
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const walkable = this.walkability[y]?.[x]
        const key = walkable ? 'tile-floor' : 'tile-wall'
        this.add.image(x * this.tileSize + 16, y * this.tileSize + 16, key).setDepth(0)
      }
    }
    for (const room of this.layout.rooms) {
      const color = Phaser.Display.Color.HexStringToColor(room.color || '#d9e2e8').color
      const g = this.add.graphics().setDepth(1)
      g.fillStyle(color, 0.35)
      g.fillRect(
        room.x * this.tileSize,
        room.y * this.tileSize,
        room.width * this.tileSize,
        room.height * this.tileSize,
      )
      g.lineStyle(2, 0x13262f, 0.45)
      g.strokeRect(
        room.x * this.tileSize,
        room.y * this.tileSize,
        room.width * this.tileSize,
        room.height * this.tileSize,
      )
      this.add
        .text(room.x * this.tileSize + 6, room.y * this.tileSize + 4, room.name, {
          fontFamily: 'monospace',
          fontSize: '10px',
          color: '#13262f',
        })
        .setDepth(2)
    }
  }

  private drawFurniture() {
    for (const item of this.layout.furniture) {
      const key = `furn-${item.kind}`
      const texture = this.textures.exists(key) ? key : 'furn-desk'
      this.add
        .image(item.tile_x * this.tileSize + 16, item.tile_y * this.tileSize + 16, texture)
        .setDepth(3)
        .setData('furniture', item)
    }
  }

  private spawnEmployees() {
    for (const employee of this.layout.employees) {
      this.upsertAgent(employee)
    }
  }

  upsertAgent(employee: OfficeEmployee) {
    const existing = this.agents.get(employee.id)
    if (existing) {
      existing.employee = employee
      this.applyActivity(existing, employee.presence.visual_activity || 'waiting')
      return existing
    }
    const palette = appearancePaletteIndex(employee.appearance || '', employee.id)
    const body = this.add.image(0, 0, `agent-${palette}`).setOrigin(0.5, 1)
    const status = this.add.image(0, -30, 'status-waiting').setOrigin(0.5)
    const label = this.add
      .text(0, -42, `${employee.first_name}`, {
        fontFamily: 'monospace',
        fontSize: '9px',
        color: '#f4f8fa',
        backgroundColor: '#13262f88',
        padding: { x: 3, y: 1 },
      })
      .setOrigin(0.5)
    const progress = this.add.graphics()
    const root = this.add.container(
      employee.presence.tile_x * this.tileSize + 16,
      employee.presence.tile_y * this.tileSize + 24,
      [body, status, label, progress],
    )
    root.setDepth(10)
    root.setSize(20, 28)
    root.setInteractive(new Phaser.Geom.Rectangle(-10, -28, 20, 28), Phaser.Geom.Rectangle.Contains)
    const agent: AgentSprite = {
      root,
      body,
      status,
      label,
      progress,
      employee,
      path: [],
      moving: false,
    }
    root.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
      pointer.event.stopPropagation?.()
      const screen = { x: pointer.x, y: pointer.y }
      if (pointer.rightButtonDown()) this.callbacks.onContextEmployee(employee, screen)
      else this.callbacks.onSelectEmployee(employee, screen)
    })
    this.agents.set(employee.id, agent)
    this.applyActivity(agent, employee.presence.visual_activity || 'waiting')
    return agent
  }

  applyActivity(agent: AgentSprite, activity: string) {
    const key = `status-${activity}`
    if (this.textures.exists(key)) agent.status.setTexture(key)
    agent.label.setText(`${agent.employee.first_name} · ${ACTIVITY_LABELS[activity] || activity}`)
    agent.progress.clear()
    if (activity === 'working' || activity === 'writing' || activity === 'documents') {
      agent.progress.fillStyle(0x3dd68c, 0.9)
      agent.progress.fillRect(-10, -36, 20 * 0.65, 3)
      this.tweens.add({
        targets: agent.body,
        y: -1,
        duration: 400,
        yoyo: true,
        repeat: -1,
      })
    } else if (activity === 'phone') {
      this.tweens.add({
        targets: agent.status,
        angle: { from: -12, to: 12 },
        duration: 350,
        yoyo: true,
        repeat: -1,
      })
    } else if (activity === 'meeting') {
      this.tweens.add({
        targets: agent.root,
        scaleX: 1.05,
        scaleY: 1.05,
        duration: 700,
        yoyo: true,
        repeat: -1,
      })
    } else if (activity === 'break') {
      agent.body.setAlpha(0.85)
    } else {
      agent.body.setAlpha(1)
      agent.body.y = 0
      agent.root.setScale(1)
    }
  }

  updatePresence(
    employeeId: number,
    data: { tile_x?: number; tile_y?: number; visual_activity?: string; work_status?: string },
  ) {
    const agent = this.agents.get(employeeId)
    if (!agent) return
    if (data.visual_activity) this.applyActivity(agent, data.visual_activity)
    if (data.tile_x != null && data.tile_y != null) {
      const goal = { x: Math.round(data.tile_x), y: Math.round(data.tile_y) }
      const start = {
        x: Math.round(agent.root.x / this.tileSize),
        y: Math.round(agent.root.y / this.tileSize),
      }
      const path = astar(this.walkability, start, goal)
      if (path.length > 1) {
        agent.path = path.slice(1)
        agent.moving = true
        this.applyActivity(agent, 'walking')
      } else {
        agent.root.x = goal.x * this.tileSize + 16
        agent.root.y = goal.y * this.tileSize + 24
      }
    }
  }

  setLayout(layout: OfficeLayout) {
    this.layout = layout
    this.walkability = layout.walkability
    for (const employee of layout.employees) this.upsertAgent(employee)
  }

  update(_time: number, delta: number) {
    const speed = 0.08 * delta
    for (const agent of this.agents.values()) {
      if (!agent.moving || agent.path.length === 0) continue
      const next = agent.path[0]
      const tx = next.x * this.tileSize + 16
      const ty = next.y * this.tileSize + 24
      const dx = tx - agent.root.x
      const dy = ty - agent.root.y
      const dist = Math.hypot(dx, dy)
      if (dist < 2) {
        agent.root.x = tx
        agent.root.y = ty
        agent.path.shift()
        if (agent.path.length === 0) {
          agent.moving = false
          this.applyActivity(agent, agent.employee.presence.visual_activity || 'waiting')
        }
      } else {
        agent.root.x += (dx / dist) * Math.min(speed, dist)
        agent.root.y += (dy / dist) * Math.min(speed, dist)
      }
    }
  }
}