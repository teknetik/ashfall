using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 // A copy of the scavenger's bearings. West is left, north is up, as on the world map.
 public sealed class FreightSketch : VisualElement
 {
  public FreightSketch()
  {
   name="freight-sketch";
   pickingMode=PickingMode.Ignore;
   AddToClassList("freight-sketch");
   generateVisualContent+=Draw;
   Caption("FREIGHT · THIRD NIGHT",3,2);
   Caption("Wash notch",5,63);
   Caption("Leaning spar",40,63);
   Caption("Cairn",78,63);
  }

  void Caption(string text,float left,float top)
  {
   var label=new Label(text){pickingMode=PickingMode.Ignore};
   label.AddToClassList("freight-sketch-label");
   label.style.left=Length.Percent(left);
   label.style.top=Length.Percent(top);
   Add(label);
  }

  void Draw(MeshGenerationContext context)
  {
   var pen=context.painter2D;
   float w=contentRect.width,h=contentRect.height;
   if(w<=0||h<=0)return;
   Vector2 Point(float x,float y)=>new Vector2(x*w,y*h);
   void Stroke(params Vector2[] points)
   {
    pen.BeginPath();
    pen.MoveTo(points[0]);
    for(int i=1;i<points.Length;i++)pen.LineTo(points[i]);
    pen.Stroke();
   }

   pen.strokeColor=new Color(.67f,.61f,.48f);
   pen.lineWidth=1.5f;
   Stroke(Point(.03f,.49f),Point(.09f,.40f),Point(.14f,.42f),Point(.18f,.54f),Point(.23f,.40f),
    Point(.31f,.35f),Point(.39f,.44f),Point(.55f,.42f),Point(.68f,.48f),Point(.78f,.52f),Point(.96f,.47f));
   pen.strokeColor=new Color(.88f,.74f,.47f);
   pen.lineWidth=2.5f;
   Stroke(Point(.43f,.59f),Point(.40f,.29f),Point(.46f,.31f));
   Stroke(Point(.42f,.41f),Point(.45f,.38f));
   Stroke(Point(.42f,.45f),Point(.45f,.42f));
   Stroke(Point(.17f,.56f),Point(.20f,.59f));
   Stroke(Point(.78f,.59f),Point(.80f,.53f),Point(.88f,.53f),Point(.91f,.59f),Point(.78f,.59f));
   Stroke(Point(.81f,.52f),Point(.83f,.45f),Point(.86f,.46f),Point(.88f,.52f));
  }
 }
}
