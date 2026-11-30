using System.Collections;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

// Saídas do mundo usadas pelos créditos e pelo menu do Esc.
public static class FluxoDoJogo
{
    public static void Salvar()
    {
        if (WorldSaveGameManager.instance && WorldSaveGameManager.instance.player)
            WorldSaveGameManager.instance.SaveGame();
    }

    // Salva, encerra a sessão de rede (libera a porta para a tela inicial abrir o host de novo) e carrega o menu.
    public static IEnumerator VoltarAoMenu()
    {
        Salvar();

        NetworkManager rede = NetworkManager.Singleton;
        if (rede && rede.IsListening)
        {
            rede.Shutdown();
            while (rede.ShutdownInProgress) yield return null;
        }

        AsyncOperation carregar = SceneManager.LoadSceneAsync(0);
        while (!carregar.isDone) yield return null;
    }

    public static void SairDoJogo()
    {
        Salvar();
#if UNITY_EDITOR
        UnityEditor.EditorApplication.isPlaying = false;
#else
        Application.Quit();
#endif
    }
}
