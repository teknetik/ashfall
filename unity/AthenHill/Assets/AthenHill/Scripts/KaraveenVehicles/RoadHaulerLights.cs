using UnityEngine;
namespace AthenHill
{
 /// Authored vehicle lamps. LightBudget counts these script-owned lamps as unmanaged and reduces other real lamps.
 [DefaultExecutionOrder(950)]
 public sealed class RoadHaulerLights:MonoBehaviour
 {
  public YardMuleVehicle vehicle;
  public RoadHaulerMechanisms mechanisms;
  public CityTimeOfDay clock;
  public Light[] headlights=System.Array.Empty<Light>();
  public Light serviceLamp;
  [Min(0)]public float headlightIntensity=2.6f,serviceIntensity=1.25f;
  void Update()
  {
   float night=clock?Mathf.InverseLerp(.08f,.35f,clock.LampStrength):1;
   bool on=vehicle&&vehicle.IsOccupied&&night>.01f;
   foreach(var lamp in headlights)if(lamp){lamp.enabled=on;lamp.intensity=headlightIntensity*night;}
   bool service=vehicle&&!vehicle.IsOccupied&&mechanisms&&mechanisms.leftService.weight>.2f&&night>.01f;
   if(serviceLamp){serviceLamp.enabled=service;serviceLamp.intensity=serviceIntensity*night;}
  }
  void OnDisable(){foreach(var lamp in headlights)if(lamp)lamp.enabled=false;if(serviceLamp)serviceLamp.enabled=false;}
 }
}
