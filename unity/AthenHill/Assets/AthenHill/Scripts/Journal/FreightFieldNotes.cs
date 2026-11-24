using System;
using System.Collections.Generic;
using System.Linq;
using static AthenHill.FreightInvestigation;

namespace AthenHill
{
 public static class FreightFieldNotes
 {
  // The sequence follows the evidence trail. Each entry is unlocked by its own discovery.
  static readonly (string flag,string source,string finding)[] entries =
  {
   (Notebook,"Scavenger’s last page","Three nights, the same worker. Match the two strokes in the drawing to the leaning spar at the survey cairn."),
   (Sketch,"Survey cairn","The notch in the wash aligns with the old loading rail. The pencil marks record a freight route."),
   (Manifest,"Pell’s manifest","Pell found the same stamp in the Node 07 tally. The receiver’s name is missing, but the consignment still has a loading rail."),
   (Conflict,"Worker record","IDENTITY CONFLICT. The worker read the wrist unit as a possible receiver. Its acknowledgement never arrived. The same record explains the pistol. The worker logged the loose sidearm as return freight and took it to the depot on its old shift."),
   (Seals,"Freight box","The consignment held pump seals. The ration court and the Karaveen both use this size."),
   (OrenHeard,"Oren","A dry tap costs the ration court a queue every morning. Bring seals to the court to put it back in service."),
   (CaravanHeard,"Daro","The cart supplies people beyond the Tube network. Bring seals to the goods dock to get it on the road."),
   (FirstDeliveryWater,"Ration court","The first shipment went into the tap. The Karaveen still need the second set."),
   (FirstDeliveryCaravan,"Node 07","The first shipment left on the cart. The ration court still needs the second set."),
   (Maintenance,"Waystation relay","The local bypass released the next consignment and restarted the loading rail."),
   (Listening,"Waystation receiver","A return pulse released the next consignment. It carried no station signature."),
   (SecondDelivery,"Delivery record","Both consignments reached their destinations.")
  };

  public static string Entries(ISet<string> flags)
   =>flags==null?"":string.Join("\n\n",entries.Where(entry=>flags.Contains(entry.flag)).Select(entry=>entry.source+"\n"+entry.finding));

  public static string StampAnswer(ISet<string> flags)
  {
   if(flags==null||!flags.Contains(Sketch))return "";
   if(flags.Contains(Manifest))return "Node 07. Pell matched the mark on the scavenger’s sketch to a consignment in the dock ledger.";
   if(flags.Contains(Conflict))return "The worker’s loading rail and the scavenger’s route share this mark.";
   return "The sketch and the leaning spar share this mark. A dock tally might identify the receiver.";
  }

  public static bool IsDiscovery(string flag)=>entries.Any(entry=>entry.flag==flag);

  public static string Resume(WardSaveData save,string fallback)
  {
   var flags=new HashSet<string>(save.city?.flags??Array.Empty<string>());
   var latest=entries.FirstOrDefault(entry=>entry.flag==save.city?.lastDiscovery&&flags.Contains(entry.flag));
   if(latest.flag==null)latest=entries.LastOrDefault(entry=>flags.Contains(entry.flag));
   if(latest.flag==null)return fallback;
   string lead=ContinueLead(flags);
   if(flags.Contains(WorkerDown)&&!flags.Contains(Conflict))lead="Read the worker’s cached report at the rail.";
   else if(flags.Contains(Manifest)&&!flags.Contains(Conflict))lead="Inspect the loading rail in Pell’s manifest.";

   bool awaitingFirst=flags.Contains(Seals)&&!flags.Contains(FirstDeliveryWater)&&!flags.Contains(FirstDeliveryCaravan);
   bool awaitingSecond=(flags.Contains(Maintenance)||flags.Contains(Listening))&&!flags.Contains(SecondDelivery);
   if(awaitingFirst)
   {
    if(!flags.Contains(OrenHeard))lead="Hear Oren at the ration court.";
    else if(!flags.Contains(CaravanHeard))lead="Find Daro and ask about the Karaveen cart.";
    else lead="Choose the ration taps or the Karaveen cart.";
   }
   if((awaitingFirst||awaitingSecond)&&!HasSeals(save.items))
    lead=HasSeals(save.stash)?"Retrieve the seals from your locker.":"Recover the seals at the loading rail.";

   return latest.source+" · "+(string.IsNullOrEmpty(lead)?fallback:lead);
  }

  static bool HasSeals(ItemStack[] items)=>items!=null&&Array.Exists(items,item=>item?.itemId==SealItem&&item.quantity>0);
 }
}
