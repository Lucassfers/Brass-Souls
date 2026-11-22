using UnityEngine;

public class MeleeWeaponDamageCollider : DamageCollider
{
    [Header("Attacking Character")]
    public CharacterManager characterCausingDamage;

    [Header("Weapon Attack Modifiers")]
    public float light_Attack_01_Modifier;
    public float light_Attack_02_Modifier;
    public float heavy_Attack_01_Modifier;
    public float heavy_Attack_02_Modifier;
    public float charge_Attack_01_Modifier;
    public float charge_Attack_02_Modifier;
    public float running_Attack_01_Modifier;
    public float rolling_Attack_01_Modifier;
    public float backstep_Attack_01_Modifier;

    [Header("Varredura do Golpe")]
    // O TRIGGER SOZINHO PERDE GOLPES: A FÍSICA SÓ CHECA A CADA 0.02s E A LÂMINA CHEGA A ANDAR MAIS DE 1 METRO NESSE TEMPO,
    // ENTÃO ELA PODE ATRAVESSAR O INIMIGO ENTRE DUAS CHECAGENS (PRINCIPALMENTE COLADO NELE).
    // ENQUANTO O COLISOR ESTÁ ABERTO, A LÂMINA É VARRIDA ENTRE A POSE DO QUADRO ANTERIOR E A ATUAL.
    // A VARREDURA TAMBÉM ENXERGA OS COLISORES DO CORPO DO ALVO, QUE NÃO GERAM EVENTO DE TRIGGER POR NÃO TEREM RIGIDBODY
    [SerializeField] LayerMask sweepLayers = ~0;
    [SerializeField] float sweepStepDistance = 0.05f;
    [SerializeField] int maxSweepSteps = 16;

    private BoxCollider bladeCollider;
    private bool hasPreviousBladePose = false;
    private Vector3 previousBladeCenter;
    private Quaternion previousBladeRotation;
    private static readonly Collider[] sweepResults = new Collider[32];

    protected override void Awake()
    {
        base.Awake();

        if (damageCollider == null)
        {
            damageCollider = GetComponent<Collider>();
        }

        bladeCollider = damageCollider as BoxCollider;
        damageCollider.enabled = false;
    }

    private void LateUpdate()
    {
        // NO LATEUPDATE O ANIMATOR JÁ POSICIONOU A ARMA NESTE QUADRO
        if (bladeCollider == null || !bladeCollider.enabled || characterCausingDamage == null)
        {
            hasPreviousBladePose = false;
            return;
        }

        SweepBlade();
    }

    private void SweepBlade()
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

        // AS PONTAS DA LÂMINA SÃO O QUE MAIS SE MOVE, ENTÃO O NÚMERO DE PASSOS VEM DELAS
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
                TryDamageCollider(sweepResults[j]);
            }
        }

        previousBladeCenter = bladeCenter;
        previousBladeRotation = bladeRotation;
    }

    public override void EnableDamageCollider()
    {
        base.EnableDamageCollider();

        hasPreviousBladePose = false;
    }

    protected override void OnTriggerEnter(Collider other)
    {
        TryDamageCollider(other);
    }

    private void TryDamageCollider(Collider other)
    {
        if (characterCausingDamage == null)
            return;

        CharacterManager damageTarget = other.GetComponentInParent<CharacterManager>();

        if (damageTarget != null)
        {
            if (damageTarget == characterCausingDamage)
                return;

            contactPoint = other.gameObject.GetComponent<Collider>().ClosestPointOnBounds(transform.position);


            DamageTarget(damageTarget);
        }
    }

    protected override void GetBlockingDotValue(CharacterManager damageTarget)
    {
        directionFromAttackToDamageTarget = characterCausingDamage.transform.position - damageTarget.transform.position;
        dotValueFromAttackToDamageTarget = Vector3.Dot(directionFromAttackToDamageTarget, damageTarget.transform.forward);
    }

   

    protected override void DamageTarget(CharacterManager damageTarget)
    {
        if (charactersDamaged.Contains(damageTarget))
            return;

        charactersDamaged.Add(damageTarget);

        TakeDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeDamageEffect);
        damageEffect.physicalDamage = physicalDamage;
        damageEffect.magicDamage = magicDamage;
        damageEffect.fireDamage = fireDamage;
        damageEffect.eterDamage = eterDamage;
        damageEffect.contactPoint = contactPoint;
        damageEffect.angleHitFrom = Vector3.SignedAngle(characterCausingDamage.transform.forward, damageTarget.transform.forward, Vector3.up);

        switch (characterCausingDamage.characterCombatManager.currentAttackType)
        {
            case AttackType.LightAttack01:
                ApplyAttackDamageModifiers(light_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.LightAttack02:
                ApplyAttackDamageModifiers(light_Attack_02_Modifier, damageEffect);
                break;
            case AttackType.HeavyAttack01:
                ApplyAttackDamageModifiers(heavy_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.HeavyAttack02:
                ApplyAttackDamageModifiers(heavy_Attack_02_Modifier, damageEffect);
                break;
            case AttackType.ChargedAttack01:
                ApplyAttackDamageModifiers(charge_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.ChargedAttack02:
                ApplyAttackDamageModifiers(charge_Attack_02_Modifier, damageEffect);
                break;
            default:
                break;
        }

        //damageTarget.characterEffectsManager.ProcessInstantEffect(damageEffect);

        if (characterCausingDamage.IsOwner)
        {
            damageTarget.characterNetworkManager.NotifyTheServerOfCharacterDamageServerRpc(damageTarget.NetworkObjectId,
            characterCausingDamage.NetworkObjectId,
            damageEffect.physicalDamage,
            damageEffect.magicDamage,
            damageEffect.fireDamage,
            damageEffect.eterDamage,
            damageEffect.poiseDamage,
            damageEffect.angleHitFrom,
            damageEffect.contactPoint.x,
            damageEffect.contactPoint.y,
            damageEffect.contactPoint.z);
        }

        switch (characterCausingDamage.characterCombatManager.currentAttackType)
        {
            case AttackType.LightAttack01:
                ApplyAttackDamageModifiers(light_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.LightAttack02:
                ApplyAttackDamageModifiers(light_Attack_02_Modifier, damageEffect);
                break;
            case AttackType.HeavyAttack01:
                ApplyAttackDamageModifiers(heavy_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.HeavyAttack02:
                ApplyAttackDamageModifiers(heavy_Attack_02_Modifier, damageEffect);
                break;
            case AttackType.ChargedAttack01:
                ApplyAttackDamageModifiers(charge_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.ChargedAttack02:
                ApplyAttackDamageModifiers(charge_Attack_02_Modifier, damageEffect);
                break;
            case AttackType.RunningAttack01:
                ApplyAttackDamageModifiers(running_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.RollingAttack01:
                ApplyAttackDamageModifiers(rolling_Attack_01_Modifier, damageEffect);
                break;
            case AttackType.BackstepAttack01:
                ApplyAttackDamageModifiers(backstep_Attack_01_Modifier, damageEffect);
                break;
            default:
                break;
        }
    }

    private void ApplyAttackDamageModifiers(float modifier, TakeDamageEffect damage)
    {
        damage.physicalDamage *= modifier;
        damage.magicDamage *= modifier;
        damage.fireDamage *= modifier;
        damage.eterDamage *= modifier;
        damage.poiseDamage *= modifier;


    }
}
