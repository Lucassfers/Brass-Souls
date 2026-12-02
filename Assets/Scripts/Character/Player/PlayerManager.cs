using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using Unity.Netcode;
using System.Collections;


public class PlayerManager : CharacterManager // HERDA DE CHARACTER MANAGER
{
    [HideInInspector] public PlayerAnimatorManager playerAnimatorManager;
    [HideInInspector] public PlayerLocomotionManager playerLocomotionManager;
    [HideInInspector] public PlayerNetworkManager playerNetworkManager;
    [HideInInspector] public PlayerStatsManager playerStatsManager;
    [HideInInspector] public PlayerInventoryManager playerInventoryManager;
    [HideInInspector] public PlayerEquipmentManager playerEquipmentManager;
    [HideInInspector] public PlayerCombatManager playerCombatManager;
    [HideInInspector] public PlayerInteractionManager playerInteractionManager;

    // ONDE O JOGADOR ENTROU NO MUNDO NESTA SESSÃO; RENASCE AQUI SE AINDA NÃO USOU NENHUMA CALDEIRA
    Vector3 posicaoInicial;

    protected override void Awake()
    {
        base.Awake();

        // FAZER MAIS COISAS APENAS PARA O PLAYER AQUI

        playerLocomotionManager = GetComponent<PlayerLocomotionManager>();
        playerAnimatorManager = GetComponent<PlayerAnimatorManager>();
        playerNetworkManager = GetComponent<PlayerNetworkManager>();
        playerStatsManager = GetComponent<PlayerStatsManager>();
        playerInventoryManager = GetComponent<PlayerInventoryManager>();
        playerEquipmentManager = GetComponent<PlayerEquipmentManager>();
        playerCombatManager = GetComponent<PlayerCombatManager>();
        playerInteractionManager = GetComponent<PlayerInteractionManager>();
    }

    protected override void Update()
    {
        base.Update();

        // TROCAR O runtimeAnimatorController (ARMA/ATAQUE) ZERA OS PARÂMETROS: REAPLICA TODO FRAME, EM TODOS OS CLIENTES
        WeaponItem leftWeapon = playerInventoryManager.currentLeftHandWeapon;
        animator.SetBool("hasShield", leftWeapon != null && leftWeapon.weaponClass == WeaponClass.MediumShield);
        animator.SetBool("isBlocking", playerNetworkManager.isBlocking.Value);

        if (!IsOwner) return;

        // PEGA TODO O MOVIMENTO DO PLAYER AQUI
        playerLocomotionManager.HandleAllMovement();

        // REGENERA A STAMINA DO PLAYER AQUI
        playerStatsManager.RegenerateStamina();

    }

    protected override void LateUpdate()
    {
        if (!IsOwner) return;

        base.LateUpdate();

        PlayerCamera.instance.HandleAllCameraActions();
    }

    protected override void OnEnable()
    {
        base.OnEnable();
    }

    protected override void OnDisable()
    {
        base.OnDisable();
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();
        NetworkManager.Singleton.OnClientConnectedCallback += OnClientConnectedCallback;

        // SE ESSE É O PLAYER OBJECT CONTROLADO POR ESSE CLIENT
        if (IsOwner)
        {
            posicaoInicial = transform.position; // o load do save abaixo sobrescreve, se houver
            PlayerCamera.instance.player = this;
            PlayerInputManager.instance.player = this;
            WorldSaveGameManager.instance.player = this;

            // UPDATE THE TOTAL AMOUNT OF HEALTH OR STAMINA WHEN THE STAT LINKED TO EITHER CHANGES
            playerNetworkManager.vitality.OnValueChanged += playerNetworkManager.SetNewMaxHealthValue;
            playerNetworkManager.endurance.OnValueChanged += playerNetworkManager.SetNewMaxStaminaValue;

            // ATUALIZA A BARRA DE ESTATÍSTICAS DA UI QUANDO UMA ESTATÍSTICA MUDA (SAÚDE OU STAMINA)
            playerNetworkManager.currentHealth.OnValueChanged += PlayerUIManager.instance.playerUIHudManager.SetNewHealthValue;
            playerNetworkManager.currentStamina.OnValueChanged += PlayerUIManager.instance.playerUIHudManager.SetNewStaminaValue;
            playerNetworkManager.currentStamina.OnValueChanged += playerStatsManager.ResetStaminaRegenTimer;

            // CLIENTE QUE ENTROU: RECEBE OS BARRIS E CAIXAS QUE JÁ FORAM QUEBRADOS NA SESSÃO
            if (!IsServer)
                playerNetworkManager.RequestBrokenBreakablesServerRpc();
        }

        if (!IsOwner)
            characterNetworkManager.currentHealth.OnValueChanged += characterUIManager.OnHPChanged;

        // STATUS
        playerNetworkManager.currentHealth.OnValueChanged += playerNetworkManager.CheckHP;

        // LOCK ON
        playerNetworkManager.isLockedOn.OnValueChanged += playerNetworkManager.OnIsLockedOnChanged;
        playerNetworkManager.currentTargetNetworkObjectID.OnValueChanged += playerNetworkManager.OnLockOnTargetIDChange;

        // ATUALIZA A ARMA EQUIPADA QUANDO O ID DA ARMA MUDAR
        playerNetworkManager.currentRightHandWeaponID.OnValueChanged += playerNetworkManager.OnCurrentRightHandWeaponIDChange;
        playerNetworkManager.currentLeftHandWeaponID.OnValueChanged += playerNetworkManager.OnCurrentLeftHandWeaponIDChange;
        playerNetworkManager.currentWeaponBeingUsed.OnValueChanged += playerNetworkManager.OnCurrentWeaponBeingUsedIDChange;
        playerNetworkManager.isBlocking.OnValueChanged += playerNetworkManager.OnIsBlockingChanged;

        // NASCE COM O EQUIPAMENTO INICIAL DO PREFAB (ESPADA NA DIREITA, ESCUDO NA ESQUERDA)
        if (IsOwner)
        {
            playerNetworkManager.currentRightHandWeaponID.Value = playerInventoryManager.currentRightHandWeapon.itemID;
            playerNetworkManager.currentLeftHandWeaponID.Value = playerInventoryManager.currentLeftHandWeapon.itemID;
        }

        // FLAGS
        playerNetworkManager.isChargingAttack.OnValueChanged += playerNetworkManager.OnIsChargingAttackChaged;

        if (IsOwner && !IsServer)
        {
            LoadGameDataFromCurrentCharacterData(ref WorldSaveGameManager.instance.currentCharacterData);
        }
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        NetworkManager.Singleton.OnClientConnectedCallback -= OnClientConnectedCallback;

        // SE ESSE É O PLAYER OBJECT CONTROLADO POR ESSE CLIENT
        if (IsOwner)
        {
            // UPDATE THE TOTAL AMOUNT OF HEALTH OR STAMINA WHEN THE STAT LINKED TO EITHER CHANGES
            playerNetworkManager.vitality.OnValueChanged -= playerNetworkManager.SetNewMaxHealthValue;
            playerNetworkManager.endurance.OnValueChanged -= playerNetworkManager.SetNewMaxStaminaValue;

            // ATUALIZA A BARRA DE ESTATÍSTICAS DA UI QUANDO UMA ESTATÍSTICA MUDA (SAÚDE OU STAMINA)
            playerNetworkManager.currentHealth.OnValueChanged -= PlayerUIManager.instance.playerUIHudManager.SetNewHealthValue;
            playerNetworkManager.currentStamina.OnValueChanged -= PlayerUIManager.instance.playerUIHudManager.SetNewStaminaValue;
            playerNetworkManager.currentStamina.OnValueChanged -= playerStatsManager.ResetStaminaRegenTimer;
        }

        if (!IsOwner)
            characterNetworkManager.currentHealth.OnValueChanged -= characterUIManager.OnHPChanged;

        // STATUS
        playerNetworkManager.currentHealth.OnValueChanged -= playerNetworkManager.CheckHP;

        // LOCK ON
        playerNetworkManager.isLockedOn.OnValueChanged -= playerNetworkManager.OnIsLockedOnChanged;
        playerNetworkManager.currentTargetNetworkObjectID.OnValueChanged -= playerNetworkManager.OnLockOnTargetIDChange;

        // ATUALIZA A ARMA EQUIPADA QUANDO O ID DA ARMA MUDAR
        playerNetworkManager.currentRightHandWeaponID.OnValueChanged -= playerNetworkManager.OnCurrentRightHandWeaponIDChange;
        playerNetworkManager.currentLeftHandWeaponID.OnValueChanged -= playerNetworkManager.OnCurrentLeftHandWeaponIDChange;
        playerNetworkManager.currentWeaponBeingUsed.OnValueChanged -= playerNetworkManager.OnCurrentWeaponBeingUsedIDChange;

        // FLAGS
        playerNetworkManager.isChargingAttack.OnValueChanged -= playerNetworkManager.OnIsChargingAttackChaged;
    }

    private void OnClientConnectedCallback(ulong clientID)
    {
        WorldGameSessionManager.instance.AddPlayerToSession(this);

        // SE SOMOS O HOST NÃO PRECISAMOS CARREGAR OS PLAYERS PARA SINCRONIZAR
        if (!IsServer && IsOwner)
        {
            foreach (var player in WorldGameSessionManager.instance.players)
            {
                if (player != this)
                {
                    player.LoadOtherPlayerCharacterWhenJoiningServer();
                }
            }
        }
    }

    public override IEnumerator ProcessDeathEvent(bool manuallySelectDeathAnimation = false)
    {
        // JÁ MORTO: OUTRA CHAMADA DA MESMA MORTE, NÃO RENASCE DUAS VEZES
        if (isDead.Value)
            yield break;

        if (IsOwner)
        {
            PlayerUIManager.instance.playerUIPopUpManager.SendYouDiedPopUp();
            SoltarLockOn();
        }

        // ANIMAÇÃO DE MORTE + 5 s DO "VOCÊ MORREU"
        yield return base.ProcessDeathEvent(manuallySelectDeathAnimation);

        if (IsOwner)
        {
            yield return TelaDeRenascimento.Instancia.Escurecer(1.0f);
            RenascerNaCaldeira();
            yield return new WaitForSecondsRealtime(0.35f);
            yield return TelaDeRenascimento.Instancia.Clarear(1.4f);
        }
    }

    // RENASCE NA ÚLTIMA CALDEIRA USADA (OU ONDE COMEÇOU) E, NO HOST, RESETA OS INIMIGOS COMO NO DESCANSO
    private void RenascerNaCaldeira()
    {
        int idCaldeira = WorldSaveGameManager.instance.currentCharacterData.ultimaCaldeiraDaOrdemID;

        if (CaldeiraDaOrdemInteractable.TentarPegarCaldeira(idCaldeira, out var caldeira))
        {
            caldeira.PosicionarJogador(this);
            playerNetworkManager.NotifyServerOfRenascerNaCaldeiraServerRpc(idCaldeira);
        }
        else
        {
            characterController.enabled = false;
            transform.SetPositionAndRotation(posicaoInicial, Quaternion.identity);
            characterController.enabled = true;
        }

        ReviveCharacter();

        if (IsServer && WorldAIManager.instance != null)
            WorldAIManager.instance.ResetAllCharacters();
    }

    public override void ReviveCharacter()
    {
        base.ReviveCharacter();

        if (IsOwner)
        {
            isDead.Value = false;
            playerNetworkManager.currentHealth.Value = playerNetworkManager.maxHealth.Value;
            playerNetworkManager.currentStamina.Value = playerNetworkManager.maxStamina.Value;
            // RESTAURAR PONTOS DE FOCO

            // PLAY REBIRTH EFFECTS
            // CAMINHO COMPLETO: SÓ "Empty" TOCARIA O DA UPPERBODY E O Dead_01 (ACTION OVERRIDE) CONTINUARIA
            playerAnimatorManager.PlayTargetActionAnimation("Action Override.Empty", false);

            // O lock-on pode ter sido ligado durante a morte; os inimigos são despawnados logo depois do renascer.
            SoltarLockOn();
        }
    }

    // SOLTA O LOCK-ON (SÓ O DONO ESCREVE O isLockedOn). SEM ISSO, AO RENASCER O ALVO ERA DESPAWNADO COM O
    // LOCK-ON AINDA LIGADO E A CÂMERA PARAVA DE GIRAR COM O MOUSE.
    private void SoltarLockOn()
    {
        if (!IsOwner)
            return;

        if (PlayerCamera.instance != null)
            PlayerCamera.instance.ClearLockOnTargets();

        if (playerNetworkManager.isLockedOn.Value)
            playerNetworkManager.isLockedOn.Value = false;

        // VOLTA A ALTURA DA CÂMERA PARA A DE SEM LOCK-ON
        playerCombatManager.SetTarget(null);
    }

    public void SaveGameDataToCurrentCharacterData(ref CharacterSaveData currentCharacterData)
    {
        currentCharacterData.sceneIndex = SceneManager.GetActiveScene().buildIndex;

        currentCharacterData.characterName = playerNetworkManager.characterName.Value.ToString();
        currentCharacterData.xPosition = transform.position.x;
        currentCharacterData.yPosition = transform.position.y;
        currentCharacterData.zPosition = transform.position.z;

        currentCharacterData.currentHealth = playerNetworkManager.currentHealth.Value;
        currentCharacterData.currentStamina = playerNetworkManager.currentStamina.Value;

        currentCharacterData.vitality = playerNetworkManager.vitality.Value;
        currentCharacterData.endurance = playerNetworkManager.endurance.Value;
    }

    public void LoadGameDataFromCurrentCharacterData(ref CharacterSaveData currentCharacterData)
    {
        playerNetworkManager.characterName.Value = currentCharacterData.characterName;
        Vector3 myPosition = new Vector3(currentCharacterData.xPosition, currentCharacterData.yPosition, currentCharacterData.zPosition);
        transform.position = myPosition;
        posicaoInicial = myPosition;
        // O prefab fica girado 180° para aparecer de frente na tela de título; no mundo o jogador começa olhando para +Z, como a câmera.
        transform.rotation = Quaternion.identity;

        playerNetworkManager.vitality.Value = currentCharacterData.vitality;
        playerNetworkManager.endurance.Value = currentCharacterData.endurance;

        // ISSO SERÁ MOVIDO QUANDO SALVAR E CARREGAR FOR ADICIONADO
        playerNetworkManager.maxHealth.Value = playerStatsManager.CalculateHealthBasedOnVitalityLevel(playerNetworkManager.vitality.Value); 
        playerNetworkManager.maxStamina.Value = playerStatsManager.CalculateStaminaBasedOnEnduranceLevel(playerNetworkManager.endurance.Value);
        playerNetworkManager.currentHealth.Value = currentCharacterData.currentHealth;
        playerNetworkManager.currentStamina.Value = currentCharacterData.currentStamina;
        PlayerUIManager.instance.playerUIHudManager.SetMaxStaminaValue(playerNetworkManager.maxStamina.Value);
    }

    private void LoadOtherPlayerCharacterWhenJoiningServer()
    {
        playerNetworkManager.OnCurrentRightHandWeaponIDChange(0, playerNetworkManager.currentRightHandWeaponID.Value);
        playerNetworkManager.OnCurrentLeftHandWeaponIDChange(0, playerNetworkManager.currentLeftHandWeaponID.Value);
        
        playerNetworkManager.OnIsBlockingChanged(false, playerNetworkManager.isBlocking.Value);

        if (playerNetworkManager.isLockedOn.Value)
        {
            playerNetworkManager.OnLockOnTargetIDChange(0, playerNetworkManager.currentTargetNetworkObjectID.Value);
        }
    }
}
