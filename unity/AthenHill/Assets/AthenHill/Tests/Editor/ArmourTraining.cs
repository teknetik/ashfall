using NUnit.Framework;
namespace AthenHill.Tests
{
 /// 24 Nov 2026: every armour piece has equip requirements (Armour Handling 15–30, Strength 11–12 for the leg plates
 /// and the plate carrier). Tests that wear armour train the colonist to them first, as a player spends points.
 static class ArmourTraining
 {
  public static void Train(CharacterModel c)
  {
   for(int i=0;i<4&&c.Attribute("strength")<12;i++)if(!c.TryRaiseAttribute("strength",out _))break;
   for(int i=0;i<40&&c.Skill("armourHandling")<30;i++)if(!c.TryRaiseSkill("armourHandling",out _))break;
   Assert.That(c.Skill("armourHandling"),Is.GreaterThanOrEqualTo(30f),"enough skill points for Armour Handling 30");
   Assert.That(c.Attribute("strength"),Is.GreaterThanOrEqualTo(12f),"enough attribute points for Strength 12");
  }
 }
}
