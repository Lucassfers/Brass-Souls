using System.Collections.Generic;
using UnityEngine;

// Marca malhas de água para o WaterRippleSystem.
public class SuperficieDeAgua : MonoBehaviour
{
    public static readonly List<SuperficieDeAgua> Instancias = new List<SuperficieDeAgua>();
    public MeshFilter meshFilter;
    public MeshRenderer meshRenderer;

    void Reset()
    {
        PreencherComponentes();
    }

    void OnEnable()
    {
        PreencherComponentes();
        if (!Instancias.Contains(this)) Instancias.Add(this);
    }

    void OnDisable()
    {
        Instancias.Remove(this);
    }

    void PreencherComponentes()
    {
        if (meshFilter == null) meshFilter = GetComponent<MeshFilter>();
        if (meshRenderer == null) meshRenderer = GetComponent<MeshRenderer>();
    }
}
