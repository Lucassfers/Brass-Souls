#if UNITY_EDITOR
using System.Linq;
using UnityEditor;
using UnityEngine;

// Aplica sozinho o setup de Parry/Riposte quando o editor carrega (sem precisar clicar nos menus).
// Uma tentativa por sessão do editor (SessionState). Se já está tudo aplicado, não faz nada e não loga.
// Ordem: StanceRiposteSetup.Configure() só se os estados base do Henrique não existirem; depois
// ParryRiposteAnimationSetup.Run(). Os menus continuam disponíveis para reaplicar à mão.
[InitializeOnLoad]
static class ParryRiposteAutoApply
{
    const string TriedKey = "BrassSouls.ParryRiposteAutoApply.Tried";

    static ParryRiposteAutoApply()
    {
        if (SessionState.GetBool(TriedKey, false))
            return;
        EditorApplication.update += Tick;
    }

    static void Tick()
    {
        // Espera o editor ficar ocioso (fora do Play, sem compilar/importar).
        if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || EditorApplication.isUpdating)
            return;
        // Os FBX novos ainda não foram importados: tenta de novo no próximo reload.
        if (!ParryRiposteAnimationSetup.ClipsImported())
        {
            EditorApplication.update -= Tick;
            return;
        }

        EditorApplication.update -= Tick;
        SessionState.SetBool(TriedKey, true);

        var missing = ParryRiposteAnimationSetup.Missing();
        if (missing.Count == 0)
            return;

        bool ranBase = false;
        if (!ParryRiposteAnimationSetup.BaseStatesExist())
        {
            StanceRiposteSetup.Configure();
            ranBase = true;
            if (!ParryRiposteAnimationSetup.BaseStatesExist())
            {
                Debug.LogError("[Parry/Riposte automático] Configurar Stance e Riposte não criou os estados base; veja o relatório acima.");
                return;
            }
        }

        bool ok = ParryRiposteAnimationSetup.Run();
        AssetDatabase.SaveAssets();
        var still = ParryRiposteAnimationSetup.Missing();
        string text = "[Parry/Riposte automático] faltava: " + string.Join(", ", missing) +
            (ranBase ? " | rodou Configurar Stance e Riposte" : "") +
            " | rodou Aplicar Animações Parry e Riposte: " + (ok && still.Count == 0 ? "OK" : "FALHOU, ainda falta: " + string.Join(", ", still));
        if (ok && still.Count == 0) Debug.Log(text);
        else Debug.LogError(text);
    }
}
#endif
