using System.Collections;
using UnityEngine;

public class StoryDirector : MonoBehaviour
{
    [SerializeField] int bossID = 0;
    [SerializeField, TextArea(2, 4)] string[] openingLines;
    [SerializeField] StoryLine[] afterOpening;
    [SerializeField, TextArea(2, 4)] string[] endingLines;
    [SerializeField] string endingFooter = "Fim da demonstração — obrigado por jogar";
    [SerializeField] float endingDelay = 7f;
    [SerializeField] float releaseToCardDelay = 4f;
    [SerializeField] GameObject[] enableOnRelease;
    [SerializeField] GameObject[] disableOnRelease;

    AIBossCharacterManager boss;
    bool endingStarted;

    void Start()
    {
        CharacterSaveData data = WorldSaveGameManager.instance ? WorldSaveGameManager.instance.currentCharacterData : null;
        bool defeatedAtStart = false;
        bool awakenedAtStart = false;
        if (data != null)
        {
            if (data.bossesDefeated != null) data.bossesDefeated.TryGetValue(bossID, out defeatedAtStart);
            if (data.bossesAwakened != null) data.bossesAwakened.TryGetValue(bossID, out awakenedAtStart);
        }
        if (defeatedAtStart)
        {
            SetObjects(disableOnRelease, false);
            return;
        }
        StartCoroutine(FindBoss());
        if (!awakenedAtStart) StartCoroutine(Opening());
    }

    IEnumerator Opening()
    {
        while (!StoryUI.instance) yield return null;
        StoryUI ui = StoryUI.instance;
        yield return ui.PlayCard(openingLines, null, true);
        if (!endingStarted)
        {
            bool fechou = false;
            ComoJogar.Abrir(() => fechou = true);
            while (!fechou) yield return null;
        }
        // a música da abertura (vinda da cinemática) se despede; fica só o ambiente da vila
        AudioDoJogo.PararMusica(8f);
        if (ui && !endingStarted) ui.PlaySubtitles(afterOpening);
    }

    IEnumerator FindBoss()
    {
        while (!boss)
        {
            foreach (AIBossCharacterManager candidate in FindObjectsByType<AIBossCharacterManager>(FindObjectsSortMode.None))
            {
                if (candidate.bossID != bossID || !candidate.IsSpawned) continue;
                boss = candidate;
                boss.hasBeenDefeated.OnValueChanged += OnBossDefeated;
                // A derrota pode ter chegado antes da busca local encontrar o boss.
                if (boss.hasBeenDefeated.Value) OnBossDefeated(false, true);
                yield break;
            }
            yield return new WaitForSecondsRealtime(.5f);
        }
    }

    void OnBossDefeated(bool previous, bool current)
    {
        if (!current || endingStarted) return;
        endingStarted = true;
        StartCoroutine(Ending());
    }

    IEnumerator Ending()
    {
        yield return new WaitForSecondsRealtime(Mathf.Max(0, endingDelay));
        SetObjects(enableOnRelease, true);
        SetObjects(disableOnRelease, false);
        yield return new WaitForSecondsRealtime(Mathf.Max(0, releaseToCardDelay));
        while (!StoryUI.instance) yield return null;
        StoryUI.instance.PlayCard(endingLines, endingFooter);
        // Os créditos entram pretos por baixo do cartão e começam quando ele termina; no fim voltam ao menu.
        TelaDeCreditos.Tocar();
    }

    void SetObjects(GameObject[] objects, bool active)
    {
        if (objects == null) return;
        foreach (GameObject target in objects)
            if (target) target.SetActive(active);
    }

    void OnDestroy()
    {
        if (boss) boss.hasBeenDefeated.OnValueChanged -= OnBossDefeated;
    }
}
