using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class CharacterEffectsManager : MonoBehaviour
{
    CharacterManager character;

    [Header("VFX")]
    [SerializeField] GameObject bloodSplatterVFX;
    [SerializeField] GameObject criticalBloodSplatterVFX;

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    public virtual void ProcessInstantEffect(InstantCharacterEffect effect)
    {
        effect.ProcessEffect(character);
    }

    public void PlayBloodSplatterVFX(Vector3 contactPoint)
    {
        if (bloodSplatterVFX != null)
        {
            GameObject bloodSplatter = Instantiate(bloodSplatterVFX, contactPoint, Quaternion.identity);
        }
        else
        {
            GameObject bloodSplatter = Instantiate(WorldCharacterEffectsManager.instance.bloodSplatterVFX, contactPoint, Quaternion.identity);
        }

        PlayOneShotVFX(WorldCharacterEffectsManager.instance.hitImpactVFX, contactPoint, WorldCharacterEffectsManager.instance.hitImpactScale);
    }

    [SerializeField] float atrasoDaAlma = 1.8f; // ESPERA O CORPO CAIR ANTES DA ALMA SUBIR

    public void PlayDeathVFX()
    {
        StartCoroutine(SoltarAlma());
    }

    private IEnumerator SoltarAlma()
    {
        yield return new WaitForSeconds(atrasoDaAlma);
        GameObject prefab = WorldCharacterEffectsManager.instance.deathVFX;
        if (prefab == null)
            yield break;
        Transform ponto = character.characterCombatManager.lockOnTransform;
        Vector3 posicao = ponto != null ? ponto.position : transform.position + Vector3.up;
        // USA A ROTAÇÃO DO PREFAB (CONE APONTADO PARA CIMA); IDENTITY MANDAVA A ALMA PARA O LADO
        Destroy(Instantiate(prefab, posicao, prefab.transform.rotation), 6f);
    }

    public static void PlayOneShotVFX(GameObject prefab, Vector3 position, float scale = 1f)
    {
        if (prefab == null)
            return;
        GameObject vfx = Instantiate(prefab, position, Quaternion.identity);
        vfx.transform.localScale *= scale;
        Destroy(vfx, 6f);
    }

    public void PlayBlockSparksVFX(Vector3 contactPoint)
    {
        GameObject effect = WorldCharacterEffectsManager.instance.blockSparksVFX;
        if (effect != null)
        {
            GameObject sparks = Instantiate(effect, contactPoint, Quaternion.identity);
            Destroy(sparks, 3f);
        }
    }

    // AVISO DE PARRY (ESTILO SEKIRO): BRILHO + "SHING" NA LÂMINA UM POUCO ANTES DO GOLPE APARÁVEL ACERTAR.
    // CHAMADO ONDE A ANIMAÇÃO DE ATAQUE TOCA (DONO E CÓPIAS REMOTAS), ENTÃO TODO CLIENTE VÊ.
    const float antecedenciaDoAviso = 0.4f;
    const float somAntesDoBrilho = 0.15f; // O "SHING" CRESCE ATÉ O PICO EM ~0,25 s
    Coroutine avisoDeParry;

    public void AgendarAvisoDeParry()
    {
        if (!(character is AICharacterManager) || WorldCharacterEffectsManager.instance == null ||
            WorldCharacterEffectsManager.instance.parryTellVFX == null)
            return;

        if (avisoDeParry != null)
            StopCoroutine(avisoDeParry);
        avisoDeParry = StartCoroutine(AvisoDeParry());
    }

    private IEnumerator AvisoDeParry()
    {
        // O CrossFade SÓ APARECE NO ANIMATOR NO QUADRO SEGUINTE
        yield return null;

        int camada = character.animator.GetLayerIndex("Action Override");
        if (camada < 0)
            yield break;

        AnimatorClipInfo[] clipes = character.animator.IsInTransition(camada)
            ? character.animator.GetNextAnimatorClipInfo(camada)
            : character.animator.GetCurrentAnimatorClipInfo(camada);
        if (clipes.Length == 0)
            yield break;

        float momentoDoGolpe = -1f;
        foreach (AnimationEvent evento in clipes[0].clip.events)
        {
            if (evento.functionName.StartsWith("Open") && evento.functionName.EndsWith("DamageCollider"))
            {
                momentoDoGolpe = evento.time;
                break;
            }
        }
        if (momentoDoGolpe < 0f)
            yield break;

        float brilhoEm = Mathf.Max(0.05f, momentoDoGolpe - antecedenciaDoAviso) - Time.deltaTime;
        float somEm = Mathf.Max(0f, brilhoEm - somAntesDoBrilho);

        yield return new WaitForSeconds(somEm);
        if (!AindaAparavel())
            yield break;
        character.characterSoundFXManager.PlaySoundFX(WorldSoundFXManager.instance.parryTellSFX, .6f, true, .04f);

        yield return new WaitForSeconds(brilhoEm - somEm);
        if (!AindaAparavel())
            yield break;

        WorldCharacterEffectsManager efeitos = WorldCharacterEffectsManager.instance;
        BoxCollider lamina = null;
        DamageCollider arma = character.GetComponentInChildren<EnemySwordDamageCollider>(true);
        if (arma != null)
            lamina = arma.GetComponent<BoxCollider>();

        GameObject brilho;
        if (lamina != null)
        {
            // PRESO À LÂMINA PARA ACOMPANHAR O MOVIMENTO DA ESPADA
            brilho = Instantiate(efeitos.parryTellVFX, lamina.transform);
            brilho.transform.localPosition = lamina.center;
            brilho.transform.localRotation = Quaternion.identity;
            float escalaPai = Mathf.Max(0.0001f, lamina.transform.lossyScale.x);
            brilho.transform.localScale = Vector3.one * (efeitos.parryTellScale / escalaPai);
        }
        else
        {
            Transform peito = character.characterCombatManager.lockOnTransform;
            brilho = Instantiate(efeitos.parryTellVFX, peito != null ? peito.position : transform.position + Vector3.up * 1.3f, Quaternion.identity);
            brilho.transform.localScale *= efeitos.parryTellScale;
        }
        Destroy(brilho, 2f);
    }

    private bool AindaAparavel()
    {
        return character != null && !character.isDead.Value && character.characterNetworkManager.isParryable.Value;
    }

    public void PlayCriticalBloodSplatterVFX(Vector3 position)
    {
        GameObject effect = criticalBloodSplatterVFX != null ? criticalBloodSplatterVFX :
            WorldCharacterEffectsManager.instance.criticalBloodSplatterVFX;
        if (effect != null)
            Instantiate(effect, position, Quaternion.identity);
    }
}
