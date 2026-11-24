using UnityEngine;
using static AthenHill.FreightInvestigation;

namespace AthenHill
{
 public sealed class FreightLoadingJob : MonoBehaviour
 {
  public GameSession session;
  public WorldInteractable loader, retreat;
  public FeralDroid patrolPrefab;
  public Transform patrolPost;
  public GameObject loaded;
  const int Duration = 8;
  const int Payout = 12;
  const string Prefix = "freight:load:";
  const string Offer = "E · Offer to run the loading winch";
  int sortie = -1, checkpoint, shownSeconds = -1;
  float seconds;
  string opened, paid, withdrawn, killed;
  string[] progressKeys;
  FeralDroid patrol;

  bool Has(string key) => session.HasFlag(key);
  bool Active => Has(opened) && !Has(paid) && !Has(withdrawn);

  void OnEnable()
  {
   if (loader) loader.Used += UseLoader;
   if (retreat) retreat.Used += Withdraw;
  }

  void OnDisable()
  {
   if (loader) loader.Used -= UseLoader;
   if (retreat) retreat.Used -= Withdraw;
  }

  void ReadSortie(int current)
  {
   sortie = current;
   string keys = Prefix + current + ":";
   opened = keys + "opened";
   paid = keys + "paid";
   withdrawn = keys + "withdrawn";
   killed = keys + "patrol_down";
   progressKeys = new[] { keys + "two", keys + "four", keys + "six", keys + "ready" };
   checkpoint = 0;
   while (checkpoint < progressKeys.Length && Has(progressKeys[checkpoint])) checkpoint++;
   seconds = checkpoint * 2;
   shownSeconds = -1;
   loader.prompt = Offer;
   PrunePriorSorties(session, Prefix, keys);
   RemovePatrol();
  }

  void Update()
  {
   if (!session.HasStarted || !session.player || !Repaired(session)) return;
   var expedition = session.Expedition;
   if (!expedition) return;
   if (sortie != expedition.Sortie) ReadSortie(expedition.Sortie);

   bool available = expedition.Outside;
   bool active = Active;
   bool loadPaid = Has(paid);
   bool left = Has(withdrawn);
   bool canLoad = available && !loadPaid && !left;
   bool canLeave = available && active;
   if (loader.enabled != canLoad) loader.enabled = canLoad;
   if (retreat.enabled != canLeave) retreat.enabled = canLeave;
   if (loaded.activeSelf != loadPaid) loaded.SetActive(loadPaid);

   if (!active && !loadPaid) return;
   float distance = (loader.transform.position - session.player.transform.position).sqrMagnitude;
   if (!available || distance > 28 * 28)
   {
    if (active) Withdraw();
    else RemovePatrol();
    return;
   }
   if (!Has(killed) && !patrol) SpawnPatrol();
   if (!active) return;
   if (session.State == CityState.Play && distance <= 9)
   {
    seconds = Mathf.Min(Duration, seconds + Time.deltaTime);
    int reached = Mathf.FloorToInt(seconds / 2);
    while (checkpoint < reached) session.SetFlag(progressKeys[checkpoint++]);
   }
   int displayed = Mathf.FloorToInt(seconds);
   if (shownSeconds == displayed) return;
   shownSeconds = displayed;
   loader.prompt = displayed < Duration
    ? $"Loading freight · {displayed}/{Duration} s · stay at the winch"
    : "E · Log loaded freight and collect 12 credits";
  }

  void UseLoader()
  {
   if (!loader.enabled) return;
   if (!Active)
   {
    session.SetFlag(opened);
    session.Notify("Hold by the winch until the pallets lock. A feral patrol is coming down the lane. The red release post lets you leave the load.", "Freight loading");
    return;
   }
   if (seconds < Duration || session.Shop == null) return;
   if (!session.Shop.Grant(null, 0, Payout, out string reason))
   {
    session.Notify(reason, "Freight loading");
    return;
   }
   session.SetFlag(paid);
   session.Notify("Load logged. 12 credits paid for this sortie.", "Freight loading");
  }

  void Withdraw()
  {
   if (!Active) return;
   session.SetFlag(withdrawn);
   RemovePatrol();
   session.Notify("Loading stood down. A new sortie can try another load.", "Freight loading");
  }

  void SpawnPatrol()
  {
   var combat = session.player.GetComponent<PlayerCombat>();
   if (!combat) return;
   patrol = Instantiate(patrolPrefab, patrolPost.position, patrolPost.rotation, transform);
   patrol.displayName = "Feral freight patrol";
   patrol.aggroRadius = Mathf.Max(patrol.aggroRadius, 20);
   var threat = patrol.GetComponent<DroidThreat>();
   if (threat) threat.experience = 0;
   patrol.Bind(combat, session, patrolPost.position);
   patrol.Killed += OnPatrolKilled;
  }

  void OnPatrolKilled(FeralDroid _) => session.SetFlag(killed);

  void RemovePatrol()
  {
   if (!patrol) return;
   patrol.Killed -= OnPatrolKilled;
   patrol.gameObject.SetActive(false);
   Destroy(patrol.gameObject);
   patrol = null;
  }
 }
}
