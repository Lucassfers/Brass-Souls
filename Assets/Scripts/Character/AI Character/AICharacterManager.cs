using System.Collections;
using UnityEngine;
using UnityEngine.AI;
using Unity.Netcode;

public class AICharacterManager : CharacterManager
{
    [Header("Character Name")]
    public string characterName = "";

    [HideInInspector] public GameObject dropAoMorrer;   // definido pelo AICharacterSpawner

    [Header("Stats")]
    // O INSPECTOR DO NETCODE NÃO SALVA O VALOR DE UMA NetworkVariable NO PREFAB, ENTÃO A VIDA DA IA É DEFINIDA AQUI
    [SerializeField] int baseMaxHealth = 100;

    [HideInInspector] public AICharacterNetworkManager aiCharacterNetworkManager;
    [HideInInspector] public AICharacterCombatManager aiCharacterCombatManager;
    [HideInInspector] public AICharacterLocomotionManager aiCharacterLocomotionManager;

    [Header("Navmesh Agent")]
    public NavMeshAgent navMeshAgent;

    // DESEMPENHO: O CAMINHO ERA RECALCULADO (CalculatePath, SÍNCRONO) A CADA FixedUpdate EM TODO INIMIGO COM ALVO.
    // AGORA SÓ A CADA repathInterval, OU NA HORA SE O ALVO ANDOU MAIS QUE repathTargetMoveThreshold OU O AGENTE FICOU SEM CAMINHO.
    [SerializeField] float repathInterval = 0.25f;
    [SerializeField] float repathTargetMoveThreshold = 1f;
    private NavMeshPath cachedPath;
    private float nextRepathTime;
    private Vector3 lastRepathDestination;

    public void RepathTo(Vector3 destination)
    {
        if (navMeshAgent == null || !navMeshAgent.enabled || !navMeshAgent.isOnNavMesh)
            return;

        bool targetMoved = (destination - lastRepathDestination).sqrMagnitude > repathTargetMoveThreshold * repathTargetMoveThreshold;
        if (Time.time < nextRepathTime && navMeshAgent.hasPath && !targetMoved)
            return;

        if (cachedPath == null)
            cachedPath = new NavMeshPath();

        navMeshAgent.CalculatePath(destination, cachedPath);
        navMeshAgent.SetPath(cachedPath);
        lastRepathDestination = destination;
        nextRepathTime = Time.time + repathInterval;
    }

    [Header("Current State")]
    [SerializeField] protected AIState currentState;

    [Header("States")]
    public IdleState idle;
    public PursueTargetState pursueTarget;
    public CombatStanceState combatStance;
    public AttackState attack;

    protected override void Awake()
    {
        base.Awake();

        aiCharacterNetworkManager = GetComponent<AICharacterNetworkManager>();
        aiCharacterCombatManager = GetComponent<AICharacterCombatManager>();
        aiCharacterLocomotionManager = GetComponent<AICharacterLocomotionManager>();

        navMeshAgent = GetComponentInChildren<NavMeshAgent>();
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        if (IsOwner)
        {            
            idle = Instantiate(idle);
            pursueTarget = Instantiate(pursueTarget);
            combatStance = Instantiate(combatStance);
            attack = Instantiate(attack);
            currentState = idle;

            // O prefab serializa currentHealth = 0; sem isso a IA nasce sem vida.
            aiCharacterNetworkManager.maxHealth.Value = baseMaxHealth;
            aiCharacterNetworkManager.currentHealth.Value = aiCharacterNetworkManager.maxHealth.Value;
        }

        aiCharacterNetworkManager.currentHealth.OnValueChanged += aiCharacterNetworkManager.CheckHP;
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        aiCharacterNetworkManager.currentHealth.OnValueChanged -= aiCharacterNetworkManager.CheckHP;
    }

    public override IEnumerator ProcessDeathEvent(bool manuallySelectDeathAnimation = false)
    {
        if (IsServer && !isDead.Value && dropAoMorrer != null)
        {
            GameObject drop = Instantiate(dropAoMorrer, transform.position + Vector3.up * 0.05f, Quaternion.Euler(0f, transform.eulerAngles.y, 0f));
            drop.GetComponent<NetworkObject>().Spawn(true);
        }

        return base.ProcessDeathEvent(manuallySelectDeathAnimation);
    }

    protected override void OnEnable()
    {
        base.OnEnable();

        if (characterUIManager.hasFloatingHPBar)
            characterNetworkManager.currentHealth.OnValueChanged += characterUIManager.OnHPChanged;
    }

    protected override void OnDisable()
    {
        base.OnDisable();

        if (characterUIManager.hasFloatingHPBar)
            characterNetworkManager.currentHealth.OnValueChanged -= characterUIManager.OnHPChanged;
    }

    protected override void Update()
    {
        base.Update();

        aiCharacterCombatManager.HandleActionRecovery();
    }

    protected override void FixedUpdate()
    {
        base.FixedUpdate();

        if (IsOwner)
            ProcessStateMachine();
    }

    private void ProcessStateMachine()
    {
        // ANTES - GIRO/COLISAO (2026-10-07): retomava a IA ainda durante a saida do giro.
        // AIState nextState = currentState?.Tick(this);
        AICharacterAnimatorManager aiAnimator = characterAnimatorManager as AICharacterAnimatorManager;
        AIState nextState = aiAnimator != null && aiAnimator.IsPivoting
            ? currentState
            : currentState?.Tick(this);

        if (nextState != null)
        {
            currentState = nextState;
        }

        navMeshAgent.transform.localPosition = Vector3.zero;
        navMeshAgent.transform.localRotation = Quaternion.identity;

        if (aiCharacterCombatManager.currentTarget != null)
        {
            aiCharacterCombatManager.targetsDirection = aiCharacterCombatManager.currentTarget.transform.position - transform.position;
            aiCharacterCombatManager.viewableAngle = WorldUtilityManager.Instance.GetAngleOfTarget(transform, aiCharacterCombatManager.targetsDirection);
            aiCharacterCombatManager.distanceFromTarget = Vector3.Distance(transform.position, aiCharacterCombatManager.currentTarget.transform.position);
        }

        if (navMeshAgent.enabled)
        {
            Vector3 agentDestination = navMeshAgent.destination;
            float remainingDistance = Vector3.Distance(agentDestination, transform.position);

            if (remainingDistance > navMeshAgent.stoppingDistance)
            {
                aiCharacterNetworkManager.isMoving.Value = true;
            }
            else
            {
                aiCharacterNetworkManager.isMoving.Value = false;
            }
        }
        else
        {
            aiCharacterNetworkManager.isMoving.Value = false;
        }
    }

}
