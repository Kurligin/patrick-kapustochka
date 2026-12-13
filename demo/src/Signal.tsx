import { useEffect, useRef } from 'react'
import type { SessionController } from './session'
import type { Scene } from './director'

// A stereo signal drawn through the space between the hosts. Only the speaking side reacts.
export function Signal({ scene, controller }: { scene: Scene; controller: SessionController }) {
  const ref = useRef<HTMLCanvasElement>(null)
  const sceneRef = useRef(scene)
  sceneRef.current = scene
  useEffect(() => {
    const canvas = ref.current!,
      ctx = canvas.getContext('2d')!,
      stage = canvas.parentElement!
    const reduced = matchMedia('(prefers-reduced-motion: reduce)')
    let id = 0,
      last = 0,
      level = 0,
      w = 0,
      h = 0
    const resize = () => {
      const d = Math.min(2, window.devicePixelRatio)
      w = canvas.clientWidth
      h = canvas.clientHeight
      canvas.width = w * d
      canvas.height = h * d
      ctx.setTransform(d, 0, 0, d, 0, 0)
    }
    const ro = new ResizeObserver(resize)
    ro.observe(canvas)
    resize()
    function draw(ms: number) {
      id = requestAnimationFrame(draw)
      if (ms - last < (reduced.matches ? 125 : 31)) return
      last = ms
      const { speaker, live, ready, awaiting } = sceneRef.current
      const t = reduced.matches ? 0 : ms * 0.00056
      const target = awaiting ? controller.mic.level : live ? controller.audio.level() : 0
      level += (target - level) * (level < target ? 0.75 : 0.27)
      stage.style.setProperty('--level', String(reduced.matches ? 0 : level))
      stage.style.setProperty('--time', String(controller.audio.fraction()))
      ctx.clearRect(0, 0, w, h)
      const a = w * 0.5,
        b = h * 0.5,
        n = w > 650 ? 230 : 110
      ctx.globalCompositeOperation = 'lighter'
      for (const left of [true, false]) {
        const active = awaiting || (left ? speaker === 'lera' : speaker === 'max')
        const span = 1.02 * a
        const ink = left ? '75,167,255' : '255,142,78'
        const tint = (opacity: number) => `rgba(${ink},${opacity})`
        const grad = ctx.createLinearGradient(0, 0, span, 0)
        grad.addColorStop(0, tint(0))
        grad.addColorStop(0.24, tint(0.6))
        grad.addColorStop(0.6, tint(1))
        grad.addColorStop(1, tint(0.09))
        ctx.save()
        ctx.translate(a + (left ? -1 : 1) * span, b)
        ctx.scale(left ? 1 : -1, 1)
        ctx.strokeStyle = grad
        const beat = active ? level : 0
        for (let l = 0; l < 27; l++) {
          const p = l / 26,
            cycle = p * 2 - 1
          ctx.beginPath()
          for (let i = 0; i <= n; i++) {
            const u = i / n,
              x = span * u
            const envelope = Math.sin(u * Math.PI) ** 1.5
            const f =
              Math.sin(8.7 * u + cycle * 1.72 + t * (left ? 1 : -0.83)) +
              Math.cos(14 * u - 2.2 * cycle - t * 0.93) * 0.4
            const y =
              envelope *
              (b * 0.36 * f * (0.12 + 0.86 * Math.abs(cycle)) +
                beat * b * 0.65 * Math.sin(u * 19 + p * 4 + t * 8)) *
              Math.sin(u * 4.25 + 0.3)
            if (!i) ctx.moveTo(x, y)
            else ctx.lineTo(x, y)
          }
          ctx.lineWidth = l % 9 === 0 ? 1.15 : 0.72
          ctx.globalAlpha = (l % 9 === 0 ? 0.57 : 0.233) * (ready ? 1 : active ? 1 : 0.45)
          ctx.stroke()
        }
        ctx.fillStyle = grad
        for (let i = 0; i < 180; i++) {
          const x = ((i / 180) * span + t * 6) % span
          const y =
            Math.sin(i * 37.1 + t * 0.23) *
            b *
            0.67 *
            Math.sin(i * 53.8) *
            Math.sin((x / span) * Math.PI)
          ctx.globalAlpha = 0.13 + 0.33 * Math.cos(i * 17 + t) ** 2
          ctx.fillRect(x, y, 1, 1)
        }
        ctx.restore()
      }
    }
    id = requestAnimationFrame(draw)
    return () => {
      cancelAnimationFrame(id)
      ro.disconnect()
    }
  }, [controller])
  return <canvas aria-hidden ref={ref} className="signal" />
}
