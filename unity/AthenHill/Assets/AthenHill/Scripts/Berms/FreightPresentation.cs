using UnityEngine;
using static AthenHill.FreightInvestigation;

namespace AthenHill
{
 public sealed class FreightPresentation : MonoBehaviour
 {
  public GameSession session;
  public FreightPoint workerReader;
  public Health workerHealth;
  public GameObject worker, wreck, clearTrail, repairLamp, cargoCart, loadedCargo, water;
  public Transform routeStart, routeEnd, cartDestination;
  public Animation workerAnimation;
  public AnimationClip idle, walk;
  public Light bearingLight;
  public AudioSource bearingAudio;
  float phase, cartProgress, pingTime, identityPauseUntil;
  bool initialized, rolling, wasWalking, replacementStarted;
  Vector3 cartStart;
  AudioClip ping;

  void Start()
  {
   workerHealth.Died += RecordWorkerDeath;
   cartStart = cargoCart.transform.position;
   ping = AudioClip.Create("Freight bearing ping", 4800, 1, 24000, false);
   var samples = new float[4800];
   for (int i = 0; i < samples.Length; i++)
   {
    float life = (float)i / samples.Length;
    samples[i] = Mathf.Sin(i * 2 * Mathf.PI * 880 / 24000) * Mathf.Sin(life * Mathf.PI) * .3f;
   }
   ping.SetData(samples, 0);
  }

  void OnDestroy()
  {
   if (workerHealth) workerHealth.Died -= RecordWorkerDeath;
   if (ping) Destroy(ping);
  }

  void RecordWorkerDeath()
  {
   session.SetFlag(WorkerDown);
   session.Notify("The worker is down. Its last report is cached at the loading rail.", "Freight");
  }

  void Update()
  {
   if (!session.HasStarted) return;
   bool running = session.HasFlag(Sketch);
   bool repaired = Repaired(session);
   bool down = session.HasFlag(WorkerDown);
   if (running) AssignLane(session);
   bool dust = running && LaneDust(session);
   bool replacement = down && repaired;
   Visible(worker, running && (!down || replacement));
   Visible(wreck, running && down);
   if (replacement && !replacementStarted)
   {
    workerHealth.Restore();
    workerHealth.AdjustIncomingDamage = _ => 0;
    replacementStarted = true;
   }
   Visible(clearTrail, running && !dust && !repaired);
   Visible(repairLamp, running && repaired);
   UpdateWorker(running && (!down || replacement));
   UpdateBearing(running && dust && !repaired);
   bool both = session.HasFlag(SecondDelivery);
   Visible(water, session.HasFlag(FirstDeliveryWater) || both);
   UpdateCart(session.HasFlag(FirstDeliveryCaravan) || both);
  }

  static void Visible(GameObject go, bool value)
  {
   if (go.activeSelf != value) go.SetActive(value);
  }

  void UpdateWorker(bool active)
  {
   if (!active || !session.player || session.State != CityState.Play) return;
   Vector3 facing = session.player.transform.position - worker.transform.position;
   facing.y = 0;
   bool near = facing.sqrMagnitude < 8 && Mathf.Abs(session.player.transform.position.y - worker.transform.position.y) < 3;
   bool paused = Time.time < identityPauseUntil;
   if (near && !session.HasFlag(Conflict) && identityPauseUntil <= 0)
   {
    identityPauseUntil = Time.time + 3;
    paused = true;
   }
   if (paused && Time.time > identityPauseUntil - 2 && near && !session.HasFlag(Conflict))
    workerReader.Use();
   if (!paused && !session.HasFlag(Conflict)) identityPauseUntil = 0;

   Vector3 direction = facing;
   if (!paused)
   {
    Vector3 segment = routeEnd.position - routeStart.position;
    phase = Mathf.Repeat(phase + Time.deltaTime * .9f / Mathf.Max(segment.magnitude, 1), 2);
    float t = 1 - Mathf.Abs(phase - 1);
    Vector3 next = Vector3.Lerp(routeStart.position, routeEnd.position, t);
    direction = next - worker.transform.position;
    // Ground follows the lip of the wash between the authored rail endpoints.
    var ray = next + Vector3.up * 2f + routeStart.right * 1.3f;
    if (Physics.Raycast(ray, Vector3.down, out var hit, 4f, ~0, QueryTriggerInteraction.Ignore))
     next.y = hit.point.y;
    worker.transform.position = next;
   }
   if (direction.sqrMagnitude > .0001f)
    worker.transform.rotation = Quaternion.RotateTowards(worker.transform.rotation, Quaternion.LookRotation(direction), Time.deltaTime * 210);

   bool walking = !paused;
   if (workerAnimation && (walking != wasWalking || !workerAnimation.isPlaying))
   {
    var clip = walking ? walk : idle;
    if (clip) workerAnimation.CrossFade(clip.name, .15f);
   }
   wasWalking = walking;
  }

  void UpdateBearing(bool active)
  {
   bool flash = active && Time.time < pingTime - 2.8f;
   if (bearingLight.enabled != flash) bearingLight.enabled = flash;
   if (!active || Time.time < pingTime || !session.player ||
    Vector3.Distance(session.player.transform.position, bearingLight.transform.position) > 42) return;
   pingTime = Time.time + 3;
   if (ping) bearingAudio.PlayOneShot(ping, session.Settings.Sound.effects);
  }

  void UpdateCart(bool sent)
  {
   if (!initialized)
   {
    // The first frame after Continue already has the saved delivery flags.
    rolling = sent;
    cartProgress = sent ? 1 : 0;
    initialized = true;
   }
   if (!sent)
   {
    rolling = false;
    cartProgress = 0;
   }
   else if (!rolling)
   {
    rolling = true;
    cartProgress = session.reducedMotion ? 1 : 0;
   }
   if (rolling) cartProgress = Mathf.MoveTowards(cartProgress, 1, Time.deltaTime / 7f);
   Visible(cargoCart, cartProgress < 1);
   Visible(loadedCargo, rolling);
   if (cartProgress < 1)
   {
    var position = Vector3.Lerp(cartStart, cartDestination.position, cartProgress);
    if (cargoCart.transform.position != position) cargoCart.transform.position = position;
   }
  }
 }
}
