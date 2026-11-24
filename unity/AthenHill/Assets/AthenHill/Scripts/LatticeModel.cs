using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace AthenHill
{
 [Serializable]
 public sealed class LatticeState
 {
  public bool bootSeen;
  public string[] unlockedModules,activeModules,loadedPrograms,scannedIds;
 }

 public sealed class LatticeModel:IDisposable
 {
  public const string EmpPulse="emp_pulse",NanoOvercharge="nano_overcharge",FieldScan="field_scan_ping",NanoRepair="nano_repair";
  readonly CharacterModel character;
  readonly ShopModel pack;
  readonly Func<int> capacity;
  readonly HashSet<string> installed=new HashSet<string>(StringComparer.Ordinal);
  readonly HashSet<string> enabled=new HashSet<string>(StringComparer.Ordinal);
  readonly HashSet<string> programs=new HashSet<string>(StringComparer.Ordinal);
  readonly HashSet<string> online=new HashSet<string>(StringComparer.Ordinal);
  readonly HashSet<string> discoveries=new HashSet<string>(StringComparer.Ordinal);
  readonly Dictionary<string,LatticeModule> modules;
  readonly LatticeModule[] priorityOrder;

  public IReadOnlyList<LatticeModule> Modules {get;}
  public bool BootSeen {get;private set;}
  public int CapacityUsed {get;private set;}
  public int CapacityMax {get;private set;}
  public int SensorRange=>36+Mathf.FloorToInt(character?.Stat("latticeSignalRange")??0);
  public event Action Changed;

  public LatticeModel(CharacterModel character,ShopModel pack,LatticeCatalog catalog)
   :this(catalog?.modules,pack,()=>Mathf.FloorToInt(character?.Stat("latticeCapacity")??0))
  {
   this.character=character;
   if(character!=null)character.Changed+=OnHardwareChanged;
  }

  public LatticeModel(IEnumerable<LatticeModule> definitions,ShopModel pack,Func<int> capacity)
  {
   this.pack=pack;this.capacity=capacity;
   modules=new Dictionary<string,LatticeModule>(StringComparer.Ordinal);
   foreach(var entry in definitions??Array.Empty<LatticeModule>())
    if(entry!=null&&!string.IsNullOrEmpty(entry.id)&&!modules.ContainsKey(entry.id))modules.Add(entry.id,entry);
   Modules=modules.Values.ToArray();
   priorityOrder=Modules.OrderByDescending(m=>m.priority).ThenBy(m=>m.id,StringComparer.Ordinal).ToArray();
   Restore(null,false);
  }

  public void Dispose(){if(character!=null)character.Changed-=OnHardwareChanged;}

  public LatticeModule Definition(string id)=>id!=null&&modules.TryGetValue(id,out var module)?module:null;
  public bool Installed(string id)=>installed.Contains(id);
  public bool Enabled(string id)=>enabled.Contains(id)||programs.Contains(id);
  public bool Online(string id)=>online.Contains(id);
  public bool Has(LatticeCapability capability)=>Tier(capability)>0;

  public int Tier(LatticeCapability capability)
  {
   if(capability==LatticeCapability.None)return 0;
   int tier=0;
   foreach(var id in online)
   {
    var module=modules[id];
    if(module.capability==capability||
       (capability==LatticeCapability.Minimap&&module.capability==LatticeCapability.ThreatAnalysis))
     tier=Math.Max(tier,module.tier);
   }
   return tier;
  }

  public bool TryInstall(string id,out string reason)
  {
   var module=Definition(id);
   if(module==null){reason="Unknown Lattice module.";return false;}
   if(Installed(id)){reason="This software is already installed.";return false;}
   if(!string.IsNullOrEmpty(module.requiredDiscovery)&&!HasDiscovery(module.requiredDiscovery))
   {reason="No compatible signal on file.";return false;}
   bool chipRequired=!string.IsNullOrEmpty(module.chipItemId);
   if(chipRequired&&(pack==null||pack.Quantity(module.chipItemId)<1))
   {
    var chip=pack?.Spec(module.chipItemId);
    reason=chip?.HasTag("field_supply_only")==true?$"Tamsin stocks the {chip.name} at Field Supply.":$"Carry the {chip?.name??"installation chip"} to install this module.";
    return false;
   }
   if(!chipRequired&&string.IsNullOrEmpty(module.requiredDiscovery))
   {reason="No installation source available.";return false;}
   if(!string.IsNullOrEmpty(module.requiredModule)&&!Installed(module.requiredModule))
   {reason=$"Install {Definition(module.requiredModule)?.label??module.requiredModule} first.";return false;}
   if(chipRequired&&!pack.TryApply(new[]{new KeyValuePair<string,int>(module.chipItemId,-1)},0,out reason))return false;
   installed.Add(id);
   reason="Installed. Enable it to reserve capacity.";
   Changed?.Invoke();
   return true;
  }

  public bool TrySetEnabled(string id,bool value,out string reason)
  {
   var module=Definition(id);
   if(module==null||!Installed(id)){reason="Module not installed.";return false;}
   var requested=module.kind==LatticeModuleKind.Program?programs:enabled;
   if(requested.Contains(id)==value){reason=Status(id);return true;}
   if(value)
   {
    int shortfall=Cost(module)-(CapacityMax-CapacityUsed);
    if(shortfall>0){reason=CapacityReason(shortfall);return false;}
    requested.Add(id);
   }
   else requested.Remove(id);
   Reconcile();
   reason=Status(id);
   Changed?.Invoke();
   return true;
  }

  public string Status(string id)
  {
   if(!Installed(id))return "Module not installed.";
   var module=Definition(id);
   if(module==null)return "Software unavailable.";
   if(!Enabled(id))return module.kind==LatticeModuleKind.Program?"Program unloaded.":"Module disabled.";
   if(Online(id))return "Online.";
   return CapacityReason(Math.Max(1,Cost(module)-(CapacityMax-CapacityUsed)));
  }

  static string CapacityReason(int shortfall)=>$"Needs {shortfall} more capacity.";
  static int Cost(LatticeModule module)=>Math.Max(0,module.capacityCost);

  void OnHardwareChanged()
  {
   // Capacity is derived from committed character stats. Changes to the rest of the pack
   // do not need to rebuild the device interface.
   if(CurrentCapacity()==CapacityMax)return;
   Reconcile();
   Changed?.Invoke();
  }

  int CurrentCapacity()=>Math.Max(0,capacity?.Invoke()??0);
  void Reconcile()
  {
   CapacityMax=CurrentCapacity();
   CapacityUsed=0;
   online.Clear();
   foreach(var module in priorityOrder)
   {
    bool requested=module.kind==LatticeModuleKind.Program?programs.Contains(module.id):enabled.Contains(module.id);
    if(!requested||!Installed(module.id))continue;
    int cost=Cost(module);
    if(cost>CapacityMax-CapacityUsed)continue;
    CapacityUsed+=cost;
    online.Add(module.id);
   }
  }

  public bool MarkBootSeen()
  {
   if(BootSeen)return false;
   BootSeen=true;Changed?.Invoke();return true;
  }

  public bool HasDiscovery(string id)=>discoveries.Contains(id);
  public bool Discover(string id)
  {
   if(string.IsNullOrWhiteSpace(id)||!discoveries.Add(id))return false;
   Changed?.Invoke();return true;
  }

  static string[] CaptureIds(HashSet<string> ids)=>ids.OrderBy(id=>id,StringComparer.Ordinal).ToArray();
  public LatticeState Capture()=>new LatticeState
  {
   bootSeen=BootSeen,unlockedModules=CaptureIds(installed),activeModules=CaptureIds(enabled),
   loadedPrograms=CaptureIds(programs),scannedIds=CaptureIds(discoveries)
  };

  public void Restore(LatticeState state,bool continuing)
  {
   BootSeen=continuing||state?.bootSeen==true;
   // JsonUtility can materialize an empty nested object for a v4 save without Lattice data.
   // Captures from this model always record the installed starter program IDs.
   bool legacy=state?.unlockedModules==null||state.unlockedModules.Length==0;
   RestoreIds(installed,state?.unlockedModules);
   RestoreIds(enabled,state?.activeModules);
   RestoreIds(programs,state?.loadedPrograms);
   RestoreIds(discoveries,state?.scannedIds);
   foreach(var module in Modules)
    if(module.starter)
    {
     installed.Add(module.id);
     if(legacy)
     {
      var requested=module.kind==LatticeModuleKind.Program?programs:enabled;
      requested.Add(module.id);
     }
    }
   Reconcile();
   Changed?.Invoke();
  }

  static void RestoreIds(HashSet<string> target,string[] ids)
  {
   target.Clear();
   foreach(var id in ids??Array.Empty<string>())
    if(!string.IsNullOrWhiteSpace(id))target.Add(id);
  }
 }
}
