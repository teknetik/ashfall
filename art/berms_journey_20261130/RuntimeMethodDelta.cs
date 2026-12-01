using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

// Offline comparison of the properly built players; never loads Unity or game code.
static class RuntimeMethodDelta
{
    static string Digest(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();

    static string TypeName(MetadataReader reader, TypeDefinitionHandle handle)
    {
        var type = reader.GetTypeDefinition(handle);
        var parent = type.GetDeclaringType();
        return parent.IsNil
            ? reader.GetString(type.Namespace) + "." + reader.GetString(type.Name)
            : TypeName(reader, parent) + "+" + reader.GetString(type.Name);
    }

    static Dictionary<string, string> ReadMethods(string path)
    {
        using var file = File.OpenRead(path);
        using var pe = new PEReader(file);
        var reader = pe.GetMetadataReader();
        var result = new Dictionary<string, string>();
        foreach (var typeHandle in reader.TypeDefinitions)
        foreach (var methodHandle in reader.GetTypeDefinition(typeHandle).GetMethods())
        {
            var method = reader.GetMethodDefinition(methodHandle);
            var key = TypeName(reader, typeHandle) + "::" + reader.GetString(method.Name)
                + ":" + Convert.ToHexString(reader.GetBlobBytes(method.Signature));
            var material = new StringBuilder().Append(method.Attributes).Append('|').Append(method.ImplAttributes);
            if (method.RelativeVirtualAddress != 0)
            {
                var body = pe.GetMethodBody(method.RelativeVirtualAddress);
                material.Append('|').Append(body.MaxStack).Append('|').Append(body.LocalVariablesInitialized)
                    .Append('|').Append(MetadataTokens.GetToken(body.LocalSignature))
                    .Append('|').Append(Convert.ToHexString(body.GetILBytes()));
                foreach (var region in body.ExceptionRegions)
                    material.Append('|').Append(region.Kind).Append(':').Append(region.TryOffset)
                        .Append(':').Append(region.TryLength).Append(':').Append(region.HandlerOffset)
                        .Append(':').Append(region.HandlerLength).Append(':').Append(region.FilterOffset)
                        .Append(':').Append(MetadataTokens.GetToken(region.CatchType));
            }
            result.Add(key, Digest(Encoding.UTF8.GetBytes(material.ToString())));
        }
        return result;
    }

    static int Main(string[] args)
    {
        var before = ReadMethods(args[0]);
        var after = ReadMethods(args[1]);
        var added = after.Keys.Except(before.Keys).OrderBy(x => x).ToArray();
        var removed = before.Keys.Except(after.Keys).OrderBy(x => x).ToArray();
        var changed = before.Keys.Intersect(after.Keys).Where(k => before[k] != after[k]).OrderBy(x => x)
            .Select(k => new { method = k, beforeSha256 = before[k], afterSha256 = after[k] }).ToArray();
        var passed = added.Length == 0 && removed.Length == 0 && changed.Length == 1
            && changed[0].method.StartsWith("AthenHill.YardMuleVehicle::FixedUpdate:", StringComparison.Ordinal);
        Console.WriteLine(JsonSerializer.Serialize(new {
            passed,
            scope = "Raw method IL, signature, flags, stack, locals and exception-region comparison. Exact source input comparison separately covers assets and fields.",
            beforeAssemblySha256 = Digest(File.ReadAllBytes(args[0])),
            afterAssemblySha256 = Digest(File.ReadAllBytes(args[1])),
            beforeMethodCount = before.Count,
            afterMethodCount = after.Count,
            unchangedMethods = before.Keys.Intersect(after.Keys).Count(k => before[k] == after[k]),
            added, removed, changed
        }, new JsonSerializerOptions { WriteIndented = true }));
        return passed ? 0 : 1;
    }
}
