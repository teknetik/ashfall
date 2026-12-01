using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Resolve IL operands to stable names, so adding a UI cache field does not
// falsely report every subsequently renumbered metadata token as a code change.
static class NormalizedRuntimeDelta
{
    static Dictionary<string,string> aliases=new Dictionary<string,string>();
    static string Canon(string value)
    {
        if(!value.Contains("AthenHill.OcularHud",StringComparison.Ordinal))return value;
        foreach(var pair in aliases.OrderByDescending(p=>p.Key.Length))value=value.Replace(pair.Key,pair.Value,StringComparison.Ordinal);
        return value;
    }
    static Dictionary<string,string> GeneratedAliases(IEnumerable<TypeDefinition> all)
    {
        var types=all.ToArray();
        var ocular=types.Single(t=>t.FullName=="AthenHill.OcularHud");
        var result=new Dictionary<string,string>();
        foreach(var type in types.Where(t=>t.FullName==ocular.FullName||t.FullName.StartsWith(ocular.FullName+"/",StringComparison.Ordinal)))
        {
            bool generated=type.CustomAttributes.Any(a=>a.AttributeType.FullName=="System.Runtime.CompilerServices.CompilerGeneratedAttribute");
            var iterator=Regex.Match(type.Name,@"^<([^>]+)>d__\d+$");
            if(generated&&iterator.Success)result.Add(type.FullName,"AthenHill.OcularHud/<"+iterator.Groups[1].Value+">d__#");
            var display=Regex.Match(type.Name,@"^<>c__DisplayClass\d+_(\d+)$");
            if(generated&&display.Success)
            {
                var owners=type.Methods.Select(m=>Regex.Match(m.Name,@"^<([^>]+)>"))
                    .Where(m=>m.Success).Select(m=>m.Groups[1].Value).Distinct().ToArray();
                if(owners.Length==0)
                    owners=ocular.Methods.Where(m=>!m.Name.StartsWith("<",StringComparison.Ordinal)&&m.HasBody&&
                        (m.Body.Variables.Any(v=>v.VariableType.FullName.Contains(type.FullName,StringComparison.Ordinal))||
                         m.Body.Instructions.Any(i=>i.Operand is MemberReference member&&member.FullName.Contains(type.FullName,StringComparison.Ordinal))))
                        .Select(m=>m.Name).Distinct().ToArray();
                if(owners.Length!=1)throw new InvalidDataException("Ambiguous generated owner: "+type.FullName);
                result.Add(type.FullName,"AthenHill.OcularHud/<>c__DisplayClass_"+owners[0]+"_"+display.Groups[1].Value);
            }
            foreach(var method in type.Methods)
            {
                if(!generated&&!method.CustomAttributes.Any(a=>a.AttributeType.FullName=="System.Runtime.CompilerServices.CompilerGeneratedAttribute"))continue;
                var local=Regex.Match(method.Name,@"^<([^>]+)>g__([^|]+)\|(\d+)_(\d+)$");
                if(local.Success)result.Add(type.FullName+"::"+method.Name,type.FullName+"::<"+local.Groups[1].Value+">g__"+local.Groups[2].Value+"|#_"+local.Groups[4].Value);
                var lambda=Regex.Match(method.Name,@"^<([^>]+)>b__(\d+)_(\d+)$");
                if(!lambda.Success)continue;
                string owner=lambda.Groups[1].Value,index=lambda.Groups[3].Value;
                result.Add(type.FullName+"::"+method.Name,type.FullName+"::<"+owner+">b__#_"+index);
                string field="<>9__"+lambda.Groups[2].Value+"_"+index;
                if(type.Fields.Any(f=>f.Name==field))result.Add(type.FullName+"::"+field,type.FullName+"::<>9__"+owner+"_"+index);
            }
        }
        return result;
    }
    static string Digest(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    static IEnumerable<TypeDefinition> Types(TypeDefinition type)
    {
        yield return type;
        foreach(var child in type.NestedTypes)
            foreach(var nested in Types(child))yield return nested;
    }
    static string Operand(object value) => value switch {
        null => "",
        Instruction i => "IL:"+i.Offset,
        Instruction[] items => "ILs:"+string.Join(",",items.Select(i=>i.Offset)),
        MethodReference m => "Method:"+Canon(m.FullName),
        FieldReference f => "Field:"+Canon(f.FullName),
        TypeReference t => "Type:"+Canon(t.FullName),
        ParameterDefinition p => "Parameter:"+p.Index+":"+Canon(p.ParameterType.FullName),
        VariableDefinition v => "Variable:"+v.Index+":"+Canon(v.VariableType.FullName),
        CallSite c => "CallSite:"+c.ToString(),
        string s => "String:"+Convert.ToHexString(Encoding.UTF8.GetBytes(s)),
        IFormattable f => f.ToString(null,CultureInfo.InvariantCulture),
        _ => value.ToString()
    };
    static (Dictionary<string,string> methods,Dictionary<string,string> fields,Dictionary<string,string> generatedAliases) Read(string path)
    {
        using var assembly=AssemblyDefinition.ReadAssembly(path,new ReaderParameters { ReadSymbols=false });
        var types=assembly.MainModule.Types.SelectMany(Types).ToArray();
        aliases=GeneratedAliases(types);
        var methods=new Dictionary<string,string>();var fields=new Dictionary<string,string>();
        foreach(var type in types)
        {
            foreach(var field in type.Fields)
                fields.Add(Canon(field.FullName),field.Attributes+"|"+(field.HasConstant?Operand(field.Constant):""));
            foreach(var method in type.Methods)
            {
                var text=new StringBuilder().Append(method.Attributes).Append('|').Append(method.ImplAttributes);
                if(method.HasBody)
                {
                    var body=method.Body;text.Append('|').Append(body.MaxStackSize).Append('|').Append(body.InitLocals);
                    foreach(var local in body.Variables)text.Append('|').Append(Canon(local.VariableType.FullName));
                    foreach(var instruction in body.Instructions)
                        text.Append('|').Append(instruction.Offset).Append(':').Append(instruction.OpCode.Code).Append(':').Append(Operand(instruction.Operand));
                    foreach(var region in body.ExceptionHandlers)
                        text.Append('|').Append(region.HandlerType).Append(':').Append(Operand(region.TryStart)).Append(':').Append(Operand(region.TryEnd))
                            .Append(':').Append(Operand(region.HandlerStart)).Append(':').Append(Operand(region.HandlerEnd))
                            .Append(':').Append(Operand(region.FilterStart)).Append(':').Append(Operand(region.CatchType));
                }
                methods.Add(Canon(method.FullName),Digest(Encoding.UTF8.GetBytes(text.ToString())));
            }
        }
        return (methods,fields,aliases);
    }
    static int Main(string[] args)
    {
        var before=Read(args[0]);var after=Read(args[1]);var permitted=args.Skip(2).ToHashSet();
        var added=after.methods.Keys.Except(before.methods.Keys).OrderBy(x=>x).ToArray();
        var removed=before.methods.Keys.Except(after.methods.Keys).OrderBy(x=>x).ToArray();
        var changed=before.methods.Keys.Intersect(after.methods.Keys).Where(k=>before.methods[k]!=after.methods[k]).OrderBy(x=>x).ToArray();
        var addedFields=after.fields.Keys.Except(before.fields.Keys).OrderBy(x=>x).ToArray();
        var removedFields=before.fields.Keys.Except(after.fields.Keys).OrderBy(x=>x).ToArray();
        var changedFields=before.fields.Keys.Intersect(after.fields.Keys).Where(k=>before.fields[k]!=after.fields[k]).OrderBy(x=>x).ToArray();
        var passed=added.Length==0&&removed.Length==0&&removedFields.Length==0&&changedFields.Length==0&&permitted.SetEquals(changed);
        Console.WriteLine(JsonSerializer.Serialize(new {passed,
            scope="Method IL normalized to stable member/type names, signatures, flags, stack, locals and exception regions. Only OcularHud CompilerGenerated type/member ordinals are canonicalized by owning source method; literal strings and numeric IL operands remain exact. Field signatures/flags/constants compared separately.",
            beforeAssemblySha256=Digest(File.ReadAllBytes(args[0])),afterAssemblySha256=Digest(File.ReadAllBytes(args[1])),
            beforeMethodCount=before.methods.Count,afterMethodCount=after.methods.Count,unchangedMethods=before.methods.Count-changed.Length,
            permittedMethods=permitted.OrderBy(x=>x).ToArray(),added,removed,changed,addedFields,removedFields,changedFields,
            generatedAliasesBefore=before.generatedAliases,generatedAliasesAfter=after.generatedAliases
        },new JsonSerializerOptions {WriteIndented=true}));
        return passed?0:1;
    }
}
