using UnityEngine;
using System.Collections.Generic;

public class WorldGameSessionManager : MonoBehaviour
{
    public static WorldGameSessionManager instance;

    [Header("Player Ativos Na Sessão")]
    public List<PlayerManager> players = new List<PlayerManager>();


    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
        }
        else
        {
            Destroy(gameObject);
        }
    }

    public void AddPlayerToSession(PlayerManager player)
    {
        if (!players.Contains(player))
        {
            players.Add(player);
        }

        // Remove os slots nulos
        for (int i = players.Count -1; i > -1; i--)
        {
            if (players[i] == null)
            {
                players.RemoveAt(i);
            }
        }
    }

    public void RemovePlayerFromActivePlayersList(PlayerManager player)
    {
        if (players.Contains(player))
        {
            players.Remove(player);
        }

        // Remove os slots nulos
        for (int i = players.Count - 1; i > -1; i--)
        {
            if (players[i] == null)
            {
                players.RemoveAt(i);
            }
        }
    }
}
