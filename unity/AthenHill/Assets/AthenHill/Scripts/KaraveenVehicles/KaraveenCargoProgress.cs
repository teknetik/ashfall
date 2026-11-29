using System;
using System.Collections.Generic;
namespace AthenHill
{
 /// Durable mission state is carried by ordinary story flags, so old saves need no schema migration.
 /// Loaded flags are historical: delivering a crate adds its delivered flag instead of erasing its load record.
 public sealed class KaraveenCargoProgress
 {
  public const int CrateCount=3;
  public const string Prefix="karaveen:mule:first:",AcceptedFlag=Prefix+"accepted",PaidFlag=Prefix+"paid",CancelledFlag=Prefix+"cancelled";
  readonly ISet<string> flags;readonly Action<string> record;
  public KaraveenCargoProgress(ISet<string> flags,Action<string> record=null)
  {this.flags=flags??throw new ArgumentNullException(nameof(flags));this.record=record??(id=>flags.Add(id));}
  public bool Accepted=>Paid||flags.Contains(AcceptedFlag);
  public bool Paid=>flags.Contains(PaidFlag);
  public bool Active=>Accepted&&!Paid;
  public bool LoadedEver(int index)=>Valid(index)&&(Paid||flags.Contains(LoadedFlag(index))||flags.Contains(DeliveredFlag(index)));
  public bool Delivered(int index)=>Valid(index)&&(Paid||flags.Contains(DeliveredFlag(index)));
  public bool OnVehicle(int index)=>LoadedEver(index)&&!Delivered(index);
  public int LoadedCount {get{int count=0;for(int i=0;i<CrateCount;i++)if(OnVehicle(i))count++;return count;}}
  public int DeliveredCount {get{int count=0;for(int i=0;i<CrateCount;i++)if(Delivered(i))count++;return count;}}
  public bool AllLoaded {get{for(int i=0;i<CrateCount;i++)if(!LoadedEver(i))return false;return true;}}
  public bool ReadyToPay=>Accepted&&!Paid&&DeliveredCount==CrateCount;
  public string Signature=>string.Join("",Accepted?"1":"0",Paid?"1":"0",LoadedEver(0)?"1":"0",LoadedEver(1)?"1":"0",LoadedEver(2)?"1":"0",Delivered(0)?"1":"0",Delivered(1)?"1":"0",Delivered(2)?"1":"0");
  public static bool Valid(int index)=>index>=0&&index<CrateCount;
  public static string LoadedFlag(int index)=>Prefix+"loaded:"+index;
  public static string DeliveredFlag(int index)=>Prefix+"delivered:"+index;
  public bool TryAccept(){if(Accepted)return false;flags.Remove(CancelledFlag);record(AcceptedFlag);return true;}
  public bool TryLoad(int index){if(!Active||!Valid(index)||LoadedEver(index))return false;record(LoadedFlag(index));return true;}
  public bool TryUnload(int index){if(!Active||!OnVehicle(index))return false;record(DeliveredFlag(index));return true;}
  /// The callback must commit the money atomically. A failed payment leaves this receipt claimable.
  public bool TryPay(Func<bool> pay){if(!ReadyToPay||pay==null||!pay())return false;record(PaidFlag);return true;}
  public bool TryCancel()
  {
   if(!Active)return false;
   flags.Remove(AcceptedFlag);for(int i=0;i<CrateCount;i++){flags.Remove(LoadedFlag(i));flags.Remove(DeliveredFlag(i));}
   record(CancelledFlag);return true;
  }
 }
}
