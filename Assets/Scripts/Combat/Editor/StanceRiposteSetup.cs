#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using Object = UnityEngine.Object;

public static class StanceRiposteSetup
{
    const string Controllers = "Assets/Data/Animator Controllers/";
    const string EffectsPrefab = "Assets/Prefabs/World Managers/World Character Effects Manager.prefab";
    const string SoundPrefab = "Assets/Prefabs/World Managers/World Sound FX Manager.prefab";
    const string ParryPath = "Assets/Data/Items/BrassSouls/Parry Brass Souls.asset";
    const string OrcAttackFolder = "Assets/Data/AI Attack Actions/Orc";
    const string StunPath = "Assets/Addons/Blink/Art/Animations/Animations_Starter_Pack/Combat/StunnedLoop.fbx";
    const string AttackBase = "Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/main/straight_sword_main_charged_attack_01_release";
    const string VictimPath = "Assets/Addons/MoCapCentral/MC_Sample/Animations/Fight/MCU_am_Ready_Fight_01_Knockdown_A.FBX";
    const string RisePath = "Assets/Addons/MoCapCentral/MC_Sample/Animations/Injured/MCU_am_InjuredBelly_DropToFloor_GetUp.FBX";
    const string RiseName = "Get_Up_Provisorio";
    const string UndoName = "Configurar Stance e Riposte";

    sealed class Location
    {
        public AnimatorState state;
        public AnimatorStateMachine machine;
        public int layer;
        public string path;
    }

    sealed class ClipSetup
    {
        public string path;
        public ModelImporter importer;
        public ModelImporterClipAnimation[] clips;
        public ModelImporterClipAnimation clip;
        public AnimationClip motion;
    }

    [MenuItem("Brass Souls/Combate/Configurar Stance e Riposte")]
    public static void Configure()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode)
        {
            Debug.LogError("Stance/Riposte: execute fora do Play Mode.");
            return;
        }

        var report = new StringBuilder("Stance/Riposte — relatório\n");
        Undo.IncrementCurrentGroup();
        int group = Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName(UndoName);
        try
        {
            // Valida as dependências antes de gravar assets.
            var enemy = RequireAsset<AnimatorController>(Controllers + "Enemy.controller");
            var humanoid = RequireAsset<AnimatorController>(Controllers + "Humanoid.controller");
            var orc = RequireAsset<AnimatorController>(Controllers + "Orc.controller");
            foreach (var controller in new[] { enemy, humanoid, orc })
                ValidateBool(controller);
            var dead = Find(enemy, "Dead_01");
            var hit = Find(enemy, "Hit_Forward_Medium_01");
            var attack = Find(humanoid, "Main_Light_Attack_01");
            var enemyReturn = ReturnTransition(hit.state);
            var attackReturn = ReturnTransition(attack.state);
            Require(enemyReturn.destinationState != null &&
                enemyReturn.destinationState.behaviours.Any(b => b is ResetActionFlag),
                "O retorno do hit deve apontar para um estado com ResetActionFlag.");

            var stun = ReadClip(StunPath, "StunnedLoop", "human_male_stunned_01");
            string attackPath = AssetImporter.GetAtPath(AttackBase + "_full.fbx") != null
                ? AttackBase + "_full.fbx" : AttackBase + ".fbx";
            string attackName = Path.GetFileNameWithoutExtension(attackPath);
            var player = ReadClip(attackPath, attackName, attackName);
            var victim = ReadClip(VictimPath, "MCU_am_Ready_Fight_01_Knockdown_A", "Unreal Take");
            var rise = ReadClip(RisePath, "MCU_am_InjuredBelly_DropToFloor_GetUp", "Unreal Take");

            var effectsAsset = RequireAsset<GameObject>(EffectsPrefab);
            var effects = RequireComponent<WorldCharacterEffectsManager>(effectsAsset);
            Require(effects.takeDamageEffect != null, "takeDamageEffect não atribuído.");
            Require(effects.bloodSplatterVFX != null, "bloodSplatterVFX não atribuído.");
            string damagePath = Sibling(AssetDatabase.GetAssetPath(effects.takeDamageEffect), "Take Critical Damage.asset");
            ValidateDestination<TakeCriticalDamageEffect>(damagePath);
            string bloodPath = AssetDatabase.GetAssetPath(effects.bloodSplatterVFX);
            Require(bloodPath.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase), "O VFX original deve ser um prefab.");
            string criticalPath = Sibling(bloodPath, Path.GetFileNameWithoutExtension(bloodPath) + " Critical.prefab");
            ValidateDestination<GameObject>(criticalPath);
            var sourceParticles = effects.bloodSplatterVFX.GetComponentsInChildren<ParticleSystem>(true);
            Require(sourceParticles.Length > 0, "O VFX original não contém ParticleSystem.");
            var existingBlood = AssetDatabase.LoadAssetAtPath<GameObject>(criticalPath);
            if (existingBlood != null)
                ValidateParticles(effects.bloodSplatterVFX, existingBlood);

            var soundAsset = RequireAsset<GameObject>(SoundPrefab);
            var sound = RequireComponent<WorldSoundFXManager>(soundAsset);
            AudioClip stanceSound = sound.stanceBreakSFX != null ? sound.stanceBreakSFX : FindSound(
                "guard_break", "guardbreak", "break", "shield", "heavy impact", "impact");
            AudioClip criticalSound = sound.criticalStrikeSFX != null ? sound.criticalStrikeSFX : FindSound(
                "stab", "pierce", "flesh", "gore", "critical", "sword_hit", "hit");
            AudioClip parrySound = sound.parrySFX != null ? sound.parrySFX : FindSound(
                "parry", "deflect", "clang", "metal_hit", "sword_clash", "shield", "block", "metal");
            var parry = RequireAsset<Parry>(ParryPath);
            Require(AssetDatabase.IsValidFolder(OrcAttackFolder), "Pasta de ataques Orc ausente: " + OrcAttackFolder);
            var orcPaths = FindOrcPrefabs();

            ImportClip(stun, new[] { Event("PlayStanceBreakSoundFX", 0),
                Event("EnableIsRipostable", 0.15f / stun.motion.length) }, false, report);
            ImportClip(player, Array.Empty<AnimationEvent>(), false, report);
            ImportClip(victim, new[] { Event("ApplyCriticalDamage", 0.35f) }, false, report);
            ImportClip(rise, Array.Empty<AnimationEvent>(), true, report);

            foreach (var controller in new[] { enemy, humanoid, orc })
                EnsureBool(controller);
            // Recarrega os subassets após o reimport.
            AnimationClip stunClip = LoadMotion(StunPath, stun.clip.name);
            float speed = Mathf.Min(1f, stunClip.length / 2.8f);
            var broken = EnsureState(dead, "Stance_Break_01", stunClip, speed, new Vector3(600, 100));
            var riposted = EnsureState(dead, "Riposted_01", LoadMotion(VictimPath, victim.clip.name), 1, new Vector3(600, 180));
            var getUp = EnsureState(dead, "Get_Up_01", LoadMotion(RisePath, RiseName), 1, new Vector3(850, 180));
            SetTransition(broken, enemyReturn, null, 2.8f * speed / stunClip.length, 0, false);
            // PARRY REUTILIZA O STUN E OS EVENTOS DE RIPOSTE DA QUEBRA DE POSTURA.
            var stanceLocation = Find(enemy, "Stance_Break_01");
            var parried = EnsureState(stanceLocation, "Parried_01", stunClip, broken.speed, new Vector3(600, 380));
            var stanceReturn = ReturnTransition(broken);
            SetTransition(parried, stanceReturn, null, stanceReturn.exitTime, stanceReturn.duration, false);
            report.AppendLine($"Enemy: {Parent(stanceLocation.path)}.Parried_01; mesmo clipe, speed e retorno de Stance_Break_01.");
            SetTransition(riposted, null, getUp, 0.95f, 0.15f, true);
            SetTransition(getUp, enemyReturn, null, 0.95f, enemyReturn.duration, false);
            var riposte = EnsureState(attack, "Riposte_01", LoadMotion(attackPath, player.clip.name), 1, new Vector3(600, 300));
            SetTransition(riposte, attackReturn, null, 0.9f, attackReturn.duration, false);
            EditorUtility.SetDirty(enemy);
            EditorUtility.SetDirty(humanoid);
            report.AppendLine($"Enemy: {dead.path}; novos estados em {Parent(dead.path)}; retorno {enemyReturn.destinationState.name}; stance speed={speed:F4}, duração ~2,8 s.");
            report.AppendLine($"Humanoid: {attack.path}; riposte {Parent(attack.path)}.Riposte_01; retorno {DestinationName(attackReturn)}; camada {attack.layer}.");
            if (attack.layer != 0)
                report.AppendLine("ATENÇÃO: ataques fora da base. O runtime usa Play(nome, -1, 0); validar resolução do nome curto nessa camada. Se falhar, usar o caminho completo acima no runtime.");

            TakeCriticalDamageEffect criticalDamage = AssetDatabase.LoadAssetAtPath<TakeCriticalDamageEffect>(damagePath);
            if (criticalDamage == null)
            {
                criticalDamage = ScriptableObject.CreateInstance<TakeCriticalDamageEffect>();
                AssetDatabase.CreateAsset(criticalDamage, damagePath);
                Undo.RegisterCreatedObjectUndo(criticalDamage, UndoName);
                EditorUtility.CopySerializedManagedFieldsOnly(effects.takeDamageEffect, criticalDamage);
                EditorUtility.SetDirty(criticalDamage);
                report.AppendLine("Efeito criado e campos copiados: " + damagePath);
            }
            else report.AppendLine("Efeito reutilizado: " + damagePath);

            ConfigureBlood(effects.bloodSplatterVFX, bloodPath, criticalPath, report);
            EditPrefab(EffectsPrefab, root =>
            {
                var manager = RequireComponent<WorldCharacterEffectsManager>(root);
                return Assign(manager, "takeCriticalDamageEffect", criticalDamage) |
                    Assign(manager, "criticalBloodSplatterVFX", RequireAsset<GameObject>(criticalPath));
            });
            EditPrefab(SoundPrefab, root =>
            {
                var manager = RequireComponent<WorldSoundFXManager>(root);
                bool changed = false;
                if (manager.stanceBreakSFX == null) changed |= Assign(manager, "stanceBreakSFX", stanceSound);
                if (manager.criticalStrikeSFX == null) changed |= Assign(manager, "criticalStrikeSFX", criticalSound);
                if (manager.parrySFX == null) changed |= Assign(manager, "parrySFX", parrySound);
                return changed;
            });
            report.AppendLine("stanceBreakSFX: " + AssetDatabase.GetAssetPath(stanceSound));
            report.AppendLine("criticalStrikeSFX: " + AssetDatabase.GetAssetPath(criticalSound));
            report.AppendLine("parrySFX: " + AssetDatabase.GetAssetPath(parrySound));
            ConfigureParryWeapons(parry, report);
            ConfigureOrcParry(report);
            int changedOrcs = 0;
            foreach (string path in orcPaths)
            {
                EditPrefab(path, root =>
                {
                    bool changed = false;
                    foreach (var manager in OrcManagers(root, path))
                    {
                        var so = new SerializedObject(manager);
                        var flag = Property(so, "ignoreStanceBreak");
                        if (flag.boolValue) continue;
                        Undo.RecordObject(manager, UndoName);
                        flag.boolValue = true;
                        so.ApplyModifiedProperties();
                        EditorUtility.SetDirty(manager);
                        report.AppendLine($"Orc: {path} / {AnimationUtility.CalculateTransformPath(manager.transform, root.transform)}: ignoreStanceBreak false → true.");
                        changed = true;
                    }
                    if (changed) changedOrcs++;
                    return changed;
                });
            }
            report.AppendLine($"Prefabs Orc encontrados: {orcPaths.Count}; alterados: {changedOrcs}.");
            AssetDatabase.SaveAssets();
            report.AppendLine("Concluído. Reimportações e criação/cópia de arquivos não têm reversão completa pelo Undo; objetos editados foram registrados.");
            Debug.Log(report.ToString());
        }
        catch (Exception exception)
        {
            Debug.LogError(report + "\nABORTADO: " + exception.Message + "\n" + exception.StackTrace);
        }
        finally { Undo.CollapseUndoOperations(group); }
    }

    static void ConfigureParryWeapons(Parry parry, StringBuilder report)
    {
        var so = new SerializedObject(parry);
        var cost = Property(so, "staminaCost");
        if (cost.intValue == 0)
        {
            Undo.RecordObject(parry, UndoName);
            cost.intValue = 15;
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(parry);
        }
        report.AppendLine($"Parry: {ParryPath}; staminaCost={parry.staminaCost}.");

        // PRESERVA AS HABILIDADES JA ATRIBUIDAS AOS ESCUDOS.
        foreach (string path in AssetDatabase.FindAssets("t:WeaponItem", new[] { "Assets" })
            .Select(AssetDatabase.GUIDToAssetPath).Distinct().OrderBy(p => p, StringComparer.Ordinal))
        {
            var weapon = AssetDatabase.LoadAssetAtPath<WeaponItem>(path);
            if (weapon == null || weapon.weaponClass != WeaponClass.MediumShield)
                continue;

            if (weapon.BrassSoulsAction == null)
            {
                Assign(weapon, "BrassSoulsAction", parry);
                report.AppendLine("Escudo: Parry atribuido em " + path);
            }
            else report.AppendLine($"Escudo: {path}; habilidade preservada: {AssetDatabase.GetAssetPath(weapon.BrassSoulsAction)}.");
        }
    }

    static void ConfigureOrcParry(StringBuilder report)
    {
        // BUSCA RECURSIVA RESTRITA A ORC; NAO GRAVA OS ATAQUES DE ENEMY.
        foreach (string path in AssetDatabase.FindAssets("t:AICharacterAttackAction", new[] { OrcAttackFolder })
            .Select(AssetDatabase.GUIDToAssetPath).Distinct().OrderBy(p => p, StringComparer.Ordinal))
        {
            var attack = RequireAsset<AICharacterAttackAction>(path);
            var so = new SerializedObject(attack);
            var flag = Property(so, "isParryable");
            if (flag.boolValue)
            {
                Undo.RecordObject(attack, UndoName);
                flag.boolValue = false;
                so.ApplyModifiedProperties();
                EditorUtility.SetDirty(attack);
                report.AppendLine("Orc: isParryable true -> false: " + path);
            }
            else report.AppendLine("Orc: isParryable=false preservado: " + path);
        }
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

    static T RequireComponent<T>(GameObject root) where T : Component
    {
        var components = root.GetComponentsInChildren<T>(true);
        Require(components.Length == 1, $"Esperado um {typeof(T).Name} em {root.name}; encontrados {components.Length}.");
        return components[0];
    }

    static void ValidateDestination<T>(string path) where T : Object
    {
        if (AssetDatabase.LoadMainAssetAtPath(path) != null || File.Exists(path)) RequireAsset<T>(path);
    }

    static string Sibling(string path, string name)
    {
        Require(!string.IsNullOrEmpty(path) && path.StartsWith("Assets/", StringComparison.Ordinal), "Asset original fora de Assets: " + path);
        return Path.GetDirectoryName(path).Replace('\\', '/') + "/" + name;
    }

    static SerializedProperty Property(SerializedObject so, string name)
    {
        var property = so.FindProperty(name);
        Require(property != null, $"Campo obrigatório {name} ausente em {so.targetObject.name}.");
        return property;
    }

    static bool Assign(Object target, string name, Object value)
    {
        var so = new SerializedObject(target);
        var property = Property(so, name);
        if (property.objectReferenceValue == value) return false;
        Undo.RecordObject(target, UndoName);
        property.objectReferenceValue = value;
        so.ApplyModifiedProperties();
        EditorUtility.SetDirty(target);
        return true;
    }

    static void EditPrefab(string path, Func<GameObject, bool> edit)
    {
        var asset = RequireAsset<GameObject>(path);
        Undo.RegisterFullObjectHierarchyUndo(asset, UndoName);
        var root = PrefabUtility.LoadPrefabContents(path);
        try
        {
            if (!edit(root)) return;
            EditorUtility.SetDirty(root);
            PrefabUtility.SaveAsPrefabAsset(root, path, out bool success);
            Require(success, "Falha ao salvar prefab: " + path);
            EditorUtility.SetDirty(asset);
        }
        finally { PrefabUtility.UnloadPrefabContents(root); }
    }

    static ClipSetup ReadClip(string path, string name, string take)
    {
        var importer = AssetImporter.GetAtPath(path) as ModelImporter;
        Require(importer != null, "ModelImporter ausente: " + path);
        Require(importer.animationType == ModelImporterAnimationType.Human, "FBX não humanoide: " + path);
        var clips = importer.clipAnimations;
        if (clips.Length == 0) clips = importer.defaultClipAnimations;
        var matches = clips.Where(c => c.name == name && c.takeName == take).ToArray();
        Require(matches.Length == 1, $"Clipe/take obrigatório ausente ou ambíguo: {path}: {name} / {take}.");
        var motion = LoadMotion(path, name);
        Require(motion.length > 0 && matches[0].lastFrame > matches[0].firstFrame, "Clipe sem duração: " + path);
        return new ClipSetup { path = path, importer = importer, clips = clips, clip = matches[0], motion = motion };
    }

    static AnimationClip LoadMotion(string path, string name)
    {
        var clips = AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c => c.name == name).ToArray();
        Require(clips.Length == 1, $"AnimationClip ausente ou ambíguo: {path} / {name}.");
        return clips[0];
    }

    static AnimationEvent Event(string function, float normalizedTime)
    {
        return new AnimationEvent { functionName = function, time = Mathf.Clamp01(normalizedTime) };
    }

    static void ImportClip(ClipSetup setup, AnimationEvent[] events, bool addRise, StringBuilder report)
    {
        Undo.RegisterCompleteObjectUndo(setup.importer, UndoName);
        if (!addRise) setup.clip.loopTime = false;
        if (events.Length > 0)
        {
            var names = new HashSet<string>(events.Select(e => e.functionName));
            setup.clip.events = (setup.clip.events ?? Array.Empty<AnimationEvent>())
                .Where(e => !names.Contains(e.functionName)).Concat(events).OrderBy(e => e.time).ToArray();
        }
        var clips = setup.clips.ToList();
        if (addRise)
        {
            var matches = clips.Where(c => c.name == RiseName).ToArray();
            Require(matches.Length <= 1, "Mais de um clipe " + RiseName);
            ModelImporterClipAnimation trimmed;
            if (matches.Length == 0)
            {
                trimmed = new ModelImporterClipAnimation();
                // Copia também máscaras e ajustes de root motion do original.
                foreach (var property in typeof(ModelImporterClipAnimation).GetProperties(BindingFlags.Instance | BindingFlags.Public))
                    if (property.CanRead && property.GetSetMethod() != null && property.GetIndexParameters().Length == 0)
                        property.SetValue(trimmed, property.GetValue(setup.clip));
                foreach (var field in typeof(ModelImporterClipAnimation).GetFields(BindingFlags.Instance | BindingFlags.Public))
                    if (!field.IsInitOnly) field.SetValue(trimmed, field.GetValue(setup.clip));
                trimmed.name = RiseName;
                clips.Add(trimmed);
            }
            else trimmed = matches[0];
            trimmed.takeName = setup.clip.takeName;
            trimmed.firstFrame = (setup.clip.firstFrame + setup.clip.lastFrame) * 0.5f;
            trimmed.lastFrame = setup.clip.lastFrame;
            trimmed.loopTime = false;
            // Eventos do original não pertencem ao novo trecho.
            trimmed.events = Array.Empty<AnimationEvent>();
            report.AppendLine($"{RiseName}: take {trimmed.takeName}, frames {trimmed.firstFrame}–{trimmed.lastFrame}; original preservado.");
        }
        setup.importer.clipAnimations = clips.ToArray();
        EditorUtility.SetDirty(setup.importer);
        setup.importer.SaveAndReimport();
        report.AppendLine($"FBX: {setup.path}; clipe {setup.clip.name}; take {setup.clip.takeName}.");
    }

    static Location Find(AnimatorController controller, string name)
    {
        var hits = new List<Location>();
        for (int i = 0; i < controller.layers.Length; i++)
            FindRecursive(controller.layers[i].stateMachine, controller.layers[i].name, i, name, hits);
        Require(hits.Count == 1, $"Estado {name} ausente ou ambíguo em {controller.name}.");
        return hits[0];
    }

    static void FindRecursive(AnimatorStateMachine machine, string path, int layer, string name, List<Location> hits)
    {
        foreach (var child in machine.states)
            if (child.state.name == name)
                hits.Add(new Location { state = child.state, machine = machine, layer = layer, path = path + "." + name });
        foreach (var child in machine.stateMachines)
            FindRecursive(child.stateMachine, path + "." + child.stateMachine.name, layer, name, hits);
    }

    static string Parent(string path) { return path.Substring(0, path.LastIndexOf('.')); }

    static string DestinationName(AnimatorStateTransition transition)
    {
        return transition.isExit ? "Exit" : transition.destinationState != null
            ? transition.destinationState.name : transition.destinationStateMachine.name;
    }

    static AnimatorStateTransition ReturnTransition(AnimatorState state)
    {
        var transitions = state.transitions.Where(t => !t.mute && t.conditions.Length == 0 &&
            (t.isExit || t.destinationState != null || t.destinationStateMachine != null)).ToArray();
        Require(transitions.Length == 1, "Retorno incondicional ausente ou ambíguo: " + state.name);
        return transitions[0];
    }

    static void ValidateBool(AnimatorController controller)
    {
        var parameters = controller.parameters.Where(p => p.name == "isDead").ToArray();
        Require(parameters.Length <= 1 && parameters.All(p => p.type == AnimatorControllerParameterType.Bool),
            "Parâmetro isDead duplicado ou de tipo incompatível: " + controller.name);
    }

    static void EnsureBool(AnimatorController controller)
    {
        if (controller.parameters.Any(p => p.name == "isDead")) return;
        Undo.RecordObject(controller, UndoName);
        controller.AddParameter("isDead", AnimatorControllerParameterType.Bool);
        EditorUtility.SetDirty(controller);
    }

    static AnimatorState EnsureState(Location neighbor, string name, AnimationClip clip, float speed, Vector3 position)
    {
        var matches = neighbor.machine.states.Where(s => s.state.name == name).ToArray();
        Require(matches.Length <= 1, "Estado duplicado: " + name);
        Undo.RegisterCompleteObjectUndo(neighbor.machine, UndoName);
        var state = matches.Length == 1 ? matches[0].state : neighbor.machine.AddState(name, position);
        if (matches.Length == 0) Undo.RegisterCreatedObjectUndo(state, UndoName);
        Undo.RecordObject(state, UndoName);
        state.motion = clip;
        state.speed = speed;
        state.speedParameterActive = false;
        state.timeParameterActive = false;
        state.writeDefaultValues = neighbor.state.writeDefaultValues;
        EditorUtility.SetDirty(state);
        EditorUtility.SetDirty(neighbor.machine);
        return state;
    }

    static void SetTransition(AnimatorState source, AnimatorStateTransition template, AnimatorState destination,
        float exitTime, float duration, bool aliveOnly)
    {
        // Estes estados pertencem ao setup e têm uma única saída.
        Undo.RegisterCompleteObjectUndo(source, UndoName);
        var transitions = source.transitions;
        var transition = transitions.Length > 0 ? transitions[0] : source.AddTransition(source);
        if (transitions.Length == 0) Undo.RegisterCreatedObjectUndo(transition, UndoName);
        foreach (var extra in transitions.Skip(1)) source.RemoveTransition(extra);
        Undo.RecordObject(transition, UndoName);
        transition.destinationState = null;
        transition.destinationStateMachine = null;
        transition.isExit = false;
        if (destination != null) transition.destinationState = destination;
        else if (template.isExit) transition.isExit = true;
        else if (template.destinationState != null) transition.destinationState = template.destinationState;
        else transition.destinationStateMachine = template.destinationStateMachine;
        transition.hasExitTime = true;
        transition.exitTime = exitTime;
        transition.duration = duration;
        transition.hasFixedDuration = destination != null || duration == 0 || template.hasFixedDuration;
        transition.offset = destination != null ? 0 : template.offset;
        transition.mute = false;
        transition.solo = false;
        transition.canTransitionToSelf = false;
        transition.interruptionSource = TransitionInterruptionSource.None;
        transition.conditions = Array.Empty<AnimatorCondition>();
        if (aliveOnly) transition.AddCondition(AnimatorConditionMode.IfNot, 0, "isDead");
        EditorUtility.SetDirty(transition);
        EditorUtility.SetDirty(source);
    }

    static void ValidateParticles(GameObject original, GameObject copy)
    {
        var a = original.GetComponentsInChildren<ParticleSystem>(true);
        var b = copy.GetComponentsInChildren<ParticleSystem>(true);
        Require(a.Length == b.Length, "Hierarquia do VFX Critical difere do original.");
        for (int i = 0; i < a.Length; i++)
            Require(AnimationUtility.CalculateTransformPath(a[i].transform, original.transform) ==
                AnimationUtility.CalculateTransformPath(b[i].transform, copy.transform), "ParticleSystem divergente no VFX Critical.");
    }

    static ParticleSystem.MinMaxCurve Scale(ParticleSystem.MinMaxCurve curve)
    {
        switch (curve.mode)
        {
            case ParticleSystemCurveMode.Constant: curve.constant *= 2.5f; break;
            case ParticleSystemCurveMode.TwoConstants:
                curve.constantMin *= 2.5f;
                curve.constantMax *= 2.5f;
                break;
            default: curve.curveMultiplier *= 2.5f; break;
        }
        return curve;
    }

    static void ConfigureBlood(GameObject original, string originalPath, string criticalPath, StringBuilder report)
    {
        if (AssetDatabase.LoadAssetAtPath<GameObject>(criticalPath) == null)
            Require(AssetDatabase.CopyAsset(originalPath, criticalPath), "Falha ao copiar VFX: " + criticalPath);
        EditPrefab(criticalPath, root =>
        {
            ValidateParticles(original, root);
            var source = original.GetComponentsInChildren<ParticleSystem>(true);
            var target = root.GetComponentsInChildren<ParticleSystem>(true);
            for (int i = 0; i < target.Length; i++)
            {
                Undo.RecordObject(target[i], UndoName);
                var main = target[i].main;
                main.startSpeed = Scale(source[i].main.startSpeed);
                var emission = target[i].emission;
                var sourceEmission = source[i].emission;
                emission.rateOverTime = Scale(sourceEmission.rateOverTime);
                var bursts = new ParticleSystem.Burst[sourceEmission.burstCount];
                sourceEmission.GetBursts(bursts);
                for (int j = 0; j < bursts.Length; j++)
                {
                    var burst = bursts[j];
                    burst.count = Scale(burst.count);
                    bursts[j] = burst;
                }
                emission.SetBursts(bursts);
                EditorUtility.SetDirty(target[i]);
            }
            return true;
        });
        report.AppendLine("VFX: " + criticalPath + "; velocidade, emissão e bursts = original × 2,5 (sem acumular).");
    }

    static AudioClip FindSound(params string[] preferences)
    {
        string[] paths = AssetDatabase.FindAssets("t:AudioClip", new[] { "Assets" })
            .Select(AssetDatabase.GUIDToAssetPath).Distinct().OrderBy(p => p, StringComparer.Ordinal).ToArray();
        foreach (string preference in preferences)
            foreach (string path in paths)
            {
                string folder = Path.GetDirectoryName(path);
                if (folder.IndexOf("Music", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    folder.IndexOf("Musica", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    folder.IndexOf("Música", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                foreach (var clip in AssetDatabase.LoadAllAssetsAtPath(path).OfType<AudioClip>().OrderBy(c => c.name, StringComparer.Ordinal))
                    if (clip.name.IndexOf(preference, StringComparison.OrdinalIgnoreCase) >= 0) return clip;
            }
        throw new InvalidOperationException("Nenhum áudio existente corresponde a: " + string.Join(", ", preferences));
    }

    static IEnumerable<AICharacterCombatManager> OrcManagers(GameObject root, string path)
    {
        bool orcName = Path.GetFileNameWithoutExtension(path).IndexOf("Orc", StringComparison.OrdinalIgnoreCase) >= 0;
        return root.GetComponentsInChildren<AICharacterCombatManager>(true)
            .Where(manager => manager is AIOrcCombatManager || orcName);
    }

    static List<string> FindOrcPrefabs()
    {
        var paths = new List<string>();
        foreach (string path in AssetDatabase.FindAssets("t:Prefab", new[] { "Assets" })
            .Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p, StringComparer.Ordinal))
        {
            var root = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (root == null) continue;
            var managers = OrcManagers(root, path).ToArray();
            foreach (var manager in managers) Property(new SerializedObject(manager), "ignoreStanceBreak");
            if (managers.Length > 0) paths.Add(path);
        }
        Require(paths.Count > 0, "Nenhum prefab de personagem Orc encontrado.");
        return paths;
    }
}
#endif
