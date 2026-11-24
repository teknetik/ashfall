using System;
using UnityEngine;
namespace AthenHill
{
 /// requires: a QuestConditions expression (empty = always offered). setFlag: a story flag recorded (and saved) when the
 /// choice is taken. action: "" (go to next), "close", "shop" (this colonist's counter) or "fabricator" (the workbench
 /// the colonist keeps, NpcAgent.workbench).
 [Serializable] public class DialogueChoice {public string id,label,next,action;[Tooltip("QuestConditions expression; empty = always offered.")]public string requires;public string setFlag;}
 [Serializable] public class DialogueNode {public string id,title;[TextArea(3,8)]public string text;[Tooltip("Offline spoken take for this node; the text remains the subtitle and fallback.")]public AudioClip voice;public DialogueChoice[] choices;}
 /// A conversation opening: the first entry whose condition holds picks the node the colonist greets with.
 [Serializable] public class DialogueEntry {public string node;[Tooltip("QuestConditions expression; empty = always.")]public string requires;}
 /// What this colonist's counter offers ("shop" choices). Basic General shows all three lists.
 [Serializable] public class ShopProfile
 {
  public string title="Basic General",subtitle="Mira · Supplies, parts and salvage";
  [Tooltip("Tradeable catalog items with a buy price, including supplies and equipment.")]public bool supplies=true;
  [Tooltip("Common and uncommon crafting parts at their parts price.")]public bool parts=true;
  [Tooltip("Raw salvage bought at its sell price.")]public bool salvage=true;
  [Tooltip("When set, the supplies list (buying and selling) holds only items carrying one of these tags (Field Supply: field_supply). Empty = every supply item.")]
  public string[] stockTags=new string[0];
  [Tooltip("Items carrying any of these tags are never traded at this counter (Basic General leaves field_supply_only to Field Supply).")]
  public string[] excludeTags=new string[0];
  [Tooltip("Digital magazine shelf: magazines (items tagged magazine) download their schematics to the field slate.")]
  public bool magazines;
  [Tooltip("Hand-made goods (items tagged made) this trader buys, by tag (made:weapon, made:component, made:armour, made:pack). Made goods sell only to a trader that names one of their tags (crafting depth, 23 Nov 2026).")]
  public string[] buysMade=new string[0];
  public bool BuysMade(ItemSpec item)
  {
   if(item==null||buysMade==null)return false;
   foreach(var tag in buysMade)if(!string.IsNullOrEmpty(tag)&&item.HasTag(tag))return true;
   return false;
  }
  public bool Stocks(ItemSpec item)
  {
   if(item==null)return false;
   if(excludeTags!=null)foreach(var tag in excludeTags)if(!string.IsNullOrEmpty(tag)&&item.HasTag(tag))return false;
   if(stockTags==null||stockTags.Length==0)return true;
   foreach(var tag in stockTags)if(!string.IsNullOrEmpty(tag)&&item.HasTag(tag))return true;
   return false;
  }
 }
 [CreateAssetMenu(menuName="Athen Hill/NPC definition")]
 public class NpcDefinition : ScriptableObject
 {
  public string id,displayName,role;
  [Tooltip("Openings tried in order; none matching (or none listed) opens at \"greeting\".")]
  public DialogueEntry[] entries=new DialogueEntry[0];
  public DialogueNode[] nodes;
  public ShopProfile shop=new ShopProfile();
  [Header("First visit (23 Nov 2026)")]
  [Tooltip("Item handed over the first time the player talks to this colonist on the city visit (empty = none).")]
  public string firstVisitGift="";
  [Min(1)]public int firstVisitGiftCount=1;
 }
}
