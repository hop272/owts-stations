# OWTS Station Kit

Shared CC0 textures and ready-made station parts for Open World Train Sim
station plugins. Use this kit so every station model does not remake the same
bench, fence, canopy, lamp post and brick texture.

## What is here

| Folder | Contents |
| --- | --- |
| `textures/` | 1024 px CC0 textures: colour, normal (OpenGL, +Y up) and roughness JPEGs |
| `parts/` | Low-poly GLB parts with textures embedded in each file |
| `starter/` | `station_kit_starter.blend` with all parts, materials and linked textures |
| `CREDITS.md` | Licence, source, author and licence for every texture and part |

The whole kit is about 12 MB. Every texture is 1024 × 1024 (the flat glass
normal map is 512 × 512). No 4K sets.

## Start in Blender

1. Clone the repository and keep the `assets/` folder together. Material image
   paths in the starter file are relative (`//../textures/...`), so do not move
   the `.blend` away from `assets/textures/`.
2. Open `assets/starter/station_kit_starter.blend`.
3. All parts are in the `StationKitParts` collection, laid out in a row on the
   ground. Materials already have the colour, normal and roughness maps linked.
4. Duplicate or append the parts you need into your own station scene. Move a
   part so its origin sits at the place you want, or copy the object data and
   set the location.
5. Edit the `NameBoard` and `NumberBoard` image textures to show your station
   name and platform number. The starter uses `STATION` and `1` as placeholders.
6. Export the station model as one binary glTF: **File > Export > glTF 2.0**,
   format **glTF Binary (.glb)**, with images embedded. That file is the
   plugin's `station.glb`.

To start from a single part in Godot or another tool, load the GLB directly
from `assets/parts/`. Each GLB embeds the textures it uses, so it works alone.

## Model frame and sizes

Every part uses the same frame as a station plugin: origin at the ground
contact point, **+Y up**, **+Z along the direction of travel**, **+X to the
left of travel** (right-handed). All parts sit on Y = 0.

| Part | File | Size X × Y × Z (m) | Triangles | Notes |
| --- | --- | --- | --- | --- |
| Lamp post | `parts/lamp_post.glb` | 0.68 × 5.28 × 0.60 | 320 | Cast iron, ladder bar, glass lantern |
| Bench | `parts/bench.glb` | 1.86 × 0.94 × 0.59 | 252 | Cast iron ends, timber seat and back slats |
| Litter bin | `parts/litter_bin.glb` | 0.46 × 1.00 × 0.45 | 256 | Cast iron, dark opening band |
| Rectangular planter | `parts/planter_rect.glb` | 1.26 × 0.56 × 0.56 | 156 | Timber, soil top |
| Round planter | `parts/planter_round.glb` | 0.77 × 0.56 × 0.77 | 120 | Dressed stone, soil top |
| Timber fence | `parts/fence.glb` | 2.40 × 1.18 × 0.13 | 60 | 2.4 m post-and-rail section |
| Metal railing | `parts/railing.glb` | 1.85 × 1.08 × 0.10 | 216 | 1.85 m cast iron railing section |
| Platform edge coping | `parts/platform_coping.glb` | 0.45 × 0.06 × 2.00 | 24 | 2.0 m coping along Z, white line on the −X (track) edge |
| Canopy frame | `parts/canopy_frame.glb` | 2.73 × 3.44 × 4.12 | 684 | 4.0 m bay along Z, 4 columns, knee brackets, glass roof |
| Station name board | `parts/name_board.glb` | 2.10 × 2.20 × 0.06 | 36 | Two posts, blue board, face reads from −Z/−Y; replace texture |
| Platform number board | `parts/number_board.glb` | 0.50 × 2.24 × 0.06 | 24 | Single post, white board, replace texture |

Repeating parts (coping, fence, railing, canopy) tile on the listed length so
you can place several in a row with the same spacing.

## Textures

Each folder in `textures/` holds `<name>_color.jpg`, `<name>_normal.jpg` and
`<name>_rough.jpg`. Tiles are square; the material tile size is the world
size that one texture repeat covers in the kit parts.

| Folder | Use | Tile size in kit (m) |
| --- | --- | --- |
| `brick/` | Red brick walls | 2.0 |
| `stone/` | Rough rubble stone walls | 2.5 |
| `dressed_stone/` | Dressed ashlar stone, plinths, planters | 2.0 |
| `slate_roof/` | Slate roof coverings | 1.5 |
| `concrete/` | Concrete, platform edge coping | 1.5 |
| `painted_metal/` | Painted steel and cast iron (white base plus dark and mid tinted colour maps) | 0.8 |
| `glass/` | Glazing for canopies and lanterns (colour, roughness, flat normal) | 1.0 |
| `paving/` | Platform paving and setts | 1.5 |
| `timber/` | Benches, fences, planters | 1.0 |
| `signs/` | Station name board and platform number board textures | 0..1 per board |

Normal maps are OpenGL style (+Y up). Use them as-is in Godot and Blender.

## Using the kit in a station plugin

The game downloads one zip per plugin and reads one `station.glb` from it.
Copy the kit parts and textures your station needs into your own plugin
working folder, build your `station.glb` from them, and credit the kit and its
texture sources in `credits.txt`. See the "Using the shared station kit"
section in [`../PUBLISHING.md`](../PUBLISHING.md) for the exact steps and a
credits example.

## Licence

All kit parts and textures are CC0-1.0, the same licence as the sources. See
[`CREDITS.md`](CREDITS.md).
