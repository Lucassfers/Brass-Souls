using UnityEngine;

// Na cambalhota, no back step e nos ataques que saem deles, a layer "Action Override" (corpo inteiro)
// passa por cima da "Shield Arm" e o punho dobra o escudo para dentro do antebraço.
// Este behaviour liga a layer "Shield Arm Action" (mesma máscara do braço esquerdo, acima da Action Override)
// enquanto um desses estados toca, mantendo a pose de carregar o escudo.
// Roda no Animator de cada cliente, então não precisa de sincronização de rede.
public class ManterEscudoNoBraco : StateMachineBehaviour
{
    public const string Camada = "Shield Arm Action";
    public const string Tag = "EscudoNoBraco";
    static readonly int HasShield = Animator.StringToHash("hasShield");

    int camada = -2;

    int IndiceDaCamada(Animator animator)
    {
        if (camada == -2) camada = animator.GetLayerIndex(Camada);
        return camada;
    }

    override public void OnStateEnter(Animator animator, AnimatorStateInfo stateInfo, int layerIndex)
    {
        int c = IndiceDaCamada(animator);
        if (c < 0) return;
        animator.SetLayerWeight(c, animator.GetBool(HasShield) ? 1f : 0f);
    }

    override public void OnStateExit(Animator animator, AnimatorStateInfo stateInfo, int layerIndex)
    {
        int c = IndiceDaCamada(animator);
        if (c < 0) return;
        // OnStateExit chega depois do OnStateEnter do estado seguinte: se for outra esquiva
        // (ex.: cambalhota -> ataque rolando), a camada continua ligada.
        if (animator.GetCurrentAnimatorStateInfo(layerIndex).IsTag(Tag)) return;
        animator.SetLayerWeight(c, 0f);
    }
}
