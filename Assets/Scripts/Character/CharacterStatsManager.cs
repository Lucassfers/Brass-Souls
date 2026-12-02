using UnityEngine;

public class CharacterStatsManager : MonoBehaviour
{
    CharacterManager character;
    [Header("Stamina Regeneration")]
    [SerializeField] float staminaRegenerationAmount = 2f;
    private float staminaRegenerationTimer = 0f;
    private float staminaTickTimer = 0f;
    [SerializeField] float staminaRegenerationDelay = 2f;
    [SerializeField] float blockingRegenerationMultiplier = 0.4f;
    [Header("Blocing Absorptions")]

    public float blockingPhysicalAbsorption;
    public float blockingMagicAbsorption;
    public float blockingFireAbsorption;
    public float blockingLightningAbsorption;
    public float blockingEterAbsorption;
    public float blockingStability;

    [Header("Poise")]
    public float totalPoiseDamage;
    public float offensivePoiseBonus;
    public float basePoiseDefense;
    public float defaultPoiseResetTime = 8f;
    public float poiseResetTimer = 0f;


    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    protected virtual void Start()
    {
        
    }

    protected virtual void Update()
    {
        HandlePoiseResetTimer();
        
    }

    public int CalculateHealthBasedOnVitalityLevel(int vitality)
    {
        float health = 0;

        // Atributos editados no Inspector ou carregados do save não geram máximos negativos.
        health = Mathf.Max(0, vitality) * 15f;

        return Mathf.RoundToInt(health);
    }

    public int CalculateStaminaBasedOnEnduranceLevel(int endurance)
    {
        float stamina = 0;

        stamina = Mathf.Max(0, endurance) * 10f;

        return Mathf.RoundToInt(stamina);
    }

    public virtual void RegenerateStamina()
    {
        if (!character.IsOwner) return;

        // STAMINA NÃO DEVE REGENERAR SE ESTIVER USANDO ALGO
        if (character.characterNetworkManager.isSprinting.Value) return;

        if (character.isPerformingAction) return;

        staminaRegenerationTimer += Time.deltaTime;

        if (staminaRegenerationTimer >= staminaRegenerationDelay)
        {
            if (character.characterNetworkManager.currentStamina.Value < character.characterNetworkManager.maxStamina.Value)
            {
                staminaTickTimer += Time.deltaTime;

                if (staminaTickTimer >= 0.1f) // REGENERA 10 DE STAMINA A CADA 0.1 SEGUNDOS, O QUE É 100 DE STAMINA POR SEGUNDOS
                {
                    staminaTickTimer = 0f;
                    // COM O ESCUDO ERGUIDO A STAMINA VOLTA MAIS DEVAGAR (COMO NOS SOULS)
                    float taxa = character.characterNetworkManager.isBlocking.Value ? blockingRegenerationMultiplier : 1f;
                    character.characterNetworkManager.currentStamina.Value += staminaRegenerationAmount * taxa;
                }
            }
        }
    }

    public virtual void ResetStaminaRegenTimer(float previousStaminaAmount, float currentStaminaAmount)
    {
        if (currentStaminaAmount < previousStaminaAmount)
        {
            staminaRegenerationTimer = 0;
        }
    }

    protected virtual void HandlePoiseResetTimer()
    {
        if (poiseResetTimer > 0)
        {
            poiseResetTimer -= Time.deltaTime;
        }
        else
        {
            totalPoiseDamage = 0;
        }
    }
}
