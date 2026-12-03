#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using Object = UnityEngine.Object;

// Aplica as animações de Parry/Riposte do pacote "Souls-like Essential Animations" (Parry_Parry, Parry_Stab,
// Parry_Parried, Parry_Stabbed); as versões anteriores ficaram como *_antiga.
// Rodar DEPOIS de "Brass Souls/Combate/Configurar Stance e Riposte" (que cria os estados e troca
// o Get_Up_01 pelo clipe provisório). É idempotente: pode ser rodado de novo sem duplicar nada.
public static class ParryRiposteAnimationSetup
{
    const string Controllers = "Assets/Data/Animator Controllers/";
    const string PlayerFolder = "Assets/Art/Animations/Player/Combat/";
    const string EnemyFolder = "Assets/Art/Animations/Humanoid/Enemy/";
    const string OverrideFolder = "Assets/Art/Animations/_Controller";
    const string AvatarModel = "Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx";
    // FBX do pacote importado pelo usuário; usam o avatar do próprio pacote (ADC), não o do ModularCharacters.
    const string SoulsFolder = "Assets/animations/Souls-like Essentials/";
    const string SoulsAvatar = SoulsFolder + "ADC.fbx";
    const string UpperBodyLayer = "Upperbody Override";
    const string UndoName = "Aplicar Animações Parry e Riposte";

    // Quadro (30 fps) em que a lâmina do Parry_Stab entra na vítima (o Parry_Stabbed dá o tranco no mesmo quadro).
    const int ImpactFrame = 20;
    // Parry_Parried: recua até o q16 e fica atordoado até ~q56; a partir daqui pode sofrer riposte.
    const int RipostableFrame = 12;
    // O Parry_Parried já se recompõe sozinho (q64–80); sai para o Empty no fim.
    const float ParriedExitTime = 0.97f;
    // Parry_Stabbed: cai no q87, fica no chão até q135 e levanta até q205. Riposted_01 = 0–135
    // (se morrer, fica caído); Get_Up_01 = 135–205 do mesmo FBX (só toca se estiver vivo).
    const int StabbedDownFrame = 135;

    sealed class ClipSpec
    {
        public string path, name;
        public int firstFrame, lastFrame;
        public bool bakeXZ;
        public string avatarModel = AvatarModel;
        public AnimationEvent[] events = Array.Empty<AnimationEvent>();
    }

    static readonly ClipSpec Parry = new ClipSpec { path = PlayerFolder + "Parry_01.fbx", name = "Parry_01", lastFrame = 26, bakeXZ = true };
    static readonly ClipSpec ParryLand = new ClipSpec { path = SoulsFolder + "Parry_Parry.FBX", avatarModel = SoulsAvatar, name = "Parry_Land_01", lastFrame = 30, bakeXZ = true };
    static readonly ClipSpec Riposte = new ClipSpec { path = SoulsFolder + "Parry_Stab.FBX", avatarModel = SoulsAvatar, name = "Riposte_01", lastFrame = 115, bakeXZ = true };
    static readonly ClipSpec Riposted = new ClipSpec
    {
        path = SoulsFolder + "Parry_Stabbed.FBX", avatarModel = SoulsAvatar, name = "Riposted_01", lastFrame = StabbedDownFrame, bakeXZ = false,
        events = new[] { new AnimationEvent { functionName = "ApplyCriticalDamage", time = ImpactFrame / (float)StabbedDownFrame } }
    };
    // Clipe próprio (o Stance_Break_01 continua no StunnedLoop com o som de quebra de postura).
    // Sem PlayStanceBreakSoundFX: no parry quem toca o som é o jogador (PlayParrySoundFX).
    static readonly ClipSpec Parried = new ClipSpec
    {
        path = SoulsFolder + "Parry_Parried.FBX", avatarModel = SoulsAvatar, name = "Parried_01", lastFrame = 80, bakeXZ = false,
        events = new[] { new AnimationEvent { functionName = "EnableIsRipostable", time = RipostableFrame / 80f } }
    };
    static readonly ClipSpec GetUp = new ClipSpec { path = EnemyFolder + "Get_Up_01.fbx", avatarModel = SoulsAvatar, name = "Get_Up_01", firstFrame = StabbedDownFrame, lastFrame = 205, bakeXZ = false };

    sealed class Location
    {
        public AnimatorState state;
        public AnimatorStateMachine machine;
        public string path;
    }

    [MenuItem("Brass Souls/Combate/Aplicar Animações Parry e Riposte")]
    public static void Apply()
    {
        Run();
    }


    // Usado pelo menu e por ParryRiposteAutoApply. Sem diálogos; devolve true se aplicou tudo.
    public static bool Run()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode)
        {
            Debug.LogError("Parry/Riposte: execute fora do Play Mode.");
            return false;
        }

        var report = new StringBuilder("Animações Parry/Riposte — relatório\n");
        Undo.IncrementCurrentGroup();
        int group = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(UndoName);
        try
        {
            var humanoid = RequireAsset<AnimatorController>(Controllers + "Humanoid.controller");
            var enemy = RequireAsset<AnimatorController>(Controllers + "Enemy.controller");
            var riposteState = Find(humanoid, "Riposte_01");
            var ripostedState = Find(enemy, "Riposted_01");
            var getUpState = Find(enemy, "Get_Up_01");
            var parriedState = Find(enemy, "Parried_01");
            int upperIndex = Array.FindIndex(humanoid.layers, l => l.name == UpperBodyLayer);
            Require(upperIndex >= 0, "Camada ausente em Humanoid.controller: " + UpperBodyLayer);
            var upperMachine = humanoid.layers[upperIndex].stateMachine;
            var upperEmpty = upperMachine.defaultState;
            Require(upperEmpty != null && upperEmpty.motion == null, "O estado padrão de " + UpperBodyLayer + " deve ser vazio.");
            foreach (var spec in new[] { Parry, ParryLand, Riposte, Riposted, GetUp, Parried })
            {
                var avatar = AssetDatabase.LoadAllAssetsAtPath(spec.avatarModel).OfType<Avatar>().FirstOrDefault();
                Require(avatar != null && avatar.isHuman, "Avatar humanoide ausente: " + spec.avatarModel);
                ImportClip(spec, avatar, report);
            }

            var riposteClip = LoadMotion(Riposte);
            var ripostedClip = LoadMotion(Riposted);
            var getUpClip = LoadMotion(GetUp);
            SetMotion(riposteState, riposteClip, report);
            SetMotion(ripostedState, ripostedClip, report);
            SetMotion(getUpState, getUpClip, report);
            var parriedClip = LoadMotion(Parried);
            SetMotion(parriedState, parriedClip, report);
            SetExitTime(parriedState, ParriedExitTime, report);

            var parry = EnsureState(upperMachine, "Parry_01", LoadMotion(Parry), upperEmpty, new Vector3(520, 120));
            var land = EnsureState(upperMachine, "Parry_Land_01", LoadMotion(ParryLand), upperEmpty, new Vector3(520, 200));
            // Saídas por tempo para o vazio da camada (a lógica do parry é só um timer; nada prende o jogador).
            SetReturn(parry, upperEmpty, 0.85f, 0.12f);
            SetReturn(land, upperEmpty, 0.67f, 0.2f);
            report.AppendLine($"Humanoid: {UpperBodyLayer}.Parry_01 (saída 0,85 / 0,12 s) e {UpperBodyLayer}.Parry_Land_01 (saída 0,67 / 0,2 s) -> {upperEmpty.name}.");

            CheckOverrides(new Object[] { riposteClip, ripostedClip, getUpClip, parriedClip, LoadMotion(Parry), LoadMotion(ParryLand) }, report);

            EditorUtility.SetDirty(humanoid);
            EditorUtility.SetDirty(enemy);
            AssetDatabase.SaveAssets();
            report.AppendLine($"EnableIsRipostable em Parried_01: quadro {RipostableFrame}/80 ({RipostableFrame / 30f:F2} s); sem som de quebra de postura.");
            report.AppendLine($"ApplyCriticalDamage em Riposted_01: quadro {ImpactFrame}/{StabbedDownFrame} (normalizado {ImpactFrame / (float)StabbedDownFrame:F4}, {ImpactFrame / 30f:F2} s).");
            report.AppendLine("Posição de riposte no código: (0,1; 0; 1,2) — WorldUtilityManager.GetRipostingPositionBasedOnWeaponClass.");
            report.AppendLine("Concluído. Reimportações não têm reversão completa pelo Undo; estados e transições foram registrados.");
            Debug.Log(report.ToString());
            return true;
        }
        catch (Exception exception)
        {
            Debug.LogError(report + "\nABORTADO: " + exception.Message + "\n" + exception.StackTrace);
            return false;
        }
        finally { Undo.CollapseUndoOperations(group); }
    }

    // ---------------------------------------------------------------- verificação (sem exceções)
    public static bool ClipsImported()
    {
        return new[] { Parry, ParryLand, Riposte, Riposted, GetUp, Parried }
            .All(s => AssetImporter.GetAtPath(s.path) is ModelImporter);
    }

    // Estados criados pelo StanceRiposteSetup (Henrique).
    public static bool BaseStatesExist()
    {
        var humanoid = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Humanoid.controller");
        var enemy = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Enemy.controller");
        if (humanoid == null || enemy == null) return false;
        return Count(humanoid, "Riposte_01") == 1 && new[] { "Riposted_01", "Parried_01", "Stance_Break_01", "Get_Up_01" }
            .All(n => Count(enemy, n) == 1);
    }

    // O que ainda falta aplicar; lista vazia = tudo certo.
    public static List<string> Missing()
    {
        var missing = new List<string>();
        var humanoid = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Humanoid.controller");
        var enemy = AssetDatabase.LoadAssetAtPath<AnimatorController>(Controllers + "Enemy.controller");
        if (humanoid == null || enemy == null)
        {
            missing.Add("controllers");
            return missing;
        }
        var upper = humanoid.layers.FirstOrDefault(l => l.name == UpperBodyLayer);
        foreach (var spec in new[] { Parry, ParryLand })
        {
            var state = upper?.stateMachine.states.Select(c => c.state).FirstOrDefault(st => st.name == spec.name);
            if (state == null || !UsesClip(state, spec)) missing.Add(UpperBodyLayer + "." + spec.name);
        }
        CheckState(humanoid, Riposte, missing);
        foreach (var spec in new[] { Riposted, Parried, GetUp })
            CheckState(enemy, spec, missing);
        return missing;
    }

    static void CheckState(AnimatorController controller, ClipSpec spec, List<string> missing)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, spec.name, hits);
        if (hits.Count != 1 || !UsesClip(hits[0].state, spec)) missing.Add(controller.name + "." + spec.name);
    }

    static bool UsesClip(AnimatorState state, ClipSpec spec)
    {
        return state.motion != null && AssetDatabase.GetAssetPath(state.motion) == spec.path && state.motion.name == spec.name;
    }

    static int Count(AnimatorController controller, string name)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, name, hits);
        return hits.Count;
    }

    static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    static T RequireAsset<T>(string path) where T : Object
    {
        T asset = AssetDatabase.LoadAssetAtPath<T>(path);
        Require(asset != null, "Asset obrigatório ausente/incompatível: " + path);
        return asset;
    }

    static string Signature(ModelImporter importer, ModelImporterClipAnimation clip)
    {
        var events = string.Join(";", (clip.events ?? Array.Empty<AnimationEvent>()).Select(e => e.functionName + "@" + e.time.ToString("F5")));
        return $"{importer.animationType}|{importer.avatarSetup}|{(importer.sourceAvatar != null ? importer.sourceAvatar.name : "")}|" +
               $"{clip.name}|{clip.takeName}|{clip.firstFrame}|{clip.lastFrame}|{clip.loopTime}|{clip.lockRootRotation}|" +
               $"{clip.lockRootHeightY}|{clip.lockRootPositionXZ}|{clip.keepOriginalOrientation}|{clip.keepOriginalPositionY}|" +
               $"{clip.keepOriginalPositionXZ}|{clip.heightFromFeet}|{events}";
    }

    static void ImportClip(ClipSpec spec, Avatar avatar, StringBuilder report)
    {
        var importer = AssetImporter.GetAtPath(spec.path) as ModelImporter;
        Require(importer != null, "FBX ausente (rode os scripts de ArtSource/ParryRiposte/tools): " + spec.path);
        var clips = importer.clipAnimations;
        if (clips.Length == 0) clips = importer.defaultClipAnimations;
        Require(clips.Length >= 1, "FBX sem take de animação: " + spec.path);
        var clip = clips.FirstOrDefault(c => c.name == spec.name) ?? clips[0];
        string before = Signature(importer, clip);

        clip.name = spec.name;
        clip.firstFrame = spec.firstFrame;
        clip.lastFrame = spec.lastFrame;
        clip.loopTime = false;
        clip.loopPose = false;
        clip.lockRootRotation = true;
        clip.lockRootHeightY = true;
        clip.lockRootPositionXZ = spec.bakeXZ;
        clip.keepOriginalOrientation = true;
        clip.keepOriginalPositionY = true;
        clip.keepOriginalPositionXZ = true;
        clip.heightFromFeet = false;
        var names = new HashSet<string>(spec.events.Select(e => e.functionName));
        clip.events = (clip.events ?? Array.Empty<AnimationEvent>())
            .Where(e => !names.Contains(e.functionName)).Concat(spec.events).OrderBy(e => e.time).ToArray();

        bool importerChanged = importer.animationType != ModelImporterAnimationType.Human ||
            importer.avatarSetup != ModelImporterAvatarSetup.CopyFromOther || importer.sourceAvatar != avatar;
        if (!importerChanged && Signature(importer, clip) == before && importer.clipAnimations.Length == 1)
        {
            report.AppendLine($"FBX: {spec.path}; {spec.name} já configurado.");
            return;
        }
        Undo.RegisterCompleteObjectUndo(importer, UndoName);
        importer.animationType = ModelImporterAnimationType.Human;
        importer.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
        importer.sourceAvatar = avatar;
        importer.importAnimation = true;
        importer.clipAnimations = new[] { clip };
        EditorUtility.SetDirty(importer);
        importer.SaveAndReimport();
        report.AppendLine($"FBX: {spec.path}; clipe {spec.name} {spec.firstFrame}–{spec.lastFrame}, root XZ {(spec.bakeXZ ? "baked" : "root motion")}, eventos [{string.Join(", ", clip.events.Select(e => e.functionName + "@" + e.time.ToString("F3")))}].");
    }

    static AnimationClip LoadMotion(ClipSpec spec)
    {
        var clips = AssetDatabase.LoadAllAssetsAtPath(spec.path).OfType<AnimationClip>()
            .Where(c => c.name == spec.name).ToArray();
        Require(clips.Length == 1, $"AnimationClip ausente ou ambíguo: {spec.path} / {spec.name}.");
        return clips[0];
    }

    static Location Find(AnimatorController controller, string name)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, name, hits);
        Require(hits.Count == 1, $"Estado {name} ausente ou ambíguo em {controller.name}. Rode antes \"Configurar Stance e Riposte\".");
        return hits[0];
    }

    static void FindRecursive(AnimatorStateMachine machine, string path, string name, List<Location> hits)
    {
        foreach (var child in machine.states)
            if (child.state.name == name)
                hits.Add(new Location { state = child.state, machine = machine, path = path + "." + name });
        foreach (var child in machine.stateMachines)
            FindRecursive(child.stateMachine, path + "." + child.stateMachine.name, name, hits);
    }

    // Troca só o motion; transições e behaviours ficam. Exit times normalizados acompanham a nova duração.
    static void SetMotion(Location location, AnimationClip clip, StringBuilder report)
    {
        var state = location.state;
        var old = state.motion as AnimationClip;
        float oldLength = old != null ? old.length : 0f;
        if (state.motion != clip)
        {
            Undo.RecordObject(state, UndoName);
            state.motion = clip;
            state.speed = 1;
            EditorUtility.SetDirty(state);
        }
        var exits = string.Join(", ", state.transitions.Where(t => t.hasExitTime)
            .Select(t => $"{(t.destinationState != null ? t.destinationState.name : t.isExit ? "Exit" : "?")}@{t.exitTime:F2} ({t.exitTime * clip.length:F2} s)"));
        report.AppendLine($"{location.path}: {(old != null ? old.name : "vazio")} ({oldLength:F2} s) -> {clip.name} ({clip.length:F2} s); saídas mantidas: {exits}.");
    }

    // Ajusta só o exit time das saídas incondicionais (destino e duração ficam como o setup do Henrique deixou).
    static void SetExitTime(Location location, float exitTime, StringBuilder report)
    {
        foreach (var transition in location.state.transitions.Where(t => t.hasExitTime && t.conditions.Length == 0))
        {
            if (Mathf.Approximately(transition.exitTime, exitTime)) continue;
            Undo.RecordObject(transition, UndoName);
            transition.exitTime = exitTime;
            EditorUtility.SetDirty(transition);
        }
        report.AppendLine($"{location.path}: speed 1, exit time {exitTime:F2}.");
    }

    static AnimatorState EnsureState(AnimatorStateMachine machine, string name, AnimationClip clip, AnimatorState neighbor, Vector3 position)
    {
        var matches = machine.states.Where(s => s.state.name == name).ToArray();
        Require(matches.Length <= 1, "Estado duplicado: " + name);
        Undo.RegisterCompleteObjectUndo(machine, UndoName);
        var state = matches.Length == 1 ? matches[0].state : machine.AddState(name, position);
        if (matches.Length == 0) Undo.RegisterCreatedObjectUndo(state, UndoName);
        Undo.RecordObject(state, UndoName);
        state.motion = clip;
        state.speed = 1;
        state.speedParameterActive = false;
        state.timeParameterActive = false;
        state.writeDefaultValues = neighbor.writeDefaultValues;
        EditorUtility.SetDirty(state);
        EditorUtility.SetDirty(machine);
        return state;
    }

    static void SetReturn(AnimatorState source, AnimatorState destination, float exitTime, float seconds)
    {
        Undo.RegisterCompleteObjectUndo(source, UndoName);
        var transitions = source.transitions;
        var transition = transitions.Length > 0 ? transitions[0] : source.AddTransition(destination);
        if (transitions.Length == 0) Undo.RegisterCreatedObjectUndo(transition, UndoName);
        foreach (var extra in transitions.Skip(1)) source.RemoveTransition(extra);
        Undo.RecordObject(transition, UndoName);
        transition.isExit = false;
        transition.destinationStateMachine = null;
        transition.destinationState = destination;
        transition.hasExitTime = true;
        transition.exitTime = exitTime;
        transition.hasFixedDuration = true;
        transition.duration = seconds;
        transition.offset = 0;
        transition.mute = false;
        transition.solo = false;
        transition.canTransitionToSelf = false;
        transition.interruptionSource = TransitionInterruptionSource.None;
        transition.conditions = Array.Empty<AnimatorCondition>();
        EditorUtility.SetDirty(transition);
        EditorUtility.SetDirty(source);
    }

    // Os overrides de arma trocam clipes do controller base; clipes novos não aparecem neles,
    // então os estados novos tocam iguais com o Medium Shield e o Straight Sword.
    static void CheckOverrides(Object[] clips, StringBuilder report)
    {
        foreach (string path in AssetDatabase.FindAssets("t:AnimatorOverrideController", new[] { OverrideFolder })
            .Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p, StringComparer.Ordinal))
        {
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(path);
            var overrides = new List<KeyValuePair<AnimationClip, AnimationClip>>();
            controller.GetOverrides(overrides);
            var hit = overrides.Where(o => o.Value != null && clips.Contains(o.Key)).Select(o => o.Key.name).ToArray();
            report.AppendLine(hit.Length == 0
                ? $"Override {path}: não substitui os clipes novos."
                : $"ATENÇÃO: override {path} substitui {string.Join(", ", hit)}.");
        }
    }
}
#endif
