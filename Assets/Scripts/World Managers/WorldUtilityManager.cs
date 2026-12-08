using UnityEngine;

public class WorldUtilityManager : MonoBehaviour
{
    public static WorldUtilityManager Instance;

    [Header("Layers")]
    [SerializeField] LayerMask characterLayers;
    [SerializeField] LayerMask enviroLayers;

    private void Awake()
    {
        if (Instance == null)
        {
            Instance = this;
        }
        else
        {
            Destroy(gameObject);
        }
    }

    public LayerMask GetCharacterLayers()
    {
        return characterLayers;
    }

    public LayerMask GetEnviroLayers()
    {
        return enviroLayers;
    }

    public bool CanIDamageThisTarget(CharacterGroup attackingCharacter, CharacterGroup targetCharacter)
    {
        if (attackingCharacter == CharacterGroup.Team01)
        {
            switch (targetCharacter)
            {
                case CharacterGroup.Team01: return false;
                case CharacterGroup.Team02: return true;
                default:
                    break;
            }
        }
        else if (attackingCharacter == CharacterGroup.Team02)
        {
            switch (targetCharacter)
            {
                case CharacterGroup.Team01: return true;
                case CharacterGroup.Team02: return false;
                default:
                    break;
            }
        }

        return false;
        
    }

    public float GetAngleOfTarget(Transform characterTransform, Vector3 targetsDirection)
    {
        targetsDirection.y = 0;
        float viewableAngle = Vector3.Angle(characterTransform.forward, targetsDirection);
        Vector3 cross = Vector3.Cross(characterTransform.forward, targetsDirection);

        if (cross.y < 0) viewableAngle = -viewableAngle;

        return viewableAngle;
    }

    public DamageIntensity GetDamageIntensityBasedOnPoiseDamage(float poiseDamage)
    {
        DamageIntensity damageIntensity = DamageIntensity.Ping;

        if(poiseDamage >= 10)
           damageIntensity = DamageIntensity.Light;
        if (poiseDamage >= 30)
            damageIntensity = DamageIntensity.Medium;
        if (poiseDamage >= 70)
            damageIntensity = DamageIntensity.Heavy;
        if (poiseDamage >= 120)
            damageIntensity = DamageIntensity.Colossal;

        return damageIntensity;
    }

    public Vector3 GetRipostingPositionBasedOnWeaponClass(WeaponClass weaponClass)
    {
        // PROVISÓRIO para Critical Strike remastered: mantém o encaixe antigo até revisar .boss/relatorios/86-medida.txt.
        // A chamada ocorre NA VÍTIMA: este vetor posiciona O ATACANTE nos eixos locais dela (ambos se encaram).
        // O menu de medição propõe peitoV - Ry(180) * (mãoA + meia lâmina); confirmar com a arma/avatar do jogo.
        Vector3 position = new Vector3(0.1f, 0, 1.2f);
        switch (weaponClass)
        {
            case WeaponClass.StraightSword:
                // AJUSTE AQUI SE A ANIMAÇÃO DESTA CLASSE PEDIR OUTRA POSIÇÃO.
                break;
            case WeaponClass.Spear:
                // AJUSTE AQUI SE A ANIMAÇÃO DESTA CLASSE PEDIR OUTRA POSIÇÃO.
                break;
            case WeaponClass.MediumShield:
                // AJUSTE AQUI SE A ANIMAÇÃO DESTA CLASSE PEDIR OUTRA POSIÇÃO.
                break;
            case WeaponClass.Fist:
                // AJUSTE AQUI SE A ANIMAÇÃO DESTA CLASSE PEDIR OUTRA POSIÇÃO.
                break;
        }

        return position;
    }
}
