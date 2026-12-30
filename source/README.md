# Source code of the page

React 18, Tailwind CSS 3, Three.js and Framer Motion, built with Vite.

    npm install
    npm run dev      # local server
    npm run build    # writes ../index.html and ../app

## Where to change things

| What | File |
| --- | --- |
| All copy, links, dates, FAQ, system requirements | `src/data/content.js` |
| File behind the Download button | `LOCO_DOWNLOAD` in `index.html` |
| Pictures in About, Game Modes, Updates and Community | `../visual/pictures/`, made by `tools/blender/stills.py` |
| Section order and station names | `STATIONS` in `src/data/content.js`, then `src/App.jsx` |
| Brand colours and fonts | `tailwind.config.js` and `src/index.css` |
| Trailer file and caption | `../visual/trailer/`, `TRAILER` in `src/data/content.js` |
| Sky, ground and light per station | `src/three/palette.js` |
| Camera angle per station | `SHOTS` in `src/three/world.js` |
| How the train moves, springs, rods | `src/three/train.js` |
| Animals and tail physics | `src/three/crew.js` (places, tails), `src/three/toon.js` (body rig, faces, gestures) |
| What grows and stands where | `src/three/layout.js` |
| Ground shape and ground texture | `src/three/palette.js`, `src/three/terrain.js` |
| Clouds, smoke, dust, snow | `src/three/atmosphere.js` |
| Bloom, occlusion, focus, grading | `src/three/post.js` |
| The 3D models themselves | `tools/blender/*.py`, then `sh tools/build-models.sh` |

## Download buttons

Put the file in `../download/` and name it
`LocoRailsAndTails` with its own extension (`.zip`, `.exe`, `.msi`, `.rar`, `.7z`, `.dmg`, `.apk`).
Every Download button uses it. For another name or address edit `LOCO_DOWNLOAD` in
`index.html`. Until the file exists the button answers with a short note.

## 3D

`sh tools/build-models.sh` rebuilds the models with Blender 5 (`PYTHON` points to a
Python that has `bpy`, `numpy`, `scipy`, `scikit-image`). The crew is sculpted as
smooth volumes, then dressed and given fur. `foliage_tex.py` draws the plant and
rock textures, `stills.py` renders the pictures (its header lists the steps) and
`finish.py` saves them as WebP.

A worker (`src/three/builder.worker.js`) unpacks the models and builds the ground
and the layout, so the page keeps scrolling while the world loads. Every shader is
compiled and every station drawn once before the train appears. After that the
page watches its own frame times and moves between five quality levels (`LEVELS`
in `src/three/world.js`). The world stops while the trailer plays or the tab is
hidden.

The train and its animals are original designs, not the heroes of the game.

## Opening, crew and moving scenery

- Opening film: `openingShot()` in `src/three/world.js`, loading board and steam in `src/components/TrainStage.jsx`.
- What each animal does: `ACTS` (the gestures) and `HERE` (extra ones per stretch of the route) in `src/three/toon.js`.
- Tumbleweeds, butterflies, flags and chimney smoke: `src/three/life.js`. Wind: `SWAY` and `SPRING` in `src/three/materials.js`.
- Game logo: `python tools/logo.py logo.png` prepares the files in `../visual/logo`.

## Sound

Every sound is synthesised by `tools/sound/make.py` (music, five places, train, clicks) and
saved in `../sound`. `src/lib/sound.js` mixes them: `PLACES`, `LOUD` and `TUNE` set what each
station sounds like. Add `data-sound="name"` to an element to change its click. To use other
recordings, keep the file names and loop lengths in `src/lib/sounds.json`.

## Media

The trailer is the original MP4, byte for byte. The screenshots are official ones,
converted to WebP. This is a design prototype, not the official website. Loco:
Rails & Tails belongs to Hot Potato Games. Get their approval before publishing it.
