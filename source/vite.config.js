import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { createReadStream, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

// The site is the folder above this one. Pictures, models, sound and the download live there
// once, and are used by both `npm run dev` and the finished page.
const SITE = fileURLToPath(new URL('..', import.meta.url))
const TYPE = { json: 'application/json', mp3: 'audio/mpeg', mp4: 'video/mp4', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg' }
const type = (f) => TYPE[f.split('.').pop()] || 'application/octet-stream'

const site = {
  name: 'loco-site',
  configureServer(server) {
    server.middlewares.use((req, res, next) => {
      const path = decodeURIComponent(req.url.split('?')[0])
      if (!/^\/(visual|sound|download)\//.test(path) || path.includes('..')) return next()
      try { if (!statSync(SITE + path).isFile()) throw 0 } catch { res.statusCode = 404; return res.end() }
      res.setHeader('Content-Type', type(path))
      createReadStream(SITE + path).pipe(res)
    })
  },
  closeBundle() {
    // A page opened with a double click may not read files, so for that case only they are also packed here
    const all = {}
    for (const d of ['visual/models-3d', 'visual/textures', 'sound'])
      for (const f of readdirSync(`${SITE}/${d}`)) if (TYPE[f.split('.').pop()]) all[`${d}/${f}`] = `data:${type(f)};base64,${readFileSync(`${SITE}/${d}/${f}`).toString('base64')}`
    writeFileSync(`${SITE}/app/pack.js`, `window.LOCO_FILES=${JSON.stringify(all)}`)
    const html = readFileSync(`${SITE}/index.html`, 'utf8').replace(/ crossorigin/g, '').replace(/ vite-ignore/g, '')
      .replace(/<script type="module" src="([^"]+)"><\/script>/, `<script>if (location.protocol === 'file:') document.write('<script src="./app/pack.js" defer><\\/script>')</script>\n  <script defer src="$1"></script>`)
    writeFileSync(`${SITE}/index.html`, html)
  },
}

export default defineConfig(({ command }) => ({
  base: command === 'build' ? './' : '/',
  publicDir: false,
  plugins: [react(), site],
  worker: { format: 'iife' },
  build: {
    outDir: '..', emptyOutDir: false, modulePreload: false, chunkSizeWarningLimit: 2000,
    assetsInlineLimit: (f) => (/\.woff2?$/.test(f) ? true : false),
    rollupOptions: { output: { format: 'iife', inlineDynamicImports: true, entryFileNames: 'app/site.js', assetFileNames: 'app/[name][extname]' } },
  },
}))
