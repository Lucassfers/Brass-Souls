// BRASS SOULS: registra interatores ativos tambem no editor.
using System.Collections.Generic;
using UnityEngine;
 
// BRASS SOULS: mantem o registro atualizado no editor e durante o jogo.
[ExecuteAlways]
public class ShaderInteractor : MonoBehaviour
{
    public float radius = 1f;
    // BRASS SOULS: altura zero preserva a esfera; valores positivos estendem o volume vertical.
    public float height = 0f;

    // BRASS SOULS: acompanha entradas e saidas de todos os jogadores sem buscas por quadro.
    public static readonly List<ShaderInteractor> All = new List<ShaderInteractor>();

    private void OnEnable()
    {
        if (!All.Contains(this))
            All.Add(this);
    }

    private void OnDisable()
    {
        All.Remove(this);
    }
}