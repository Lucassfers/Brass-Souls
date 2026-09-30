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
        public const string Root = "Assets/UI/BrassSouls/Sprites/";
        public const string CatalogPath = "Assets/UI/BrassSouls/HUD/BrassHudSprites.asset";

        [MenuItem("Tools/Brass Souls/UI/Import HUD sprite artwork")]
        public static void Import() => Build();

        public static BrassHudSprites Build()
        {
            BakeAuxiliary();
            AssetDatabase.Refresh();
            var art = AssetDatabase.LoadAssetAtPath<BrassHudSprites>(CatalogPath);
            if (!art) { art = ScriptableObject.CreateInstance<BrassHudSprites>(); AssetDatabase.CreateAsset(art, CatalogPath); }
            ImportSlices("HUD/slot-frame-simple.png", true, false);
            ImportSlices("HUD/bar-frame.png", false, true);
            art.slotFrameHalf = SpriteAt("HUD/slot-frame-simple.png", "FrameHalf");
            art.barCap = SpriteAt("HUD/bar-frame.png", "Cap");
            art.barRail = SpriteAt("HUD/bar-frame.png", "Rail");
            art.slotWell = ImportOne("HUD/slot-well.png");
            art.barFill = ImportOne("HUD/bar-fill.png");
            art.healthSeal = ImportOne("HUD/health-seal.png");
            art.staminaSeal = ImportOne("HUD/stamina-seal.png");
            art.sword = ImportOne("HUD/sword-sigil.png");
            art.spell = ImportOne("HUD/spell-sigil.png");
            art.item = ImportOne("HUD/item-sigil.png");
            art.deathCrest = ImportOne("Death/death-crest.png");
            art.deathMist = ImportOne("Death/ash-mist.png");
            art.vignette = ImportOne("Death/vignette.png");
            art.rule = ImportOne("Death/rule.png");
            RecordIconBounds(art);
            EditorUtility.SetDirty(art);
            AssetDatabase.SaveAssets();
            return art;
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
            if (frame)
            {
                // Both frame sides use this exact same half, reflected in the UI: pixel-exact symmetry.
                rects.Add(Rectangle(path, "FrameHalf", new Rect(bounds.x, bounds.y, Mathf.Floor(bounds.width / 2), bounds.height)));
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
            importer.maxTextureSize = relativePath.Contains("frame") || relativePath.Contains("crest") ? 1024 :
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
        }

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
