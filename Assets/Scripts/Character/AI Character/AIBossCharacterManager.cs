using UnityEngine;
using Unity.Netcode;
using System.Collections;
using System.Collections.Generic;


public class AIBossCharacterManager : AICharacterManager
{
    public int bossID = 0;

    [Header("Music")]
    [SerializeField] AudioClip bossIntroClip;
    [SerializeField] AudioClip bossBattleLoopClip;

    [Header("Status")]
    public NetworkVariable<bool> bossFightIsActive = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> hasBeenAwakened = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> hasBeenDefeated = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    [SerializeField] List<FogWallInteractable> fogWalls;
    [SerializeField] string sleepAnimation;
    [SerializeField] string awakenAnimation;

    [Header("Phase Shift")]
    public float minimumHealthPercentageToShift = 50;
    [SerializeField] string phaseShiftAnimation = "Phase_Change_01";
    [SerializeField] CombatStanceState phase02CombatStanceState;
    [SerializeField] bool hasPhaseShifted = false;

    [Header("States")]
    [SerializeField] BossSleepState sleepState;

    [Header("Quebráveis pisados")]
    [Tooltip("Folga além do raio do CharacterController para quebrar velas, caixas e barris por onde o boss passa.")]
    [SerializeField] float breakableTrampleMargin = 0.4f;
    [SerializeField] float breakableTrampleInterval = 0.1f;
    private static readonly Collider[] breakableTrampleResults = new Collider[32];
    private float nextBreakableTrampleTime;

    protected override void Awake()
    {
        base.Awake();
    }

    protected override void Update()
    {
        base.Update();

        HandleTrampleBreakables();
    }

    // SÓ O SERVIDOR DECIDE; DORMINDO NÃO QUEBRA (O BOSS PODE COMEÇAR AO LADO DAS VELAS)
    private void HandleTrampleBreakables()
    {
        if (!IsServer || !IsSpawned || isDead.Value || !hasBeenAwakened.Value)
            return;

        if (Time.time < nextBreakableTrampleTime)
            return;

        nextBreakableTrampleTime = Time.time + breakableTrampleInterval;

        CharacterController cc = characterController;
        Vector3 centro;
        float raio;
        float meiaAltura;

        if (cc != null)
        {
            centro = transform.TransformPoint(cc.center);
            raio = cc.radius * transform.lossyScale.x;
            meiaAltura = Mathf.Max(0f, cc.height * transform.lossyScale.y * 0.5f - raio);
        }
        else
        {
            centro = transform.position + Vector3.up;
            raio = 0.8f;
            meiaAltura = 0.2f;
        }

        Vector3 pontaDeCima = centro + Vector3.up * meiaAltura;
        Vector3 pontaDeBaixo = centro - Vector3.up * meiaAltura;

        int quantidade = Physics.OverlapCapsuleNonAlloc(pontaDeBaixo, pontaDeCima, raio + breakableTrampleMargin,
            breakableTrampleResults, ~0, QueryTriggerInteraction.Ignore);

        for (int i = 0; i < quantidade; i++)
        {
            if (BreakableObject.TryGetFromCollider(breakableTrampleResults[i], out BreakableObject breakable))
                aiCharacterNetworkManager.ServerBreakBreakable(breakable, transform.position);
        }
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        bossFightIsActive.OnValueChanged += OnBossFightIsActiveChanged;
        OnBossFightIsActiveChanged(false, bossFightIsActive.Value);

        if (IsOwner)
        {
            sleepState = Instantiate(sleepState);
            currentState = sleepState;
        }

        if (IsServer)
        {
            if (!WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.ContainsKey(bossID))
            {
                WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Add(bossID, false);
                WorldSaveGameManager.instance.currentCharacterData.bossesDefeated.Add(bossID, false);
            }
            else
            {
                hasBeenDefeated.Value = WorldSaveGameManager.instance.currentCharacterData.bossesDefeated[bossID];
                hasBeenAwakened.Value = WorldSaveGameManager.instance.currentCharacterData.bossesAwakened[bossID];
            }

            // fogWalls = new List<FogWallInteractable>();

            // foreach(var fogWall in WorldObjectManager.instance.fogWalls)
            // {
            //     if (fogWall.fogWallID == bossID)
            //         fogWalls.Add(fogWall);
            // }

            StartCoroutine(GetFogWallsFromWorldObjectManager());

            if (hasBeenAwakened.Value)
            {
                for (int i = 0; i < fogWalls.Count; i++)
                {
                    fogWalls[i].isActive.Value = true;
                }
            }

            if (hasBeenDefeated.Value)
            {
                for (int i = 0; i < fogWalls.Count; i++)
                {
                    fogWalls[i].isActive.Value = false;
                }

                aiCharacterNetworkManager.isActive.Value = false;
            }
        }

        if (!hasBeenAwakened.Value)
        {
            animator.Play(sleepAnimation);
        }
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        bossFightIsActive.OnValueChanged -= OnBossFightIsActiveChanged;

        // O jogador morreu no meio da luta e o reset despawnou o boss: a barra e a música iam ficar órfãs.
        if (bossHealthBarInstance != null) Destroy(bossHealthBarInstance);
        if (bossFightIsActive.Value && WorldSoundFXManager.instance != null && WorldSoundFXManager.instance.isActiveAndEnabled)
            WorldSoundFXManager.instance.StopBossMusic();
    }

    GameObject bossHealthBarInstance;

    private IEnumerator GetFogWallsFromWorldObjectManager()
    {
        while (WorldObjectManager.instance.fogWalls.Count == 0)
            yield return null;

        fogWalls = new List<FogWallInteractable>();

        foreach (var fogWall in WorldObjectManager.instance.fogWalls)
        {
            if (fogWall.fogWallID == bossID)
                fogWalls.Add(fogWall);
        }
    }

    public override IEnumerator ProcessDeathEvent(bool manuallySelectDeathAnimation = false)
    {
        if (isDead.Value)
            yield break;

        PlayerUIManager.instance.playerUIPopUpManager.SendBossDefeatedPopUp("GRANDE INIMIGO DERROTADO");

        if (IsOwner)
        {
            characterNetworkManager.currentHealth.Value = 0;
            isDead.Value = true;
            bossFightIsActive.Value = false;

            foreach (var fogWall in fogWalls)
            {
                fogWall.isActive.Value = false;
            }

            if (!manuallySelectDeathAnimation)
            {
                characterAnimatorManager.PlayTargetActionAnimation("Dead_01", true);
            }

            hasBeenDefeated.Value = true;

            if (!WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.ContainsKey(bossID))
                {
                    WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Add(bossID, true);
                    WorldSaveGameManager.instance.currentCharacterData.bossesDefeated.Add(bossID, true);
                }
                else
                {
                    WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Remove(bossID);
                    WorldSaveGameManager.instance.currentCharacterData.bossesDefeated.Remove(bossID);
                    WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Add(bossID, true);
                    WorldSaveGameManager.instance.currentCharacterData.bossesDefeated.Add(bossID, true);
                }

                WorldSaveGameManager.instance.SaveGame();
        }


        yield return new WaitForSeconds(5);

        // DESATIVA O CHARACTER
    }

    public void WakeBoss(CharacterManager target = null)
    {
        if (IsOwner)
        {
            if (!hasBeenAwakened.Value)
            {
                characterAnimatorManager.PlayTargetActionAnimation(awakenAnimation, true);
            }

            bossFightIsActive.Value = true;
            hasBeenAwakened.Value = true;
            currentState = idle;

            // O gatilho fica longe do boss (fora do detectionRadius); quem entrou na arena vira o alvo.
            if (target != null && !target.isDead.Value)
                characterCombatManager.SetTarget(target);

            if (!WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.ContainsKey(bossID))
            {
                WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Add(bossID, true);
            }
            else
            {
                WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Remove(bossID);
                WorldSaveGameManager.instance.currentCharacterData.bossesAwakened.Add(bossID, true);
            }

            for (int i = 0; i < fogWalls.Count; i++)
            {
                fogWalls[i].isActive.Value = true;
            }
        }
    }

    private void OnBossFightIsActiveChanged(bool oldStatus, bool newStatus)
    {
        if (bossFightIsActive.Value)
        {
            WorldSoundFXManager.instance.PlayBossTrack(bossIntroClip, bossBattleLoopClip);

            if (bossHealthBarInstance != null) Destroy(bossHealthBarInstance);
            GameObject bossHealthBar = Instantiate(PlayerUIManager.instance.playerUIHudManager.bossHealthBarObject, PlayerUIManager.instance.playerUIHudManager.bossHealthBarParent);
            bossHealthBarInstance = bossHealthBar;

            UI_Boss_HP_Bar bossHPBar = bossHealthBar.GetComponentInChildren<UI_Boss_HP_Bar>();
            bossHPBar.EnableBossHPBar(this);
        }
        else
        {
            WorldSoundFXManager.instance.StopBossMusic();
        }
    }

    public void PhaseShift()
    {
        // A troca de fase acontece uma vez; sem isso, todo golpe abaixo do limite reiniciava a fase 2.
        if (hasPhaseShifted)
            return;

        hasPhaseShifted = true;
        combatStance = Instantiate(phase02CombatStanceState);
        currentState = combatStance;
        StartCoroutine(PlayPhaseShiftAnimationAfterHit());
    }

    private IEnumerator PlayPhaseShiftAnimationAfterHit()
    {
        // O CheckHP roda dentro do TakeDamageEffect, que toca a animação de dano logo depois no mesmo frame.
        // Esperar um frame garante que a animação de troca de fase substitua a de dano, e não o contrário.
        yield return null;

        if (isDead.Value)
            yield break;

        characterAnimatorManager.PlayTargetActionAnimation(phaseShiftAnimation, true);
    }
}
