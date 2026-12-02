using UnityEngine;
using Unity.Netcode;
using System.Collections.Generic;

public class CharacterAnimatorManager : MonoBehaviour
{
    CharacterManager character;

    int vertical;
    int horizontal;

    [Header("Flags")]
    public bool applyRootMotion = false;

    [Header("Damage Animations")]
    public string lastDamageAnimationPlayed;

    // PING HIT REACTIONS
    [SerializeField] string hit_Forward_Ping_01 = "Hit_Forward_Ping_01";
    [SerializeField] string hit_Forward_Ping_02 = "Hit_Forward_Ping_02";

    [SerializeField] string hit_Backward_Ping_01 = "Hit_Backward_Ping_01";
    [SerializeField] string hit_Backward_Ping_02 = "Hit_Backward_Ping_02";

    [SerializeField] string hit_Left_Ping_01 = "Hit_Left_Ping_01";
    [SerializeField] string hit_Left_Ping_02 = "Hit_Left_Ping_02";
    
    [SerializeField] string hit_Right_Ping_01 = "Hit_Right_Ping_01";
    [SerializeField] string hit_Right_Ping_02 = "Hit_Right_Ping_02";

    public List<string> forward_Ping_Damage = new List<string>();
    public List<string> backward_Ping_Damage = new List<string>();
    public List<string> left_Ping_Damage = new List<string>();
    public List<string> right_Ping_Damage = new List<string>();

    // MEDIUM HIT REACTIONS
    [SerializeField] string hit_Forward_Medium_01 = "Hit_Forward_Medium_01";
    [SerializeField] string hit_Forward_Medium_02 = "Hit_Forward_Medium_02";

    [SerializeField] string hit_Backward_Medium_01 = "Hit_Backward_Medium_01";
    [SerializeField] string hit_Backward_Medium_02 = "Hit_Backward_Medium_02";

    [SerializeField] string hit_Left_Medium_01 = "Hit_Left_Medium_01";
    [SerializeField] string hit_Left_Medium_02 = "Hit_Left_Medium_02";
    
    [SerializeField] string hit_Right_Medium_01 = "Hit_Right_Medium_01";
    [SerializeField] string hit_Right_Medium_02 = "Hit_Right_Medium_02";

    public List<string> forward_Medium_Damage = new List<string>();
    public List<string> backward_Medium_Damage = new List<string>();
    public List<string> left_Medium_Damage = new List<string>();
    public List<string> right_Medium_Damage = new List<string>();

    // NOVO - HIT-STOP (2026-11-16): antes nao existia; o golpe atravessava o alvo sem peso.
    // Congela a animacao por um instante. Roda local em cada cliente (o dano chega a todos por ClientRpc).
    private float hitStopEndTime;

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();

        vertical = Animator.StringToHash("Vertical");
        horizontal = Animator.StringToHash("Horizontal");
    } 

    protected virtual void Start()
    {
        forward_Ping_Damage.Add(hit_Forward_Ping_01);
        forward_Ping_Damage.Add(hit_Forward_Ping_02);

        backward_Ping_Damage.Add(hit_Backward_Ping_01);
        backward_Ping_Damage.Add(hit_Backward_Ping_02);

        left_Ping_Damage.Add(hit_Left_Ping_01);
        left_Ping_Damage.Add(hit_Left_Ping_02);

        right_Ping_Damage.Add(hit_Right_Ping_01);
        right_Ping_Damage.Add(hit_Right_Ping_02);

        forward_Medium_Damage.Add(hit_Forward_Medium_01);
        forward_Medium_Damage.Add(hit_Forward_Medium_02);

        backward_Medium_Damage.Add(hit_Backward_Medium_01);
        backward_Medium_Damage.Add(hit_Backward_Medium_02);

        left_Medium_Damage.Add(hit_Left_Medium_01);
        left_Medium_Damage.Add(hit_Left_Medium_02);

        right_Medium_Damage.Add(hit_Right_Medium_01);
        right_Medium_Damage.Add(hit_Right_Medium_02);
    }

    // NOVO - HIT-STOP (2026-11-16): chamado pelo TakeDamageEffect em quem bateu e em quem apanhou.
    public void HitStop(float duration)
    {
        hitStopEndTime = Time.time + duration;
        character.animator.speed = 0f;
    }

    // NOVO - HIT-STOP (2026-11-16): devolve a velocidade quando o tempo acaba. Timer no Update em vez de corrotina:
    // se o personagem for desativado no meio do hit-stop, a velocidade volta sozinha ao reativar.
    protected virtual void Update()
    {
        if (character.animator.speed == 0f && Time.time >= hitStopEndTime)
            character.animator.speed = 1f;
    }

    public string GetRandomAnimationFromList(List<string> animationList)
    {
        List<string> finalList = new List<string>();

        foreach (var item in animationList)
        {
            finalList.Add(item);
        }

        finalList.Remove(lastDamageAnimationPlayed);

        for (int i = finalList.Count -1; i > -1; i--)
        {
            if (finalList[i] == null)
            {
                finalList.RemoveAt(i);
            }
        }

        int randomValue = Random.Range(0, finalList.Count);

        return finalList[randomValue];
    }

    public void UpdateAnimatorMovementParameters(float horizontalMovement, float verticalMovement, bool isSprinting = false)
    {
        // atualize os parâmetros do animator com base nos valores de horizontal e vertical
        // você pode usar esses valores para controlar as animações de movimento do personagem
        float snappedHorizontal;
        float snappedVertical;

        // if (isSprinting)
        // {
        //     snappedVertical = 2;
        // }
        //character.animator.SetFloat(horizontal, snappedHorizontal, 0.1f, Time.deltaTime);
        //character.animator.SetFloat(vertical, snappedVertical, 0.1f, Time.deltaTime);
       

       if (horizontalMovement > 0f && horizontalMovement <= 0.5f)
        {
            snappedHorizontal = 0.5f;
        }
        else if (horizontalMovement > 0.5f && horizontalMovement <= 1f)
        {
            snappedHorizontal = 1f;
        }
        else if (horizontalMovement < 0f && horizontalMovement >= -0.5f)
        {
            snappedHorizontal = -0.5f;
        }
        else if (horizontalMovement < -0.5f && horizontalMovement >= -1f)
        {
            snappedHorizontal = -1f;
        }
        else
        {
            snappedHorizontal = 0f;
        }

        if (verticalMovement > 0f && verticalMovement <= 0.5f)
        {
            snappedVertical = 0.5f;
        }
        else if (verticalMovement > 0.5f && verticalMovement <= 1f)
        {
            snappedVertical = 1f;
        }
        else if (verticalMovement < 0f && verticalMovement >= -0.5f)
        {
            snappedVertical = -0.5f;
        }
        else if (verticalMovement < -0.5f && verticalMovement >= -1f)
        {
            snappedVertical = -1f;
        }
        else
        {
            snappedVertical = 0f;
        }

        
        if (isSprinting)
        {
            snappedVertical = 2;
        }

        character.animator.SetFloat(horizontal, snappedHorizontal, 0.1f, Time.deltaTime);
        character.animator.SetFloat(vertical, snappedVertical, 0.1f, Time.deltaTime);
       
    }

    public virtual void PlayTargetActionAnimation(
        string targetAnimation, 
        bool isPerformingAction, 
        bool applyRootMotion = true, 
        bool canRotate = false, 
        bool canMove = false)

        
    {
        this.applyRootMotion = applyRootMotion;
        character.animator.CrossFade(targetAnimation, 0.2f, -1, 0f); // início explícito: repetir a mesma ação (ex.: esquiva encadeada) reinicia o estado
        // PODE SER USADO PARA PARAR O MOVIMENTO DO PERSONAGEM QUANDO ELE ESTIVER REALIZANDO UMA AÇÃO
        // EX: SE VOCE RECEBER DANO, E COMEÇAR A FAZER UMA ANIMAÇÃO DE DANO
        // ESSA FLAG VAI FICAR TRUE SE VOCÊ ESTIVER STUNADO 
        // NOS PODEMOS CHECAR ISSO ANTES DE PERMITIR QUE O PERSONAGEM SE MOVA
        character.isPerformingAction = isPerformingAction;
        character.characterLocomotionManager.canRotate = canRotate;
        character.characterLocomotionManager.canMove = canMove;

        character.characterNetworkManager.NotifyTheServerOFActionAnimationServerRpc(NetworkManager.Singleton.LocalClientId, targetAnimation, applyRootMotion);

        
    }

    public virtual void PlayTargetActionAnimationInstantly(string targetAnimation, bool isPerformingAction,
        bool applyRootMotion = true, bool canRotate = false, bool canMove = false)
    {
        this.applyRootMotion = applyRootMotion;
        character.animator.Play(targetAnimation, -1, 0f);
        character.isPerformingAction = isPerformingAction;
        character.characterLocomotionManager.canRotate = canRotate;
        character.characterLocomotionManager.canMove = canMove;

        // A INTERRUPÇÃO NÃO PASSA PELO EVENTO QUE FECHA A ARMA.
        if (character is AICharacterManager aiCharacter)
            aiCharacter.aiCharacterCombatManager.CloseAllDamageColliders();

        character.characterNetworkManager.NotifyTheServerOfInstantActionAnimationServerRpc(
            NetworkManager.Singleton.LocalClientId, targetAnimation, applyRootMotion);
    }

    // CAMADA "Upperbody Override" (MÁSCARA UPPERBODY): AS PERNAS CONTINUAM NA LOCOMOÇÃO.
    // NÃO ALTERA FLAGS DE AÇÃO; O ESTADO VOLTA SOZINHO PARA "Empty" PELO EXIT TIME.
    const string UpperBodyLayer = "Upperbody Override";
    string upperBodyAnimation;
    float upperBodyStartTime = -100f;

    public void PlayUpperBodyAnimationLocally(string targetAnimation)
    {
        int layer = character.animator.GetLayerIndex(UpperBodyLayer);
        if (layer < 0)
            return;

        upperBodyAnimation = targetAnimation;
        upperBodyStartTime = Time.time;
        character.animator.CrossFade(targetAnimation, 0.05f, layer, 0f);
    }

    public void PlayUpperBodyAnimation(string targetAnimation)
    {
        PlayUpperBodyAnimationLocally(targetAnimation);
        character.characterNetworkManager.NotifyTheServerOfUpperBodyAnimationServerRpc(
            NetworkManager.Singleton.LocalClientId, targetAnimation);
    }

      public virtual void PlayTargetAttackActionAnimation(
        WeaponItem weapon,
        AttackType attackType,
        string targetAnimation, 
        bool isPerformingAction, 
        bool applyRootMotion = true, 
        bool canRotate = false, 
        bool canMove = false)
    {
        character.characterCombatManager.currentAttackType = attackType;
        character.characterCombatManager.lastAttackAnimationPerformed = targetAnimation;

        if (weapon != null)
            UpdateAnimatorController(weapon.weaponAnimator);

        this.applyRootMotion = applyRootMotion;
        character.animator.CrossFade(targetAnimation, 0.2f, -1, 0f); // início explícito: repetir a mesma ação (ex.: esquiva encadeada) reinicia o estado
        character.isPerformingAction = isPerformingAction;
        character.characterLocomotionManager.canRotate = canRotate;
        character.characterLocomotionManager.canMove = canMove;

        character.characterNetworkManager.NotifyTheServerOFAttackActionAnimationServerRpc(NetworkManager.Singleton.LocalClientId, targetAnimation, applyRootMotion);
        character.characterEffectsManager.AgendarAvisoDeParry();

        
    }

    public void UpdateAnimatorController(AnimatorOverrideController weaponController)
    {
        if (weaponController == null)
            return;

        // PARRY (2026-12-01): o clique do Mouse 2 liga o parry e a guarda no mesmo frame; o estado de guarda
        // (ToggleBlockingController) troca o controller e isso reinicia TODAS as camadas, matando o Parry_01
        // que acabou de começar. Mesmo controller: não reatribui. Controller diferente: devolve a animação
        // da camada Upperbody Override no mesmo ponto.
        if (character.animator.runtimeAnimatorController == weaponController)
            return;

        int layer = character.animator.GetLayerIndex(UpperBodyLayer);
        int stateHash = 0;
        float normalizedTime = 0f;
        if (layer >= 0)
            CaptureUpperBodyState(layer, weaponController, out stateHash, out normalizedTime);

        character.animator.runtimeAnimatorController = weaponController;

        if (stateHash != 0)
            character.animator.Play(stateHash, layer, normalizedTime);
    }

    void CaptureUpperBodyState(int layer, RuntimeAnimatorController next, out int stateHash, out float normalizedTime)
    {
        stateHash = 0;
        normalizedTime = 0f;
        Animator animator = character.animator;
        // Pedido feito neste mesmo frame tem prioridade: o StateInfo ainda mostra o estado anterior.
        bool requestedThisFrame = !string.IsNullOrEmpty(upperBodyAnimation) && upperBodyStartTime == Time.time;

        if (!requestedThisFrame)
        {
            bool inTransition = animator.IsInTransition(layer);
            AnimatorStateInfo info = inTransition
                ? animator.GetNextAnimatorStateInfo(layer) : animator.GetCurrentAnimatorStateInfo(layer);
            // Saindo para o Empty: nada a restaurar (não re-toca o estado que está terminando).
            if (inTransition && info.IsName(UpperBodyLayer + ".Empty"))
                return;
            if (!info.IsName(UpperBodyLayer + ".Empty") && info.normalizedTime < 1f && info.length > 0f)
            {
                stateHash = info.fullPathHash;
                normalizedTime = info.normalizedTime;
                return;
            }
        }

        // O CrossFade pedido ainda não aparece no StateInfo: usa o pedido guardado.
        if (string.IsNullOrEmpty(upperBodyAnimation))
            return;

        float length = 0f;
        foreach (AnimationClip clip in next.animationClips)
        {
            if (clip != null && clip.name == upperBodyAnimation)
            {
                length = clip.length;
                break;
            }
        }

        float elapsed = Time.time - upperBodyStartTime;
        if (length <= 0f || elapsed >= length)
            return;

        stateHash = Animator.StringToHash(UpperBodyLayer + "." + upperBodyAnimation);
        normalizedTime = elapsed / length;
    }

     public virtual void EnableCanDoCombo()
    {

    }

    public virtual void DisableCanDoCombo()
    {

    }
}
