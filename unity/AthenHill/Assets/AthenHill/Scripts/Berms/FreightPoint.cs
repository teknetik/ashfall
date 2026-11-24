using System.Collections.Generic;
using UnityEngine;
using static AthenHill.FreightInvestigation;

namespace AthenHill
{
 public enum FreightAction { Page, Sketch, Worker, Conflict, Seals, Water, Caravan, Maintain, Listen, Lane }

 [RequireComponent(typeof(WorldInteractable))]
 public sealed class FreightPoint : MonoBehaviour
 {
  public FreightAction action;
  public string targetLabel;
  public GameSession session;
  WorldInteractable interaction;
  static readonly List<FreightPoint> Points = new List<FreightPoint>();
  public static FreightPoint Find(FreightAction action) => Points.Find(p => p.action == action);

  void OnEnable()
  {
   interaction = GetComponent<WorldInteractable>();
   interaction.Used += Use;
   Points.Add(this);
   if (session) session.Changed += Refresh;
   Refresh();
  }

  void OnDisable()
  {
   interaction.Used -= Use;
   Points.Remove(this);
   if (session) session.Changed -= Refresh;
  }

  void Refresh()
  {
   if (!session) return;
   bool open = CampDone(session) && Available();
   if (interaction.enabled != open) interaction.enabled = open;
   if (!open) return;
   interaction.prompt = action switch
   {
    FreightAction.Page => "E · Read the scavenger's last page",
    FreightAction.Sketch => "E · Compare the sketch at the cairn",
    FreightAction.Worker => "E · Read the freight worker",
    FreightAction.Conflict => session.HasFlag(WorkerDown) ? "E · Read cached worker report" : "E · Check the loading rail",
    FreightAction.Seals => session.HasFlag(Seals) ? "E · Recover replacement pump seals" : "E · Collect pump seals",
    FreightAction.Water => "E · Give pump seals to the ration court",
    FreightAction.Caravan => "E · Give pump seals to the Karaveen",
    FreightAction.Maintain => "E · Repair the freight relay and release cargo",
    FreightAction.Listen => "E · Listen for acknowledgements and release cargo",
    _ => "E · Read freight lane conditions"
   };
  }

  bool Available() => action switch
  {
   FreightAction.Page => true,
   FreightAction.Sketch => session.HasFlag(Notebook),
   FreightAction.Worker => session.HasFlag(Sketch) && !session.HasFlag(Conflict) && !session.HasFlag(WorkerDown),
   FreightAction.Conflict => session.HasFlag(Sketch) && (session.HasFlag(WorkerDown) || session.HasFlag(Manifest) || session.HasFlag(Conflict)),
   FreightAction.Seals => session.HasFlag(Conflict) && (!session.HasFlag(Seals) || CanRecoverSeals(session)),
   FreightAction.Water or FreightAction.Caravan => CanChooseDelivery(session) ||
    SecondChapter(session) && !session.HasFlag(SecondDelivery) && (session.HasFlag(Maintenance) || session.HasFlag(Listening)) &&
    session.HasFlag(action == FreightAction.Water ? FirstDeliveryCaravan : FirstDeliveryWater),
   FreightAction.Maintain or FreightAction.Listen => SecondChapter(session) && !session.HasFlag(Maintenance) && !session.HasFlag(Listening),
   _ => session.HasFlag(Sketch)
  };

  public void Use()
  {
   if (!session || !CampDone(session) || !Available()) return;
   switch (action)
   {
    case FreightAction.Page:
     session.SetFlag(Notebook);
     session.Notify(PageText, "Scavenger's notebook");
     break;
    case FreightAction.Sketch:
     var spar = Find(FreightAction.Lane);
     if (!session.HasFlag(Sketch) && spar && session.player && session.follow &&
      !SketchFacesSpar(session.player.transform.position, Quaternion.Euler(0, session.follow.yaw, 0) * Vector3.forward, spar.transform.position))
     {
      session.Notify("From the cairn, face the leaning freight spar west-northwest. The sketch beside the last page is in J → Ward Notes.", "Freight survey");
      return;
     }
     session.SetFlag(Sketch);
     session.Notify("The drawing matches the leaning spar and wash notch. Follow the worker's trail west from here, or show Pell the mark beside the sketch.", "Freight survey");
     break;
    case FreightAction.Worker:
    case FreightAction.Conflict:
     session.SetFlag(Conflict);
     session.Notify(ConflictText + " " + SidearmReceipt + " Manual release at the seal box.", action == FreightAction.Worker ? "Freight worker" : "Loading rail");
     break;
    case FreightAction.Seals:
     if (session.HasFlag(Seals)) RecoverSeals(session);
     else if (TakeSeals(session, Seals))
      session.Notify("One set of pump seals. Hear Oren at the ration court and Daro of the Karaveen before you decide where it goes.", "Freight");
     break;
    case FreightAction.Water:
    case FreightAction.Caravan:
     MakeDelivery(session, action == FreightAction.Water);
     break;
    case FreightAction.Maintain:
     if (TakeSeals(session, Maintenance))
      session.Notify("Local bypass holding. The loading worker is back on its circuit. The relay released a second set of seals.", "Waystation freight relay");
     break;
    case FreightAction.Listen:
     if (TakeSeals(session, Listening))
      session.Notify("A return pulse came back without a station signature. The local latch opened on the next retry. Take the second set of seals.", "Waystation freight relay");
     break;
    case FreightAction.Lane:
     session.Notify(LaneForecast(session), "Freight lane");
     break;
   }
   Refresh();
  }
 }
}
