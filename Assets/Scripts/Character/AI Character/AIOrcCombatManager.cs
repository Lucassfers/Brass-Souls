using System.Collections.Generic;
using UnityEngine;

public class AIOrcCombatManager : AICharacterCombatManager
{
    AIOrcCharacterManager orcManager;
    [Header("Damage Collider")]
    [SerializeField] OrcAxDamageCollider orcAxDamageCollider;
    [SerializeField] OrcStrikeCollider orcStrikeCollider;
    public float strikeAttackAOERadius = 1.5f;

    [Header("Damage")]
    public int baseDamage = 25;
    [SerializeField] float basePoiseDamage = 20f;
    [SerializeField] float attack01DamageModifier = 1f;
    [SerializeField] float attack02DamageModifier = 1.4f;
    [SerializeField] float attack03DamageModifier = 1.8f;
    public float strongAttackDamageModifier = 5f;

    [Header("VFX")]
    public GameObject orcImpactVFX;
    
    protected override void Awake()
    {
        base.Awake();

        orcManager = GetComponent<AIOrcCharacterManager>();
    }

    public void SetAttack01Damage()
    {
        aiCharacter.characterSoundFXManager.PlayAttackGruntSoundFX();
        orcAxDamageCollider.physicalDamage = baseDamage * attack01DamageModifier;
        orcAxDamageCollider.poiseDamage = basePoiseDamage * attack01DamageModifier;
    }

    public void SetAttack02Damage()
    {
        aiCharacter.characterSoundFXManager.PlayAttackGruntSoundFX();
        orcAxDamageCollider.physicalDamage = baseDamage * attack02DamageModifier;
        orcAxDamageCollider.poiseDamage = basePoiseDamage * attack02DamageModifier;
    }

    public void SetAttack03Damage()
    {
        aiCharacter.characterSoundFXManager.PlayAttackGruntSoundFX();
        orcAxDamageCollider.physicalDamage = baseDamage * attack03DamageModifier;
        orcAxDamageCollider.poiseDamage = basePoiseDamage * attack03DamageModifier;
    }

    public void OpenAxDamageCollider()
    {
        orcAxDamageCollider.EnableDamageCollider();
        orcManager.characterSoundFXManager.PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(orcManager.orcSoundFXManager.axWhooshes));
    }

    public void CloseAxDamageCollider()
    {
        orcAxDamageCollider.DisableDamageCollider();
    }

    // O golpe de área (orcStrikeCollider) é instantâneo e não fica aberto; só o machado precisa fechar.
    public override void CloseAllDamageColliders()
    {
        if (orcAxDamageCollider != null)
            orcAxDamageCollider.DisableDamageCollider();
    }

    public void ActivateAxeStrike()
    {
        // CÓDIGO ANTIGO (BASEADO NO VÍDEO, ONDE O FX ERA APLICADO NO PÉ DO BOSS):
        //     GameObject strikeVFX = Instantiate(orcImpactVFX, orcStrikeAx);
        //     Collider[] colliders = Physics.OverlapSphere(orcStrikeAx.position, ...);
        //
        // POR QUE FUNCIONAVA NO VÍDEO: Instantiate(prefab, parent) CRIA O FX COMO FILHO DO TRANSFORM.
        // NO STOMP, O PAI ERA O OSSO DO PÉ, QUE JÁ ESTÁ NO CHÃO, QUASE SEM ROTAÇÃO E PARADO DURANTE O EFEITO.
        //
        // POR QUE NÃO FUNCIONAVA AQUI: O PAI ERA O MACHADO, CUJO PIVÔ FICA NO CABO (NA MÃO DO ORC). ENTÃO O FX:
        //     1. NASCIA NA MÃO, E NÃO NO CHÃO ONDE A LÂMINA BATE;
        //     2. HERDAVA A ROTAÇÃO DO MACHADO, DEIXANDO O "GROUND RING" DE LADO/EM PÉ;
        //     3. SUBIA JUNTO COM O MACHADO DEPOIS DO GOLPE (O FX USA SIMULATION SPACE = LOCAL).
        //
        // CÓDIGO NOVO:
        //     - orcStrikeAx AGORA APONTA PARA "Axe_Impact_Point" (FILHO DO MACHADO, POSICIONADO NA LÂMINA), NÃO PARA O MACHADO EM SI;
        //     - USAMOS SÓ A POSIÇÃO DA LÂMINA, COM A ALTURA (Y) TRAVADA NO CHÃO (ALTURA DOS PÉS DO ORC);
        //     - O FX NASCE SOLTO NO MUNDO (SEM PAI) E COM Quaternion.identity, OU SEJA, DEITADO NO CHÃO E PARADO NO LUGAR DO IMPACTO.


        orcStrikeCollider.StrikeAttack();
    }

    public override void PivotTowardsTarget(AICharacterManager aiCharacter)
    {
        if (!aiCharacter.IsOwner || aiCharacter.isPerformingAction || currentTarget == null)
            return;


        if (viewableAngle >= 61 && viewableAngle <= 110)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_90", true);
        }
        else if (viewableAngle <= -61 && viewableAngle >= -110)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_90", true);
        }
        else if (viewableAngle >= 146 && viewableAngle <= 180)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_180", true);
        }
        else if (viewableAngle <= -146 && viewableAngle >= -180)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_180", true);
        }
    }
}
