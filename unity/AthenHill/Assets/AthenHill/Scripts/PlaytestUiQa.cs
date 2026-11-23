#if UNITY_EDITOR || DEBUG
using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Development-bridge operations for the playtest-fix interface checks (23 Nov 2026, check_playtest_ui_native.py):
 ///   dev.ui.xp {amount}                      grant experience (levels up like a kill)
 ///   dev.ui.quickLoot {on}                   the QA fast path: E and searches take everything straight to the pack
 ///   dev.ui.cache {items:[{itemId,quantity}], source}   leave a salvage cache 1.6 m in front of the player
 ///   dev.ui.stash                            lease the home if needed and open its locker (from play)
 ///   dev.ui.save                             write the save now
 /// Development players only, like every dev.* command.
 public static class PlaytestUiQa
 {
  public static DevBridgeCommands.Result Execute(string action,JObject command,GameSession session)
  {
   switch(action)
   {
    case "dev.ui.xp":
    {
     var t=command["amount"];if(t==null||t.Type!=JTokenType.Integer)return DevBridgeCommands.Result.Fail("invalid_argument","amount must be an integer.");
     int amount=(int)t;if(amount<1||amount>10000)return DevBridgeCommands.Result.Fail("invalid_range","amount is 1–10000.");
     if(session.Character==null)return DevBridgeCommands.Result.Fail("unavailable","No character model.");
     if(!session.Character.GrantExperience(amount,out var reason))return DevBridgeCommands.Result.Fail("refused",reason);
     return DevBridgeCommands.Result.Ok();
    }
    case "dev.ui.quickLoot":
    {
     var t=command["on"];if(t==null||t.Type!=JTokenType.Boolean)return DevBridgeCommands.Result.Fail("invalid_argument","on must be a JSON boolean.");
     LootPanel.QuickLoot=(bool)t;return DevBridgeCommands.Result.Ok();
    }
    case "dev.ui.cache":
    {
     if(session.State!=CityState.Play)return DevBridgeCommands.Result.Fail("invalid_state","Drop a test cache from play.");
     var crafting=session.GetComponent<CraftingSession>();if(!crafting||!session.player)return DevBridgeCommands.Result.Fail("unavailable","No crafting session or player.");
     var list=new List<ItemStack>();
     if(command["items"] is JArray items)foreach(var i in items.OfType<JObject>())
     {
      var id=i["itemId"]?.Type==JTokenType.String?(string)i["itemId"]:null;int q=i["quantity"]?.Type==JTokenType.Integer?(int)i["quantity"]:0;
      if(id==null||session.Shop.Spec(id)==null||q<1||q>99)return DevBridgeCommands.Result.Fail("unknown_item","Each item needs a catalogue itemId and a quantity 1–99.");
      list.Add(new ItemStack(id,q));
     }
     if(list.Count==0)return DevBridgeCommands.Result.Fail("invalid_argument","items is empty.");
     var p=session.player.transform;var fwd=session.player.visual?session.player.visual.forward:p.forward;fwd.y=0;if(fwd.sqrMagnitude<.01f)fwd=Vector3.forward;
     var cache=crafting.DropCache(p.position+fwd.normalized*1.6f,list,command["source"]?.Type==JTokenType.String?(string)command["source"]:"Test cache");
     return cache?DevBridgeCommands.Result.Ok():DevBridgeCommands.Result.Fail("unavailable","No cache prefab.");
    }
    case "dev.ui.stash":
    {
     var home=session.Home;if(!home)return DevBridgeCommands.Result.Fail("unavailable","No home in this scene.");
     if(!session.HasFlag(WardHome.LeasedFlag))session.SetFlag(WardHome.LeasedFlag);
     session.OpenStash(home);
     return session.State==CityState.Stash?DevBridgeCommands.Result.Ok():DevBridgeCommands.Result.Fail("invalid_state","Open the locker from play.");
    }
    case "dev.ui.save":
    {
     var save=session.GetComponent<WardSaveGame>();
     return save&&save.SaveNow("qa")?DevBridgeCommands.Result.Ok():DevBridgeCommands.Result.Fail("unavailable","The save is not ready.");
    }
   }
   return DevBridgeCommands.Result.Fail("unknown_action","Unknown dev.ui operation.");
  }
 }
}
#endif
