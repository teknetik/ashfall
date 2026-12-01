using System;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{ReadSymbols=true});
IEnumerable<TypeDefinition> All(IEnumerable<TypeDefinition> ts){foreach(var t in ts){yield return t;foreach(var c in All(t.NestedTypes))yield return c;}}
foreach(var t in All(module.Types))foreach(var m in t.Methods){
 if(!m.HasBody||m.Name!="DepthFirstOnVisualsChanged")continue;
 Console.WriteLine(m.FullName);
 foreach(var instruction in m.Body.Instructions){var sp=m.DebugInformation.GetSequencePoint(instruction);if(sp!=null)Console.WriteLine("LINE "+sp.StartLine);Console.WriteLine(instruction);}
}
