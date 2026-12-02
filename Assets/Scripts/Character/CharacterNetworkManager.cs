using Unity.Netcode;
using UnityEngine;

public class CharacterNetworkManager : NetworkBehaviour
{
    CharacterManager character;

    [Header("Active")]
    public NetworkVariable<bool> isActive = new NetworkVariable<bool>(true, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    [Header("Position")]
    // VECTOR3 É USADO PARA GUARDAR A POSIÇÃO DO PERSONAGEM, QUATERNION É USADO PARA GUARDAR A ROTAÇÃO DO PERSONAGEM
    public NetworkVariable<Vector3> networkPostion = new NetworkVariable<Vector3>(Vector3.zero, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<Quaternion> networkRotation = new NetworkVariable<Quaternion>(Quaternion.identity, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public Vector3 networkPositionVelocity;
    public float networkPositionSmoothTime = 0.1f;
    public float networkRotationSmoothTime = 0.1f;

    [Header("Animator")]
    public NetworkVariable<bool> isMoving = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<float> horizontalMovement = new NetworkVariable<float>(0f, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<float> verticalMovement = new NetworkVariable<float>(0f, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<float> moveAmount = new NetworkVariable<float>(0f, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    [Header("Target")]
    public NetworkVariable<ulong> currentTargetNetworkObjectID = new NetworkVariable<ulong>(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    [Header("Flags")]
    public NetworkVariable<bool> isRipostable = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isBeingCriticallyDamaged = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isBlocking = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isParrying = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isParryable = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isAttacking = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isInvulnerable = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isLockedOn = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isSprinting = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isJumping = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isChargingAttack = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    
    [Header("Resources")]
    public NetworkVariable<int> currentHealth = new NetworkVariable<int>(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<int> maxHealth = new NetworkVariable<int>(100, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<float> currentStamina = new NetworkVariable<float>(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<int> maxStamina = new NetworkVariable<int>(100, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    
    [Header("Stats")]
    public NetworkVariable<int> vitality = new NetworkVariable<int>(1, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<int> endurance = new NetworkVariable<int>(1, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    public virtual void CheckHP(int oldValue, int newValue)
    {
        if (character.IsOwner)
        {
            // Normalizar antes da morte evita alternar entre zero e um máximo negativo.
            int validHealth = Mathf.Clamp(currentHealth.Value, 0, Mathf.Max(0, maxHealth.Value));
            if (currentHealth.Value != validHealth)
            {
                currentHealth.Value = validHealth;
                // O Netcode chama OnValueChanged imediatamente; a nova chamada trata a morte.
                return;
            }
        }

        if (currentHealth.Value <= 0 && !character.isDead.Value)
        {
            character.StartCoroutine(character.ProcessDeathEvent());
        }
    }

    public void OnLockOnTargetIDChange(ulong oldID, ulong newID)
    {
        if (!IsOwner)
        {
            character.characterCombatManager.currentTarget = NetworkManager.Singleton.SpawnManager.SpawnedObjects[newID].gameObject.GetComponent<CharacterManager>();
        }
    }

    public void OnIsLockedOnChanged(bool oldValue, bool isLockedOn)
    {
        if (!isLockedOn)
        {
            character.characterCombatManager.currentTarget = null;
        }
    }

    public void OnIsChargingAttackChaged(bool oldStatus, bool newStatus)
    {
        character.animator.SetBool("isChargingAttack", isChargingAttack.Value);
    }

    public void OnIsMovingChanged(bool oldStatus, bool newStatus)
    {
        character.animator.SetBool("isMoving", isMoving.Value);
    }

    public virtual void OnIsActiveChanged(bool oldStatus, bool newStatus)
    {
        gameObject.SetActive(isActive.Value);
    }

    public virtual void OnIsDeadChanged(bool oldStatus, bool newStatus)
    {
        character.animator.SetBool("isDead", newStatus);

        // RODA EM TODOS OS CLIENTES; JOGADOR NÃO SOLTA ALMA (TEM A TELA DE MORTE)
        if (newStatus && !oldStatus && !(character is PlayerManager))
            character.characterEffectsManager.PlayDeathVFX();
    }

    public virtual void OnIsBlockingChanged(bool oldStatus, bool newStatus)
    {
        character.animator.SetBool("isBlocking", isBlocking.Value);
    }

    // UM SERVER RPC É UMA FUNÇÃO QUE PODE SER CHAMADA PELO CLIENTE PARA EXECUTAR NO SERVIDOR (NO NOSSO CASO O HOST)
    [ServerRpc]
    public void NotifyTheServerOFActionAnimationServerRpc(ulong clientID, string animationID, bool applyRootMotion)
    {
        // SE ESSE CHARACTER É O HOST/SERVER, ENTÃO ATIVA O CLIENT RPC
        if (IsServer)
        {
            PlayActionAnimationForAllClientsClientRpc(clientID, animationID, applyRootMotion);
        }   
    }

    // UM CLIENT RPC É UMA FUNÇÃO QUE PODE SER CHAMADA PELO SERVIDOR PARA EXECUTAR EM TODOS OS CLIENTES (NO NOSSO CASO O HOST E OS CLIENTES)
    [ClientRpc]
    public void PlayActionAnimationForAllClientsClientRpc(ulong clientID, string animationID, bool applyRootMotion)
    {
        // TENDO CERTEZA QUE A FUNÇÃO NO CHARACTER QUE ENVIOU ISSO PARA NÃO EXECUTAR A ANIMAÇÃO DUAS VEZES
        if (IsClient)
        {
            if (clientID != NetworkManager.Singleton.LocalClientId)
            {
                PerformActionAnimationFromServer(animationID, applyRootMotion);
            }
        }

    }
        private void PerformActionAnimationFromServer(string animationID, bool applyRootMotion)
        {
            character.characterAnimatorManager.applyRootMotion = applyRootMotion;
            character.animator.CrossFade(animationID, 0.2f, -1, 0f); // início explícito: repetir a mesma ação reinicia o estado

            // STUN POR GOLPE (2026-12-01): a reação de dano de uma IA corta o ataque antes do evento que fecha o
            // colisor da arma. Fecha também aqui, porque o dano do inimigo é detectado no cliente atingido.
            AICharacterManager aiCharacter = character as AICharacterManager;
            if (aiCharacter != null && aiCharacter.aiCharacterCombatManager != null && animationID.StartsWith("Hit_") && animationID.Contains("_Medium_"))
                aiCharacter.aiCharacterCombatManager.CloseAllDamageColliders();
        }

    [ServerRpc]
    public void NotifyTheServerOfInstantActionAnimationServerRpc(ulong clientID, string animationID, bool applyRootMotion)
    {
        if (IsServer)
            PlayInstantActionAnimationForAllClientsClientRpc(clientID, animationID, applyRootMotion);
    }

    [ClientRpc]
    public void PlayInstantActionAnimationForAllClientsClientRpc(ulong clientID, string animationID, bool applyRootMotion)
    {
        if (IsClient && clientID != NetworkManager.Singleton.LocalClientId)
            PerformInstantActionAnimationFromServer(animationID, applyRootMotion);
    }

    private void PerformInstantActionAnimationFromServer(string animationID, bool applyRootMotion)
    {
        character.characterAnimatorManager.applyRootMotion = applyRootMotion;
        character.animator.Play(animationID, -1, 0f);

        // FECHA TAMBÉM NAS CÓPIAS REMOTAS QUANDO A AÇÃO INTERROMPE UM ATAQUE.
        if (character is AICharacterManager aiCharacter)
            aiCharacter.aiCharacterCombatManager.CloseAllDamageColliders();
    }

    // ANIMAÇÃO SÓ DA PARTE DE CIMA (EX.: PARRY): NÃO MEXE EM isPerformingAction NEM EM applyRootMotion.
    [ServerRpc]
    public void NotifyTheServerOfUpperBodyAnimationServerRpc(ulong clientID, string animationID)
    {
        if (IsServer)
            PlayUpperBodyAnimationForAllClientsClientRpc(clientID, animationID);
    }

    [ClientRpc]
    public void PlayUpperBodyAnimationForAllClientsClientRpc(ulong clientID, string animationID)
    {
        if (IsClient && clientID != NetworkManager.Singleton.LocalClientId)
            character.characterAnimatorManager.PlayUpperBodyAnimationLocally(animationID);
    }

        // ATTACK ---------------------------

        [ServerRpc]
    public void NotifyTheServerOFAttackActionAnimationServerRpc(ulong clientID, string animationID, bool applyRootMotion)
    {
        // SE ESSE CHARACTER É O HOST/SERVER, ENTÃO ATIVA O CLIENT RPC
        if (IsServer)
        {
            PlayAttackActionAnimationForAllClientsClientRpc(clientID, animationID, applyRootMotion);
        }   
    }

    // UM CLIENT RPC É UMA FUNÇÃO QUE PODE SER CHAMADA PELO SERVIDOR PARA EXECUTAR EM TODOS OS CLIENTES (NO NOSSO CASO O HOST E OS CLIENTES)
    [ClientRpc]
    public void PlayAttackActionAnimationForAllClientsClientRpc(ulong clientID, string animationID, bool applyRootMotion)
    {
        // TENDO CERTEZA QUE A FUNÇÃO NO CHARACTER QUE ENVIOU ISSO PARA NÃO EXECUTAR A ANIMAÇÃO DUAS VEZES
        if (IsClient)
        {
            if (clientID != NetworkManager.Singleton.LocalClientId)
            {
                PerformAttackActionAnimationFromServer(animationID, applyRootMotion);
            }
        }

    }
        private void PerformAttackActionAnimationFromServer(string animationID, bool applyRootMotion)
        {
            character.characterAnimatorManager.applyRootMotion = applyRootMotion;
            character.animator.CrossFade(animationID, 0.2f, -1, 0f); // início explícito: repetir a mesma ação reinicia o estado
            character.characterEffectsManager.AgendarAvisoDeParry();
        }

    [ServerRpc(RequireOwnership = false)]
    public void NotifyTheServerOfParryServerRpc(ulong parriedCharacterID)
    {
        if (!IsServer || !NetworkManager.Singleton.SpawnManager.SpawnedObjects.TryGetValue(
            parriedCharacterID, out NetworkObject parriedObject))
            return;

        CharacterManager parriedCharacter = parriedObject.GetComponent<CharacterManager>();
        if (parriedCharacter == null || parriedCharacter.isDead.Value ||
            !parriedCharacter.characterNetworkManager.isParryable.Value)
            return;

        NotifyTheServerOfParryClientRpc(parriedCharacterID);
    }

    [ClientRpc]
    public void NotifyTheServerOfParryClientRpc(ulong parriedCharacterID)
    {
        ProcessParryFromServer(parriedCharacterID);
    }

    public void ProcessParryFromServer(ulong parriedCharacterID)
    {
        if (!NetworkManager.Singleton.SpawnManager.SpawnedObjects.TryGetValue(
            parriedCharacterID, out NetworkObject parriedObject))
            return;

        CharacterManager parriedCharacter = parriedObject.GetComponent<CharacterManager>();
        if (parriedCharacter == null || parriedCharacter.isDead.Value)
            return;

        if (parriedCharacter.IsOwner)
        {
            parriedCharacter.characterNetworkManager.isParryable.Value = false;
            parriedCharacter.characterAnimatorManager.PlayTargetActionAnimationInstantly("Parried_01", true);
        }

        // SOM E FAÍSCA EM TODOS OS CLIENTES (ESTE NetworkManager É O DE QUEM DEFENDEU)
        character.characterSoundFXManager.PlayParrySoundFX();
        Transform peito = character.characterCombatManager.lockOnTransform;
        Vector3 origem = peito != null ? peito.position : character.transform.position + Vector3.up * 1.3f;
        Vector3 rumo = Vector3.ProjectOnPlane(parriedCharacter.transform.position - character.transform.position, Vector3.up).normalized;
        WorldCharacterEffectsManager efeitos = WorldCharacterEffectsManager.instance;
        if (efeitos != null)
            CharacterEffectsManager.PlayOneShotVFX(efeitos.parryVFX, origem + rumo * 0.6f, efeitos.parryVFXScale);

        // FECHA AS HITBOXES TAMBEM NAS COPIAS REMOTAS.
        if (parriedCharacter is AICharacterManager aiCharacter)
            aiCharacter.aiCharacterCombatManager.CloseAllDamageColliders();
    }

    [ServerRpc(RequireOwnership = false)]
    public void NotifyTheServerOfRiposteServerRpc(ulong damagedCharacterID, ulong characterCausingDamageID,
        string criticalDamageAnimation, int weaponID, float physical, float magic, float fire, float eter, float poise)
    {
        if (IsServer)
        {
            // A RPC PERTENCE À VÍTIMA; NÃO ACEITA UMA VÍTIMA DIFERENTE NESTE OBJETO.
            if (damagedCharacterID != NetworkObjectId || character.isDead.Value ||
                !isRipostable.Value || isBeingCriticallyDamaged.Value || isInvulnerable.Value)
                return;

            NotifyTheServerOfRiposteClientRpc(damagedCharacterID, characterCausingDamageID, criticalDamageAnimation,
                weaponID, physical, magic, fire, eter, poise);
        }
    }

    [ClientRpc]
    public void NotifyTheServerOfRiposteClientRpc(ulong damagedCharacterID, ulong characterCausingDamageID,
        string criticalDamageAnimation, int weaponID, float physical, float magic, float fire, float eter, float poise)
    {
        ProcessRiposteFromServer(damagedCharacterID, characterCausingDamageID, criticalDamageAnimation,
            weaponID, physical, magic, fire, eter, poise);
    }

    public void ProcessRiposteFromServer(ulong damagedCharacterID, ulong characterCausingDamageID,
        string criticalDamageAnimation, int weaponID, float physical, float magic, float fire, float eter, float poise)
    {
        if (!NetworkManager.Singleton.SpawnManager.SpawnedObjects.TryGetValue(damagedCharacterID, out NetworkObject damagedObject) ||
            !NetworkManager.Singleton.SpawnManager.SpawnedObjects.TryGetValue(characterCausingDamageID, out NetworkObject attackingObject))
            return;

        CharacterManager damagedCharacter = damagedObject.GetComponent<CharacterManager>();
        CharacterManager characterCausingDamage = attackingObject.GetComponent<CharacterManager>();
        WeaponItem weapon = WorldItemDatabase.Instance.GetWeaponByID(weaponID);
        if (damagedCharacter == null || characterCausingDamage == null || damagedCharacter == characterCausingDamage ||
            weapon == null || WorldCharacterEffectsManager.instance.takeCriticalDamageEffect == null ||
            !WorldUtilityManager.Instance.CanIDamageThisTarget(characterCausingDamage.characterGroup, damagedCharacter.characterGroup))
            return;

        // SÓ O DONO VALIDA AS FLAGS; NOS REMOTOS ELAS PODEM CHEGAR ANTES DA RPC.
        if (damagedCharacter.IsOwner && (damagedCharacter.isDead.Value ||
            damagedCharacter.characterNetworkManager.isBeingCriticallyDamaged.Value ||
            damagedCharacter.characterNetworkManager.isInvulnerable.Value))
            return;

        TakeCriticalDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeCriticalDamageEffect);
        damageEffect.physicalDamage = physical;
        damageEffect.magicDamage = magic;
        damageEffect.fireDamage = fire;
        damageEffect.eterDamage = eter;
        damageEffect.poiseDamage = poise;
        damageEffect.characterCausingDamage = characterCausingDamage;
        damagedCharacter.characterEffectsManager.ProcessInstantEffect(damageEffect);
        Destroy(damageEffect);

        if (damagedCharacter.IsOwner)
        {
            damagedCharacter.characterNetworkManager.isBeingCriticallyDamaged.Value = true;
            damagedCharacter.characterNetworkManager.isRipostable.Value = false;
            damagedCharacter.characterAnimatorManager.PlayTargetActionAnimationInstantly(criticalDamageAnimation, true);
        }

        // A VÍTIMA GIRA NO SEU DONO; O ATACANTE É REPOSICIONADO NO DONO DELE.
        if (damagedCharacter.IsOwner || characterCausingDamage.IsOwner)
        {
            damagedCharacter.characterCombatManager.StartCoroutine(
                damagedCharacter.characterCombatManager.ForceMoveEnemyCharacterToRipostePosition(characterCausingDamage,
                    WorldUtilityManager.Instance.GetRipostingPositionBasedOnWeaponClass(weapon.weaponClass)));
        }
    }

    [ServerRpc(RequireOwnership = false)]
    public void NotifyTheServerOfCharacterDamageServerRpc(
        ulong damagedCharacterID, 
        ulong characterCausingDamageID,
        float physicalDamage, 
        float magicDamage, 
        float fireDamage, 
        float eterDamage, 
        float poiseDamage, // não decidi ainda se vou usar poiseDamage
        float angleHitFrom, 
        float contactPointX,
        float contactPointY,
        float contactPointZ
        )
    {
        if (IsServer)
        {
            NotifyTheServerOfCharacterDamageClientRpc(damagedCharacterID, characterCausingDamageID, physicalDamage, magicDamage, fireDamage, eterDamage, poiseDamage, angleHitFrom, contactPointX, contactPointY, contactPointZ);
        }
    }

    [ClientRpc]
    public void NotifyTheServerOfCharacterDamageClientRpc(
        ulong damagedCharacterID, 
        ulong characterCausingDamageID,
        float physicalDamage, 
        float magicDamage, 
        float fireDamage, 
        float eterDamage, 
        float poiseDamage, // não decidi ainda se vou usar poiseDamage
        float angleHitFrom, 
        float contactPointX,
        float contactPointY,
        float contactPointZ
        )
    {
        ProcessCharacterDamageFromServer(damagedCharacterID, characterCausingDamageID, physicalDamage, magicDamage, fireDamage, eterDamage, poiseDamage, angleHitFrom, contactPointX, contactPointY, contactPointZ);
    }

    public void ProcessCharacterDamageFromServer(
        ulong damagedCharacterID, 
        ulong characterCausingDamageID,
        float physicalDamage, 
        float magicDamage, 
        float fireDamage, 
        float eterDamage, 
        float poiseDamage, // não decidi ainda se vou usar poiseDamage
        float angleHitFrom, 
        float contactPointX,
        float contactPointY,
        float contactPointZ
        )
    {
        CharacterManager damagedCharacter = NetworkManager.Singleton.SpawnManager.SpawnedObjects[damagedCharacterID].gameObject.GetComponent<CharacterManager>();
        CharacterManager characterCausingDamage = NetworkManager.Singleton.SpawnManager.SpawnedObjects[characterCausingDamageID].gameObject.GetComponent<CharacterManager>();
        TakeDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeDamageEffect);

        damageEffect.physicalDamage = physicalDamage;
        damageEffect.magicDamage = magicDamage;
        damageEffect.fireDamage = fireDamage;
        damageEffect.eterDamage = eterDamage;
        damageEffect.poiseDamage = poiseDamage;
        damageEffect.angleHitFrom = angleHitFrom;
        damageEffect.contactPoint = new Vector3(contactPointX, contactPointY, contactPointZ);
        damageEffect.characterCausingDamage = characterCausingDamage;

        damagedCharacter.characterEffectsManager.ProcessInstantEffect(damageEffect);
    }
}
