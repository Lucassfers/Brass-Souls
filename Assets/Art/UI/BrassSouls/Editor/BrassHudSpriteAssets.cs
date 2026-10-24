using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.U2D.Sprites;
using UnityEngine;

namespace BrassSouls.UI.Editor
{
    /// <summary>Import only: slices real artwork, records icon bounds and bakes simple auxiliary gradients.</summary>
    public static class BrassHudSpriteAssets
    {
        public const string Root = "Assets/Art/UI/BrassSouls/Sprites/";
        public const string CatalogPath = "Assets/Art/UI/BrassSouls/HUD/BrassHudSprites.asset";
        const string RefinedBarFrame = "HUD/bar-frame-refined.png";
        const string StatFrame = "HUD/status-frame-minimal.png";
        const string StatMedallion = "HUD/status-medallion.png";
        const string StatFill = "HUD/status-fill.png";
        const string DeathBand = "Death/band.png";

        [MenuItem("Tools/Brass Souls/UI/Import HUD sprite artwork")]
        public static void Import() => Build();

        public static BrassHudSprites Build()
        {
            BakeAuxiliary();
            AssetDatabase.Refresh();
            var art = AssetDatabase.LoadAssetAtPath<BrassHudSprites>(CatalogPath);
            if (!art) { art = ScriptableObject.CreateInstance<BrassHudSprites>(); AssetDatabase.CreateAsset(art, CatalogPath); }
            ImportSlices("HUD/slot-frame-simple.png", true, false);
            ImportSlices(RefinedBarFrame, false, false);
            ImportSlices("HUD/bar-frame.png", false, true);
            art.slotFrameHalf = SpriteAt("HUD/slot-frame-simple.png", "FrameHalf");
            art.barFrameHalf = SpriteAt(RefinedBarFrame, "BarFrameHalf");
            art.barCap = SpriteAt("HUD/bar-frame.png", "Cap");
            art.barRail = SpriteAt("HUD/bar-frame.png", "Rail");
            art.slotWell = ImportOne("HUD/slot-well.png");
            art.barFill = ImportOne("HUD/bar-fill.png");
            ImportStatusArtwork(art);
            art.healthSeal = ImportOne("HUD/health-seal.png");
            art.staminaSeal = ImportOne("HUD/stamina-seal.png");
            art.sword = ImportOne("HUD/sword-sigil.png");
            art.spell = ImportOne("HUD/spell-sigil.png");
            art.item = ImportOne("HUD/item-sigil.png");
            art.deathCrest = ImportOne("Death/death-crest.png");
            art.deathMist = ImportOne("Death/ash-mist.png");
            art.vignette = ImportOne("Death/vignette.png");
            art.rule = ImportOne("Death/rule.png");
            art.deathBand = ImportOne(DeathBand);
            RecordIconBounds(art);
            EditorUtility.SetDirty(art);
            AssetDatabase.SaveAssets();
            return art;
        }

        // Dedicated bar artwork: reimport only this asset, keeping slots/death-screen references intact.
        public static void ImportRefinedBarFrame(BrassHudSprites art)
        {
            AssetDatabase.ImportAsset(Root + RefinedBarFrame);
            ImportSlices(RefinedBarFrame, false, false);
            art.barFrameHalf = SpriteAt(RefinedBarFrame, "BarFrameHalf");
            EditorUtility.SetDirty(art);
            AssetDatabase.SaveAssetIfDirty(art);
        }

        // Focused status import: slots, item bounds, fonts and death assets are untouched.
        public static void ImportStatusArtwork(BrassHudSprites art)
        {
            foreach (var path in new[] { StatFrame, StatMedallion, StatFill })
                AssetDatabase.ImportAsset(Root + path);
            ImportSlices(StatFrame, false, false);
            ImportSlices(StatMedallion, false, false);
            art.statFrameHalf = SpriteAt(StatFrame, "StatFrameHalf");
            art.statMedallionHalf = SpriteAt(StatMedallion, "MedallionHalf");
            art.statFill = ImportOne(StatFill);
            var frame = art.statFrameHalf;
            art.statFillInsets = new Vector2(frame.border.x, Mathf.Max(frame.border.y, frame.border.w)) / frame.rect.height;
            EditorUtility.SetDirty(art);
            AssetDatabase.SaveAssetIfDirty(art);
        }

        // Focused death import: only the band gradient is baked/imported; other artwork is untouched.
        public static void ImportDeathBand(BrassHudSprites art)
        {
            BakeDeathBand();
            AssetDatabase.ImportAsset(Root + DeathBand);
            art.deathBand = ImportOne(DeathBand);
            EditorUtility.SetDirty(art);
            AssetDatabase.SaveAssetIfDirty(art);
        }

        static Sprite ImportOne(string path)
        {
            ImportSlices(path, false, false);
            return SpriteAt(path, "Artwork");
        }

        static Sprite SpriteAt(string path, string name) => AssetDatabase.LoadAllAssetsAtPath(Root + path).OfType<Sprite>().First(s => s.name == name);

        static void ImportSlices(string relativePath, bool frame, bool bar)
        {
            string path = Root + relativePath;
            var texture = ReadTexture(path);
            Rect bounds = VisibleBounds(texture, new Rect(0, 0, texture.width, texture.height));
            var rects = new List<SpriteRect>();
            if (relativePath == StatFrame)
            {
                var half = Rectangle(path, "StatFrameHalf", new Rect(bounds.x, bounds.y, Mathf.Floor(bounds.width / 2), bounds.height));
                // Small flat terminals and chamfered corners stay fixed; only the straight rails stretch.
                float clearance = RailClearance(texture, bounds);
                half.border = new Vector4(bounds.height * .22f, clearance, 0, clearance);
                rects.Add(half);
            }
            else if (relativePath == StatMedallion)
                rects.Add(Rectangle(path, "MedallionHalf", new Rect(bounds.x, bounds.y, Mathf.Floor(bounds.width / 2), bounds.height)));
            else if (relativePath == RefinedBarFrame)
            {
                // Use one half twice for exact symmetry. End fittings remain fixed as the bar grows.
                var barHalf = Rectangle(path, "BarFrameHalf", new Rect(bounds.x, bounds.y, Mathf.Floor(bounds.width / 2), bounds.height));
                barHalf.border = new Vector4(bounds.height * 1.45f, bounds.height * .34f, 0, bounds.height * .34f);
                rects.Add(barHalf);
            }
            else if (frame)
            {
                // Both frame sides use this exact same half, reflected in the UI: pixel-exact symmetry.
                var halfBounds = new Rect(bounds.x, bounds.y, Mathf.Floor(bounds.width / 2), bounds.height);
                rects.Add(Rectangle(path, "FrameHalf", halfBounds));
                // The right edge is the seam between mirrored halves. Only the outer corners stay fixed.
                var barHalf = Rectangle(path, "BarFrameHalf", halfBounds);
                barHalf.border = new Vector4(72, 72, 0, 72);
                rects.Add(barHalf);
            }
            else if (bar)
            {
                rects.Add(Rectangle(path, "Cap", new Rect(bounds.x, bounds.y, Mathf.Ceil(bounds.width * .125f), bounds.height)));
                rects.Add(Rectangle(path, "Rail", new Rect(Mathf.Floor(bounds.center.x - 16), bounds.y, 32, bounds.height)));
            }
            else rects.Add(Rectangle(path, "Artwork", bounds));
            UnityEngine.Object.DestroyImmediate(texture);

            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Multiple;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = false;
            importer.sRGBTexture = true;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.filterMode = FilterMode.Bilinear;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            // Keep the original files, but avoid loading full concept-art resolution for tiny HUD icons.
            importer.maxTextureSize = relativePath == StatFrame || relativePath == StatFill ? 2048 :
                relativePath.Contains("frame") || relativePath.Contains("crest") ? 1024 :
                relativePath.Contains("mist") ? 2048 : 512;
            importer.isReadable = false;
            importer.spritePixelsPerUnit = 100;
            var settings = new TextureImporterSettings();
            importer.ReadTextureSettings(settings);
            settings.spriteMeshType = SpriteMeshType.FullRect;
            settings.spriteExtrude = 0;
            importer.SetTextureSettings(settings);
            var factory = new SpriteDataProviderFactories(); factory.Init();
            var provider = factory.GetSpriteEditorDataProviderFromObject(importer);
            provider.InitSpriteEditorDataProvider();
            // Keep references stable when the user moves the artwork folder.
            var previous = provider.GetSpriteRects();
            foreach (var rect in rects)
            {
                var existing = previous.FirstOrDefault(r => r.name == rect.name);
                if (existing != null) rect.spriteID = existing.spriteID;
            }
            provider.SetSpriteRects(rects.ToArray());
            var names = provider.GetDataProvider<ISpriteNameFileIdDataProvider>();
            names.SetNameFileIdPairs(rects.Select(r => new SpriteNameFileIdPair(r.name, r.spriteID)));
            provider.Apply();
            importer.SaveAndReimport();
        }

        static SpriteRect Rectangle(string path, string name, Rect rect)
        {
            // Stable subasset IDs allow safe reimport without breaking prefab references.
            return new SpriteRect { name = name, rect = rect, pivot = new Vector2(.5f, .5f), alignment = SpriteAlignment.Center,
                spriteID = new GUID(Hash128.Compute(path + ":" + name).ToString()) };
        }

        static Texture2D ReadTexture(string path)
        {
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            if (!texture.LoadImage(File.ReadAllBytes(path))) throw new InvalidOperationException("Cannot decode HUD source: " + path);
            return texture;
        }

        static Rect VisibleBounds(Texture2D texture, Rect area)
        {
            var pixels = texture.GetPixels32();
            int left = (int)area.xMax, right = (int)area.xMin, bottom = (int)area.yMax, top = (int)area.yMin;
            for (int y = (int)area.yMin; y < (int)area.yMax; y++)
                for (int x = (int)area.xMin; x < (int)area.xMax; x++)
                    if (pixels[y * texture.width + x].a >= 12)
                    { left = Math.Min(left, x); right = Math.Max(right, x); bottom = Math.Min(bottom, y); top = Math.Max(top, y); }
            return left > right || bottom > top ? area : Rect.MinMaxRect(left, bottom, right + 1, top + 1);
        }

        static float RailClearance(Texture2D texture, Rect bounds)
        {
            // Measure the inner edge of the actual rail artwork, rather than guessing its padding.
            var pixels = texture.GetPixels32();
            int x = (int)bounds.center.x;
            float bottom = 0, top = 0;
            for (int y = (int)bounds.yMin; y < (int)bounds.yMax; y++)
            {
                if (pixels[y * texture.width + x].a < 12) continue;
                if (y < bounds.center.y) bottom = Mathf.Max(bottom, y - bounds.yMin + 1);
                else top = Mathf.Max(top, bounds.yMax - y);
            }
            return Mathf.Clamp(Mathf.Max(bottom, top) + 1, 1, bounds.height * .45f);
        }

        static void RecordIconBounds(BrassHudSprites art)
        {
            art.iconBounds.Clear();
            var sprites = new HashSet<Sprite> { art.sword, art.spell, art.item };
            foreach (string guid in AssetDatabase.FindAssets("t:Item", new[] { "Assets/Data" }))
            {
                var item = AssetDatabase.LoadAssetAtPath<Item>(AssetDatabase.GUIDToAssetPath(guid));
                if (item && item.itemIcon) sprites.Add(item.itemIcon);
            }
            foreach (var sprite in sprites)
            {
                string path = AssetDatabase.GetAssetPath(sprite);
                if (!File.Exists(path) || !new[] { ".png", ".jpg", ".jpeg" }.Contains(Path.GetExtension(path).ToLowerInvariant())) continue;
                var source = ReadTexture(path);
                // The source may be larger than an imported, platform-downscaled texture.
                float sx = (float)source.width / sprite.texture.width, sy = (float)source.height / sprite.texture.height;
                var area = new Rect(sprite.rect.x * sx, sprite.rect.y * sy, sprite.rect.width * sx, sprite.rect.height * sy);
                Rect b = VisibleBounds(source, area);
                art.iconBounds.Add(new BrassHudSprites.IconBounds { sprite = sprite,
                    visiblePixels = new Rect((b.x - area.x) / sx, (b.y - area.y) / sy, b.width / sx, b.height / sy) });
                UnityEngine.Object.DestroyImmediate(source);
            }
        }

        static void BakeAuxiliary()
        {
            // Only these simple gradients are authored mathematically. All ornamentation comes from source artwork.
            Bake("HUD/slot-well.png", 128, 128, (x, y) => {
                float d = Mathf.Clamp01(Vector2.Distance(new Vector2(x, y), new Vector2(.5f, .5f)) * 1.45f);
                return Color.Lerp(new Color(.085f, .095f, .10f, .97f), new Color(.012f, .017f, .022f, .98f), d);
            });
            Bake("HUD/bar-fill.png", 32, 64, (x, y) => {
                float v = .48f + .40f * Mathf.Sin(y * Mathf.PI) + .12f * y;
                return new Color(v, v, v, 1);
            });
            Bake("Death/vignette.png", 512, 256, (x, y) => {
                float d = Vector2.Distance(new Vector2(x, y), new Vector2(.5f, .5f)) * 1.5f;
                return new Color(.008f, .012f, .018f, Mathf.SmoothStep(0, .94f, Mathf.InverseLerp(.3f, 1, d)));
            });
            Bake("Death/rule.png", 512, 8, (x, y) => new Color(.78f, .61f, .39f,
                Mathf.Pow(Mathf.Sin(x * Mathf.PI), 1.7f) * Mathf.Sin(y * Mathf.PI)));
            BakeDeathBand();
        }

        // White so the UI tint decides the colour; solid core with soft top/bottom and slightly lighter screen edges.
        static void BakeDeathBand() => Bake(DeathBand, 512, 128, (x, y) => {
            float core = 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.22f, 1, Mathf.Abs(y * 2 - 1)));
            float sides = Mathf.Lerp(.72f, 1, Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0, .22f, Mathf.Min(x, 1 - x))));
            return new Color(1, 1, 1, core * sides);
        });

        static void Bake(string path, int width, int height, Func<float, float, Color> sample)
        {
            path = Root + path;
            if (File.Exists(path)) return; // Never overwrite an artist's replacement.
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false);
            var pixels = new Color[width * height];
            for (int y = 0; y < height; y++) for (int x = 0; x < width; x++) pixels[y * width + x] = sample((float)x / (width - 1), (float)y / (height - 1));
            texture.SetPixels(pixels); texture.Apply(); File.WriteAllBytes(path, texture.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(texture);
        }
    }
}
