using System.Linq;
using UnityEngine.UIElements;
namespace AthenHill
{
 static class RecipePinView
 {
  public static string Progress(CraftingModel model,ItemSpec item)
  {
   var pinned=model?.PinnedRecipe;
   if(pinned==null||item==null||!model.PendingInputs(pinned).Any(input=>input!=null&&RecipePartProgress.Matches(input,item)))return "";
   var matches=model.PartsFor(pinned).Where(part=>RecipePartProgress.Matches(part.Input,item))
    .Select(part=>(part.Input.kind=="tag"?CraftingText.InputName(model,part.Input)+" · ":"")+part.Counts).Distinct().ToArray();
   return matches.Length==0?"":pinned.name+"\n"+string.Join("\n",matches);
  }

  public static void UpdateLock(Button button,GameSession session,string id,bool show,string label="")
  {
   button.style.display=show?DisplayStyle.Flex:DisplayStyle.None;
   if(!show)return;
   bool locked=session.Locks.IsLocked(id);
   button.text=(locked?"Unlock":"Lock")+label;
   var name=session.Shop.Spec(id)?.name??id;
   button.tooltip=locked?$"Unlock {name} for bulk storage and sale.":$"Keep {name} when storing or selling items.";
  }
 }
}
