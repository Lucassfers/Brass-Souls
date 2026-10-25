using UnityEngine;
using TMPro;

public class UI_Character_HP_Bar : UI_StatBar
{
    private CharacterManager character;
    private AICharacterManager aiCharacter;
    private PlayerManager playerCharacter;

    [SerializeField] bool displayCharacterNameOnDamage = false;
    [SerializeField] float defaultTimerBeforeBarHides = 3f;
    [SerializeField] float hideTimer = 0f;
    [SerializeField] int currentDamageTaken = 0;
    [SerializeField] TextMeshProUGUI characterName;
    [SerializeField] TextMeshProUGUI characterDamage;
    [HideInInspector] public int oldHealthValue = 0;

    protected override void Awake()
    {
        base.Awake();
        
        character = GetComponentInParent<CharacterManager>();
        
        if (character != null)
        {
            aiCharacter = character as AICharacterManager;
            playerCharacter = character as PlayerManager;
        }
    }

    protected override void Start()
    {
        base.Start();

        gameObject.SetActive(false);
    }

    public override void SetStat(int newValue)
    {
        if (displayCharacterNameOnDamage)
        {
            characterName.enabled = true;

            if (aiCharacter != null)
                characterName.text = aiCharacter.characterName;

            if (playerCharacter != null)
                characterName.text = playerCharacter.playerNetworkManager.characterName.Value.ToString();
        }

        slider.maxValue = character.characterNetworkManager.maxHealth.Value;

        currentDamageTaken = Mathf.RoundToInt(currentDamageTaken + (oldHealthValue - newValue));

        if (currentDamageTaken < 0)
        {
            currentDamageTaken = Mathf.Abs(currentDamageTaken);
            characterDamage.text = "+ " + currentDamageTaken.ToString();
        }
        else
        {
            characterDamage.text = "- " + currentDamageTaken.ToString();
        }

        bool isDamaged = character.characterNetworkManager.currentHealth.Value != character.characterNetworkManager.maxHealth.Value;

        // A BARRA ESCONDIDA REAPARECE NA VIDA ANTERIOR, PARA O RASTRO DE DANO JÁ APARECER NO PRIMEIRO GOLPE
        if (isDamaged && !gameObject.activeSelf)
        {
            slider.value = oldHealthValue;
            gameObject.SetActive(true);
        }

        slider.value = newValue;

        if (isDamaged)
            hideTimer = defaultTimerBeforeBarHides;
    }

    private void Update()
    {
        // A CÂMERA DO JOGADOR NÃO TEM A TAG MainCamera, ENTÃO O Camera.main FICA NULO
        if (PlayerCamera.instance != null)
            transform.LookAt(transform.position + PlayerCamera.instance.cameraObject.transform.forward);

        if (hideTimer > 0)
        {
            hideTimer -= Time.deltaTime;
        }
        else
        {
            gameObject.SetActive(false);
        }
    }

    private void OnDisable()
    {
        currentDamageTaken = 0;
    }
}
