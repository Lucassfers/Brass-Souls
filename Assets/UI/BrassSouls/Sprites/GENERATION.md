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

## death-mist

Use case: stylized-concept. Production transparent VFX sprite for a refined dark fantasy death screen. A wide horizontal, very wispy cloud of cold grey ash smoke, muted rusty red undertones near the center, a few tiny dim copper embers. Shape flows from left and right like an extinguished breath. Extremely soft translucent alpha edges fading completely to transparent long before canvas borders, real alpha background, no rectangle or frame. Ethereal painterly smoke with fine layered curls, understated and elegant, not explosive or fiery. Darker empty transparent central region reserved for large typography. No text, no objects, no skulls, no scenery. Wide landscape 3:1 composition.
