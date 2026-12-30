import { useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { Icon } from './ui.jsx'

// Full-screen viewer shared by the gallery and the trailers
export default function Dialog({ label, onClose, onStep, wide, children }) {
  const ref = useRef(null)
  useEffect(() => {
    const before = document.activeElement
    ref.current.querySelector('button').focus()
    document.documentElement.style.overflow = 'hidden'
    const key = (e) => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'ArrowLeft') onStep?.(-1)
      if (e.key === 'ArrowRight') onStep?.(1)
      if (e.key === 'Tab') {
        const f = [...ref.current.querySelectorAll('button,a,video')]
        const edge = e.shiftKey ? f[0] : f[f.length - 1]
        if (document.activeElement === edge) { e.preventDefault(); (e.shiftKey ? f[f.length - 1] : f[0]).focus() }
      }
    }
    window.addEventListener('keydown', key)
    return () => { window.removeEventListener('keydown', key); document.documentElement.style.overflow = ''; before?.focus?.({ preventScroll: true }) }
  }, [onClose, onStep])
  return (
    <motion.div ref={ref} className="dialog" role="dialog" aria-modal="true" aria-label={label} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <button className="round close" type="button" onClick={onClose} aria-label="Close"><Icon name="close" /></button>
      <motion.div className={`dialog-in ${wide ? 'wide' : ''}`} initial={{ scale: wide ? 0.7 : 0.92, y: wide ? 80 : 24 }} animate={{ scale: 1, y: 0 }} exit={{ scale: wide ? 0.8 : 0.95, y: wide ? 60 : 12 }} transition={{ type: 'spring', stiffness: 210, damping: 25 }}>{children}</motion.div>
    </motion.div>
  )
}
