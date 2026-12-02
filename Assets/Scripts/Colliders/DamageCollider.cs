using System.Collections.Generic;
using UnityEngine;

public class DamageCollider : MonoBehaviour
{
    [Header("Collider")]
    [SerializeField] protected Collider damageCollider;

    [Header("Damage")]
    public float physicalDamage = 0; // (No futuro será dividido em "Padrão"(Standard), "Golpe"(Strike), "Corte"(Slash) e "Perfurante"(Pierce))
    [UnityEngine.Serialization.FormerlySerializedAs("magicalDamage")]
    public float magicDamage = 0;
    public float fireDamage = 0;
    public float lightningDamage = 0;
    public float eterDamage = 0;

    [Header("Poise")]
    public float poiseDamage = 0; // Dano de poise (quebra de postura) que este colisor causa ao atingir um alvo

    [Header("Contact Point")]
    protected Vector3 contactPoint;

    [Header("Characters Damaged")]
    protected List<CharacterManager> charactersDamaged = new List<CharacterManager>();

    [Header("Block")]
    protected Vector3 directionFromAttackToDamageTarget;
    protected float dotValueFromAttackToDamageTarget;

    [Header("Varredura do Golpe")]
    // O TRIGGER SOZINHO PERDE GOLPES: A FÍSICA SÓ CHECA A CADA 0.02s E A LÂMINA CHEGA A ANDAR MAIS DE 1 METRO NESSE TEMPO,
    // ENTÃO ELA PODE ATRAVESSAR O ALVO ENTRE DUAS CHECAGENS (PRINCIPALMENTE COLADO NELE).
    // ENQUANTO O COLISOR ESTÁ ABERTO, A LÂMINA É VARRIDA ENTRE A POSE DO QUADRO ANTERIOR E A ATUAL.
    // A VARREDURA TAMBÉM ENXERGA OS COLISORES DO CORPO DO ALVO, QUE NÃO GERAM EVENTO DE TRIGGER POR NÃO TEREM RIGIDBODY
    [SerializeField] LayerMask sweepLayers = ~0;
    [SerializeField] float sweepStepDistance = 0.05f;
    // 32 PASSOS DE 5 cm COBREM 1,6 m DE PERCURSO DA PONTA POR QUADRO (ATAQUES COM INVESTIDA EM FPS BAIXO)
    [SerializeField] int maxSweepSteps = 32;

    private bool hasPreviousBladePose = false;
    private Vector3 previousBladeCenter;
    private Quaternion previousBladeRotation;
    private static readonly Collider[] sweepResults = new Collider[32];

    // QUEM EMPUNHA ESTE COLISOR (INIMIGOS); A VARREDURA ENXERGA O PRÓPRIO CORPO DELE
    private CharacterManager owningCharacter;

    // RASTRO DA LÂMINA (CRIADO NA PRIMEIRA VEZ QUE O COLISOR ABRE)
    private WeaponTrail weaponTrail;


    protected virtual void Awake()
    {
        owningCharacter = GetComponentInParent<CharacterManager>();
    }

    private void LateUpdate()
    {
        // NO LATEUPDATE O ANIMATOR JÁ POSICIONOU A ARMA NESTE QUADRO
        BoxCollider bladeCollider = damageCollider as BoxCollider;

        if (bladeCollider == null || !bladeCollider.enabled)
        {
            hasPreviousBladePose = false;
            return;
        }

        SweepBlade(bladeCollider);
    }

    private void SweepBlade(BoxCollider bladeCollider)
    {
        Transform bladeTransform = bladeCollider.transform;
        Vector3 bladeCenter = bladeTransform.TransformPoint(bladeCollider.center);
        Quaternion bladeRotation = bladeTransform.rotation;
        Vector3 halfExtents = Vector3.Scale(bladeCollider.size, bladeTransform.lossyScale) * 0.5f;
        halfExtents = new Vector3(Mathf.Abs(halfExtents.x), Mathf.Abs(halfExtents.y), Mathf.Abs(halfExtents.z));

        if (!hasPreviousBladePose)
        {
            previousBladeCenter = bladeCenter;
            previousBladeRotation = bladeRotation;
            hasPreviousBladePose = true;
        }

        // AS PONTAS DA LÂMINA SÃO O QUE MAIS SE MOVE, ENTÃO O NÚMERO DE PASSOS VEM DELAS (EIXO LONGO = Y)
        Vector3 bladeEnd = new Vector3(0, halfExtents.y, 0);
        float tipTravel = Vector3.Distance(previousBladeCenter + previousBladeRotation * bladeEnd, bladeCenter + bladeRotation * bladeEnd);
        float baseTravel = Vector3.Distance(previousBladeCenter - previousBladeRotation * bladeEnd, bladeCenter - bladeRotation * bladeEnd);
        int steps = Mathf.Clamp(Mathf.CeilToInt(Mathf.Max(tipTravel, baseTravel) / sweepStepDistance), 1, maxSweepSteps);

        for (int i = 1; i <= steps; i++)
        {
            float t = (float)i / steps;
            Vector3 center = Vector3.Lerp(previousBladeCenter, bladeCenter, t);
            Quaternion rotation = Quaternion.Slerp(previousBladeRotation, bladeRotation, t);
            int hitCount = Physics.OverlapBoxNonAlloc(center, halfExtents, sweepResults, rotation, sweepLayers, QueryTriggerInteraction.Ignore);

            for (int j = 0; j < hitCount; j++)
            {
                OnTriggerEnter(sweepResults[j]);
            }
        }

        previousBladeCenter = bladeCenter;
        previousBladeRotation = bladeRotation;
    }

    protected virtual void OnTriggerEnter(Collider other)
    {
        // O PARRY PODE FECHAR A ARMA DURANTE A VARREDURA DESTE QUADRO.
        if (damageCollider != null && !damageCollider.enabled)
            return;

        CharacterManager damageTarget = other.GetComponentInParent<CharacterManager>();

        if (damageTarget != null)
        {
            // CHECA SE PODEMOS DANO A ESTE ALVO COM BASE NO FOGO AMIGO (TAMBÉM IMPEDE ACERTAR O PRÓPRIO CORPO)
            if (owningCharacter != null && !WorldUtilityManager.Instance.CanIDamageThisTarget(owningCharacter.characterGroup, damageTarget.characterGroup))
                return;

            contactPoint = other.gameObject.GetComponent<Collider>().ClosestPointOnBounds(transform.position);

            // CHECA SE O ALVO ESTÁ BLOQUEANDO

            if (damageTarget.characterNetworkManager.isInvulnerable.Value)
                return;

            if (CheckForParry(damageTarget))
                return;

            CheckForBlock(damageTarget);
            DamageTarget(damageTarget);
        }
    }

    protected virtual bool CheckForParry(CharacterManager damageTarget)
    {
        // TODO: parry PvP. ARMAS DO JOGADOR NAO PUBLICAM isParryable.
        if (owningCharacter == null || charactersDamaged.Contains(damageTarget) ||
            !owningCharacter.characterNetworkManager.isParryable.Value ||
            !damageTarget.characterNetworkManager.isParrying.Value)
            return false;

        GetBlockingDotValue(damageTarget);
        if (dotValueFromAttackToDamageTarget <= 0.3f)
            return false;

        // CONSOME O CONTATO EM TODAS AS COPIAS, SEM BLOQUEIO, DANO OU SANGUE.
        charactersDamaged.Add(damageTarget);
        if (damageTarget.IsOwner)
        {
            damageTarget.characterNetworkManager.NotifyTheServerOfParryServerRpc(owningCharacter.NetworkObjectId);
            damageTarget.GetComponent<PlayerCombatManager>()?.OnParrySuccess();
        }

        return true;
    }

    protected virtual void CheckForBlock(CharacterManager damageTarget)
    {
        if (charactersDamaged.Contains(damageTarget))
            return;

        GetBlockingDotValue(damageTarget);

        // DEBUG TEMPORÁRIO: REMOVER DEPOIS DE DIAGNOSTICAR O BLOQUEIO
        Debug.Log("[CheckForBlock] " + GetType().Name + " -> " + damageTarget.name +
            " | isBlocking: " + damageTarget.characterNetworkManager.isBlocking.Value +
            " | dot: " + dotValueFromAttackToDamageTarget +
            " | IsOwner: " + damageTarget.IsOwner);

        // O ALVO ESTÁ BLOQUEANDO, REDUZIR DANO OU CANCELAR DANO
        // IMPLEMENTAR LÓGICA DE BLOQUEIO AQUI
        if (damageTarget.characterNetworkManager.isBlocking.Value && dotValueFromAttackToDamageTarget > 0.3f)
        {
            charactersDamaged.Add(damageTarget);
            TakeBlockedDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeBlockedDamageEffect);

            damageEffect.physicalDamage = physicalDamage;
            damageEffect.magicDamage = magicDamage;
            damageEffect.fireDamage = fireDamage;
            damageEffect.eterDamage = eterDamage;
            damageEffect.poiseDamage = poiseDamage;
            damageEffect.staminaDamage = poiseDamage;
            damageEffect.contactPoint = contactPoint;
            
            damageTarget.characterEffectsManager.ProcessInstantEffect(damageEffect);
        }
    }

    protected virtual void GetBlockingDotValue(CharacterManager damageTarget)
    {
        directionFromAttackToDamageTarget = transform.position - damageTarget.transform.position;
        dotValueFromAttackToDamageTarget = Vector3.Dot(directionFromAttackToDamageTarget, damageTarget.transform.forward);
    }

    protected virtual void DamageTarget(CharacterManager damageTarget)
    {

        if (charactersDamaged.Contains(damageTarget))
            return;

        charactersDamaged.Add(damageTarget);

        TakeDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeDamageEffect);
        damageEffect.physicalDamage = physicalDamage;
        damageEffect.magicDamage = magicDamage;
        damageEffect.fireDamage = fireDamage;
        damageEffect.eterDamage = eterDamage;
        damageEffect.poiseDamage = poiseDamage;
        damageEffect.contactPoint = contactPoint;

        damageTarget.characterEffectsManager.ProcessInstantEffect(damageEffect);
    }
    public virtual void EnableDamageCollider()
    {
        // SE O ATAQUE ANTERIOR FOI INTERROMPIDO ANTES DE FECHAR O COLISOR, A LISTA AINDA TERIA OS ALVOS DELE
        // E ESTE ATAQUE NÃO CONSEGUIRIA ACERTAR NINGUÉM QUE JÁ TIVESSE SIDO ATINGIDO
        charactersDamaged.Clear();
        hasPreviousBladePose = false;
        damageCollider.enabled = true;
        SetTrail(true);
    }

    public virtual void DisableDamageCollider()
    {
        damageCollider.enabled = false;
        SetTrail(false);
        charactersDamaged.Clear(); // Possibilita causar dano a um mesmo alvo em ataques diferentes, mas não no mesmo ataque
    }

    private void SetTrail(bool emitindo)
    {
        if (weaponTrail == null)
        {
            WorldCharacterEffectsManager effects = WorldCharacterEffectsManager.instance;
            if (!emitindo || effects == null || effects.weaponTrailMaterial == null || !(damageCollider is BoxCollider box))
                return;
            weaponTrail = WeaponTrail.Criar(box, effects.weaponTrailMaterial, effects.weaponTrailColor);
        }

        weaponTrail.SetEmitindo(emitindo);
    }
}
