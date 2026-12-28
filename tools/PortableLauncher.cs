using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;

[assembly: AssemblyTitle("Apple Cast")]
[assembly: AssemblyDescription("Apple Cast for Windows x64")]
internal static class PortableLauncher
{
    static Stream Resource(string name)
    {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }

    static string Hash(Stream stream)
    {
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }

    static string ReadManifest(Dictionary<string, string> files)
    {
        string id;
        using (var stream = Resource("Manifest")) id = Hash(stream);
        using (var reader = new StreamReader(Resource("Manifest"), Encoding.UTF8))
        {
            string line;
            while ((line = reader.ReadLine()) != null)
            {
                string name = line.Substring(66);
                if (name.IndexOfAny(new char[] { '\\', ':', '\0' }) >= 0 ||
                    Array.Exists(name.Split('/'), s => s == "" || s == "." || s == ".."))
                    throw new InvalidDataException(name);
                files.Add(name, line.Substring(0, 64));
            }
        }
        foreach (string name in new[] { "AppleCast.exe", "components/base_library.zip",
                  "runtime/msys64/ucrt64/bin/uxplay-animated.exe", "tools/AirDrop.cmd",
                  "tools/cards-airdrop.ps1", "tools/check-airdrop.ps1", "tools/setup-airdrop.ps1", "runtime/airdrop/nekodrop-engine.exe" })
            if (!files.ContainsKey(name)) throw new InvalidDataException(name);
        return id.Substring(0, 24);
    }

    // With no output directory this is the build-time self-check. It never launches the app.
    static void ReadPackage(Dictionary<string, string> files, string directory)
    {
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using (var archive = new ZipArchive(Resource("Files"), ZipArchiveMode.Read))
        {
            foreach (var entry in archive.Entries)
            {
                string name = entry.FullName;
                if (!files.ContainsKey(name) || !seen.Add(name)) throw new InvalidDataException(name);
                using (var source = entry.Open())
                {
                    if (directory == null)
                    {
                        if (Hash(source) != files[name]) throw new InvalidDataException(name);
                    }
                    else
                    {
                        string path = Path.Combine(directory, name);
                        Directory.CreateDirectory(Path.GetDirectoryName(path));
                        using (var dest = new FileStream(path, FileMode.CreateNew, FileAccess.Write))
                            source.CopyTo(dest);
                    }
                }
            }
        }
        if (seen.Count != files.Count) throw new InvalidDataException("Incomplete Apple Cast package.");
    }

    static void CheckCache(Dictionary<string, string> files, string directory)
    {
        foreach (var file in files)
        {
            string path = Path.Combine(directory, file.Key);
            using (var input = File.OpenRead(path))
                if (Hash(input) != file.Value) throw new InvalidDataException("文件校验失败\n" + path);
        }
    }

    internal static string Prepare(string parent, string id, Dictionary<string, string> files)
    {
        Directory.CreateDirectory(parent);
        string folder = Path.Combine(parent, id);
        if (!Directory.Exists(folder))
        {
            // Publish only a complete, verified directory even on two simultaneous launches.
            string stage = Path.Combine(parent, ".tmp-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(stage);
            try
            {
                ReadPackage(files, stage);
                CheckCache(files, stage);
                try { Directory.Move(stage, folder); return folder; }
                catch (IOException) { if (!Directory.Exists(folder)) throw; }
            }
            finally
            {
                if (Directory.Exists(stage)) Directory.Delete(stage, true);
            }
        }
        CheckCache(files, folder);
        return folder;
    }

    [STAThread]
    static int Main(string[] args)
    {
        bool check = args.Length == 1 && args[0] == "--verify-package";
        try
        {
            var files = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            string id = ReadManifest(files);
            if (check) { ReadPackage(files, null); return 0; }
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (String.IsNullOrEmpty(local)) throw new DirectoryNotFoundException("LocalAppData");
            string folder = Prepare(Path.Combine(local, "Apple Cast", "packages"), id, files);
            var info = new ProcessStartInfo(Path.Combine(folder, "AppleCast.exe"));
            info.WorkingDirectory = folder;
            info.UseShellExecute = false;
            info.EnvironmentVariables["APPLECAST_PORTABLE"] = "1";
            Process.Start(info);
            return 0;
        }
        catch (Exception error)
        {
            if (check) Console.Error.WriteLine(error);
            else MessageBox.Show("无法打开 Apple Cast。请检查本机可用空间和文件完整性。\n\n" +
                                 error.Message, "Apple Cast", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
