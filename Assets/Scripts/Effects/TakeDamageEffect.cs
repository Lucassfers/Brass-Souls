using UnityEngine;

[CreateAssetMenu(menuName = "Character Effects/Instant Effects/Take Damage")]
public class TakeDamageEffect : InstantCharacterEffect
{
    public float healthDamage;

    public override void ProcessEffect(CharacterManager character)
    {
        CalculateHealthDamage(character);
    }

    private void CalculateHealthDamage(CharacterManager character)
    {
        if (character.IsOwner)
        {
            Debug.Log("CHARACTER IS TAKING: " + healthDamage + " HEALTH DAMAGE");
            character.characterNetworkManager.currentHealth.Value -= healthDamage;
        }
    }
}
