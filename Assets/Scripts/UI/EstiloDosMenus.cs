using BrassSouls.UI;
using TMPro;
using UnityEngine;

// Fonte e cores dos menus montados por código (Esc e Configurações). Fica em Resources/UI/EstiloDosMenus.asset.
[CreateAssetMenu(menuName = "Brass Souls/Estilo dos Menus")]
public class EstiloDosMenus : ScriptableObject
{
    public const string CaminhoResources = "UI/EstiloDosMenus";

    public TMP_FontAsset fonte;
    public BrassUIPalette paleta;
}
