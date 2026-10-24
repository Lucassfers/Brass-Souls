# HUD sprite generation

Generated with the built-in image_gen tool. All selected PNGs are stored in this project's Sprites/HUD and Sprites/Death folders. Original outputs are preserved in the tool's generated_images folder.

The Unity importer trims transparent margins by sprite rectangles, preserves source PNGs, and imports matching mirrored halves for exact frame symmetry. Only slot well, fill, vignette and rule are simple baked auxiliary gradients.

## slot-frame

This ornate square version is retained as an earlier design; the active equipment frame is now `slot-frame-simple.png`.

Use case: stylized-concept. Production game UI sprite, SINGLE square equipment slot FRAME only for Brass Souls, stylized elegant dark fantasy. Transparent background AND transparent empty inner opening. Orthographic flat front view, no perspective, no tilt, exact bilateral and vertical symmetry. Thin antique champagne brass outer rim, dark oxidized recess, inner narrow soft ivory bevel, delicately sculpted acanthus blade corner pieces, small subtle pointed crest at top and bottom, square overall shape. Refined graphic hand-painted finish rather than photoreal metal, restrained details readable at 96px. The opening is square and occupies central 72 percent, perfectly centered. Entire frame occupies 88 percent of square canvas with equal 6 percent transparent margins on all sides. No icon, no text, no background tile, no scene, no cast shadow outside the frame, no excessive curly baroque flourishes, no diamond rotation. Crisp production sprite edges, 1024x1024 PNG genuine alpha transparency. Frame must be straight, beautifully finished and precisely symmetrical.

## slot-frame-simple

Built-in image_gen, transparent PNG. Source: `exec-aa717588-b8f6-427c-b994-f85bddb7c0df.png`; copied to `Sprites/HUD/slot-frame-simple.png`. Imported as a mirrored half for exact symmetry; all four equipment slots use 84 × 112 canvas units. No empty category artwork is displayed.

Use case: stylized-concept. Asset type: production transparent PNG game UI equipment slot frame for Brass Souls, original stylized dark fantasy. ONE simple tall rectangular frame, portrait aspect width:height 3:4, perfectly centered front orthographic view, absolutely straight vertical and horizontal edges, exact bilateral symmetry. Thin muted antique bronze outer rim, charcoal inset groove, narrow softly worn champagne inner bevel. Only tiny restrained etched corner notches, NO leaf flourishes or ornamental crests. Clean elegant restrained frame inspired by understated medieval fantasy interfaces, readable at 84 by 112 pixels. Frame wall occupies only 4 percent of width on each side. Empty center is completely transparent, exterior is completely transparent. Frame occupies 80 percent image height with equal clear margins, portrait silhouette 3:4 within square canvas. Subtle hand painted metal finish with very slight wear, matte subdued bronze, not photoreal. No icon, no text, no tile background, no glow, no oversized corners, no vines, no acanthus, no crown, no gems, no perspective, no tilt, no cast shadow. Crisp finished sprite and genuine alpha.

## bar_frame

Production game UI sprite: one very long thin horizontal dark fantasy resource BAR FRAME, isolated on actual transparent background with EMPTY TRANSPARENT INNER OPENING. Original stylized Brass Souls aesthetic: aged champagne brass with charcoal recess, fine inner polished rim. Horizontal straight rectangular rails, perfect front orthographic view, bilateral symmetry, no perspective. Delicate pointed acanthus finials ONLY in outermost 10 percent at left and right; central 80 percent two uninterrupted perfectly horizontal fine metal rails without ornament or shading along length, made for 9-slice horizontal expansion. Aspect ratio 8:1 for actual frame within a wide transparent canvas, frame centered with generous transparent margin, frame height modest. No text, no fill color, no symbols, no giant crest, no colored glow. Crisp refined hand-painted production art, subtle texture, not photorealistic. Center opening fully transparent. Metal fine and understated; strong straight geometry, symmetric ends.

## health_seal

Production HUD sprite, single small round ruby EMBER SEAL for a stylized dark fantasy game Brass Souls. True transparent background, orthographic exact front view, centered, zero tilt, perfectly bilateral symmetric silhouette. Circular antique brass medallion ring, short elegant leaflike pointed top and bottom, inward curving symmetrical two acanthus leaves enclosing a sculpted glowing ruby teardrop flame. Deep oxblood enamel behind the flame. Soft ember highlights, fine champagne brass relief, clean silhouette, subtle carved recess. Graphical hand-painted refined aesthetic, readable when reduced to 48 pixels, modest detail not photorealistic. Equal transparent margins all around, occupies 80 percent of square canvas, no text, no letters, no scene, no external shadow, no random surrounding ornaments.

## stamina_seal

Production HUD sprite, single small round JADE THORN SEAL for a stylized dark fantasy game Brass Souls. True transparent background, orthographic exact front view, centered, zero tilt, perfectly bilateral symmetric silhouette. Circular antique brass medallion ring, short elegant leaflike pointed top and bottom, inward curving symmetrical two acanthus leaves enclosing one upright carved jade leaf with central vein. Deep green enamel behind the leaf. Gentle mint highlights, fine champagne brass relief, clean silhouette, subtle carved recess. Graphical hand-painted refined aesthetic, readable when reduced to 48 pixels, modest detail not photorealistic. Equal transparent margins all around, occupies 80 percent of square canvas, no text, no letters, no scene, no external shadow, no random surrounding ornaments.

## sword_sigil

One isolated upright short sword icon for a dark fantasy HUD empty weapon slot. True transparent background. Exact front orthographic view, blade vertically aligned with canvas center, straight vertical central axis, perfectly symmetric crossguard. Point UP, hilt below. Slender worn silver blade, antique champagne brass guard and charcoal leather grip, modest carved pommel. Stylized hand-painted graphic art, clean silhouette readable at 36 pixels, matte restrained colors, no texture noise. Full sword perfectly centered bounding box with equal clear space on opposite sides, occupies central 72 percent of square image height. No surrounding frame, text, tilt, diagonal pose, perspective, smoke, or background.

## spell_sigil

One isolated mystical spell icon for a dark fantasy HUD empty spell slot. True transparent background. A small upright faceted pale aquamarine crystal suspended between two symmetrical curved antique champagne brass leaf wings, with tiny pointed cap above and below. Exact centered orthographic front view, precisely bilateral symmetric, restrained clean hand-painted graphic art readable at 36 pixels. Pale cyan glass and muted aged brass, dark recess for volume. Full icon centered with equal opposite margins, occupies central 70 percent of square canvas. No text, no surrounding frame, no floating particles, no perspective, no external glow.

## item_sigil

One isolated elegant healing flask icon for a dark fantasy HUD empty item slot. True transparent background. Upright small rounded charcoal glass flask with amber liquid, symmetric short neck, antique champagne brass stopper and a thin brass collar, subtle stylized carved leaf ornament on center front. Perfect front orthographic view, exactly vertical, bilateral symmetry. Matte refined hand-painted graphic art readable at 36 pixels, restrained dark fantasy palette. Full flask exactly centered bounding box, equal opposite margins, occupies central 70 percent of square canvas. No text, no surrounding frame, no perspective, no external glow, no scenery.

## death_crest

One dramatic isolated dark fantasy death-screen emblem for Brass Souls. Genuine transparent background. A broken ancient circular crown of weathered antique champagne brass and intertwined thorn leaves, a central cracked ruby ember suspended inside an EMPTY transparent opening. Upper crest like a long extinguished flame, lower crescent split into two symmetrical tapering wings with delicate falling ash immediately nearby. Original symbolic mortality, refined stylized hand-painted fantasy art, no skull, no text, no letters, no realistic environment. Front orthographic view, centered and bilaterally symmetric, subtle aged metal highlights and dark crimson jewel, dramatic yet elegant, crisp ornamental silhouette, central emblem occupies 78 percent of square canvas with comfortable transparent margin. Designed to appear ABOVE typography on a dark death screen, maintain transparent holes.

## bar-frame-refined (2026-10-05)

Generated with the built-in `image_gen` tool. Project asset: `HUD/bar-frame-refined.png`.
The Unity importer preserves alpha and creates a bordered `BarFrameHalf` subasset. Two mirrored sliced Images keep the ends symmetric and undistorted during stat growth. This replaces the plain bar frame; slot sprites are unchanged.

Final prompt:

Use case: stylized-concept.
Asset type: a finished transparent PNG sprite of ONE long horizontal HUD bar frame for a stylized dark fantasy Unity game named Brass Souls.
Subject: an original elegant ancient bronze/brass resource-bar frame, restrained souls-like composition, with a small amount of craftsmanship beyond a plain rectangle. A very long slim open frame, width to overall visible height approximately 13:1, perfectly straight parallel upper and lower rails. Chamfered rectangular inner opening, entirely transparent. Left and right terminals are narrow compact sculpted metal fittings, vertically symmetric; only a short pair of angled bevels, two tiny pinhead rivets and a small etched lozenge in each end plate. Subtle recessed straight ornamental line follows the rail. No curling scrolls, no leaves, no large wings, no medallions, no icons beside the frame. End decoration stays within the narrow bar height, with only a slight tapered tip extending horizontally.
Style: refined stylized game sprite, clean hand-painted finish and crisp precise edges; slightly graphic proportions suited to a stylized souls-like game. Weathered champagne brass over a dark gunmetal backing, muted aged warm metal, gentle top-edge highlights, shallow bevel and inner shadow for visible depth. Restrained etched detailing and a few quiet patina marks. The shape must read as crafted ancient equipment rather than a generic flat UI box. Inspired by the understated HUD composition of Elden Ring, but an original design that belongs to Brass Souls.
Composition: front orthographic view, NO perspective or tilt, exact bilateral symmetry, horizontally centered, large enough to preserve tiny bevel details. One single empty elongated frame, no filled resource bars. Put the complete frame near the middle of a wide landscape canvas with generous truly transparent margins. Keep the long middle 85% of the rails completely straight and uniform so Unity can stretch them; all detailed ornament confined to the small end fittings.
Constraints: transparent background AND transparent empty interior; preserve clean alpha, no checkerboard painted into the image, no background color, no surrounding glow, no ambient drop shadow outside the silhouette, no typography, no labels, no numbers, no runic writing, no screenshots, no multiple variants, no gems, no bright gold chrome, no excessive baroque decoration.

## Compact status artwork (2026-10-05)

Previous status sprites: `HUD/status-frame.png`, `HUD/status-medallion.png`, `HUD/status-fill.png`.
The frame was superseded by `status-frame-minimal.png`; the medallion and fill are still used.
Generated with the built-in `image_gen.imagegen` tool, with `transparent_background: true`.
The frame was refined using the initial generated frame as an image reference. Original outputs were preserved in the generator cache; selected PNGs were copied to this folder without raster postprocessing.
Unity imports cropped sprite bounds: mirrored `StatFrameHalf` with 9-slice borders, mirrored `MedallionHalf`, and `Artwork` for the fill. Rail clearance is measured from alpha. Texture compression and mipmaps are disabled. These sprites replace both previous bar-frame designs in the status HUD.

### status-frame.png — final prompt

Refine this isolated horizontal HUD frame sprite. Preserve its overall extremely long narrow shape, exact frontal alignment, restrained old bronze / pewter material, genuine transparent empty center and transparent outside.

MAKE THE LONG TOP AND BOTTOM RAILS MUCH THINNER: each rail should be only approximately 4 percent of the overall frame height. Currently the rails are visually too thick. The transparent center opening should occupy about 75 percent of total frame height, so the colored meter will dominate when composited later. Keep the rails near the top and bottom of the thin frame, perfectly straight and symmetric. A single quiet highlighted metal edge and dark undershadow within each rail suffice.

Simplify and shrink the terminal ornaments at both ends to tiny symmetrical medieval spear tip / pointed rhombus finials, with one small central incision, and no broad plates or engraved panels. Each ornament width at most 0.7 times frame height. Symmetrical left/right and top/bottom. Elegant minimal ornamentation, no large jewel, no curls, no elaborate corner shapes. 80 percent functional, 20 percent decorative. No colored fill or opaque center backing, no glow, no text, no other UI elements. Dedicated sharp finished transparent PNG sprite, one frame only.

### status-medallion.png — final prompt

Create one finished game HUD sprite: a SMALL dark fantasy medieval medallion for Brass Souls, original artwork, isolated on true transparent background. Front-facing perfectly centered orthographic view. Clean symmetrical circular dark bronze / old pewter ring with tiny restrained pointed notches at top and bottom only; no outward flourishes, no crown, no wings, no huge shield. Inside: an elegant very simple engraved vertical ember/blade motif, an upright narrow lance-like stem with two tiny mirrored branching incisions and a small dark ember diamond. This is abstract symbolic craftsmanship, not a literal weapon picture or character.

The ring is thin and lightly worn, its face is dark charcoal metal with subtle internal engraving. Restrained warm gray-bronze edge highlight, medium dark tones. Must remain readable when the entire emblem is only 48 pixels tall in a compact gameplay HUD. Therefore use just a few bold clean internal etched strokes and clear silhouette, avoid filigree, hairline noise, tiny texture overload. Integrate top/bottom notches inside the compact silhouette. Exactly symmetric on the vertical axis, carefully aligned, circular proportions. Elegant, ancient, subdued, lightly stylized. No glow, no bloom, no neon, no text, no lettering, no other UI pieces, no backdrop, no external shadow. Crisp alpha edges and transparent outside. One medallion only, no sheet or variants.

### status-fill.png — final prompt

A single finished grayscale HUD resource FILL sprite for a stylized medieval dark fantasy game. Transparent alpha outside a precisely straight VERY LONG thin horizontal strip, 24:1 aspect ratio. This is only the fill layer for a narrow health or stamina meter; NO frame, no end caps, no ornament, no icons, no text. The strip is an opaque neutral light gray surface, to be tinted red or green by Unity. Subtle fine hand painted mineral/pigment texture, soft low contrast mottling and barely visible etched grain. Calm matte surface, not glossy, not chrome. Tiny subdued light gray highlight along the very top edge, a gently darker lower edge, broad middle consistently pale gray so resource color remains readable. The left and right edges are exactly straight vertical, not tapered, flat ends. Parallel top and bottom, perfect alignment. No bright white bloom, no emitted light, no haze or halo, no backdrop, no external shadow, no colored pixels. Actual transparency outside the strip and opaque interior. Dedicated sharp game sprite for use at only 10 to 14px tall, so keep texture restrained and clean. Center the strip on the canvas with transparent margins.

## Minimal status frame (2026-10-05)

Active asset: `HUD/status-frame-minimal.png`. Generated with the built-in `image_gen.imagegen` tool and `transparent_background: true`. Selected output was copied into the project, with its original preserved in the generation cache. No raster postprocessing.

Direction reference: [official Elden Ring interface guide](https://www.bandainamcoent.asia/sea/news/elden-ring-starter-guide-tips-to-know-before-playing-the-game). Original frame artwork with flat ends, a thin double hairline and subtle corner chamfers. Unity uses mirrored `StatFrameHalf` sprites with a small fixed border; the entire meter remains expandable. This replaces the spearhead frame. The existing medallion is displayed at 28 units, centered on the health bar.

Final prompt:

Use case: ui-mockup.
Asset type: one production transparent sprite of a MINIMALIST Souls-like resource bar outline.
Draw exactly one very long, low, straight rectangular empty meter outline, width-to-height approximately 28:1. The long horizontal rails are extremely thin, like a calm one-pixel double hairline when viewed in game. The left and right ends are FLAT VERTICAL EDGES, the same slim thickness as the rails. Tiny chamfered corners ONLY, nearly square. Every part of the silhouette stays inside the rectangle. Absolutely no projection beyond either end.

This is a spare, restrained gameplay UI element inspired by the minimal status bars of Elden Ring / Dark Souls. Quiet desaturated gray-brown brass stroke, faint pale beige inner edge and darker brown outer edge. Very subtle shallow depth within the tiny stroke only. Matte finish, no shiny gold. Perfectly straight, front orthographic, precise vertical and horizontal symmetry, clean alpha edges. The subtle double hairline provides enough finish; add NOTHING else.

NO arrowheads, NO spear tips, NO spikes, NO diamonds, NO large end fittings, NO medallions, NO rivets, NO engraving, NO filigree, NO scrolls, NO gems, NO embossed metal, NO chunky bevels, NO external shadow, NO glow. This is an understated meter frame, not a fantasy illustration or ornate picture frame.
Genuine transparent background and completely transparent center opening, no colored fill, no opaque panel, no labels, no text, no numbers. Center the entire frame on a wide canvas with comfortable transparent margins. One outline only, no variants.

## Title logo (2026-10-18)

Since the animated title, the script writes layers (`logo-back`, `logo-gear`, `logo-hand-hour/minute/second`, `logo-front`, plus `logo-layout.json`) that `BrassLogoBuilder` assembles. The soul smoke is not an image: it is a live GPU fluid simulation (`Shaders/EtherSmokeSim.shader`, `BrassSoulSmoke`) emitted by the blade inlay, whose geometry the script exports in `logo-layout.json`. The still composite remains `../Logo/brass-souls-logo.png` (2700 × 1560), replacing the AI-generated `Assets/Art/UI Sprites/BrrassSouls Logo2.png` (kept, unreferenced). Not generated by an image model: it is drawn procedurally by `../Logo/brass_souls_logo.py` (Python 3, Pillow, numpy) from geometry and the project's Cinzel font, then shaded with one light direction, forged facets and reflection bands. The gear holds a clock face (radial Roman numerals, minute track, lozenge hands at 11:05) and the sword carries subtle ether-blue gems and a blade inlay. Import: Sprite, alpha is transparency, no mipmaps, Clamp, Bilinear, max 4096, BC7 (Compressed HQ). Construction rules are in `design.md` ("Logo").

## slot-beam (2026-10-18)

Active asset: `Load/slot-beam.png`, the selection beam behind the highlighted save slot. Not generated: it is a greyscale copy of `Assets/Art/Feixe Mágico de Energia Azul.png`, made so the palette accent can tint it (`BrassUIPalette.accent`). Per pixel, brightness = strongest RGB channel, stretched so the brightest opaque pixel reaches white; alpha is unchanged. The import settings copy the source (Sprite, alpha is transparency, no mipmaps, Clamp, Bilinear, max 2048). The blue original is preserved and no longer referenced by the load menu.

## death-mist

Use case: stylized-concept. Production transparent VFX sprite for a refined dark fantasy death screen. A wide horizontal, very wispy cloud of cold grey ash smoke, muted rusty red undertones near the center, a few tiny dim copper embers. Shape flows from left and right like an extinguished breath. Extremely soft translucent alpha edges fading completely to transparent long before canvas borders, real alpha background, no rectangle or frame. Ethereal painterly smoke with fine layered curls, understated and elegant, not explosive or fiery. Darker empty transparent central region reserved for large typography. No text, no objects, no skulls, no scenery. Wide landscape 3:1 composition.
