#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

// Migração explícita: nunca executa ao carregar o editor e nunca entra em Play.
public static class TrocaAnimacoesRemastered
{
    const string Package = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/";
    const string Legacy = Package + "Animations/";
    const string Remastered = Legacy + "Straight Sword Animations/Nephilim Animations (Remastered)/";
    const string Model = Package + "Models/Md_Char_Low_Poly_Man.fbx";
    const string Damage = "Assets/Art/Animations/Humanoid/Damage/";
    const string ReportPath = ".boss/relatorios/85-troca.txt";
    const string Menu = "Tools/Brass Souls/Animações/Trocar para Remastered";
    static readonly string[] OldFolders = { "main", "off", "th", "dw" };
    static readonly string[] NewFolders = { "Straight Sword Main Hand", "Straight Sword Off Hand", "Straight Sword Two Hand", "Straight Sword Dual Wield" };
    static readonly Regex Reference = new Regex(@"\{\s*fileID:\s*(?<id>-?\d+),\s*guid:\s*(?<guid>[a-fA-F0-9]{32}),\s*type:\s*3\s*\}", RegexOptions.Compiled);
    static readonly Regex GuidReference = new Regex(@"\bguid:\s*(?<guid>[a-fA-F0-9]{32})\b", RegexOptions.Compiled);
    static bool running;

    sealed class Pair
    {
        public string source, target, oldGuid, newGuid;
        public long oldId, newId;
        public bool damage, done;
        public AnimationClip oldClip, newClip;
        public ModelImporterClipAnimation before, after;
        public AnimationEvent[] events;
        public Peak oldPeak, newPeak;
    }

    sealed class Peak
    {
        public float time, frame, speed, contrast;
        public bool clear;
        public string reason;
        public override string ToString()
        {
            return reason ?? $"quadro {F(frame)}, normalizado {F(time)}, velocidade {F(speed)}, contraste {F(contrast)}, claro={clear}";
        }
    }

    sealed class ImportBackup
    {
        public string path;
        public ModelImporterClipAnimation[] clips;
        public byte[] fbx;
    }

    [MenuItem(Menu + " (simular)")]
    public static void Simular() { Run(false); }

    [MenuItem(Menu + " (aplicar)")]
    public static void Aplicar() { Run(true); }

    static void Run(bool apply)
    {
        if (running || EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || EditorApplication.isUpdating)
        {
            Debug.LogError("Remastered: aguarde o Editor ocioso, fora do Play Mode.");
            return;
        }
        if (AnimationMode.InAnimationMode())
        {
            Debug.LogError("Remastered: encerre a prévia da janela Animation antes de executar.");
            return;
        }
        running = true;
        var report = new StringBuilder();
        report.AppendLine($"\n=== {DateTime.Now:yyyy-MM-dd HH:mm:ss} | {(apply ? "APLICAR" : "SIMULAR")} ===");
        report.AppendLine("Simular grava somente este relatório. Nenhum asset é salvo na simulação.");
        report.AppendLine("Picos: RightHand relativo à raiz, uma amostra por quadro, velocidade suavizada em três intervalos.");
        report.AppendLine("Pico claro: velocidade > 0,05 unidades/s, máximo/mediana >= 1,35 e pico fora dos 2% das extremidades.");
        report.AppendLine("Core, Player, Assets/animations, interações, Enemy_Turn, Get_Up, Parried e Riposted ficam excluídos.");
        try
        {
            var controllers = ReadControllers();
            var pairs = Discover(controllers);
            using (var sampler = new Sampler())
            {
                foreach (var pair in pairs)
                {
                    EditorUtility.DisplayProgressBar("Animações Remastered", pair.source, (float)pairs.IndexOf(pair) / Math.Max(1, pairs.Count));
                    Prepare(pair, sampler, report);
                    ReportReferences(pair, controllers, report);
                }
            }
            var replacements = pairs.Where(p => !p.damage).ToDictionary(p => Key(p.oldGuid, p.oldId));
            ValidateOverrides(controllers.Keys, replacements);
            ScanOtherAssets(pairs.Where(p => !p.damage).ToArray(), report);
            report.AppendLine($"\nPlano: {pairs.Count(p => !p.damage)} pares do pacote; {pairs.Count(p => p.damage && !p.done)} Damage pendentes; {pairs.Count(p => p.done)} Damage já remastered.");
            if (apply) Apply(pairs, controllers, replacements, report);
            report.AppendLine(apply ? "RESULTADO: APLICAÇÃO CONCLUÍDA." : "RESULTADO: SIMULAÇÃO CONCLUÍDA; assets intactos.");
            Debug.Log($"Remastered: {(apply ? "aplicação" : "simulação")} concluída. Relatório: {ReportPath}");
        }
        catch (Exception e)
        {
            report.AppendLine("RESULTADO: FALHA. " + e);
            Debug.LogError("Remastered: " + e.Message + "\nConsulte " + ReportPath);
        }
        finally
        {
            EditorUtility.ClearProgressBar();
            running = false;
            Directory.CreateDirectory(Path.GetDirectoryName(Full(ReportPath)));
            // Mantém simulação, aplicação e segunda execução juntas para auditoria.
            File.AppendAllText(Full(ReportPath), report.ToString(), new UTF8Encoding(false));
        }
    }

    static Dictionary<string, string> ReadControllers()
    {
        var paths = new List<string>();
        AddFiles(paths, "Assets/Data/Animator Controllers", "*.controller");
        AddFiles(paths, "Assets/Art/Animations/_Controller", "*.overrideController");
        AddFiles(paths, "Assets/Art/Animations/NPC", "*.controller");
        Require(paths.Count > 0, "Nenhum controller encontrado.");
        var result = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (string path in paths.OrderBy(p => p, StringComparer.Ordinal))
        {
            Require(!AssetDatabase.LoadAllAssetsAtPath(path).Any(EditorUtility.IsDirty), "Há edição não salva no controller: " + path);
            string content = File.ReadAllText(Full(path));
            Require(content.StartsWith("%YAML", StringComparison.Ordinal), "Controller não está em texto YAML: " + path);
            result.Add(path, content);
        }
        return result;
    }

    static void AddFiles(List<string> paths, string folder, string pattern)
    {
        Require(Directory.Exists(Full(folder)), "Pasta ausente: " + folder);
        paths.AddRange(Directory.GetFiles(Full(folder), pattern, SearchOption.TopDirectoryOnly).Select(p => folder + "/" + Path.GetFileName(p)));
    }

    static List<Pair> Discover(Dictionary<string, string> controllers)
    {
        var references = controllers.Values.SelectMany(s => Reference.Matches(s).Cast<Match>()).ToArray();
        var pairs = new List<Pair>();
        for (int i = 0; i < OldFolders.Length; i++)
        {
            string folder = Legacy + OldFolders[i];
            Require(Directory.Exists(Full(folder)), "Pasta legada ausente: " + folder);
            foreach (string file in Directory.GetFiles(Full(folder), "*.fbx").OrderBy(p => p, StringComparer.Ordinal))
            {
                string source = folder + "/" + Path.GetFileName(file);
                if (Excluded(source)) continue;
                string guid = AssetDatabase.AssetPathToGUID(source);
                var used = references.Where(m => string.Equals(m.Groups["guid"].Value, guid, StringComparison.OrdinalIgnoreCase)).ToArray();
                if (used.Length == 0) continue;
                var pair = LoadPair(source, Remastered + NewFolders[i] + "/" + Path.GetFileName(file), false);
                Require(used.All(m => long.Parse(m.Groups["id"].Value, CultureInfo.InvariantCulture) == pair.oldId), "fileID legado desconhecido: " + source);
                pairs.Add(pair);
            }
        }
        foreach (string prefix in new[] { "", "enemy_" })
        for (int number = 1; number <= 2; number++)
        {
            string name = $"straight_sword_main_light_attack_0{number}.fbx";
            pairs.Add(LoadPair(Damage + prefix + name, Remastered + NewFolders[0] + "/" + name, true));
        }
        return pairs;
    }

    static bool Excluded(string path)
    {
        string name = Path.GetFileNameWithoutExtension(path);
        return new[] { "Pass_Through_Fog_01", "Activate_Caldeira_Da_Ordem_01", "Push_Gate_01", "Enemy_Turn_", "Get_Up_01", "Parried", "Riposted" }
            .Any(s => name.IndexOf(s, StringComparison.OrdinalIgnoreCase) >= 0);
    }

    static Pair LoadPair(string source, string target, bool damage)
    {
        Require(File.Exists(Full(source)) && File.Exists(Full(target)), "Par incompleto: " + source + " -> " + target);
        var oldImporter = Importer(source);
        var newImporter = Importer(target);
        Require(newImporter.animationType == ModelImporterAnimationType.Human, "Remastered precisa estar Human: " + target);
        Require(newImporter.sourceAvatar != null && AssetDatabase.GetAssetPath(newImporter.sourceAvatar) == Model, "Avatar remastered não é o do pacote: " + target);
        var before = OneClip(oldImporter);
        var after = OneClip(newImporter);
        var take = newImporter.defaultClipAnimations.Single(c => c.takeName == after.takeName);
        // Não reimporta para simular. Um recorte prévio impediria medir o take inteiro corretamente.
        Require(Mathf.Approximately(after.firstFrame, take.firstFrame) && Mathf.Approximately(after.lastFrame, take.lastFrame), "Remastered está recortado; importe o take inteiro antes de medir: " + target);
        var oldClip = LoadClip(source, before.name);
        var newClip = LoadClip(target, after.name);
        Id(oldClip, out string oldGuid, out long oldId);
        Id(newClip, out string newGuid, out long newId);
        bool done = damage && File.ReadAllBytes(Full(source)).SequenceEqual(File.ReadAllBytes(Full(target)));
        if (done)
            Require(Mathf.Approximately(before.firstFrame, take.firstFrame) && Mathf.Approximately(before.lastFrame, take.lastFrame), "Damage tem FBX remastered mas recorte antigo; migração incompleta: " + source);
        return new Pair { source = source, target = target, damage = damage, done = done, oldGuid = oldGuid, oldId = oldId,
            newGuid = newGuid, newId = newId, oldClip = oldClip, newClip = newClip, before = before, after = after };
    }

    static void Prepare(Pair pair, Sampler sampler, StringBuilder report)
    {
        report.AppendLine($"\nPAR: {pair.source} -> {pair.target}");
        report.AppendLine($"  Referência: {{{pair.oldId}, {pair.oldGuid}}} -> {(pair.damage ? "GUID/fileID próprios preservados" : "{" + pair.newId + ", " + pair.newGuid + "}")}");
        report.AppendLine($"  Duração: {F(pair.oldClip.length * pair.oldClip.frameRate)} quadros ({F(pair.oldClip.frameRate)} fps) -> {F(pair.newClip.length * pair.newClip.frameRate)} quadros ({F(pair.newClip.frameRate)} fps).");
        report.AppendLine($"  Faixa: {F(pair.before.firstFrame)}..{F(pair.before.lastFrame)} -> take inteiro {F(pair.after.firstFrame)}..{F(pair.after.lastFrame)}.");
        bool attack = Path.GetFileName(pair.source).IndexOf("attack", StringComparison.OrdinalIgnoreCase) >= 0;
        pair.oldPeak = attack ? sampler.Measure(pair.oldClip, pair.before) : new Peak { reason = "não-ataque; tempo normalizado preservado" };
        pair.newPeak = attack ? sampler.Measure(pair.newClip, pair.before) : new Peak { reason = "não-ataque; tempo normalizado preservado" };
        report.AppendLine("  Pico antigo: " + pair.oldPeak);
        report.AppendLine("  Pico novo: " + pair.newPeak);
        bool retime = !pair.done && pair.oldPeak.clear && pair.newPeak.clear;
        if (attack && !pair.done && !retime) report.AppendLine("  AVISO: pico sem contraste suficiente; eventos mantêm o tempo normalizado.");
        if (pair.done) report.AppendLine("  JÁ APLICADO: FBX idêntico ao remastered; eventos e importador não serão alterados novamente.");
        pair.events = pair.before.events.Select(e => CopyEvent(e, retime ? MapTime(e.time, pair.oldPeak.time, pair.newPeak.time) : e.time)).ToArray();
        for (int i = 0; i < pair.events.Length; i++)
        {
            Require(pair.before.events[i].time >= 0 && pair.before.events[i].time <= 1, "Evento fora de 0..1: " + pair.source);
            report.AppendLine($"  Evento {i}: {pair.events[i].functionName}: {F(pair.before.events[i].time)} -> {F(pair.events[i].time)} (normalizado); quadro {F(pair.before.events[i].time * pair.oldClip.length * pair.oldClip.frameRate)} -> {F(pair.events[i].time * pair.newClip.length * pair.newClip.frameRate)}.");
        }
        report.AppendLine($"  Settings preservados: loopTime={pair.before.loopTime}, loopPose/loopBlend={pair.before.loopPose}, bake rotação/Y/XZ={pair.before.lockRootRotation}/{pair.before.lockRootHeightY}/{pair.before.lockRootPositionXZ}, keepOriginal rotação/Y/XZ={pair.before.keepOriginalOrientation}/{pair.before.keepOriginalPositionY}/{pair.before.keepOriginalPositionXZ}, heightFromFeet={pair.before.heightFromFeet}, cycleOffset={F(pair.before.cycleOffset)}, mirror={pair.before.mirror}.");
    }

    static AnimationEvent CopyEvent(AnimationEvent e, float time)
    {
        return new AnimationEvent { time = time, functionName = e.functionName, stringParameter = e.stringParameter,
            floatParameter = e.floatParameter, intParameter = e.intParameter, objectReferenceParameter = e.objectReferenceParameter, messageOptions = e.messageOptions };
    }

    static float MapTime(float time, float oldPeak, float newPeak)
    {
        return time <= oldPeak ? time / oldPeak * newPeak : newPeak + (time - oldPeak) / (1f - oldPeak) * (1f - newPeak);
    }

    static void CopySettings(ModelImporterClipAnimation source, ModelImporterClipAnimation target)
    {
        target.loopTime = source.loopTime;
        // Nomes públicos da Unity 6 para os campos serializados loopBlend e loopBlend*.
        target.loopPose = source.loopPose;
        target.lockRootRotation = source.lockRootRotation;
        target.lockRootHeightY = source.lockRootHeightY;
        target.lockRootPositionXZ = source.lockRootPositionXZ;
        target.keepOriginalOrientation = source.keepOriginalOrientation;
        target.keepOriginalPositionY = source.keepOriginalPositionY;
        target.keepOriginalPositionXZ = source.keepOriginalPositionXZ;
        target.heightFromFeet = source.heightFromFeet;
        target.cycleOffset = source.cycleOffset;
        target.mirror = source.mirror;
        target.loop = source.loop;
        target.wrapMode = source.wrapMode;
        target.rotationOffset = source.rotationOffset;
        target.heightOffset = source.heightOffset;
    }

    static void ReportReferences(Pair pair, Dictionary<string, string> controllers, StringBuilder report)
    {
        foreach (var file in controllers)
        {
            int count = Reference.Matches(file.Value).Cast<Match>().Count(m => Key(m) == Key(pair.oldGuid, pair.oldId));
            if (count > 0) report.AppendLine($"  Referenciado por: {file.Key} ({count} ocorrências).");
        }
    }

    static void ScanOtherAssets(Pair[] pairs, StringBuilder report)
    {
        report.AppendLine("\nREFERÊNCIAS EXTERNAS — apenas listadas, nunca alteradas:");
        var guids = new HashSet<string>(pairs.Select(p => p.oldGuid), StringComparer.OrdinalIgnoreCase);
        if (guids.Count == 0) { report.AppendLine("  Nenhum GUID legado mapeado nesta execução."); return; }
        // Enumera pelo disco: também encontra arquivos ainda não indexados pelo AssetDatabase.
        var pending = new Stack<string>();
        pending.Push("Assets");
        int hits = 0;
        while (pending.Count > 0)
        {
            string folder = pending.Pop();
            foreach (string subdir in Directory.GetDirectories(Full(folder)))
            {
                string child = folder + "/" + Path.GetFileName(subdir);
                if (child.Equals("Assets/Addons", StringComparison.OrdinalIgnoreCase)) continue;
                if ((File.GetAttributes(subdir) & FileAttributes.ReparsePoint) == 0) pending.Push(child);
            }
            foreach (string file in Directory.GetFiles(Full(folder)))
            {
                string ext = Path.GetExtension(file).ToLowerInvariant();
                if (ext != ".prefab" && ext != ".unity" && ext != ".asset") continue;
                string path = folder + "/" + Path.GetFileName(file);
                using (var reader = new StreamReader(file))
                {
                    string line = reader.ReadLine();
                    if (line == null || !line.StartsWith("%YAML", StringComparison.Ordinal))
                    {
                        report.AppendLine("  AVISO: arquivo não YAML, não inspecionado: " + path);
                        continue;
                    }
                    var counts = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
                    while ((line = reader.ReadLine()) != null)
                    foreach (Match match in GuidReference.Matches(line))
                    {
                        string guid = match.Groups["guid"].Value;
                        if (guids.Contains(guid)) counts[guid] = counts.TryGetValue(guid, out int n) ? n + 1 : 1;
                    }
                    foreach (var count in counts)
                    {
                        hits += count.Value;
                        report.AppendLine($"  AVISO: {path}: {count.Key} ({count.Value} ocorrências), legado {AssetDatabase.GUIDToAssetPath(count.Key)}.");
                    }
                }
            }
        }
        report.AppendLine($"  Total de ocorrências externas: {hits}.");
    }

    static void ValidateOverrides(IEnumerable<string> paths, Dictionary<string, Pair> replacements)
    {
        foreach (string path in paths.Where(p => p.EndsWith(".overrideController", StringComparison.Ordinal)))
        {
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(path);
            Require(controller != null && controller.runtimeAnimatorController != null, "Override sem controller base: " + path);
            var baseKeys = new HashSet<string>(controller.runtimeAnimatorController.animationClips.Select(c => ProjectedKey(c, replacements)));
            // Inspeciona os dados serializados para também detectar chaves órfãs que GetOverrides omitiria.
            using (var serialized = new SerializedObject(controller))
            {
                var clips = serialized.FindProperty("m_Clips");
                Require(clips != null, "Não foi possível inspecionar override: " + path);
                for (int i = 0; i < clips.arraySize; i++)
                {
                    var original = clips.GetArrayElementAtIndex(i).FindPropertyRelative("m_OriginalClip").objectReferenceValue as AnimationClip;
                    Require(original != null && baseKeys.Contains(ProjectedKey(original, replacements)), "OriginalClip não casa com o controller base: " + path + " entrada " + i);
                }
            }
        }
    }

    static string ProjectedKey(AnimationClip clip, Dictionary<string, Pair> replacements)
    {
        Id(clip, out string guid, out long id);
        string key = Key(guid, id);
        return replacements.TryGetValue(key, out Pair pair) ? Key(pair.newGuid, pair.newId) : key;
    }

    static void Apply(List<Pair> pairs, Dictionary<string, string> controllers, Dictionary<string, Pair> replacements, StringBuilder report)
    {
        var backups = new List<ImportBackup>();
        var controllerBackups = new Dictionary<string, byte[]>();
        var controllerWrites = new Dictionary<string, string>();
        foreach (var file in controllers)
        {
            Require(File.ReadAllText(Full(file.Key)) == file.Value, "Controller mudou durante a análise: " + file.Key);
            string updated = Reference.Replace(file.Value, m => replacements.TryGetValue(Key(m), out Pair p)
                ? $"{{fileID: {p.newId}, guid: {p.newGuid}, type: 3}}" : m.Value);
            if (updated == file.Value) continue;
            controllerBackups.Add(file.Key, File.ReadAllBytes(Full(file.Key)));
            controllerWrites.Add(file.Key, updated);
        }
        foreach (Pair pair in pairs.Where(p => !p.done))
        {
            string path = pair.damage ? pair.source : pair.target;
            Require(!EditorUtility.IsDirty(Importer(path)), "Importador possui alterações não salvas: " + path);
            backups.Add(new ImportBackup { path = path, clips = Importer(path).clipAnimations, fbx = pair.damage ? File.ReadAllBytes(Full(path)) : null });
        }
        // Todas as cópias de recuperação ficam em memória. Metas só são gravados pelo ModelImporter.
        AssetDatabase.DisallowAutoRefresh();
        try
        {
            foreach (Pair pair in pairs.Where(p => !p.done))
            {
                string path = pair.damage ? pair.source : pair.target;
                var importer = Importer(path);
                var avatar = importer.sourceAvatar;
                var animationType = importer.animationType;
                var clip = OneClip(importer);
                var take = Importer(pair.target).defaultClipAnimations.Single(c => c.takeName == pair.after.takeName);
                CopySettings(pair.before, clip);
                clip.events = pair.events;
                clip.firstFrame = take.firstFrame;
                clip.lastFrame = take.lastFrame;
                // Damage mantém nome, internalID, GUID, avatar e demais configurações próprias.
                if (pair.damage)
                {
                    clip.takeName = take.takeName;
                    File.Copy(Full(pair.target), Full(path), true);
                }
                importer.clipAnimations = new[] { clip };
                importer.SaveAndReimport();
                Id(LoadClip(path, clip.name), out string guid, out long id);
                Require(guid == (pair.damage ? pair.oldGuid : pair.newGuid) && id == (pair.damage ? pair.oldId : pair.newId), "GUID/fileID mudou na reimportação: " + path);
                var imported = Importer(path);
                var importedClip = OneClip(imported);
                Require(imported.sourceAvatar == avatar && imported.animationType == animationType, "Avatar/tipo mudou na reimportação: " + path);
                Require(SettingsEqual(pair.before, importedClip), "Settings divergentes após importar: " + path);
                Require(Mathf.Approximately(importedClip.firstFrame, take.firstFrame) && Mathf.Approximately(importedClip.lastFrame, take.lastFrame), "Take recortado após importar: " + path);
                Require(EventsEqual(importedClip.events, pair.events), "Eventos divergentes após importar: " + path);
                report.AppendLine("  APLICADO: " + path);
            }
            // Escreve todas as chaves e motions antes de importar; evita perder overrides ao trocar a base.
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (var file in controllerWrites) File.WriteAllText(Full(file.Key), file.Value, new UTF8Encoding(false));
                foreach (string path in controllerWrites.Keys.OrderBy(p => p.EndsWith(".overrideController", StringComparison.Ordinal)))
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            }
            finally { AssetDatabase.StopAssetEditing(); }
            ValidateOverrides(controllers.Keys, new Dictionary<string, Pair>());
            foreach (var file in controllerWrites)
            {
                Require(File.ReadAllText(Full(file.Key)) == file.Value, "Controller divergiu após importar: " + file.Key);
                report.AppendLine("  REPONTADO: " + file.Key);
            }
            report.AppendLine($"  Controllers alterados: {controllerWrites.Count}. Nenhum SaveAssets global foi executado.");
        }
        catch
        {
            report.AppendLine("AVISO: aplicação falhou; restaurando apenas arquivos desta operação.");
            foreach (var backup in backups)
            {
                try
                {
                    if (backup.fbx != null) File.WriteAllBytes(Full(backup.path), backup.fbx);
                    var importer = Importer(backup.path);
                    importer.clipAnimations = backup.clips;
                    importer.SaveAndReimport();
                }
                catch (Exception e) { report.AppendLine("ERRO NA RECUPERAÇÃO: " + backup.path + ": " + e.Message); }
            }
            foreach (var file in controllerBackups) File.WriteAllBytes(Full(file.Key), file.Value);
            foreach (string path in controllerBackups.Keys.OrderBy(p => p.EndsWith(".overrideController", StringComparison.Ordinal)))
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            throw;
        }
        finally { AssetDatabase.AllowAutoRefresh(); }
    }

    static bool EventsEqual(AnimationEvent[] left, AnimationEvent[] right)
    {
        return left.Length == right.Length && left.Zip(right, (a, b) => Mathf.Approximately(a.time, b.time) && a.functionName == b.functionName
            && a.stringParameter == b.stringParameter && a.floatParameter == b.floatParameter && a.intParameter == b.intParameter
            && a.objectReferenceParameter == b.objectReferenceParameter && a.messageOptions == b.messageOptions).All(equal => equal);
    }

    static bool SettingsEqual(ModelImporterClipAnimation a, ModelImporterClipAnimation b)
    {
        return a.loopTime == b.loopTime && a.loopPose == b.loopPose && a.lockRootRotation == b.lockRootRotation
            && a.lockRootHeightY == b.lockRootHeightY && a.lockRootPositionXZ == b.lockRootPositionXZ
            && a.keepOriginalOrientation == b.keepOriginalOrientation && a.keepOriginalPositionY == b.keepOriginalPositionY
            && a.keepOriginalPositionXZ == b.keepOriginalPositionXZ && a.heightFromFeet == b.heightFromFeet
            && Mathf.Approximately(a.cycleOffset, b.cycleOffset) && a.mirror == b.mirror && a.loop == b.loop
            && a.wrapMode == b.wrapMode && Mathf.Approximately(a.rotationOffset, b.rotationOffset)
            && Mathf.Approximately(a.heightOffset, b.heightOffset);
    }

    sealed class Sampler : IDisposable
    {
        Scene scene;
        GameObject instance;
        AnimatorController controller;
        Transform hand;
        bool animationMode;

        public Sampler()
        {
            try
            {
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(Model);
                Require(model != null, "Modelo para amostragem ausente: " + Model);
                scene = EditorSceneManager.NewPreviewScene();
                instance = (GameObject)PrefabUtility.InstantiatePrefab(model, scene);
                instance.hideFlags = HideFlags.HideAndDontSave;
                var animator = instance.GetComponent<Animator>();
                Require(animator != null && animator.avatar != null && animator.avatar.isValid && animator.avatar.isHuman, "Modelo de amostragem sem avatar humano válido.");
                animator.fireEvents = false;
                animator.applyRootMotion = false;
                animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                // SampleAnimationClip requer um controller válido no Animator em algumas versões da Unity.
                controller = new AnimatorController { hideFlags = HideFlags.HideAndDontSave };
                controller.AddLayer("Amostragem");
                controller.layers[0].stateMachine.hideFlags = HideFlags.HideAndDontSave;
                animator.runtimeAnimatorController = controller;
                animator.Rebind();
                hand = animator.GetBoneTransform(HumanBodyBones.RightHand);
                Require(hand != null, "Avatar não possui HumanBodyBones.RightHand.");
                AnimationMode.StartAnimationMode();
                animationMode = true;
            }
            catch { Dispose(); throw; }
        }

        public Peak Measure(AnimationClip source, ModelImporterClipAnimation settings)
        {
            Require(source.isHumanMotion && source.length > 0 && source.frameRate > 0, "Clipe inválido para amostragem humana: " + source.name);
            // A cópia em memória prevê mirror/cycleOffset e bake finais sem alterar o importador na simulação.
            var clip = Object.Instantiate(source);
            clip.hideFlags = HideFlags.HideAndDontSave;
            try
            {
                var config = AnimationUtility.GetAnimationClipSettings(clip);
                config.loopTime = settings.loopTime;
                config.loopBlend = settings.loopPose;
                config.loopBlendOrientation = settings.lockRootRotation;
                config.loopBlendPositionY = settings.lockRootHeightY;
                config.loopBlendPositionXZ = settings.lockRootPositionXZ;
                config.keepOriginalOrientation = settings.keepOriginalOrientation;
                config.keepOriginalPositionY = settings.keepOriginalPositionY;
                config.keepOriginalPositionXZ = settings.keepOriginalPositionXZ;
                config.heightFromFeet = settings.heightFromFeet;
                config.cycleOffset = settings.cycleOffset;
                config.mirror = settings.mirror;
                config.orientationOffsetY = settings.rotationOffset;
                config.level = settings.heightOffset;
                AnimationUtility.SetAnimationClipSettings(clip, config);
                AnimationUtility.SetAnimationEvents(clip, Array.Empty<AnimationEvent>());
                int frames = Mathf.Max(3, Mathf.CeilToInt(clip.length * clip.frameRate));
                var positions = new Vector3[frames + 1];
                float step = clip.length / frames;
                for (int i = 0; i <= frames; i++)
                {
                    AnimationMode.BeginSampling();
                    try { AnimationMode.SampleAnimationClip(instance, clip, Mathf.Min(i * step, clip.length - 0.00001f)); }
                    finally { AnimationMode.EndSampling(); }
                    positions[i] = instance.transform.InverseTransformPoint(hand.position);
                }
                var speeds = new float[frames];
                for (int i = 0; i < frames; i++) speeds[i] = Vector3.Distance(positions[i + 1], positions[i]) / step;
                var smooth = new float[frames];
                for (int i = 0; i < frames; i++) smooth[i] = (speeds[Math.Max(0, i - 1)] + speeds[i] + speeds[Math.Min(frames - 1, i + 1)]) / 3f;
                int index = Array.IndexOf(smooth, smooth.Max());
                float median = smooth.OrderBy(v => v).ElementAt(frames / 2);
                float contrast = smooth[index] / Mathf.Max(0.00001f, median);
                float normalized = (index + 0.5f) / frames;
                return new Peak { time = normalized, frame = normalized * source.length * source.frameRate, speed = smooth[index], contrast = contrast,
                    clear = smooth[index] > 0.05f && contrast >= 1.35f && normalized > 0.02f && normalized < 0.98f };
            }
            finally { Object.DestroyImmediate(clip); }
        }

        public void Dispose()
        {
            if (animationMode) { AnimationMode.StopAnimationMode(); animationMode = false; }
            if (instance != null) Object.DestroyImmediate(instance);
            if (controller != null)
            {
                foreach (var layer in controller.layers) if (layer.stateMachine != null) Object.DestroyImmediate(layer.stateMachine);
                Object.DestroyImmediate(controller);
            }
            if (scene.IsValid()) EditorSceneManager.ClosePreviewScene(scene);
        }
    }

    static ModelImporter Importer(string path)
    {
        var importer = AssetImporter.GetAtPath(path) as ModelImporter;
        Require(importer != null, "ModelImporter ausente: " + path);
        return importer;
    }

    static ModelImporterClipAnimation OneClip(ModelImporter importer)
    {
        var clips = importer.clipAnimations;
        if (clips.Length == 0) clips = importer.defaultClipAnimations;
        Require(clips.Length == 1, "FBX deve ter exatamente um clipe; nenhum pareamento ambíguo será aplicado: " + importer.assetPath);
        return clips[0];
    }

    static AnimationClip LoadClip(string path, string name)
    {
        var clips = AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal)).ToArray();
        Require(clips.Length == 1 && clips[0].name == name, "Clipe importado ambíguo ou ausente: " + path + " / " + name);
        return clips[0];
    }

    static void Id(AnimationClip clip, out string guid, out long id)
    {
        Require(clip != null, "Referência de AnimationClip nula.");
        Require(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(clip, out guid, out id), "GUID/fileID indisponível: " + clip.name);
    }

    static string Key(Match m) { return Key(m.Groups["guid"].Value, long.Parse(m.Groups["id"].Value, CultureInfo.InvariantCulture)); }
    static string Key(string guid, long id) { return guid.ToLowerInvariant() + ":" + id.ToString(CultureInfo.InvariantCulture); }
    static string F(float value) { return value.ToString("0.######", CultureInfo.InvariantCulture); }
    static string Full(string path) { return Path.GetFullPath(Path.Combine(Application.dataPath, "..", path)); }
    static void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
}
#endif
