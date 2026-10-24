using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace BrassSouls.UI.Editor
{
    /// <summary>
    /// Assembles the animated title logo from the layers written by Logo/brass_souls_logo.py:
    /// dial (banner Image), gear and hands inside two band masks, front plate, then the soul smoke.
    /// Explicit and repeatable; never runs on import or at runtime. Geometry comes from logo-layout.json.
    /// </summary>
    public static class BrassLogoBuilder
    {
        const string Folder = "Assets/Art/UI/BrassSouls/Logo/";
        const string EtherShader = "BrassSouls/UI/Ether Smoke";
        const string EtherSimShader = "Hidden/BrassSouls/Ether Smoke Sim";
        const string EtherMaterialPath = Folder + "Ether Smoke.mat";

        [Serializable]
        class Layout
        {
            public float width, height, centerX, centerY, band, lowerShade;
            public float gearSize, hourSize, minuteSize, secondSize;
            public Ether ether;
        }

        /// <summary>Soul smoke area and its source (the blade inlay), in logical units from the clock pivot.</summary>
        [Serializable]
        class Ether
        {
            public float left, right, bottom, top, lineX, lineTop, lineBottom, fadeFrom;
        }

        [MenuItem("Tools/Brass Souls/UI/Apply title logo")]
        public static void ApplyFromMenu()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before styling.");
            var manager = Object.FindFirstObjectByType<TittleScreenManager>();
            if (!manager) throw new InvalidOperationException("Open Scene_Main_Menu_01 first.");
            RectTransform banner = null;
            foreach (var rect in manager.GetComponentsInChildren<RectTransform>(true))
                if (rect.name == "Title Screen Banner") { banner = rect; break; }
            if (!banner) throw new InvalidOperationException("Title Screen Banner not found.");
            Apply(banner); // rebuilds children, so it must not run while iterating the hierarchy
            EditorSceneManager.MarkSceneDirty(manager.gameObject.scene);
            EditorSceneManager.SaveScene(manager.gameObject.scene);
        }

        /// <summary>The banner keeps its size and position (set by BrassUIStyler); everything is built inside it.</summary>
        public static void Apply(RectTransform banner)
        {
            var layout = JsonUtility.FromJson<Layout>(File.ReadAllText(Folder + "logo-layout.json"));
            var image = banner.GetComponent<Image>();
            image.sprite = LoadSprite("logo-back.png"); image.preserveAspect = true; image.color = Color.white; image.raycastTarget = false;

            // Rig in the generator's logical units, origin at the clock pivot.
            float k = banner.rect.width / layout.width;
            var pivot = new Vector2(layout.centerX / layout.width, 1 - layout.centerY / layout.height);
            var rig = Child(banner, "BS Logo Rig");
            rig.anchorMin = rig.anchorMax = new Vector2(.5f, .5f);
            rig.pivot = pivot; rig.sizeDelta = new Vector2(layout.width, layout.height);
            rig.anchoredPosition = new Vector2((layout.centerX - layout.width / 2) * k, (layout.height / 2 - layout.centerY) * k);
            rig.localScale = new Vector3(k, k, 1); rig.localRotation = Quaternion.identity;
            // Own canvas: the moving parts rebatch every frame without touching the rest of the title screen.
            Add<Canvas>(rig.gameObject);

            // The gear is cut by the wordmark band: one copy per side, the lower one darker (light from above).
            var above = BandMask(rig, "BS Clock Above", pivot, layout, true);
            var below = BandMask(rig, "BS Clock Below", pivot, layout, false);
            var lower = new Color(layout.lowerShade, layout.lowerShade, layout.lowerShade, 1);
            var gearSprite = LoadSprite("logo-gear.png");
            var gear = new[]
            {
                Part(above, "BS Gear", gearSprite, layout.gearSize, new Vector2(.5f, 0), new Vector2(0, -layout.band), Color.white, 0),
                Part(below, "BS Gear", gearSprite, layout.gearSize, new Vector2(.5f, 1), new Vector2(0, layout.band), lower, 0)
            };
            // Hands are not cut by the band (they would vanish for hours): they pass behind the letters themselves.
            var handsRoot = Child(rig, "BS Clock Hands");
            handsRoot.anchorMin = handsRoot.anchorMax = pivot; handsRoot.pivot = new Vector2(.5f, .5f);
            handsRoot.sizeDelta = Vector2.zero; handsRoot.anchoredPosition = Vector2.zero; handsRoot.localScale = Vector3.one;
            foreach (var mask in new[] { above, below })
                foreach (var stale in new[] { "BS Hour Hand", "BS Minute Hand", "BS Second Hand" })
                    if (mask.Find(stale)) Object.DestroyImmediate(mask.Find(stale).gameObject);
            var centre = new Vector2(.5f, .5f);
            // Edit-time pose matches the still logo (11:05:20); BrassLogoClock takes over in Play Mode.
            var hour = new[] { Part(handsRoot, "BS Hour Hand", LoadSprite("logo-hand-hour.png"), layout.hourSize, centre, Vector2.zero, Color.white, (11 + 5 / 60f) * 30) };
            var minute = new[] { Part(handsRoot, "BS Minute Hand", LoadSprite("logo-hand-minute.png"), layout.minuteSize, centre, Vector2.zero, Color.white, (5 + 20 / 60f) * 6) };
            var second = new[] { Part(handsRoot, "BS Second Hand", LoadSprite("logo-hand-second.png"), layout.secondSize, centre, Vector2.zero, Color.white, 20 * 6) };

            var front = Child(rig, "BS Logo Front");
            Stretch(front);
            Picture(front, LoadSprite("logo-front.png"), Color.white);

            // Soul smoke: a live GPU fluid simulation (BrassSoulSmoke) whose only source is the blue inlay,
            // shown by one RawImage whose Ether Smoke material turns density into light.
            var e = layout.ether;
            var smoke = Child(rig, "BS Soul Smoke");
            smoke.anchorMin = smoke.anchorMax = pivot;
            smoke.pivot = new Vector2(-e.left / (e.right - e.left), -e.bottom / (e.top - e.bottom));
            smoke.sizeDelta = new Vector2(e.right - e.left, e.top - e.bottom);
            smoke.anchoredPosition = Vector2.zero; smoke.localScale = Vector3.one; smoke.localRotation = Quaternion.identity;
            for (int i = smoke.childCount - 1; i >= 0; i--) Object.DestroyImmediate(smoke.GetChild(i).gameObject);
            var smokeRect = Child(smoke, "Smoke");
            Stretch(smokeRect);
            var smokeImage = Add<RawImage>(smokeRect.gameObject);
            smokeImage.texture = null; smokeImage.material = EtherMaterial(); smokeImage.raycastTarget = false;
            smokeImage.color = new Color(1, 1, 1, 0); // invisible in the Editor; the simulation owns it in Play Mode
            // Draw order inside the rig: gear, hands, front plate, smoke over the blade.
            above.SetSiblingIndex(0); below.SetSiblingIndex(1); handsRoot.SetSiblingIndex(2); front.SetSiblingIndex(3); smoke.SetSiblingIndex(4);

            var clock = Add<BrassLogoClock>(banner.gameObject);
            clock.gear = gear; clock.hourHand = hour; clock.minuteHand = minute; clock.secondHand = second;
            clock.lowerShade = layout.lowerShade;
            // Recreated on every build, so it never inherits serialized values from an older version of itself.
            var oldSoul = smoke.GetComponent<BrassSoulSmoke>();
            if (oldSoul) Object.DestroyImmediate(oldSoul);
            var soul = smoke.gameObject.AddComponent<BrassSoulSmoke>();
            soul.smoke = smokeImage;
            soul.simulation = Shader.Find(EtherSimShader);
            if (!soul.simulation) throw new InvalidOperationException("Shader " + EtherSimShader + " not found.");
            // The simulation works in its own rect, normalised 0..1.
            soul.lineX = (e.lineX - e.left) / (e.right - e.left);
            soul.lineTop = (e.lineTop - e.bottom) / (e.top - e.bottom);
            soul.lineBottom = (e.lineBottom - e.bottom) / (e.top - e.bottom);
            soul.fadeFrom = (e.fadeFrom - e.bottom) / (e.top - e.bottom);
            EditorUtility.SetDirty(clock); EditorUtility.SetDirty(soul);
        }

        /// <summary>Clips everything inside the gear to one side of the wordmark band.</summary>
        static RectTransform BandMask(RectTransform rig, string name, Vector2 pivot, Layout layout, bool upper)
        {
            var mask = Child(rig, name);
            mask.anchorMin = mask.anchorMax = pivot;
            mask.pivot = new Vector2(.5f, upper ? 0 : 1);
            float reach = upper ? layout.centerY : layout.height - layout.centerY;
            mask.sizeDelta = new Vector2(layout.width, reach - layout.band);
            mask.anchoredPosition = new Vector2(0, upper ? layout.band : -layout.band);
            mask.localScale = Vector3.one; mask.localRotation = Quaternion.identity;
            var clip = Add<RectMask2D>(mask.gameObject);
            clip.softness = new Vector2Int(0, 2); // soft edge where the clockwork slides behind the nameplate
            return mask;
        }

        static RectTransform Part(RectTransform mask, string name, Sprite sprite, float size, Vector2 anchor, Vector2 offset, Color color, float clockwise)
        {
            var part = Child(mask, name);
            part.anchorMin = part.anchorMax = anchor; part.pivot = new Vector2(.5f, .5f);
            part.sizeDelta = new Vector2(size, size); part.anchoredPosition = offset;
            part.localScale = Vector3.one; part.localRotation = Quaternion.Euler(0, 0, -clockwise);
            Picture(part, sprite, color);
            return part;
        }

        static Sprite LoadSprite(string file)
        {
            string path = Folder + file;
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            if (!importer) throw new InvalidOperationException("Missing " + path + ". Run Logo/brass_souls_logo.py first.");
            // Same import for every layer: crisp UI sprite with real alpha, no mipmaps, high-quality compression.
            if (importer.textureType != TextureImporterType.Sprite || importer.mipmapEnabled || !importer.alphaIsTransparency
                || importer.maxTextureSize != 4096 || importer.textureCompression != TextureImporterCompression.CompressedHQ)
            {
                importer.textureType = TextureImporterType.Sprite; importer.spriteImportMode = SpriteImportMode.Single;
                importer.alphaSource = TextureImporterAlphaSource.FromInput; importer.alphaIsTransparency = true;
                importer.mipmapEnabled = false; importer.wrapMode = TextureWrapMode.Clamp; importer.filterMode = FilterMode.Bilinear;
                importer.maxTextureSize = 4096; importer.textureCompression = TextureImporterCompression.CompressedHQ;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        /// <summary>Display material for the soul smoke (colours, glow); created once, then tuned as an asset.</summary>
        static Material EtherMaterial()
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(EtherMaterialPath);
            if (material) return material;
            var shader = Shader.Find(EtherShader);
            if (!shader) throw new InvalidOperationException("Shader " + EtherShader + " not found.");
            material = new Material(shader) { name = "Ether Smoke" };
            AssetDatabase.CreateAsset(material, EtherMaterialPath);
            return material;
        }

        static Image Picture(RectTransform target, Sprite sprite, Color color)
        {
            var image = Add<Image>(target.gameObject);
            image.sprite = sprite; image.type = Image.Type.Simple; image.preserveAspect = false;
            image.color = color; image.raycastTarget = false;
            return image;
        }

        static T Add<T>(GameObject go) where T : Component { var c = go.GetComponent<T>(); return c ? c : go.AddComponent<T>(); }
        static RectTransform Child(Transform parent, string name)
        {
            var t = parent.Find(name) as RectTransform; if (t) return t;
            var go = new GameObject(name, typeof(RectTransform)); go.layer = 5; go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }
        static void Stretch(RectTransform t)
        {
            t.anchorMin = Vector2.zero; t.anchorMax = Vector2.one; t.pivot = new Vector2(.5f, .5f);
            t.offsetMin = t.offsetMax = Vector2.zero; t.localScale = Vector3.one; t.localRotation = Quaternion.identity;
        }
    }
}
