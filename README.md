# NBA Live Environment Tools v1.5.7

Blender tools for importing, editing, rebuilding, and creating NBA Live EBO-based models and their related FSH textures.

The add-on is focused on the NBA Live 2005-08 PC asset generation, with dedicated workflows for stadiums, courts, backboards, nets, player/coach morph models, native FSH archives, and selected original-Xbox arena assets.

> Keep backups of original game files and test exported assets individually in-game before distributing a finished package.

## What is new in v1.5.7

### Native mipmap generation

FSH rebuilding can now generate native EA-style mip chains instead of always writing a single image level.

The Blender workflows provide two controls:

```text
Mip all textures to 32
Mip to 32 TextureNames
```

- Enable **Mip all textures to 32** to mip every rebuilt/exported texture.
- Leave it disabled and enter comma-separated TextureNames to mip only selected textures.
- Mips are generated successively at half width/height until the next level would make either dimension smaller than 32 pixels.

Examples:

```text
1024x1024 -> 512x512 -> 256x256 -> 128x128 -> 64x64 -> 32x32
512x64    -> 256x32
128x128   -> 64x64 -> 32x32
64x32     -> single level
```

The writer uses the native FSH mip-count encoding and concatenates mip payloads in EA order: base level first, followed by each smaller level.

Alpha textures use alpha-aware downsampling to reduce dark fringes around transparent artwork. When rebuilding supported existing formats, DXT1, DXT5, and ARGB1555 are preserved where possible instead of being unnecessarily converted.

Mip-to-32 support is available in:

- existing EBO + FSH repacking;
- scratch stadium export;
- scratch court export;
- backboard package export.

The bundled standalone `fsh_tool.py` also supports selective mip-to-32 generation by TextureName through its GUI field and `--mip32` CLI argument.

### `odrn` / dorna handling

Stadium playoff/finals adboard texture `odrn` now follows the engine-specific layout automatically during native stadium package creation:

```text
xxxxstd.fsh      -> contains odrn
xxxxstd_vram.fsh -> odrn is not moved here
xxxxdorna.fsh    -> contains only odrn
```

For example, exporting `boststd.ebo` with an `odrn` texture creates:

```text
boststd.fsh
boststd_vram.fsh
bostdorna.fsh
```

Even if a material/archive override attempts to place `odrn` in VRAM, the stadium FSH writer forces it back into the main `xxxxstd.fsh` archive.

### Backboard mip support

The Backboard EBO panel now has the same mip controls as the environment tools:

```text
Mip all textures to 32
Mip to 32 TextureNames
```

They apply to generated/rebuilt backboard FSH textures while keeping the existing backboard package and semantic shot-clock workflow intact.

---

## Major v1.5.6 features retained in v1.5.7

### Full jumbotron material set

The **NBA Live Environments** panel includes **Create Full Jumbotron Set**.

Choose a source material and the tool creates the complete 69-channel jumbotron material set for the active mesh. The supported channels cover:

- home and away score hundreds/tens/ones;
- game clock minutes/seconds;
- shot clock;
- period;
- timeouts;
- team fouls;
- active-player slots 1-5 for both teams;
- player number tens/ones;
- player points tens/ones;
- player fouls.

All jumbotron RMS materials may share one atlas texture. Runtime identity remains separate from FSH texture identity, so materials such as:

```text
jumbo [JumboHomeTens]
jumbo [JumboHomeOnes]
jumbo [JumboAwayTens]
jumbo [JumboAwayOnes]
jumbo [JumboGameMinTens]
jumbo [JumboShotOnes]
jumbo [JumboPeriod]
```

can all point to one `jumbo` texture.

During export, `Jumbo*` runtime-bound material rows are retargeted to the shared `jumbo` FSH texture while their separate `gJumbo..._RMRuntime` bindings remain intact. Old per-channel texture names that were explicitly replaced by the shared atlas are omitted when no final material still references them.

### Semantic backboard shot-clock materials

Backboard shot-clock channels use readable Blender-facing material labels while preserving the game's native `time` / `tnum` texture names and runtime data.

The six canonical channels are:

```text
EBO.time [NBAShotClock_GameMinTens]
EBO.time [NBAShotClock_GameMinOnes]
EBO.time [NBAShotClock_GameSecTens]
EBO.time [NBAShotClock_GameSecOnes]

EBO.tnum [NBAShotClock_ShotClockTens]
EBO.tnum [NBAShotClock_ShotClockOnes]
```

Their native channel indices are:

```text
0 = GameMinTens
1 = GameMinOnes
2 = GameSecTens
3 = GameSecOnes
4 = ShotClockTens
5 = ShotClockOnes
```

The bracketed `NBAShotClock_*` name is authoritative when present. Older imported scenes without semantic aliases can still recover the proven native channel mapping from slot occurrence.

### Shared texture / RMS identity separation

Material identity is no longer assumed to be the texture name alone. Multiple EBO material rows may intentionally use the same FSH texture while keeping different RMS/render-method identities.

This is important for jumbotrons and other atlas-driven materials.

### Xbox arena import

The **Xbox Import** panel can import supported original-Xbox EA Sports VIV/BIG arena assets into Blender.

Supported selections include:

```text
Stadium (std)
Stadium Transparent (std_trans)
Court (crt)
Backboard (bbd)
Backboard Transparent (bbd_trans)
Stadium + Transparent
Backboard + Transparent
All Supported Arena Models
```

Supported XSH textures can be extracted and assigned automatically.

Xbox support is **import only**. The tool does not export/repack Xbox EBO/XSH/VIV files.

---

# Requirements

## Blender

The extension manifest requires:

```text
Blender 4.2 or newer
```

Blender 5.x is recommended for the current workflow.

The tools appear under:

```text
3D Viewport > Sidebar > NBA Live
```

## Games

The main PC environment workflows target NBA Live 2005-08-era EBO/FSH assets. Some specialized tools are game-specific:

- backboard package creation: NBA Live 2005 / 2006 profiles;
- weighted net tool: verified NBA Live 06 profile;
- player/coach morph workflow: supported base/source EBO profiles only;
- scratch court package export: NBA Live 2005 / 2006 profiles.

---

# Installation

1. Open Blender.
2. Go to **Edit > Preferences > Add-ons / Extensions**.
3. Choose **Install from Disk**.
4. Select the EBO Tools ZIP.
5. Enable **NBA Live Environment Tools**.
6. Open the 3D Viewport and press **N**.
7. Select the **NBA Live** tab.

All major panels are collapsed by default so only the workflow you need has to be expanded.

---

# Main panels

```text
NBA Live Environments
Stadium / Court EBO
Backboard EBO
Net EBO
Player / Coach Morph EBO
Xbox Import
```

| Workflow | Import | Edit | Export/Create |
|---|---:|---:|---:|
| Existing PC stadiums | Yes | Yes | Yes |
| Scratch stadiums | — | Yes | Yes |
| Existing PC courts | Yes | Yes | Yes |
| Scratch courts | — | Yes | Yes |
| Existing backboards | Yes | Yes | Yes |
| Backboard packages | — | Yes | Yes |
| NBA Live 06 nets | Yes | Yes | Yes |
| Player/coach morph EBOs | Yes | Yes | Yes |
| Native FSH archives | Yes | Yes | Yes |
| Jumbotron RMS material set | — | Yes | Yes |
| FBX interchange | Yes | Yes | Yes |
| Xbox VIV/EBO/XSH | Yes | In Blender | Import only |

---

# 1. NBA Live Environments

Use **NBA Live Environments** for existing PC court/stadium-style EBO assets.

The panel includes:

```text
FSH Directory
Extracted Textures
Extra Texture Folder
Extract FSH on Import
Repack FSH on Export
Mip all textures to 32
Mip to 32 TextureNames
Import NBA Live EBO
Export NBA Live EBO
Import NBA Live FBX
Export NBA Live FBX
Create Full Jumbotron Set
```

## Existing EBO import

The importer decodes supported Geometry records and preserves metadata needed for rebuilding. Depending on the asset/profile, imported data can include:

- positions;
- UV coordinates;
- vertex colors;
- triangle/material batches;
- RMS/runtime identity;
- FSH TextureNames;
- specialized backboard transform-selector metadata.

Do not casually rename imported Geometry objects. Their names are used to associate Blender objects with the original EBO records during export.

## Static environment editing

Supported court/stadium-style static geometry can be rebuilt with changes including:

- vertex movement;
- UV changes;
- vertex-color changes;
- material reassignment;
- adding/removing material groups;
- supported topology rebuilding inside existing Geometry objects.

Specialized backboard, net, and player/morph formats have additional structural requirements and should use their dedicated workflows.

## Material naming

Readable material form:

```text
EBO.<texture> [<RMS type>]
```

Examples:

```text
EBO.gcon [TextureStadium]
EBO.odrn [ScrollTextureDim]
jumbo [JumboHomeTens]
```

The text before the brackets is the texture/AssetName. The bracketed value is the RMS/render-method identity.

For a new imported-environment material, the explicit template/archive form is also supported:

```text
EBO.<new texture>.<template texture or RMS type>.<main|vram>
```

Examples:

```text
EBO.new0.TextureStadium.main
EBO.animated_ad.ScrollTextureDim.vram
```

Removing all faces assigned to an original environment material removes that material group during export, as long as the object retains the required compatible structure.

---

# 2. Native FSH support

The current toolchain uses native FSH parsing/rebuilding. GX/Gimex is not required for the supported formats.

## Extraction formats

The native reader supports:

```text
0x60 DXT1
0x61 DXT3
0x62 DXT5
0x6D ARGB4444
0x78 RGB565
0x7D BGRA32
0x7E ARGB1555
0x7F BGR24
```

Unsupported indexed/paletted formats are rejected rather than guessed.

## Rebuilding

When **Repack FSH on Export** is enabled:

- replacement PNGs are encoded natively;
- unrelated original FSH blocks can be preserved byte-for-byte;
- existing TextureNames can be replaced;
- supported new TextureNames can be added;
- stale renamed jumbotron texture entries can be excluded;
- main and `_vram` archives are kept separate;
- supported original DXT1/DXT5/ARGB1555 format is preserved where possible;
- original mip count is preserved for unselected rebuilt textures;
- selected/global mip-to-32 overrides regenerate the chain.

Working filenames safely replace `:` with `-` when needed and restore the original archive name during repacking.

## Missing textures

When an expected texture cannot be resolved during supported import workflows, the add-on can create a visible magenta/black placeholder PNG so the model remains inspectable in Blender. Existing real PNGs are not overwritten by placeholder generation.

## Archive-size safety

The native FSH writer protects against the observed 16 MiB crash boundary and rejects archives that would reach or exceed the configured safety limit.

---

# 3. Stadium / Court EBO

The **Stadium / Court EBO** panel creates new static packages from Blender meshes.

## Stadium packages

Typical collections:

```text
std
std_trans
```

Optional reflection collection:

```text
std_highref
```

The exporter writes the opaque and transparent EBOs plus native main/VRAM FSH archives. Texture placement can be automatic or controlled through material archive metadata.

If `odrn` is present, it is forced into the main stadium FSH and a separate `xxxxdorna.fsh` containing only `odrn` is created automatically.

## Court packages

Scratch court export supports NBA Live 2005 and NBA Live 2006 court profiles and uses the `NBACourt` RMS path.

Known working Geometry names documented by the panel include:

```text
aalogo1Shape   # merged logos
ccskirt1Shape  # endcourt
floor4Shape    # floor
```

Names are not automatically enforced, so follow the dedicated court documentation when building from scratch.

## Mipmaps

The Stadium/Court panel exposes both:

```text
Mip all textures to 32
Mip to 32 Textures
```

This is particularly useful for high-contrast court logos, line strips, text, and other textures prone to shimmering at gameplay camera distances.

---

# 4. Jumbotron materials

The jumbotron system supports dynamic stadium displays through dedicated `Jumbo*` RMS bindings.

Use **Create Full Jumbotron Set** to duplicate one source visual material into all 69 supported channels.

A single atlas texture can be shared by all channels. UV placement remains authored in Blender; runtime code changes the horizontal digit/slot selection while the material's UV row identifies the desired atlas row.

Typical channels include:

```text
JumboHomeHundreds
JumboHomeTens
JumboHomeOnes
JumboAwayHundreds
JumboAwayTens
JumboAwayOnes
JumboGameMinTens
JumboGameMinOnes
JumboGameSecTens
JumboGameSecOnes
JumboShotTens
JumboShotOnes
JumboPeriod
JumboHomeTimeouts
JumboAwayTimeouts
JumboHomeTeamFoulsTens
JumboHomeTeamFoulsOnes
JumboAwayTeamFoulsTens
JumboAwayTeamFoulsOnes
```

The full set also includes Home/Away Court1-Court5 player number, points, and foul channels.

---

# 5. Backboard EBO

The **Backboard EBO** panel supports NBA Live 2005/2006 backboard package creation and editing.

Main tools include:

```text
Prepare Imported Backboard
Create Backboard Weight Groups
Assign Support
Assign Board
Assign Rim
Transfer Backboard Weights
Validate Backboard Weights
Tag Shot Clock Materials
Validate Shot Clock
Export Backboard EBO
Export Backboard Package
```

## Package collections

NBA Live 06-style package:

```text
bbd
bbd_trans
bbd_refl
```

NBA Live 2005 additionally uses:

```text
bbd_shad
```

The exporter generates the corresponding EBO/FSH package using the selected game profile.

## Rigid weight groups

The verified backboard rigid groups are:

```text
Support = bone 1
Board / shot clock = bone 2
Rim = bone 3
```

The tool can create, assign, transfer, and validate these groups.

## Shot-clock materials

Use the semantic `NBAShotClock_*` labels shown earlier. The tool validates the six required channels and exports their native indices/runtime data.

## ScrollTextureDim

Backboard materials may explicitly use the readable runtime form:

```text
odrn [ScrollTextureDim]
```

which exports through `gScrollTextureDim_RMRuntime` instead of being forced through the ordinary backboard skin runtime.

## Transform-selector diagnostics

Specialized backboard descriptors may contain a per-vertex local-palette selector stream. When detected, the importer exposes:

```text
eagl_transform_selector
eagl_palette_size
```

The **Visualize Transform Selectors** operator creates a temporary diagnostic color layer so selector groups can be inspected in the viewport.

Selector-aware rebuild paths validate selector count/range and reject structurally unsafe data rather than writing a likely crashing EBO.

---

# 6. Net EBO

The dedicated net workflow targets the verified NBA Live 06 net profile:

```text
Geometry: netShape
TextureName: tnet
RMS: gNbaBackboardSkin_RMRuntime
```

Tools include:

- recover stock NBA Live 06 net weights;
- create net weight groups;
- assign Top / Upper / Body / Bottom groups;
- transfer and validate weights;
- adjust net width and length;
- export a new `netShape` EBO.

See `Net_Models_Documentation_End_User.md` for the complete workflow.

---

# 7. Player / Coach Morph EBO

The **Player / Coach Morph EBO** panel uses a user-supplied, compatible base EBO and existing morph EBO templates. Base files are not bundled. Load a base with **Load Base EBO**, then use **Load Morph EBO** to apply matching coordinate morphs. Loading another morph resets the single-file objects to the base first, so export or save your edits before switching.

The panel shows rendered and mapped logical vertex counts. Geometry without a verified mapping is displayed as **visual/base only**; its morph data is preserved, not made editable. **Source Morph Contents** describes the source; **Current Blender Edits** compares the mesh with its loaded state. **Reset All to Base** restores base positions.

Edit vertex positions without changing topology or vertex order. **Export Morph EBO** uses the loaded morph as a template and writes only edited, mapped Geometry with an existing supported coordinate stream. Unedited streams, unsupported or unmapped targets, and unrelated data remain from the template; the tool does not create a missing coordinate stream. Duplicate rendered vertices sharing a logical vertex are averaged on export; a warning reports substantial disagreement at seams.

**Export Base EBO** saves edited positions for mapped base Geometry while preserving skinning, mappings and materials. Reset a loaded morph first to avoid baking it into the base. Base-only Geometry without a verified mapping cannot be exported with position edits, and base export checks the original topology.

## Multiple morph files

After loading a base, choose **Load Multiple Morph EBOs** and select files. Each source gets independent editable objects for supported mapped coordinate targets. Select a filename in the panel to show its objects, or choose **Show Base / Single Morph** to return to the single-file view. Loading a new batch replaces the previous batch; changing the base clears it.

**Export Multiple Morph EBOs** writes one file per source into the chosen folder using the original filenames. Choose a different folder from the sources; existing destination files with those names can be replaced. Files with no supported coordinate targets are reported and retain their source data.

Dense coordinate streams are rewritten in place. Sparse streams must fit their original allocated slot; if an edit exceeds it, export stops and the edited area must be reduced. Changed streams are decoded and checked before writing. Test exported files in-game, and see `Player_Body_Models_Documentation_End_User.md` for model-specific guidance.

---

# 8. FBX interchange

The Environment panel includes NBA Live-specific FBX import/export helpers so compatible environment geometry can be moved through an FBX workflow while retaining the metadata required by the tool where supported.

Use the EBO importer/exporter for final game-file generation; FBX is an interchange step rather than a replacement for EBO metadata.

---

# 9. Xbox Import

The Xbox importer accepts supported EA Sports `.viv` / `.big` archives and can discover compatible Xbox arena assets automatically.

It can import model geometry, UVs, vertex colors, RMS/material identity, and supported XSH textures.

The imported collections are marked as Xbox/import-only. There is no Xbox EBO/XSH export path in this release.

---

# 10. Standalone FSH Tool

The repository also contains `fsh_tool.py`, which can run outside Blender.

It supports:

```text
Extract FSH
Rebuild FSH
Create FSH from PNG folders
```

CLI examples:

```bash
python fsh_tool.py extract a.fsh -o extracted
python fsh_tool.py rebuild a.fsh -t extracted -o rebuilt
python fsh_tool.py rebuild a.fsh -t extracted -o rebuilt --mip32 0009,0000
python fsh_tool.py create textures -o output
python fsh_tool.py create textures -o output --mip32 0009,0000
```

In the v1.5.7 repository snapshot, the standalone tool exposes selective mip-to-32 names. The Blender panels additionally expose the global **Mip all textures to 32** checkbox.

---

# Detailed documentation

Use the model-specific guides for complete workflows:

- `Stadium_Models_Documentation.md`
- `Court_Models_Documentation_End_User.md`
- `Backboard_Models_Documentation_End_User.md`
- `Net_Models_Documentation_End_User.md`
- `Player_Body_Models_Documentation_End_User.md`

These documents cover model structure, required collections/materials, workflow details, and known limitations in more depth than this README.

---

# Current limitations

- Xbox support is import-only.
- Unsupported or unfamiliar EBO/RMS layouts may be rejected instead of being guessed.
- Specialized model families must preserve required structural metadata; not every arbitrary Blender topology can be exported safely.
- Player accessory import/export is not part of the current release.
- Indexed/paletted FSH formats that are not explicitly supported are rejected.
- The bundled standalone FSH tool in this repository snapshot does not expose the Blender-side global mip-all checkbox.
- Runtime-specific game behavior should still be validated in-game after every major asset change.

---

# Recommended testing sequence

For an unfamiliar asset or a new workflow:

1. Import an untouched original file.
2. Export it without editing.
3. Verify it loads in-game.
4. Make one small UV/material change and test again.
5. Make one small geometry change and test again.
6. Only then proceed to larger topology/material/texture changes.

When reporting a failure, keep:

- the original EBO;
- the exported EBO;
- related main / `_vram` / reflection / dorna FSH files;
- the `.blend` file;
- exact Blender material names;
- the game/version being tested;
- the complete Blender traceback or in-game crash address when available.

---

# Changelog

## v1.5.7

- Added native variable-length FSH mip-chain generation.
- Added alpha-aware 2x downsampling for transparent textures.
- Added **Mip all textures to 32** and selective **Mip to 32 TextureNames** controls to Blender environment, stadium/court, and backboard workflows.
- Existing rebuilt textures preserve their native mip count unless explicitly overridden.
- DXT1, DXT5, and ARGB1555 can retain their existing format during supported rebuilds.
- Fixed standalone native PNG row orientation so PNG scanlines are not vertically flipped unnecessarily.
- `odrn` is now forced into the main `xxxxstd.fsh` during native stadium package creation.
- Native stadium package creation now generates `xxxxdorna.fsh` containing only `odrn` when that texture exists.

## v1.5.6

- Added the full 69-channel jumbotron material generator.
- Added shared `jumbo` atlas retargeting while preserving distinct jumbotron RMS/runtime bindings.
- Added cleanup of superseded per-channel jumbotron texture names during supported FSH rebuilds.
- Added semantic `NBAShotClock_*` backboard shot-clock names.
- Expanded jumbotron RMS coverage to scores, clocks, period, timeouts, team fouls, and active-five player number/points/fouls channels.
- Added Xbox VIV/EBO/XSH arena import support.
- Added/expanded FBX environment interchange.
- Added updated stadium, court, backboard, net, and player/body end-user documentation.

---

# License / distribution

Follow the license included with the project/repository. Do not redistribute copyrighted EA game assets with the tool.
