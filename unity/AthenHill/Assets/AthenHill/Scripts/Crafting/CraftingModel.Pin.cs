using System;
using System.Collections.Generic;
using System.Linq;
namespace AthenHill
{
 public partial class CraftingModel
 {
  public string PinnedRecipeId {get;private set;}
  public CraftRecipe PinnedRecipe=>PinnedRecipeId==null?null:Recipe(PinnedRecipeId);

  /// A single known schematic can be pinned. Passing null clears the pin.
  public bool SetPinnedRecipe(string id)
  {
   if(id==PinnedRecipeId||id!=null&&!Knows(id))return false;
   PinnedRecipeId=id;
   Changed?.Invoke();
   return true;
  }

  public IReadOnlyList<RecipePartProgress> PartsFor(CraftRecipe recipe)
  {
   if(recipe==null)return Array.Empty<RecipePartProgress>();
   var requirements=PendingInputs(recipe)
    .Where(input=>input!=null&&input.quantity>0).ToArray();
   var covered=new CraftIngredient[requirements.Length];
   // Protect exact parts before filling interchangeable tags. The allocator can reassign earlier
   // choices while counting coverage, so one item is never counted toward two requirements.
   foreach(int i in Enumerable.Range(0,requirements.Length).OrderBy(i=>requirements[i].kind!="item"))
   {
    var input=requirements[i];
    var line=new CraftIngredient{kind=input.kind,id=input.id};
    covered[i]=line;
    int limit=Math.Min(Available(input),input.quantity);
    while(line.quantity<limit)
    {
     line.quantity++;
     if(IngredientAllocator.TryAllocate(covered.Where(x=>x!=null&&x.quantity>0).ToArray(),items,Pool,out _))continue;
     line.quantity--;
     break;
    }
   }
   return requirements.Select((input,i)=>new RecipePartProgress(input,
    (int)Math.Min(int.MaxValue,MatchingItems(input).Sum(item=>(long)pack.Quantity(item.id))),
    FromReserve(input),input.quantity-covered[i].quantity)).ToArray();
  }

  public IReadOnlyList<CraftIngredient> PendingInputs(CraftRecipe recipe)
   =>recipe==null?Array.Empty<CraftIngredient>():OnBenchRecipe(recipe.id)?AssemblyWaitingFor:recipe.inputs??Array.Empty<CraftIngredient>();

  public IEnumerable<ItemSpec> MatchingItems(CraftIngredient input)=>items.Where(item=>RecipePartProgress.Matches(input,item));
 }

 public readonly struct RecipePartProgress
 {
  public readonly CraftIngredient Input;
  public readonly int Carried,Locker,Needed;
  public RecipePartProgress(CraftIngredient input,int carried,int locker,int needed)
  {Input=input;Carried=carried;Locker=locker;Needed=needed;}
  public string Counts=>$"{Carried} carried · {Locker} in locker · {Needed} still needed";
  public static bool Matches(CraftIngredient input,ItemSpec item)=>item!=null&&
   (input.kind=="item"?item.id==input.id:input.kind=="tag"&&item.HasTag(input.id));
 }
}
