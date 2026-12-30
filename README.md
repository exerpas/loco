# Loco: Rails & Tails, página del juego

Prototipo de página interactiva con un tren 3D para el juego **Loco: Rails & Tails**.
Es un concepto de diseño no oficial. El nombre, el logo, el tráiler y las capturas pertenecen a sus dueños, Hot Potato Games.

## Qué hay en cada carpeta

| Carpeta | Contenido |
| --- | --- |
| `index.html` | La página. Se abre con doble clic o desde GitHub Pages |
| `visual/` | **Todo lo visual** |
| `visual/logo/` | Logo del juego e icono de Steam |
| `visual/screenshots/` | Capturas del juego |
| `visual/pictures/` | Ilustraciones de About, Game Modes, Community y el tren del menú |
| `visual/trailer/` | Tráiler y su portada |
| `visual/models-3d/` | Tren, personajes, edificios y naturaleza en 3D |
| `visual/textures/` | Nubes, roca, madera y plantas |
| `sound/` | Música, ambiente y efectos |
| `download/` | Pon aquí el juego con el nombre `LocoRailsAndTails` (`.zip`, `.exe`...) |
| `app/` | Programa de la página ya preparado. No hace falta tocarlo |
| `source/` | Código para modificar la página |

Para cambiar una imagen, sustituye el archivo en `visual/` por otro con el mismo nombre.

## Ponerla en internet con GitHub Pages

En el repositorio: **Settings → Pages → Deploy from a branch → main → / (root) → Save**.

## Modificar el código

    cd source
    npm install
    npm run dev      # verla mientras la cambias
    npm run build    # actualizar index.html y app/

Más detalles en `source/README.md`.
