import { useEffect, useRef } from 'react'
import { motion, useMotionValue, useSpring, useTransform } from 'framer-motion'
import { art } from './Art.jsx'

// The menu train. Rendered side on, in the same units as the big one (1 unit = --k),
// so the wheels can be placed where they really sit and roll by the distance travelled.
const WHEELS = [[-1.45, 0.68], [-0.02, 0.68], [1.3, 0.42], [2.35, 0.42], [-5.65, 0.42], [-3.85, 0.42]]

export default function NavTrain({ x, unit }) {
  const box = useRef(null)
  const smooth = useSpring(x, { stiffness: 26, damping: 12, mass: 1.1 })
  const left = useTransform(smooth, (v) => v - unit * 5.7)
  const gone = useMotionValue(0) // always grows: the train turns round instead of reversing
  const big = useTransform(gone, (d) => (d / (0.68 * unit)) * 57.3), small = useTransform(gone, (d) => (d / (0.42 * unit)) * 57.3)

  useEffect(() => {
    let before = smooth.get(), rest
    const off = smooth.on('change', (v) => {
      const d = v - before; before = v
      if (Math.abs(d) > 200) return
      gone.set(gone.get() + Math.abs(d))
      const c = box.current.classList
      if (Math.abs(d) > 0.08) { c.toggle('back', d < 0); c.add('moving'); clearTimeout(rest); rest = setTimeout(() => { c.remove('moving'); c.remove('back') }, 260) }
    })
    return () => { off(); clearTimeout(rest) }
  }, [smooth, gone])

  return (
    <motion.span className="nav-train" style={{ x: left }}>
      <span ref={box}>
        <i /><i /><i />
        <img src={art('nav_body')} alt="" width="456" height="182" draggable="false" />
        {WHEELS.map(([wx, r]) => <motion.img key={wx} src={art(r > 0.5 ? 'nav_wheel_big' : 'nav_wheel_small')} alt="" draggable="false" style={{ rotate: r > 0.5 ? big : small, left: `calc(${wx + 7.4 - (r > 0.5 ? 0.7 : 0.435)} * var(--k))`, bottom: `calc(${(r > 0.5 ? 0.74 : 0.47) + 0.03 - (r > 0.5 ? 0.7 : 0.435)} * var(--k))`, width: `calc(${r > 0.5 ? 1.4 : 0.87} * var(--k))` }} />)}
      </span>
    </motion.span>
  )
}
