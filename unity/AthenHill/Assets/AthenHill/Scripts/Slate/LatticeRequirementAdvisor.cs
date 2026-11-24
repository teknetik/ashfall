using System;
using System.Collections.Generic;
using System.Linq;

namespace AthenHill
{
 public static class LatticeRequirementAdvisor
 {
  public static string Answer(string question,CharacterModel character,ShopModel pack,CraftingModel crafting)
  {
   if(character==null||pack==null||string.IsNullOrWhiteSpace(question))return null;
   var words=new HashSet<string>(SlateArchive.Tokens(question));
   if(!words.Overlaps(new[]{"equip","fit","wear","wield","requirement"}))return null;
   var known=new HashSet<string>(pack.Carried.Select(k=>k.Key),StringComparer.Ordinal);
   known.UnionWith(character.EquippedItems.Values);
   if(crafting!=null)
    foreach(string recipe in crafting.KnownRecipes)
    {
     string output=crafting.Recipe(recipe)?.outputItemId;
     if(!string.IsNullOrEmpty(output))known.Add(output);
    }
   var matches=known.Select(id=>pack.Spec(id)).Where(i=>i!=null&&character.Equipment(i.id)?.slots?.Length>0)
    .Select(i=>new{item=i,score=SlateArchive.Tokens(i.name).Distinct().Count(words.Contains)})
    .Where(m=>m.score>0).OrderByDescending(m=>m.score).ThenBy(m=>m.item.id,StringComparer.Ordinal).ToList();
   if(matches.Count==0)return "Name a piece of equipment in your pack, loadout or known schematics to check its fitting requirements.";
   var best=matches.TakeWhile(m=>m.score==matches[0].score).ToList();
   if(best.Count>1)return "Which item? "+string.Join(", ",best.Select(m=>m.item.name))+".";
   var target=best[0].item;
   var hardware=character.Equipment(target.id);
   string fitted=hardware.slots.FirstOrDefault(s=>character.Equipped(s)==target.id);
   if(fitted!=null)return target.name+" is fitted in "+fitted+".";
   string slot=hardware.slots.FirstOrDefault(s=>string.IsNullOrEmpty(character.Equipped(s)))??hardware.slots[0];
   var stats=character.StatsBeforeFit(slot);
   var lines=new List<string>{target.name+" · "+slot};
   foreach(var r in hardware.requirements??Array.Empty<CharacterRequirement>())
   {
    if(r==null||string.IsNullOrEmpty(r.stat))continue;
    var current=stats.TryGetValue(r.stat,out var stat)?stat.finalValue:0;
    string label=character.Data.Label(r.stat);
    float missing=r.minimum-current;
    lines.Add(missing>.0001f?$"{label} {current:0.##} / {r.minimum:0.##}. Need {missing:0.##} more.":$"{label} {current:0.##} / {r.minimum:0.##}. Met.");
    if(missing<=.0001f)continue;
    var skill=character.Data.skills.FirstOrDefault(s=>s.id==r.stat);
    if(skill!=null&&character.TrainedSkill(r.stat)<skill.maximum)
     lines.Add($"Train {label} in Stats. Each step adds up to {skill.trainingStep} base for {skill.cost} skill points. Available {character.SkillPoints}.");
    var attribute=character.Data.attributes.FirstOrDefault(a=>a.id==r.stat);
    if(attribute!=null&&character.BaseAttribute(r.stat)<attribute.maximum)
     lines.Add($"Raise {label} in Stats. Each base point costs {attribute.cost} attribute points. Available {character.AttributePoints}.");
    if(skill!=null)
     foreach(var dep in skill.dependencies??Array.Empty<CharacterDependency>())
      if(dep!=null&&dep.factor>0&&character.Data.attributes.Any(a=>a.id==dep.stat&&character.BaseAttribute(a.id)<a.maximum))
       lines.Add($"{character.Data.Label(dep.stat)} contributes {dep.factor:0.##} base {label} per point.");
    int beforeGear=lines.Count;
    foreach(var id in known.OrderBy(x=>x,StringComparer.Ordinal))
    {
     if(id==target.id||character.IsEquipped(id))continue;
     var gear=character.Equipment(id);
     if(gear!=null&&(gear.slots==null||gear.slots.All(s=>s==slot)))continue;
     var bonuses=gear?.modifiers??character.Modification(id)?.modifiers;
     var bonus=bonuses?.FirstOrDefault(m=>m!=null&&m.stat==r.stat&&(m.flat>0||m.percent>0));
     if(bonus==null)continue;
     string change=string.Join(" and ",new[]{bonus.flat==0?null:$"{bonus.flat:+0.##;-0.##}",bonus.percent==0?null:$"{bonus.percent:+0.##%;-0.##%}"}.Where(x=>x!=null));
     lines.Add($"{pack.Spec(id)?.name??id} ({(pack.Quantity(id)>0?"in pack":"known schematic")}) lists {change} {label} when fitted and operating.");
    }
    if(lines.Count==beforeGear)lines.Add($"No carried equipment or known schematic lists an additional {label} bonus.");
   }
   if(character.CanEquip(target.id,slot,out string reason))lines.Add("Ready to fit from your pack.");
   else if(!reason.StartsWith("Requires ",StringComparison.Ordinal))lines.Add(reason);
   return string.Join("\n",lines);
  }
 }
}
