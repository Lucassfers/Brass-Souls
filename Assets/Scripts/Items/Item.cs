using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class Item : ScriptableObject
{
    [Header("Item Information")]
    public string itemName;
    public Sprite itemIcon;

    [TextArea] public string itemDescription;
    public int itemID;
}

