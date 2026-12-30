// Rendered pictures (tools/blender/stills.py). Files live in visual/pictures.
export const art = (name) => `visual/pictures/${name}.webp`

export const Pic = ({ name, alt = '', w = 960, h = 720, className = '' }) => (
  <img className={className} src={art(name)} alt={alt} width={w} height={h} loading="lazy" decoding="async" draggable="false" />
)
